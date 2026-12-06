[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Release,
    [Parameter(Mandatory)][string]$Work,
    [Parameter(Mandatory)][string]$Proof
)
$ErrorActionPreference='Stop'
$zip=Join-Path $Release 'Caffeine-Journey-0.3.3-Windows-x64.zip'
$player=Join-Path $Release 'Windows/Caffeine Journey/Caffeine Journey.exe'
$seeds='Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves'
$routes='Evidence/Content/player-replay.json'
$science=Join-Path $Proof 'Science'
[void][IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($science))
python Tools/ClickReview/historical_props.py $player (Join-Path $Work 'Utensils') --archive (Join-Path $Proof 'Utensils')
if($LASTEXITCODE){throw 'Historical utensil check failed'}
foreach($width in @(1280,1920)){
    $out=Join-Path $Work "Science-$width"
    python Tools/ClickReview/science_objects.py --player $player --zip $zip --seeds $seeds --replay $routes --output $out --width $width --check-feedback
    if($LASTEXITCODE){throw "Science actions failed at width $width"}
    Copy-Item -LiteralPath (Join-Path $out 'science-summary.json') -Destination (Join-Path $science "science-$width.json")
}
$out=Join-Path $Work 'TeaTiming'
python Tools/ClickReview/science_objects.py --player $player --zip $zip --seeds $seeds --replay $routes --output $out --timed-pair
if($LASTEXITCODE){throw 'Repeatable tea observations failed'}
Copy-Item -LiteralPath (Join-Path $out 'science-summary.json') -Destination (Join-Path $science 'two-tea-cups.json')
