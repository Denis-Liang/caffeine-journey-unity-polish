param(
    [Parameter(Mandatory=$true)][string]$Frozen,
    [Parameter(Mandatory=$true)][string]$Rebuilt,
    [Parameter(Mandatory=$true)][string]$Report,
    [string]$Cecil='C:/Program Files/Unity/Hub/Editor/6000.3.30f1/Editor/Data/Tools/BuildPipeline/Compilation/ApiUpdater/Mono.Cecil.dll'
)
$ErrorActionPreference='Stop'
[Reflection.Assembly]::LoadFrom((Resolve-Path -LiteralPath $Cecil).Path)|Out-Null
function VisitType($type,$map){
    foreach($method in $type.Methods){
        if(-not $method.HasBody){continue}
        $body=$method.Body
        $rows=[Collections.Generic.List[string]]::new()
        $rows.Add($method.FullName)
        $rows.Add("locals $($body.InitLocals) $($body.MaxStackSize)")
        foreach($v in $body.Variables){$rows.Add($v.VariableType.FullName)}
        foreach($ins in $body.Instructions){
            $op=$ins.Operand
            if($op -is [Mono.Cecil.Cil.Instruction]){$arg=$op.Offset}
            elseif($op -is [Mono.Cecil.Cil.Instruction[]]){$arg=($op|ForEach-Object Offset) -join ','}
            elseif($null -eq $op){$arg=''}
            else{$arg=$op.ToString()}
            $rows.Add("$($ins.Offset) $($ins.OpCode.Code) $arg")
        }
        foreach($eh in $body.ExceptionHandlers){
            $rows.Add("$($eh.HandlerType) $($eh.TryStart.Offset) $($eh.TryEnd.Offset) $($eh.HandlerStart.Offset) $($eh.HandlerEnd.Offset) $($eh.FilterStart.Offset) $($eh.CatchType.FullName)")
        }
        $bytes=[Text.Encoding]::UTF8.GetBytes(($rows -join [char]10));$map[$method.FullName]=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
    }
    foreach($child in $type.NestedTypes){VisitType $child $map}
}
function GameplayMap($path){
    $a=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Resolve-Path -LiteralPath $path).Path)
    $map=@{}
    try{foreach($t in $a.MainModule.Types){VisitType $t $map}}finally{$a.Dispose()}
    return $map
}
$x=GameplayMap $Frozen;$y=GameplayMap $Rebuilt
$all=@($x.Keys)+@($y.Keys)|Sort-Object -Unique
$changed=@($all|Where-Object {$x[$_] -ne $y[$_]})
[ordered]@{frozenMethodBodies=$x.Count;rebuiltMethodBodies=$y.Count;differentMethodBodies=$changed;scope='Symbolic IL, exception handlers and locals from both Assembly-CSharp.dll files. Excludes PE headers, debug records, module GUID and Unity resource ordering.'} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $Report -Encoding utf8
if($changed.Count -gt 0){Write-Output "$($changed.Count) method body differences."}else{Write-Output "All $($all.Count) compiled method bodies match."}

