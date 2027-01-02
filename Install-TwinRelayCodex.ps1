[CmdletBinding()]
param([switch]$PrintReverseConfig)

$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Install-TwinRelay.ps1') -Component Codex -PrintReverseConfig:$PrintReverseConfig
