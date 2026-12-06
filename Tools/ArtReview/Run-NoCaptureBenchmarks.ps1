[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Python,
      [Parameter(Mandatory=$true)][string]$BuildDirectory,
      [Parameter(Mandatory=$true)][string]$RunDirectory,
      [Parameter(Mandatory=$true)][string]$EvidenceDirectory)
$ErrorActionPreference='Stop'
$repo=(Get-Item (Join-Path $PSScriptRoot '../..')).FullName
$game=(Get-Item (Join-Path $BuildDirectory 'Windows/Caffeine Journey.exe')).FullName
$expected=Get-Content -Raw -LiteralPath (Join-Path $EvidenceDirectory 'player-identity.json') | ConvertFrom-Json
$evidence=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath((Join-Path $EvidenceDirectory 'Performance'))).FullName
$run=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($RunDirectory)).FullName
$assembly=Join-Path (Split-Path $game) 'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
if((Get-FileHash -Algorithm SHA256 -LiteralPath $assembly).Hash -ne $expected.assemblySHA256){throw 'Different game assembly'}
$source=Join-Path $repo 'Evidence/Content/player-replay.json'
foreach($job in @(@('Kyoto','Kyoto-Physical'),@('Historical','Route'))){
    $target=Join-Path $evidence $job[0]
    $proof=Join-Path $target 'session.json'
    if(Test-Path -LiteralPath $proof){
        $previous=Get-Content -Raw -LiteralPath $proof | ConvertFrom-Json
        if($previous.exitCode -ne 0 -or $previous.assemblySHA256 -ne $expected.assemblySHA256){throw "Mismatched performance session $target"}
        continue
    }
    $session=Join-Path $run ($job[0]+'-'+[datetime]::Now.ToString('HHmmss'))
    Write-Output ('Started '+$job[0]+' at '+[datetime]::Now.ToString('o'))
    & $Python (Join-Path $PSScriptRoot 'native_performance.py') $game $source $session $target $job[1]
    if($LASTEXITCODE -ne 0){throw ('Unsuccessful performance lane '+$job[0])}
}
[ordered]@{finished=[datetime]::Now.ToString('o');treeSHA256=$expected.treeSHA256;assemblySHA256=$expected.assemblySHA256;observed=@('Kyoto-Physical','Route')} |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'complete.json')
