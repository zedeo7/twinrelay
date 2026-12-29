[CmdletBinding()]
param([switch]$PrintReverseConfig)

$ErrorActionPreference = 'Stop'
$python = (Get-Command python.exe -ErrorAction Stop).Source
$codex = (Get-Command codex.exe -ErrorAction Stop).Source
$bridge = Join-Path $PSScriptRoot 'plugins/deepseek-harness/server/dsh_mcp.py'

& $python -c 'import sys; sys.exit(sys.version_info < (3, 9))'
if ($LASTEXITCODE -ne 0) { throw 'TwinRelay requires Python 3.9 or later.' }

if (-not $PrintReverseConfig) {
    & $codex plugin marketplace add $PSScriptRoot
    if ($LASTEXITCODE -ne 0) { throw 'Could not register the TwinRelay marketplace.' }
    & $codex plugin add deepseek-harness@local-dsh
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the TwinRelay plugin.' }
    Write-Host 'TwinRelay installed. Open a new Codex session to load it.'
}

[ordered]@{
    serverName = 'codex_messenger'
    transport = 'stdio'
    command = $python
    args = @($bridge, '--to-codex')
    env = @{ DSH_BRIDGE_CODEX = $codex }
    toolCallTimeoutMs = 115000
} | ConvertTo-Json -Depth 4
