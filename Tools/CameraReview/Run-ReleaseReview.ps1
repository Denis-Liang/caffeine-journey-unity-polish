param(
    [Parameter(Mandatory=$true)][string]$Player,
    [Parameter(Mandatory=$true)][string]$Session,
    [Parameter(Mandatory=$true)][string]$Output,
    [string]$Interpreter = "$env:TEMP/cj-art-review-py/Scripts/python.exe",
    [ValidateSet('KyotoGate','Visual','Performance')][string]$Phase='Visual',
    [double]$KyotoSide=58,
    [double]$KyotoPitch=0
)
$ErrorActionPreference='Stop'
$workspace=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location -LiteralPath $workspace
$playerFile=(Resolve-Path -LiteralPath $Player).Path
if (-not (Test-Path $Interpreter -PathType Leaf)) { throw "Python environment missing: $Interpreter" }
$sessionDirectory=(New-Item -ItemType Directory -Force -Path $Session).FullName
$outDirectory=(New-Item -ItemType Directory -Force -Path $Output).FullName
function Invoke-ReviewStep([string]$Name,[string[]]$Parameters) {
    $started=(Get-Date).ToString('o')
    Write-Output ('START '+$Name+' '+$started)
    & $Interpreter @Parameters
    $exitCode=$LASTEXITCODE
    $entry=[pscustomobject]@{name=$Name;start=$started;finish=(Get-Date).ToString('o');exitCode=$exitCode;player=$playerFile}
    Add-Content -LiteralPath (Join-Path $sessionDirectory 'stages.jsonl') -Value ($entry|ConvertTo-Json -Compress)
    Write-Output ('END '+$Name+' '+$exitCode)
}
if ($Phase -eq 'KyotoGate') {
    Invoke-ReviewStep 'Kyoto-reverse-view' @('Tools/CameraReview/station_views.py',$playerFile,"$sessionDirectory/Gate","$outDirectory/Stations",'--rooms','Kyoto','--video')
} elseif ($Phase -eq 'Performance') {
    Invoke-ReviewStep 'Kyoto-only-no-capture' @('Tools/CameraReview/background_gpu.py',"$outDirectory/Performance/Kyoto",'Tools/ArtReview/native_performance.py',$playerFile,'Evidence/Content/player-replay.json',"$sessionDirectory/KyotoRun","$outDirectory/Performance/Kyoto",'Kyoto-Physical')
    Invoke-ReviewStep 'Historic-route-no-capture' @('Tools/CameraReview/background_gpu.py',"$outDirectory/Performance/Historical",'Tools/ArtReview/native_performance.py',$playerFile,'Evidence/Content/player-replay.json',"$sessionDirectory/HistoricRun","$outDirectory/Performance/Historical",'Route')
} else {
    Invoke-ReviewStep 'Controls' @('Tools/CameraReview/controls.py',$playerFile,"$sessionDirectory/Controls","$outDirectory/Controls")
    Invoke-ReviewStep 'Timed-subtitles' @('Tools/CameraReview/control_captions.py',"$sessionDirectory/Controls","$outDirectory/Controls")
    Invoke-ReviewStep 'Default-performances' @('Tools/CameraReview/performances.py',$playerFile,"$sessionDirectory/Default","$outDirectory/Recommended",'--seeds','Evidence/CameraPerformance/ReferenceSavepoints','--trace')
    Invoke-ReviewStep 'Side-performances' @('Tools/CameraReview/performances.py',$playerFile,"$sessionDirectory/Side","$outDirectory/Side",'--seeds','Evidence/CameraPerformance/ReferenceSavepoints','--trace','--side','--follow-handoff','--angles',[string]$KyotoSide,'36','-54','--pitches',[string]$KyotoPitch,'21','0')
    Invoke-ReviewStep 'Real-keyboard-campaign' @('Tools/CameraReview/keyboard_route.py',$playerFile,'Evidence/Content/player-replay.json',"$sessionDirectory/Keys","$outDirectory/Keyboard",'--trace')
    Invoke-ReviewStep 'Saved-view-and-retry' @('Tools/CameraReview/recover_view.py',$playerFile,"$sessionDirectory/Recovery","$outDirectory/Recovery","$outDirectory/Controls/native-checkpoint.json")
    Invoke-ReviewStep 'Historical-material-actions' @('Tools/CameraReview/room_transitions.py',$playerFile,"$sessionDirectory/HistoricActions","$outDirectory/Stations")
    Invoke-ReviewStep 'Garden-and-Huishan-working-close' @('Tools/CameraReview/working_close.py',$playerFile,"$sessionDirectory/EastClose","$outDirectory/Stations")
    Invoke-ReviewStep '11-places' @('Tools/CameraReview/station_views.py',$playerFile,"$sessionDirectory/StationInputs","$outDirectory/Stations",'--video')
    Invoke-ReviewStep 'Action-orbit' @('Tools/CameraReview/action_input.py',$playerFile,"$sessionDirectory/ActionInput","$outDirectory/ActionInput")
    Invoke-ReviewStep 'Kyoto-complete' @('Tools/CameraReview/kyoto_full.py',$playerFile,"$sessionDirectory/KyotoFull","$outDirectory/KyotoFull")
}

