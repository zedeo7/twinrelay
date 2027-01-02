[CmdletBinding()]
param(
    [switch]$PrintReverseConfig,
    [ValidateSet('Both', 'Codex', 'Dsh')]
    [string]$Component = 'Both',
    [string]$DshHome = (Join-Path $env:LOCALAPPDATA 'Programs\DeepSeek Harness')
)

$ErrorActionPreference = 'Stop'
$python = (Get-Command python.exe -ErrorAction Stop).Source
$bridge = Join-Path $PSScriptRoot 'plugins/deepseek-harness/server/dsh_mcp.py'
$dshBundle = Join-Path $PSScriptRoot 'plugins/dsh-twinrelay'

function Resolve-CodexCli {
    $command = Get-Command codex.exe -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    $resolved = & $python $bridge --find-codex 2>$null
    if ($LASTEXITCODE -eq 0 -and $resolved) {
        return ([string]($resolved | Select-Object -First 1)).Trim()
    }
    throw 'Codex CLI was not found. Install or update Codex Desktop, or put codex.exe on PATH.'
}

$installCodex = $Component -in @('Both', 'Codex')
$installDsh = $Component -in @('Both', 'Dsh')
$codex = if ($installCodex) { Resolve-CodexCli } else { $null }

& $python -c 'import sys; sys.exit(sys.version_info < (3, 9))'
if ($LASTEXITCODE -ne 0) { throw 'TwinRelay requires Python 3.9 or later.' }

if (-not $PrintReverseConfig -and $installDsh) {
    $dshExe = Join-Path $DshHome 'DeepSeek Harness.exe'
    if (-not (Test-Path -LiteralPath $dshExe -PathType Leaf)) {
        throw "DeepSeek Harness was not found at '$dshExe'. Add the local bundle from DSH's Plugins > Add plugin screen instead."
    }
    if (Get-Process -Name 'DeepSeek Harness' -ErrorAction SilentlyContinue) {
        throw "Fully quit DeepSeek Harness before running this installer so it can add the bundle safely. Reopen DSH afterward, or add '$dshBundle' from Plugins > Add plugin while DSH is open."
    }
}

function Invoke-DshCli {
    param([string[]]$Arguments)

    $dshExe = Join-Path $DshHome 'DeepSeek Harness.exe'
    if (-not (Test-Path -LiteralPath $dshExe -PathType Leaf)) {
        throw "DeepSeek Harness was not found at '$dshExe'. Add the local bundle from DSH's Plugins > Add plugin screen instead."
    }
    $quoted = $Arguments | ForEach-Object {
        if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
    }
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $dshExe
    $start.Arguments = $quoted -join ' '
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.EnvironmentVariables['ELECTRON_RUN_AS_NODE'] = '1'
    $process = [System.Diagnostics.Process]::Start($start)
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit(120000)) {
        $process.Kill()
        throw 'Timed out while adding the TwinRelay bundle to DeepSeek Harness.'
    }
    return [pscustomobject]@{
        ExitCode = $process.ExitCode
        Output = $stdout.Result
        Error = $stderr.Result
    }
}

if (-not $PrintReverseConfig -and $installCodex) {
    & $codex plugin marketplace add $PSScriptRoot
    if ($LASTEXITCODE -ne 0) { throw 'Could not register the TwinRelay marketplace.' }
    & $codex plugin add deepseek-harness@local-dsh
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the TwinRelay plugin for Codex.' }
}

if (-not $PrintReverseConfig -and $installDsh) {
    $localConfig = [ordered]@{
        python = $python
        # Leave Codex empty so versioned desktop updates never leave a stale pin.
        codex = ''
        toolTimeoutMs = 115000
    } | ConvertTo-Json
    $localConfigPath = Join-Path $dshBundle 'twinrelay.local.json'
    [System.IO.File]::WriteAllText($localConfigPath, $localConfig + "`n", [System.Text.UTF8Encoding]::new($false))

    Write-Host 'Installing the native TwinRelay tools into DeepSeek Harness...'
    $dshCli = Join-Path $DshHome 'resources\app.asar\dsh\node_modules\@deepseek-ai\dsh-desktop-host\lib\cli.js'
    $dshResult = Invoke-DshCli -Arguments @(
        '--expose-internals',
        $dshCli,
        'plugin', '--profile', 'desktop', 'add', $dshBundle
    )
    if ($dshResult.ExitCode -ne 0) {
        $details = ($dshResult.Error + "`n" + $dshResult.Output).Trim()
        throw "Could not install the DSH bundle. In DSH, use Plugins > Add plugin and choose '$dshBundle'.`n$details"
    }

    $dshProfile = Join-Path $env:USERPROFILE '.dsh/profiles/desktop/cordis.patch.yml'
    if (Test-Path -LiteralPath $dshProfile -PathType Leaf) {
        & (Join-Path $PSScriptRoot 'Install-TwinRelayDshDesktop.ps1') -SkipReverseMcp
    } else {
        Write-Host 'Open DSH once, then run Install-TwinRelayDshDesktop.ps1 -SkipReverseMcp to enable its native sidebar.'
    }
}

if (-not $PrintReverseConfig) {
    if ($Component -eq 'Both') {
        Write-Host 'TwinRelay installed. Open a new Codex session and a new DeepSeek Harness session (restart DSH if its tools do not appear).'
    } elseif ($Component -eq 'Codex') {
        Write-Host 'TwinRelay Codex plugin installed. Open a new Codex session.'
    } else {
        Write-Host 'TwinRelay DSH bundle installed. Open a new DeepSeek Harness session (restart DSH if its tools do not appear).'
    }
}

if ($PrintReverseConfig) {
    [ordered]@{
        serverName = 'codex_messenger'
        transport = 'stdio'
        command = $python
        args = @($bridge, '--to-codex')
        toolCallTimeoutMs = 115000
    } | ConvertTo-Json -Depth 4
}
