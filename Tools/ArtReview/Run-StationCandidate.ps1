[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$BuildDirectory,[Parameter(Mandatory=$true)][string]$RunDirectory,[Parameter(Mandatory=$true)][string]$EvidenceDirectory)
$ErrorActionPreference='Stop'
$deadline=[DateTime]::UtcNow.AddMinutes(25)
$marker=Join-Path $BuildDirectory 'built.json'
while(-not (Test-Path -LiteralPath $marker)){if([DateTime]::UtcNow -gt $deadline){throw "Candidate did not finish in time"}; Start-Sleep -Seconds 2}
$markerData=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
$assembly=Join-Path $BuildDirectory 'Windows/Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
if((Get-FileHash -Algorithm SHA256 -LiteralPath $assembly).Hash -ne $markerData.gameAssembly){throw "Candidate manifest differs from actual game"}
$player=Join-Path $BuildDirectory 'Windows/Caffeine Journey.exe'
$seed=Join-Path $PSScriptRoot '../../Evidence/ArtRework/ReferenceSavepoints'
& $Python (Join-Path $PSScriptRoot 'station_stills.py') $player $seed $RunDirectory $EvidenceDirectory London Milan TeaRoom Seattle Garden Huishan Molecule Chemistry Receptor Cabinet
if($LASTEXITCODE){throw "Station photography failed"}
& $Python (Join-Path $PSScriptRoot 'detail_stills.py') $player $seed (Join-Path $RunDirectory 'Detail') $EvidenceDirectory
if($LASTEXITCODE){throw "Contact photography failed"}
Copy-Item -LiteralPath $marker -Destination (Join-Path $EvidenceDirectory 'built.json')
