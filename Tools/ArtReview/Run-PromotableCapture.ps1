[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$BuildDirectory,[Parameter(Mandatory=$true)][string]$RunDirectory,[Parameter(Mandatory=$true)][string]$EvidenceDirectory,[Parameter(Mandatory=$true)][string]$MediaDirectory,[switch]$DeferMedia)
$ErrorActionPreference='Stop'
$repo=(Get-Item (Join-Path $PSScriptRoot '../..')).FullName
$game=(Get-Item (Join-Path $BuildDirectory 'Windows/Caffeine Journey.exe')).FullName
$ev=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($EvidenceDirectory)).FullName
$movies=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($MediaDirectory)).FullName
$run=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($RunDirectory)).FullName
$seeds=Join-Path $repo 'Evidence/ArtRework/ReferenceSavepoints'
$source=Join-Path $repo 'Evidence/Content/player-replay.json'
$marker=Get-Content -LiteralPath (Join-Path $BuildDirectory 'built.json') -Raw | ConvertFrom-Json
$assembly=Join-Path (Split-Path $game) 'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
if((Get-FileHash -Algorithm SHA256 -LiteralPath $assembly).Hash -ne $marker.gameAssembly){throw 'Frozen candidate marker differs from game assembly'}
function Invoke-Review([string]$Tool,[string[]]$Params){
    & $Python (Join-Path $PSScriptRoot $Tool) @Params
    if($LASTEXITCODE){throw "$Tool failed with exit code $LASTEXITCODE"}
}
Invoke-Review 'file_art_player.py' @((Split-Path $game),$ev)
Invoke-Review '../verify-embedded-content.py' @((Split-Path $game),(Join-Path $ev 'embedded-content.json'))
$id=Get-Content -LiteralPath (Join-Path $ev 'embedded-content.json') -Raw | ConvertFrom-Json
if($id.embeddedJSON_SHA256 -ne 'e979dbe97ea90fa5b6483b03453941de2854cdf8e27ec17297cac4a2a52b0a06' -or -not $id.passed){throw 'Changes detected in the original bilingual narrative bytes'}
# An interruption can resume from the last fully filed stage. Failed attempts remain in their own timestamps.
$stamp=[DateTime]::Now.ToString('MMdd-HHmmss')
if(-not (Test-Path -LiteralPath (Join-Path $ev 'kyoto-complete.json'))){
    $kyoto=Join-Path $run ("Kyoto-"+$stamp)
    Invoke-Review 'capture_kyoto.py' @($game,$kyoto,$ev,$movies)
    $end=Get-Content -LiteralPath (Join-Path $kyoto 'Proof/state.json') -Raw | ConvertFrom-Json
    if($end.node -ne 'kyotoRevisitEnd' -or $end.record -ne 'kyoto' -or -not $end.reading){throw 'Kyoto archive did not appear'}
    foreach($f in @('state.json','guests.csv','transitions.jsonl')){Copy-Item -LiteralPath (Join-Path "$kyoto/Proof" $f) -Destination (Join-Path "$ev/Kyoto" $f)}
    [ordered]@{run=$kyoto;node=$end.node;archive=$end.record;assembly=$marker.gameAssembly} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ev 'kyoto-complete.json')
}
Invoke-Review 'station_stills.py' @($game,$seeds,(Join-Path $run 'Stills'),$ev,'Milan','Seattle','London','Molecule','Cabinet','Chemistry','Receptor','Garden','TeaRoom','Huishan')
Invoke-Review 'detail_stills.py' @($game,$seeds,(Join-Path $run 'Details'),$ev)
if(Test-Path -LiteralPath (Join-Path $run 'stills-only')){
    [ordered]@{completed='Kyoto and station stills';scope='intermediate art iteration';assembly=$marker.gameAssembly} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ev 'limited-scope.json')
    return
}
if(-not (Test-Path -LiteralPath (Join-Path $ev 'route-complete.json'))){
    $route=Join-Path $run ("Personal-"+$stamp)
    Invoke-Review 'station_route.py' @($game,$source,$route)
    [ordered]@{run=$route;assembly=$marker.gameAssembly}|ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ev 'route-complete.json')
}
if(-not $DeferMedia){
    $record=Get-Content -LiteralPath (Join-Path $ev 'route-complete.json') -Raw | ConvertFrom-Json
    Invoke-Review 'publish_stations.py' @($record.run,(Join-Path $ev 'Route'),$movies)
    Invoke-Review 'review_media.py' @($movies,(Join-Path $ev 'Route/ReviewFrames'),(Join-Path $ev 'Route/media-decoding.json'))
}
Invoke-Review '../verify-tested-player.py' @((Join-Path $ev 'player-files.sha256'),(Split-Path $game),'--output',(Join-Path $ev 'actual-tested-player.json'))
Copy-Item -LiteralPath (Join-Path $BuildDirectory 'built.json') -Destination (Join-Path $ev 'built.json')

