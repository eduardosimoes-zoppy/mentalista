#Requires -Version 7.5
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('leads', 'opportunities', 'people', 'companies', 'workspaceMembers')]
    [string]$Object,
    [string]$Filter,
    [ValidatePattern('^[A-Za-z][A-Za-z0-9]*$')]
    [string[]]$Fields = @('id'),
    [ValidateRange(1, 60)]
    [int]$PageSize = 25,
    [switch]$All,
    [switch]$Schema
)

$ErrorActionPreference = 'Stop'
if ($All -and [string]::IsNullOrWhiteSpace($Filter)) {
    throw 'Informe um filtro para paginar a lista completa.'
}
if ($Schema -and ($Filter -or $All -or $PSBoundParameters.ContainsKey('Fields'))) {
    throw 'Use -Schema separadamente dos parâmetros de listagem.'
}

$token = $env:TWENTY_API_KEY
if (-not $token -and $IsWindows) { $token = [Environment]::GetEnvironmentVariable('TWENTY_API_KEY', 'User') }
if (-not $token) { throw 'Configure a credencial de leitura do Twenty no ambiente.' }
$token = $token.Trim().Trim('"').Trim("'") -replace '^Bearer\s+', ''
if (-not $token -or $token -match '\s') { throw 'Formato da credencial do Twenty inválido.' }

$endpoint = $env:TWENTY_BASE_URL
if (-not $endpoint -and $IsWindows) { $endpoint = [Environment]::GetEnvironmentVariable('TWENTY_BASE_URL', 'User') }
$base = $null
if (-not [uri]::TryCreate($endpoint, [UriKind]::Absolute, [ref]$base) -or $base.Scheme -ne 'https' -or
    -not $base.Host -or $base.UserInfo -or $base.AbsolutePath -ne '/' -or $base.Query -or $base.Fragment) {
    throw 'Configure TWENTY_BASE_URL com a origem HTTPS da instância autorizada do Twenty.'
}

$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.AllowAutoRedirect = $false
$handler.UseCookies = $false
$client = [System.Net.Http.HttpClient]::new($handler)
$client.BaseAddress = $base
$client.Timeout = [TimeSpan]::FromSeconds(25)
$client.DefaultRequestHeaders.Authorization = [System.Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer', $token)
$client.DefaultRequestHeaders.Accept.ParseAdd('application/json')

function Get-TwentyJson([string]$Path) {
    try { $response = $client.GetAsync($Path).GetAwaiter().GetResult() }
    catch { throw 'Falha de conexão ou tempo esgotado na consulta ao Twenty.' }
    try {
        if (-not $response.IsSuccessStatusCode) { throw ('Twenty retornou HTTP {0} para {1}.' -f ([int]$response.StatusCode), $Object) }
        if ([string]$response.Content.Headers.ContentType.MediaType -notmatch 'json') { throw 'O Twenty retornou uma resposta fora do formato JSON.' }
        $raw = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        try { ConvertFrom-Json -InputObject $raw -AsHashtable -Depth 100 -DateKind String }
        catch { throw 'O Twenty retornou JSON inválido.' }
    } finally {
        $response.Dispose()
    }
}

try {
    if ($Schema) {
        $metadata = Get-TwentyJson 'rest/metadata/objects'
        $entry = @($metadata.data | Where-Object { $_.namePlural -eq $Object })
        if ($entry.Count -ne 1) { throw 'O objeto está ausente ou repetido nos metadados.' }
        [pscustomobject]@{
            object = $Object
            fields = @($entry[0].fields | Select-Object name, label, type, @{Name = 'options'; Expression = { @($_.options | Select-Object label, value) } })
        } | ConvertTo-Json -Depth 8
        return
    }

    $path = "rest/${Object}?limit=${PageSize}&depth=0&order_by=createdAt%5BAscNullsLast%5D"
    if ($Filter) { $path += '&filter=' + [uri]::EscapeDataString($Filter) }
    $records = [Collections.Generic.List[object]]::new()
    $ids = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    $cursors = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $cursor = $null
    $total = $null
    do {
        $pagePath = $path
        if ($cursor) { $pagePath += '&starting_after=' + [uri]::EscapeDataString($cursor) }
        $page = Get-TwentyJson $pagePath
        if ($page.data -isnot [Collections.IDictionary] -or $page.data[$Object] -isnot [array] -or $page.pageInfo.hasNextPage -isnot [bool]) {
            throw 'Formato de lista ou paginação inesperado na resposta do Twenty.'
        }
        if ($null -ne $total -and $null -ne $page.totalCount -and $page.totalCount -ne $total) {
            throw 'A quantidade de registros mudou durante a paginação. Consulte novamente.'
        }
        if ($null -ne $page.totalCount) { $total = $page.totalCount }
        foreach ($row in $page.data[$Object]) {
            if (-not $row.id -or -not $ids.Add([string]$row.id)) { throw 'A consulta retornou um ID ausente ou repetido.' }
            $projected = [ordered]@{ id = $row.id }
            foreach ($field in $Fields) {
                if (-not $row.Contains($field)) { throw "O campo $field não veio na resposta. Confira o esquema e a permissão de leitura." }
                $projected[$field] = $row[$field]
            }
            $records.Add([pscustomobject]$projected)
        }
        $hasMore = $page.pageInfo.hasNextPage
        $cursor = $page.pageInfo.endCursor
        if ($All -and $hasMore -and (-not $cursor -or -not $cursors.Add($cursor))) { throw 'A paginação do Twenty não avançou.' }
    } while ($All -and $hasMore)

    if (-not $hasMore -and $null -ne $total -and $records.Count -ne $total) {
        throw 'A quantidade de IDs da consulta difere do total informado pela API.'
    }
    [pscustomobject]@{ object = $Object; rowCount = $records.Count; totalCount = $total; complete = (-not $hasMore); records = $records.ToArray() } | ConvertTo-Json -Depth 100
} finally {
    $client.Dispose()
}
