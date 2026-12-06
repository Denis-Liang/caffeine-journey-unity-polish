# 伦敦共读后的输入框

`classroom.json` 是 Candidate-A 第四次可见旅程在 `londonReadShared` 自动写下的存档原始字节。采样器只读，未编辑章节、物件或标记。回放完成朗读，等待玩家的多行编辑框，填写含中英文的自写回应，之后拿稿投稿。

在仓库根目录运行以下命令。将 `$player` 指向待验收包内的 `Caffeine Journey.exe`。

```powershell
$case = Resolve-Path 'Tools/QA/Inputs/LondonShared'
$run = Join-Path $env:TEMP ('cj-london-' + [guid]::NewGuid())
& ./Tools/Run-NativeReplay.ps1 -PlayerPath $player -PlanPath (Join-Path $case 'plan.json') -SeedSlot (Join-Path $case 'classroom.json') -RunDirectory $run -LogicProbe
```

保留该输入的原因是此前完整七路试玩在第 558 步查询控件过早。以完全相同的存档和操作可以单独复验这个时序问题。命令采用 Unity 的 Null Device，图像和硬件性能由另一次正式运行验收。
