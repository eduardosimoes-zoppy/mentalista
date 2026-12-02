#Requires -Version 7.5
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$Inicio,
    [Parameter(Mandatory)][ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$Ate,
    [Parameter(Mandatory)][string]$Dados,
    [ValidateSet('meta', 'google', 'todos')][string]$Canal = 'meta',
    [ValidatePattern('^\d+$')][string[]]$Campanha = @(),
    [ValidatePattern('^\d+$')][string[]]$CampanhaConhecida = @()
)

$ErrorActionPreference = 'Stop'
$firstDate = $env:TWENTY_FIRST_REPORT_DATE
if (-not $firstDate -and $IsWindows) { $firstDate = [Environment]::GetEnvironmentVariable('TWENTY_FIRST_REPORT_DATE', 'User') }
if ($firstDate -notmatch '^\d{4}-\d{2}-\d{2}$') { throw 'Configure TWENTY_FIRST_REPORT_DATE com o primeiro dia validado no Twenty (AAAA-MM-DD).' }
$firstDay = [datetimeoffset]::Parse("${firstDate}T00:00:00-03:00")
$end = [datetimeoffset]::Parse("${Ate}T00:00:00-03:00").AddDays(1)
$start = [datetimeoffset]::Parse("${Inicio}T00:00:00-03:00")
if ($start -lt $firstDay -or $start -ge $end -or $end -gt [datetimeoffset]::UtcNow) {
    throw 'Escolha dias fechados dentro da cobertura configurada, no horário de Brasília. Para datas anteriores, use a fonte histórica.'
}
$excludedConfig = $env:TWENTY_EXCLUDED_CAMPAIGNS
if (-not $excludedConfig -and $IsWindows) { $excludedConfig = [Environment]::GetEnvironmentVariable('TWENTY_EXCLUDED_CAMPAIGNS', 'User') }
$excluded = @($excludedConfig -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
if (@($excluded | Where-Object { $_ -notmatch '^\d+$' }).Count) { throw 'TWENTY_EXCLUDED_CAMPAIGNS aceita IDs numéricos separados por vírgula.' }
$out = Get-Item -LiteralPath $Dados
if (-not $out.PSIsContainer) { throw 'Informe uma pasta para os dados agregados.' }
$metrics = @('leads', 'mql', 'sql', 'ra', 'rr', 'venda', 'receita')
$files = @('crm-fonte.json') + @($metrics | ForEach-Object { "${_}.tsv" })
foreach ($file in $files) {
    if (Test-Path -LiteralPath (Join-Path $out.FullName $file)) { throw 'Use uma pasta nova para a coleta CRM. Os dados existentes foram preservados.' }
}

$reader = Join-Path $PSScriptRoot 'read-twenty.ps1'
$utcFormat = "yyyy-MM-dd'T'HH:mm:ss'Z'"
$common = 'origin[eq]:"PAID_TRAFFIC",createdAt[gte]:{0},createdAt[lt]:{1},or(hubspotId[is]:NULL,hubspotId[eq]:"")' -f $start.UtcDateTime.ToString($utcFormat), $end.UtcDateTime.ToString($utcFormat)
$base = @('pipeline', 'origin', 'createdAt', 'hubspotId', 'utmSource', 'utmCampaign', 'utmMedium', 'utmTarget', 'name')
$leadStages = [ordered]@{mql = 'mediumTouchPipelineMqlEntrada'; sql = 'mediumTouchPipelineSqlEntrada'}
$dealStages = [ordered]@{ra = 'salesPipelineReuniaoAgendadaEntrada'; rr = 'salesPipelineReuniaoRealizadaEntrada'; venda = 'salesPipelineClosedWonEntrada'}
$leadFilter = 'and(pipeline[containsAny]:["MEDIUM_TOUCH","NO_TOUCH"],' + $common + ')'
$dealFilter = 'and(pipeline[containsAny]:["SALES"],' + $common + ')'
$leadFields = $base + @($leadStages.Values) + @('originDetail', 'mediumTouchPipeline')
$dealFields = $base + @($dealStages.Values) + @('salesPipeline', 'amount')
$leads = & $reader -Object leads -Filter $leadFilter -All -PageSize 60 -Fields $leadFields | ConvertFrom-Json -AsHashtable -DateKind String
$deals = & $reader -Object opportunities -Filter $dealFilter -All -PageSize 60 -Fields $dealFields | ConvertFrom-Json -AsHashtable -DateKind String
if (-not $leads.complete -or -not $deals.complete) { throw 'A coleta do CRM está incompleta.' }

$knownMeta = @($Campanha + $CampanhaConhecida + $excluded | Where-Object { $_.Length -ge 16 } | Sort-Object -Unique)
$counts = @{}
$audit = [ordered]@{excluidos = 0; sem_campanha = 0; sem_canal = 0; id_reconciliado = 0; etapa_sem_data = 0; valor_indisponivel = 0}
foreach ($metric in $metrics) { $counts[$metric] = @{} }

function Add-Result([string]$Metric, [string]$Campaign, [string]$Target, [string]$Day, [decimal]$Value) {
    $key = "$Campaign`t$Target`t$Day"
    $counts[$Metric][$key] = [decimal]$counts[$Metric][$key] + $Value
}

function Measure-Record($Row, [bool]$IsLead) {
    $created = [datetimeoffset]::Parse($Row.createdAt)
    $expected = if ($IsLead) { 'MEDIUM_TOUCH' -in $Row.pipeline -or 'NO_TOUCH' -in $Row.pipeline } else { 'SALES' -in $Row.pipeline }
    if ($created -lt $start -or $created -ge $end -or $Row.hubspotId -or $Row.origin -ne 'PAID_TRAFFIC' -or -not $expected) {
        throw 'O Twenty retornou um registro fora do escopo solicitado.'
    }
    $source = ([string]$Row.utmSource).Trim().ToLowerInvariant()
    $campaign = ([string]$Row.utmCampaign).Trim()
    $context = @($Row.name, $Row.utmSource, $Row.utmMedium, $Row.originDetail) -join ' '
    if ($context -match '(?i)chat[\s_.-]*(ai|ia)|whats[\s_-]*app|(^|[^a-z])wpp([^a-z]|$)|(^|[^a-z])teste|webin[aá]rio|\[(launch|eng|tr[aá]fego|live|alcance|impulsionar|pp)\]' -or $campaign -in $excluded) {
        $audit.excluidos++; return
    }
    $platform = if ($source -in @('facebook', 'fb', 'instagram', 'ig', 'meta')) { 'meta' } elseif ($source -match 'google') { 'google' }
    if (-not $platform) { $audit.sem_canal++; return }
    if ($Canal -ne 'todos' -and $platform -ne $Canal) { return }
    if ($platform -eq 'meta' -and $campaign -match '^\d{16,19}$' -and $campaign -notin $knownMeta) {
        $matchesByDistance = @($knownMeta | Where-Object { $_.Length -eq $campaign.Length -and [Math]::Abs([decimal]$_ - [decimal]$campaign) -le 16 })
        if ($matchesByDistance.Count -eq 1 -and $CampanhaConhecida.Count) { $campaign = $matchesByDistance[0]; $audit.id_reconciliado++ }
    }
    if ($campaign -in $excluded) { $audit.excluidos++; return }
    if ($campaign -notmatch '^\d+$') { $audit.sem_campanha++; return }
    if ($Campanha.Count -and $campaign -notin $Campanha) { return }

    $day = $created.ToOffset([timespan]::FromHours(-3)).ToString('yyyy-MM-dd')
    $target = ([string]$Row.utmTarget).Trim() -replace '[\t\r\n]+', ' '
    if ($IsLead) {
        Add-Result 'leads' $campaign $target $day 1
        if ('MEDIUM_TOUCH' -notin $Row.pipeline) { return }
        $stages = $leadStages
    } else { $stages = $dealStages }
    $current = if ($IsLead) { $Row.mediumTouchPipeline } else { $Row.salesPipeline }
    $stageKeys = if ($IsLead) { @{MQL = 'mql'; SQL = 'sql'} } else {
        @{REUNIAO_AGENDADA = 'ra'; REUNIAO_REALIZADA = 'rr'; CLOSED_WON = 'venda'}
    }
    if ($current -and $stageKeys.ContainsKey($current) -and -not $Row[$stages[$stageKeys[$current]]]) { $audit.etapa_sem_data++ }
    foreach ($stage in $stages.GetEnumerator()) {
        $entry = $Row[$stage.Value]
        if (-not $entry -or [datetimeoffset]::Parse($entry) -ge $end) { continue }
        Add-Result $stage.Key $campaign $target $day 1
        if ($stage.Key -eq 'venda') {
            if ($Row.amount.currencyCode -eq 'BRL' -and $null -ne $Row.amount.amountMicros) {
                Add-Result 'receita' $campaign $target $day ([decimal]$Row.amount.amountMicros / 1000000)
            } else { $audit.valor_indisponivel++ }
        }
    }
}

foreach ($lead in $leads.records) { Measure-Record $lead $true }
foreach ($deal in $deals.records) { Measure-Record $deal $false }
foreach ($metric in $metrics) {
    $lines = @("utm_campaign`tutm_target`tdata`t(valor)") + @(foreach ($key in ($counts[$metric].Keys | Sort-Object)) {
        $key + "`t" + $counts[$metric][$key].ToString([Globalization.CultureInfo]::InvariantCulture)
    })
    Set-Content -LiteralPath (Join-Path $out.FullName "${metric}.tsv") -Value $lines -Encoding utf8NoBOM
}
$report = [ordered]@{fonte = 'Twenty'; unidade_lead = 'registros do CRM'; inicio = $Inicio; ate = $Ate; canal = $Canal; irregularidades = $audit}
$report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out.FullName 'crm-fonte.json') -Encoding utf8NoBOM
[pscustomobject]@{fonte = 'Twenty'; inicio = $Inicio; ate = $Ate; totais = @($metrics | ForEach-Object {
    [pscustomobject]@{etapa = $_; valor = [decimal](($counts[$_].Values | Measure-Object -Sum).Sum)}
}); irregularidades = $audit} | ConvertTo-Json -Depth 5
