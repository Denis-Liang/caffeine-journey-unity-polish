[CmdletBinding()]
param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$project=Join-Path $repo 'UnityRemake'
$dir=[IO.Path]::GetFullPath($OutputDirectory)
if((Test-Path -LiteralPath $dir) -and (!(Test-Path -LiteralPath $dir -PathType Container) -or
   (Get-ChildItem -LiteralPath $dir -Force | Select-Object -First 1))){throw "Choose an empty build directory: $dir"}
[void][IO.Directory]::CreateDirectory($dir)
$ticket=Join-Path $dir 'editor-result.txt'
$proofLiteral=ConvertTo-Json -Compress $ticket
$code="UnityEditor.EditorApplication.delayCall += () => { try { CaffeineJourney.Production.JourneyProduction.BuildWindows(); System.IO.File.WriteAllText($proofLiteral, ""ok""); } catch (System.Exception e) { System.IO.File.WriteAllText($proofLiteral, e.ToString()); UnityEngine.Debug.LogException(e); } }; return ""queued"";"
& unity recompile --project-path $project --format json
if($LASTEXITCODE -ne 0){throw 'Unity compilation failed'}
& unity command script eval $code --project-path $project
if($LASTEXITCODE -ne 0){throw 'Editor rejected build request'}
$deadline=[DateTime]::UtcNow.AddMinutes(22)
while(!(Test-Path -LiteralPath $ticket) -and [datetime]::UtcNow -lt $deadline){Start-Sleep -Seconds 2}
if(!(Test-Path -LiteralPath $ticket)){throw 'No completion from Editor; check Editor.log'}
if(([IO.File]::ReadAllText($ticket)).Trim() -ne 'ok'){throw ([IO.File]::ReadAllText($ticket))}
$source=Join-Path $project 'Builds/Windows'
$player=Join-Path $dir 'Windows'
[void][IO.Directory]::CreateDirectory($player)
Get-ChildItem -LiteralPath $source | Where-Object {$_.Name -notlike '*DoNotShip*'} | Copy-Item -Destination $player -Recurse
$dll=Join-Path $player 'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
if(!(Test-Path -LiteralPath $dll)){throw 'Built player assembly missing'}
$settings=Get-Content -LiteralPath (Join-Path $project 'ProjectSettings/ProjectSettings.asset') -Raw
$version=[regex]::Match($settings,'(?m)^\s*bundleVersion:\s*(\S+)').Groups[1].Value
if(!$version){throw 'Missing bundle version in project settings after bake'}
[ordered]@{version=$version;gameAssembly=(Get-FileHash -LiteralPath $dll).Hash;completedUtc=[DateTime]::UtcNow.ToString('o');files=(Get-ChildItem -LiteralPath $player -File -Recurse).Count} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'built.json') -Encoding utf8
Write-Output (Join-Path $player 'Caffeine Journey.exe')

