param(
    [Parameter(Mandatory=$true)][string]$Player,
    [Parameter(Mandatory=$true)][string]$Session,
    [Parameter(Mandatory=$true)][string]$Output,
    [ValidateSet('Core','Stations','All')][string]$Section='All',
    [string]$Interpreter="$env:TEMP/cj-art-review-py/Scripts/python.exe"
)
$ErrorActionPreference='Stop'
$work=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$exe=(Resolve-Path -LiteralPath $Player).Path
Set-Location -LiteralPath $work
$raw=(New-Item -ItemType Directory -Path $Session -Force).FullName
$proof=(New-Item -ItemType Directory -Path $Output -Force).FullName
$seeds=Join-Path $work 'Evidence/CameraPerformance/ReferenceSavepoints'

function Invoke-Film([string]$Name,[string[]]$Arguments) {
    # A fresh attempt directory prevents old video.ready/stop flags and input
    # histories from being mistaken for a new Windows recording after a retry.
    $run=Join-Path $raw ($Name+'-'+[Guid]::NewGuid().ToString('N'))
    $argsForPython=@($Arguments[0],$exe,$run)+$Arguments[1..($Arguments.Count-1)]
    Write-Output "$Name started"
    & $Interpreter @argsForPython
    if ($LASTEXITCODE -ne 0) {throw "$Name failed with exit code $LASTEXITCODE"}
    Write-Output "$Name finished"
}

if ($Section -in @('Core','All')) {
    Invoke-Film 'Recommended' @('Tools/CameraReview/performances.py',"$proof/Recommended",'--trace','--seeds',$seeds,'--right-drag')
    Invoke-Film 'Side' @('Tools/CameraReview/performances.py',"$proof/Side",'--trace','--seeds',$seeds,'--right-drag','--side','--follow-handoff','--angles','58','36','-54','--pitches','0','21','0')
    if (-not (Test-Path -LiteralPath "$proof/KyotoFull/window-capture.json")) {
        Invoke-Film 'KyotoFull' @('Tools/CameraReview/kyoto_full.py',"$proof/KyotoFull")
    }
}
if ($Section -in @('Stations','All')) {
    Invoke-Film 'Stations' @('Tools/CameraReview/station_views.py',"$proof/Stations",'--seeds',$seeds,'--right-drag','--video')
}

