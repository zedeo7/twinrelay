[CmdletBinding()]
param([switch]$Remove, [switch]$SkipReverseMcp)

$ErrorActionPreference = 'Stop'
$profile = Join-Path $env:USERPROFILE '.dsh/profiles/desktop/cordis.patch.yml'
if (-not (Test-Path -LiteralPath $profile -PathType Leaf)) {
    throw 'Open DeepSeek Harness Desktop once before installing the TwinRelay host connector.'
}
$begin = '# BEGIN TwinRelay Desktop connector'
$end = '# END TwinRelay Desktop connector'
$content = [System.IO.File]::ReadAllText($profile)
if ($content.Trim() -and $content -notmatch '(?m)^-\s') {
    throw 'The DSH desktop profile patch is not a YAML patch list.'
}
$pattern = "(?ms)^$([regex]::Escape($begin))\r?\n.*?^$([regex]::Escape($end))(?=\r?$)"
if ($Remove) {
    if ($content -notmatch $pattern) {
        Write-Output 'No TwinRelay Desktop connector block was found.'
        exit 0
    }
    $updated = [regex]::Replace($content, $pattern, '')
} else {
    $script = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'plugins/deepseek-harness/server/dsh_desktop.mjs')).Path
    $uri = ([uri]$script).AbsoluteUri
    $outside = [regex]::Replace($content, $pattern, '')
    $hostLines = @(
        $begin,
        '- insert:',
        '    - id: twinrelay-desktop',
        ('      name: ' + (ConvertTo-Json -InputObject $uri -Compress))
    )
    if (-not $SkipReverseMcp -and $outside -notmatch '(?m)^\s*serverName:\s*["'']?codex_messenger(?:["'']?\s*)$') {
        $python = (Get-Command python.exe -ErrorAction Stop).Source
        $bridge = Join-Path $PSScriptRoot 'plugins/deepseek-harness/server/dsh_mcp.py'
        $codex = & $python $bridge --find-codex
        if ($LASTEXITCODE -ne 0 -or -not $codex) { throw 'Codex CLI not found. Set DSH_BRIDGE_CODEX to codex.exe.' }
        $hostLines += @(
            '    - id: twinrelay-reverse-mcp',
            "      name: '@deepseek-ai/dsh-mcp-client'",
            '      config:',
            '        serverName: codex_messenger',
            '        transport: stdio',
            ('        command: ' + (ConvertTo-Json -InputObject $python -Compress)),
            ('        args: ' + (ConvertTo-Json -InputObject @($bridge, '--to-codex') -Compress)),
            '        env:',
            ('          DSH_BRIDGE_CODEX: ' + (ConvertTo-Json -InputObject $codex -Compress)),
            '        toolCallTimeoutMs: 115000'
        )
    }
    $block = ($hostLines + $end) -join [Environment]::NewLine
    if ($content -match $pattern) {
        $updated = [regex]::Replace($content, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($match) $block })
    } else {
        if ($content.Contains($begin) -or $content.Contains($end)) { throw 'TwinRelay connector marker is incomplete.' }
        $updated = $content.TrimEnd() + [Environment]::NewLine + [Environment]::NewLine + $block + [Environment]::NewLine
    }
}
if ($updated -ne $content) {
    $pending = "$profile.twinrelay.$([guid]::NewGuid().ToString('N')).tmp"
    try {
        [System.IO.File]::WriteAllText($pending, $updated, [System.Text.UTF8Encoding]::new($false))
        [System.IO.File]::Replace($pending, $profile, [NullString]::Value)
    } finally {
        if (Test-Path -LiteralPath $pending) { Remove-Item -LiteralPath $pending }
    }
}
if ($Remove) {
    Write-Output 'TwinRelay DSH connector configuration removed. Linked conversation files were retained.'
} else {
    Write-Output 'TwinRelay DSH connector is configured. If the running host does not reload, restart DSH Desktop.'
}
