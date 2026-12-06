[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Player,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [Parameter(Mandatory=$true)][ValidateSet('Highlights','Kyoto','Performance')][string]$Purpose,
    [string]$ReplayPlan,
    [switch]$Uncapped
)
$ErrorActionPreference='Stop'
$exe=(Get-Item -LiteralPath $Player).FullName
$root=[IO.Path]::GetFullPath($OutputDirectory)
if((Test-Path -LiteralPath $root) -and (Get-ChildItem -Force -LiteralPath $root | Select-Object -First 1)){throw "Choose a fresh output folder."}
$proof=[IO.Directory]::CreateDirectory((Join-Path $root 'Proof')).FullName
$profile=[IO.Directory]::CreateDirectory((Join-Path $root 'Profile')).FullName
$capture=[IO.Directory]::CreateDirectory((Join-Path $root 'Capture')).FullName
$clock=[Diagnostics.Stopwatch]::StartNew()
$launch=[Diagnostics.ProcessStartInfo]::new()
$launch.FileName=$exe
$launch.UseShellExecute=$false
$launch.WindowStyle=[Diagnostics.ProcessWindowStyle]::Normal
$arguments=@('-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0','-journey-evidence',$proof,'-journey-qa-profile',$profile,'-logFile',(Join-Path $root 'Player.log'))
if($Uncapped){$arguments+='-journey-uncapped'}
if($Purpose -eq 'Highlights'){
    if(-not $ReplayPlan){$ReplayPlan=Join-Path $PSScriptRoot '../Evidence/Content/player-replay.json'}
    [IO.File]::WriteAllText((Join-Path $profile 'interface.lang'),'en')
    $arguments+=@('-journey-replay',(Resolve-Path -LiteralPath $ReplayPlan).Path,'-journey-film-route','highlights','-journey-film',$capture)
}elseif($Purpose -eq 'Kyoto'){$arguments+=@('-journey-film',$capture)}
else{$arguments+=@('-journey-benchmark-route',$capture)}
foreach($item in $arguments){$launch.ArgumentList.Add($item)}
$process=[Diagnostics.Process]::Start($launch)
$nativeStartUtc=$process.StartTime.ToUniversalTime()
Write-Output "$Purpose player PID $($process.Id), $root"
$memory=[IO.StreamWriter]::new((Join-Path $root 'process-memory.tsv'))
try{
    $memory.WriteLine("elapsed_s`tworking_set_bytes`tprivate_bytes`tvisit`tlast_reached")
    do{
        $process.Refresh()
        if($process.HasExited){break}
        $visit='';$node=''
        $trace=Join-Path $root 'input-trace.tsv'
        if(Test-Path -LiteralPath $trace){
            $line=Get-Content -LiteralPath $trace -Tail 1
            if($line){
                $fields=$line.Split("`t")
                if($fields.Length -eq 5 -and $fields[0] -ne 'frame'){$visit=$fields[1];$node=$fields[4]}
            }
        }
        $memory.WriteLine(("{0:F3}`t{1}`t{2}`t{3}`t{4}" -f $clock.Elapsed.TotalSeconds,$process.WorkingSet64,$process.PrivateMemorySize64,$visit,$node))
        $memory.Flush()
    }while(-not $process.WaitForExit(3000))
}finally{$memory.Dispose()}
$process.WaitForExit()
$observer=Get-Item -LiteralPath (Join-Path $proof 'frames.csv') -ErrorAction SilentlyContinue
$startupMs=if($observer){[Math]::Round(($observer.CreationTimeUtc-$nativeStartUtc).TotalMilliseconds,2)}else{$null}
[ordered]@{purpose=$Purpose;elapsedSeconds=$clock.Elapsed.TotalSeconds;exitCode=$process.ExitCode;startupToObserverMs=$startupMs;startupMethod='Windows process start to creation of frame trace in the first scene; includes initialization and initial loading.';assemblySha256=(Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path (Split-Path $exe) 'Caffeine Journey_Data/Managed/Assembly-CSharp.dll')).Hash} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'session.json') -Encoding utf8
if($process.ExitCode -ne 0){throw "Native run exited $($process.ExitCode). See Player.log."}

