$ErrorActionPreference = 'Stop'

Write-Host '== Python tests =='
python -m unittest discover -s tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== Node tests =='
node --test tests/test_dsh_desktop.mjs tests/test_dsh_plugin.mjs tests/test_pocket_reader.mjs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== PowerShell installer syntax =='
foreach ($file in Get-ChildItem Install-TwinRelay*.ps1) {
    $tokens = $null; $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$tokens, [ref]$errors) | Out-Null
    if ($errors.Count) {
        $errors | ForEach-Object { Write-Error ($file.Name + ': ' + $_.Message + ' at line ' + $_.Extent.StartLineNumber) }
        exit 1
    }
}

Write-Host '== Version and release validation =='
python scripts/package_release.py --verify-only
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host '== Release archive =='
python scripts/package_release.py --output build/release
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
