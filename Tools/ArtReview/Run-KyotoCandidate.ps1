[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$BuildDirectory,[Parameter(Mandatory=$true)][string]$RunDirectory,[Parameter(Mandatory=$true)][string]$EvidenceDirectory)
$ErrorActionPreference='Stop'
$deadline=[DateTime]::UtcNow.AddMinutes(25)
$marker=Join-Path $BuildDirectory 'built.json'
while(-not (Test-Path -LiteralPath $marker)){if([DateTime]::UtcNow -gt $deadline){throw "Candidate build marker did not appear"}; Start-Sleep -Seconds 2}
$build=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
$assembly=Join-Path $BuildDirectory 'Windows/Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
if((Get-FileHash -Algorithm SHA256 -LiteralPath $assembly).Hash -ne $build.gameAssembly){throw "The materialized candidate differs from its build marker"}
$player=Join-Path $BuildDirectory 'Windows/Caffeine Journey.exe'
& $Python (Join-Path $PSScriptRoot 'capture_kyoto.py') $player $RunDirectory $EvidenceDirectory (Join-Path $EvidenceDirectory 'Media')
if($LASTEXITCODE){throw "Kyoto physical run failed"}
& $Python (Join-Path $PSScriptRoot 'review_kyoto_take.py') $RunDirectory $EvidenceDirectory $BuildDirectory
if($LASTEXITCODE){throw "Kyoto filing or media validation failed"}
