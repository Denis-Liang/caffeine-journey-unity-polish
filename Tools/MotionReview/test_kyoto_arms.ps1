[CmdletBinding()]
param([Parameter(Mandatory)][string]$PlayerPath, [Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
$repository = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$player = (Resolve-Path -LiteralPath $PlayerPath).Path
$directory = [IO.Path]::GetFullPath($OutputDirectory)
[IO.Directory]::CreateDirectory($directory) | Out-Null
$source = Get-Content -Raw -LiteralPath (Join-Path $repository 'Evidence/Content/player-replay.json') | ConvertFrom-Json
$seed = Join-Path $repository 'Evidence/CameraPerformance/ReferenceSavepoints/kyotoReady/kyoto.json'
foreach ($branch in @('lowStool','poetBowl','braceLoad')) {
    $visit = $source.cases | Where-Object { $_.steps[([Array]::IndexOf($_.steps.node,'kyotoGuests'))].action -eq $branch } | Select-Object -First 1
    if (!$visit) { throw "No original journey for $branch" }
    $first = [Array]::IndexOf($visit.steps.node,'kyotoReady')
    $last = [Array]::IndexOf($visit.steps.node,'kyotoFirst')
    if ($first -lt 0 -or $last -le $first) { throw "Missing Kyoto scenario" }
    $plan = [ordered]@{source=$source.source;probe=$true;cases=@([ordered]@{name=$branch;mode='kyoto';steps=@($visit.steps[$first..$last])})}
    $planPath = Join-Path $directory "$branch-plan.json"
    $plan | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $planPath -Encoding utf8
    & (Join-Path $repository 'Tools/Run-NativeReplay.ps1') -RunDirectory (Join-Path $directory $branch) -PlayerPath $player -PlanPath $planPath -SeedSlot $seed -LogicProbe -MeasureArms
}
