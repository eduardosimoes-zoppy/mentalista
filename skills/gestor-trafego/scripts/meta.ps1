<#
meta.ps1 - lançador do meta_api.py (e de outros scripts Python das skills de tráfego).

Por que existe: em alguns ambientes o comando "python" é o atalho da Microsoft Store
(...\WindowsApps\python.exe), que não abre fora do terminal normal. Este lançador acha um
Python de verdade e roda o script com ele.

Uso:
  powershell -NoProfile -ExecutionPolicy Bypass -File "<pasta>\meta.ps1" check
  powershell -NoProfile -ExecutionPolicy Bypass -File "<pasta>\meta.ps1" campaigns --status ACTIVE
  powershell -NoProfile -ExecutionPolicy Bypass -File "<pasta>\meta.ps1" -Script "<outro_script.py>" <args>

Ordem de busca do Python:
  1. variável META_API_PYTHON (caminho completo do python.exe);
  2. Python instalado pelo instalador oficial (%LOCALAPPDATA%\Python\pythoncore-*, %LOCALAPPDATA%\Programs\Python\Python*, C:\Python*, Program Files);
  3. o que o "py" ou o "python" apontam de verdade (sys.executable), se o atalho funcionar;
  4. Python gerenciado pelo uv (uv python find).
#>
[CmdletBinding(PositionalBinding = $false)]
param(
    [string]$Script = "",
    [Parameter(ValueFromRemainingArguments = $true)] [string[]]$Rest
)
$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Script) { $Script = Join-Path $aqui "meta_api.py" }

function Teste-Python($exe) {
    if (-not $exe -or -not (Test-Path $exe)) { return $false }
    if ($exe -like "*\WindowsApps\*") { return $false }  # atalho da Store: não serve
    try { $v = & $exe -c "import sys; print(sys.version_info[0])" 2>$null; return ($LASTEXITCODE -eq 0 -and $v -eq "3") } catch { return $false }
}

function Acha-Python {
    $cands = @()
    $env_py = [Environment]::GetEnvironmentVariable("META_API_PYTHON", "Process")
    if (-not $env_py) { $env_py = [Environment]::GetEnvironmentVariable("META_API_PYTHON", "User") }
    if ($env_py) {
        if (Teste-Python $env_py) { return $env_py }
        Write-Error "META_API_PYTHON aponta para '$env_py', que não é um Python 3 válido. Corrija o caminho (ex.: setx META_API_PYTHON `"C:\...\python.exe`")."
    }
    $cands += Get-ChildItem "$env:LOCALAPPDATA\Python\pythoncore-*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
    $cands += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
    $cands += Get-ChildItem "C:\Python*\python.exe", "$env:ProgramFiles\Python*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
    foreach ($c in $cands) { if (Teste-Python $c) { return $c } }
    foreach ($cmd in "py", "python", "python3") {
        try { $real = & $cmd -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and (Teste-Python $real)) { return $real } } catch {}
    }
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($uv) { try { $real = & $uv.Source python find 2>$null; if (Teste-Python $real) { return $real } } catch {} }
    return $null
}

$py = Acha-Python
if (-not $py) {
    Write-Host '{"error": "Nenhum Python 3 encontrado nesta maquina (o comando python aqui e so o atalho da Microsoft Store). Opcoes: (1) instalar o Python pelo site python.org ou rodar: uv python install 3.12 ; (2) se ja tem Python, apontar o caminho: setx META_API_PYTHON \"C:\\caminho\\python.exe\" e reiniciar o Claude/Codex. A API do Meta nao tem problema: so falta o interpretador."}'
    exit 3
}
$env:PYTHONUTF8 = "1"
& $py -X utf8 $Script @Rest
exit $LASTEXITCODE
