[CmdletBinding()]
param(
    [switch]$PrintReverseConfig,
    [string]$DshHome = (Join-Path $env:LOCALAPPDATA 'Programs\DeepSeek Harness')
)

$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Install-TwinRelay.ps1') -Component Dsh -DshHome $DshHome -PrintReverseConfig:$PrintReverseConfig
