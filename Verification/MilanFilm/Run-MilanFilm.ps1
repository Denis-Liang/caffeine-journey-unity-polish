param([Parameter(Mandatory)][string]$Player,[Parameter(Mandatory)][string]$Out,[string]$Route='',[string[]]$Extra=@())
$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$saves=Join-Path (Split-Path -Parent $here) 'MilanSaves'
New-Item -ItemType Directory -Force $Out | Out-Null
$profile=Join-Path $Out 'Profile'; New-Item -ItemType Directory -Force $profile | Out-Null
Copy-Item (Join-Path $saves '070-milanDosed.json') (Join-Path $profile 'personal.json') -Force
$all=(Get-Content (Join-Path $saves 'player-replay.json') -Raw -Encoding utf8 | ConvertFrom-Json).cases[0].steps
$want='milanDosed','milanLocked','milanCup','milanRunning','milanStopped'
$steps=@($all | Where-Object { $want -contains $_.node } | Select-Object -First 5)
$plan=[ordered]@{source='Natural milanDosed save, Milan bar sequence';probe=$true;cases=@([ordered]@{name='milan';mode='personal';steps=$steps})}
$planPath=Join-Path $Out 'input.json'; $plan | ConvertTo-Json -Depth 8 | Set-Content $planPath -Encoding utf8
$film=Join-Path $Out 'Film'
$a=@('-screen-fullscreen','0','-screen-width','1920','-screen-height','1080','-journey-qa-profile',$profile,'-journey-replay',$planPath,'-journey-historical-pointer','-journey-film',$film,'-logFile',(Join-Path $Out 'Player.log'))
if($Route){$a+=@('-journey-film-route',$Route)}
$a+=$Extra
$p=Start-Process -FilePath $Player -ArgumentList ($a | ForEach-Object { if($_ -match '\s'){'"'+$_+'"'}else{$_} }) -PassThru
if(!$p.WaitForExit(150000)){$p.Kill();throw 'Player timed out'}
"exit=$($p.ExitCode)"
Get-Content (Join-Path $Out 'native-result.json') -ErrorAction SilentlyContinue | Select-String '"status"|"error"|completedSteps'
Get-Content (Join-Path $film 'result.txt') -ErrorAction SilentlyContinue
