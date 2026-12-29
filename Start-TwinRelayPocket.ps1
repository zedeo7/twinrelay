[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$Workspace,
    [string[]]$Project = @(),
    [ValidateSet('Local', 'LAN', 'QuickTunnel', 'NamedTunnel')]
    [string]$Mode = 'Local',
    [string]$PublicUrl,
    [string]$Cloudflared,
    [switch]$IncludeManaged,
    [switch]$DshWeb,
    [string]$DshWebHost,
    [string]$DshWebUrl,
    [ValidateRange(1, 65535)]
    [int]$Port = 8765
)

$ErrorActionPreference = 'Stop'
$python = (Get-Command python.exe -ErrorAction Stop).Source
$scriptPath = Join-Path $PSScriptRoot 'plugins/deepseek-harness/server/pocket.py'
$launchArgs = @($scriptPath, '--workspace', $Workspace, '--port', $Port)
foreach ($directory in $Project) { $launchArgs += @('--project', $directory) }
if ($IncludeManaged) { $launchArgs += '--include-managed' }
if ($DshWeb) { $launchArgs += '--dsh-web' }
if ($DshWebHost) { $launchArgs += @('--dsh-web-host', $DshWebHost) }
if ($DshWebUrl) { $launchArgs += @('--dsh-web-url', $DshWebUrl) }
switch ($Mode) {
    'LAN' { $launchArgs += '--lan' }
    'QuickTunnel' {
        $launchArgs += '--quick-tunnel'
        if ($Cloudflared) { $launchArgs += @('--cloudflared', $Cloudflared) }
    }
    'NamedTunnel' {
        if (-not $PublicUrl) { throw 'NamedTunnel requires -PublicUrl.' }
        $launchArgs += @('--public-url', $PublicUrl)
    }
}
& $python @launchArgs
exit $LASTEXITCODE
