[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$RunDirectory,
    [string]$PlayerPath,
    [string]$PlanPath,
    [string]$SeedSlot,
    [ValidateRange(640,7680)][int]$Width = 1280,
    [ValidateRange(360,4320)][int]$Height = 720,
    [switch]$LogicProbe,
    [switch]$MeasureArms,
    [switch]$MeasureOverlap
)
$ErrorActionPreference = 'Stop'
$repoDirectory = Split-Path -Parent $PSScriptRoot
if (-not $PlayerPath) { $PlayerPath = Join-Path $repoDirectory 'UnityRemake/Builds/Regression/Caffeine Journey QA.exe' }
if (-not $PlanPath) { $PlanPath = Join-Path $repoDirectory 'Evidence/Content/player-replay.json' }
$testExecutable = (Resolve-Path -LiteralPath $PlayerPath).Path
$testPlan = (Resolve-Path -LiteralPath $PlanPath).Path
$testDirectory = [IO.Path]::GetFullPath($RunDirectory)
if ((Test-Path -LiteralPath $testDirectory) -and (Get-ChildItem -LiteralPath $testDirectory -Force | Select-Object -First 1)) {
    throw "A new output folder is required to keep the previous proof and its saves intact."
}
[IO.Directory]::CreateDirectory($testDirectory) | Out-Null
$testProfile = Join-Path $testDirectory 'Profile'
if ($SeedSlot) {
    $seed = Get-Item -LiteralPath $SeedSlot
    if ($seed.Name -notin @('personal.json','classroom.json','kyoto.json')) {throw "Expected one original-format Unity save from a real prior replay."}
    [IO.Directory]::CreateDirectory($testProfile) | Out-Null
    Copy-Item -LiteralPath $seed.FullName -Destination (Join-Path $testProfile $seed.Name)
}
$testLog = Join-Path $testDirectory 'Player.log'
# ProcessStartInfo.ArgumentList quotes spaces without evaluating shell strings.
$launch = [Diagnostics.ProcessStartInfo]::new()
$launch.FileName = $testExecutable
$launch.UseShellExecute = $false
$launch.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
$launch.CreateNoWindow = $true
foreach ($item in @('-batchmode','-force-d3d11','-screen-fullscreen','0','-screen-width',[string]$Width,'-screen-height',[string]$Height,
        '-logFile',$testLog,'-journey-replay',$testPlan,'-journey-qa-profile',$testProfile)) {
    $launch.ArgumentList.Add($item)
}
if($MeasureArms){$launch.ArgumentList.Add('-journey-joints');$launch.ArgumentList.Add($testDirectory)}
if($MeasureOverlap){$launch.ArgumentList.Add('-journey-overlap-survey');$launch.ArgumentList.Add($testDirectory)}
if($LogicProbe){ $launch.ArgumentList.Add('-nographics') }
$started=[DateTime]::UtcNow
$player = [Diagnostics.Process]::Start($launch)
Write-Output "Windows replay PID $($player.Id), proof folder $testDirectory"
& (Join-Path $PSScriptRoot 'Watch-NativePlayerMemory.ps1') -PlayerId $player.Id -RunDirectory $testDirectory
$player.WaitForExit()
$ended=[DateTime]::UtcNow
[ordered]@{player=$testExecutable;processId=$player.Id;exitCode=$player.ExitCode;startedUTC=$started.ToString('o');finishedUTC=$ended.ToString('o');elapsedSeconds=($ended-$started).TotalSeconds;width=$Width;height=$Height;rendered=(-not $LogicProbe.IsPresent)} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $testDirectory 'session.json') -Encoding utf8
$proof = Join-Path $testDirectory 'native-result.json'
if (-not (Test-Path -LiteralPath $proof)) { throw "Player exited $($player.ExitCode) before writing its result. See $testLog." }
$result = Get-Content -LiteralPath $proof -Raw -Encoding utf8 | ConvertFrom-Json
Write-Output "Result $($result.status); steps $($result.completedSteps); visits $($result.completeVisits); visited beats $($result.visited.Count)"
if ($player.ExitCode -ne 0 -or $result.status -ne 'pass') { throw $result.error }

