[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][int]$PlayerId,
    [Parameter(Mandatory=$true)][string]$RunDirectory
)
$ErrorActionPreference='Stop'
$sampleProcess=[Diagnostics.Process]::GetProcessById($PlayerId)
$started=$sampleProcess.StartTime.ToUniversalTime()
$directory=(Resolve-Path -LiteralPath $RunDirectory).Path
$sampleFile=[IO.File]::Open((Join-Path $directory 'process-memory.tsv'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$writer=[IO.StreamWriter]::new($sampleFile)
$stepsPath=Join-Path $directory 'input-trace.tsv'
try {
    $writer.WriteLine(('elapsed_s','working_set_bytes','private_bytes','visit','last_reached' -join [char]9))
    do {
        $sampleProcess.Refresh()
        if ($sampleProcess.HasExited) { break }
        $visit=''; $node=''
        if (Test-Path -LiteralPath $stepsPath) {
            $last=Get-Content -LiteralPath $stepsPath -Tail 1
            if ($last) {
                $columns=$last.Split([char]9)
                if ($columns.Length -eq 5 -and $columns[0] -ne 'frame') { $visit=$columns[1]; $node=$columns[4] }
            }
        }
        try {
            $seconds=[int]([datetime]::UtcNow-$started).TotalSeconds
            $writer.WriteLine((@($seconds,$sampleProcess.WorkingSet64,$sampleProcess.PrivateMemorySize64,$visit,$node) -join [char]9))
            $writer.Flush()
        } catch [InvalidOperationException] {
            if ($sampleProcess.HasExited) { break }
            throw
        }
    } while (-not $sampleProcess.WaitForExit(3000))
} finally {
    $writer.Dispose()
    $sampleProcess.Dispose()
}

