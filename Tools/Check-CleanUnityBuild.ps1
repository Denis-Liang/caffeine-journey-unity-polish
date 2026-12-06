[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Commit,
    [Parameter(Mandatory=$true)][string]$Scratch,
    [Parameter(Mandatory=$true)][string]$AcceptedPlayer,
    [Parameter(Mandatory=$true)][string]$Evidence,
    [string]$Editor='C:/Program Files/Unity/Hub/Editor/6000.3.30f1/Editor/Unity.exe'
)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$path=[IO.Path]::GetFullPath($Scratch);$dest=[IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($Evidence)).FullName
if(Test-Path -LiteralPath $path){throw 'Use a new directory so the check starts without an imported Library.'}
$rev=(git -C $repo rev-parse --verify "$Commit^{commit}").Trim()
if($LASTEXITCODE -ne 0 -or $rev -notmatch '^[0-9a-f]{40}$'){throw 'Invalid committed revision'}
git -C $repo worktree add --detach --no-checkout $path $rev
if($LASTEXITCODE -ne 0){throw 'Could not create a detached worktree'}
git -C $path sparse-checkout set --no-cone '/UnityRemake/' '/.gitattributes'
if($LASTEXITCODE -ne 0){throw 'Could not select the project files'}
git -C $path checkout --detach $rev
if($LASTEXITCODE -ne 0){throw 'Could not check out the commit'}
$project=Join-Path $path 'UnityRemake';$log=Join-Path $path 'clean-build.log'
if(Test-Path -LiteralPath (Join-Path $project 'Library')){throw 'Unexpected existing Library'}
$launch=[Diagnostics.ProcessStartInfo]::new();$launch.FileName=(Get-Item -LiteralPath $Editor).FullName
$launch.UseShellExecute=$false;$launch.WindowStyle=[Diagnostics.ProcessWindowStyle]::Hidden;$launch.CreateNoWindow=$true
foreach($v in @('-batchmode','-nographics','-quit','-job-worker-count','4','-buildTarget','Win64','-projectPath',$project,'-executeMethod','CaffeineJourney.Production.JourneyProduction.BuildWindows','-logFile',$log)){$launch.ArgumentList.Add($v)}
$process=[Diagnostics.Process]::Start($launch);Write-Output "Fresh checkout $rev, Unity build PID $($process.Id)"
$clock=[Diagnostics.Stopwatch]::StartNew();$process.WaitForExit()
$lines=@(Select-String -LiteralPath $log -Pattern 'Built .*Caffeine Journey.exe|warning CS\d+|error CS\d+|Exiting batchmode successfully|Application will terminate with return code' | ForEach-Object {$_.Line} | Select-Object -Unique)
$lines|Set-Content -LiteralPath (Join-Path $dest 'clean-checkout-build.txt') -Encoding utf8
if($process.ExitCode -ne 0 -or -not ($lines -match '0 errors')){throw "Clean Unity build failed; inspect $log"}
$dll='Caffeine Journey_Data/Managed/Assembly-CSharp.dll';$actual=Join-Path $project "Builds/Windows/$dll";$accepted=Join-Path $AcceptedPlayer $dll
[ordered]@{commit=$rev;hadExistingLibrary=$false;exitCode=$process.ExitCode;elapsedSeconds=$clock.Elapsed.TotalSeconds;buildWarnings=@($lines -match 'warning CS\d+');result='Succeeded';buildErrors=0;logSha256=(Get-FileHash -LiteralPath $log).Hash;rebuiltManagedSha256=(Get-FileHash -LiteralPath $actual).Hash;frozenManagedSha256=(Get-FileHash -LiteralPath $accepted).Hash;scope='Fresh project checkout, empty Library, machine UPM cache available. See separate IL comparison.'}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $dest 'clean-checkout.json') -Encoding utf8
& (Join-Path $PSScriptRoot 'Compare-GameplayIL.ps1') -Frozen $accepted -Rebuilt $actual -Report (Join-Path $dest 'clean-managed-code.json')

