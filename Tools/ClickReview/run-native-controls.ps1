[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PlayerPath,
    [Parameter(Mandatory)][string]$SeedDirectory,
    [Parameter(Mandatory)][string]$RunDirectory
)
$ErrorActionPreference = 'Stop'
$player = (Resolve-Path -LiteralPath $PlayerPath).Path
$checkpoints = (Resolve-Path -LiteralPath $SeedDirectory).Path
$output = [IO.Path]::GetFullPath($RunDirectory)
if (Test-Path -LiteralPath $output) { throw "Use a fresh directory for this run: $output" }
[IO.Directory]::CreateDirectory($output) | Out-Null
$runner = Join-Path (Split-Path -Parent $PSScriptRoot) 'Run-NativeReplay.ps1'
$plan = Join-Path $output 'controls-plan.json'
@{source='Bilingual control and saved-state inspection';inspectControls=$true;probe=$true;cases=@()} |
    ConvertTo-Json | Set-Content -LiteralPath $plan -Encoding utf8
$results = @()
foreach ($node in @('roastTurn','londonDiscussion','cabinetArrival')) {
    $matches = @(Get-ChildItem -LiteralPath $checkpoints -File -Filter "*-$node.json")
    if ($matches.Count -ne 1) { throw "Expected exactly one $node checkpoint in $checkpoints" }
    $source = $matches[0]
    $saved = Get-Content -LiteralPath $source.FullName -Raw -Encoding utf8 | ConvertFrom-Json
    if ($saved.mode -ne 'personal' -or $saved.node -ne $node) { throw "Wrong live save: $source" }
    $inputDirectory = Join-Path $output "Seeds/$node"
    [IO.Directory]::CreateDirectory($inputDirectory) | Out-Null
    $seed = Join-Path $inputDirectory 'personal.json'
    Copy-Item -LiteralPath $source.FullName -Destination $seed
    foreach ($width in @(1280,1920)) {
        $height = [int]($width*9/16)
        $take = Join-Path $output "$node-${width}x${height}"
        try {
            & $runner -PlayerPath $player -PlanPath $plan -RunDirectory $take -SeedSlot $seed -Width $width -Height $height
            $samples = Get-Content -LiteralPath (Join-Path $take 'controls-layout.tsv') -Encoding utf8
            if (-not ($samples -match "${width}x${height} zh nav") -or -not ($samples -match "${width}x${height} en nav")) {
                throw "The Player did not measure both languages at ${width}x${height}."
            }
            $pass = $true
        } catch {
            Write-Warning $_.Exception.Message
            $pass = $false
        }
        $results += [ordered]@{node=$node;width=$width;height=$height;pass=$pass;source=$source.Name;seedSHA256=(Get-FileHash -LiteralPath $seed).Hash}
        [ordered]@{player=$player;assemblySHA256=(Get-FileHash -LiteralPath (Join-Path (Split-Path $player) 'Caffeine Journey_Data/Managed/Assembly-CSharp.dll')).Hash;cases=$results} |
            ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $output 'results.json') -Encoding utf8
    }
}
if ($results.pass -contains $false) { throw 'At least one native control inspection failed.' }
