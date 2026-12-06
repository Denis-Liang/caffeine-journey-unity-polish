# 本机工具记录

2026-12-04，Windows 11 家庭版中文，构建 26200，Intel Core i9-13900HX，可见内存约 31.7 GiB。显卡为 NVIDIA GeForce RTX 4080 Laptop GPU，驱动 551.23，nvidia-smi 报告 12282 MiB。

| 工具 | 实测版本 | 实际安装或调用路径 |
| --- | --- | --- |
| Unity Hub | 3.22.3.65535（MSIX） | C:/Program Files/WindowsApps/UnityTechnologies.UnityHub_3.22.3.65535_x64__2vrhnee42bhxm/app/Unity Hub.exe |
| Unity Editor | 6000.3.30f1 LTS | C:/Program Files/Unity/Hub/Editor/6000.3.30f1/Editor/Unity.exe |
| Unity CLI | 1.3.0，Personal active | C:/Users/16776/AppData/Local/Microsoft/WindowsApps/unity.exe |
| Blender 已安装版 | 5.3.0 | C:/Program Files/Blender Foundation/Blender 5.3/blender.exe |
| Git | 2.55.0.windows.3 | C:/Program Files/Git/cmd/git.exe |
| Git LFS | 3.7.1 | C:/Program Files/Git/cmd/git-lfs.exe |
| Python | 3.13.7 | C:/Users/16776/AppData/Local/Programs/Python/Python313/python.exe |
| NVIDIA 驱动查询 | 551.23 | C:/Windows/System32/nvidia-smi.exe |

制作辅助工具使用单独 Python 虚拟环境 `%TEMP%/cj-remake-python`。表面纹理需要 NumPy、Pillow 和 SciPy，本机安装的 SciPy 为 1.18.1。录像编码可使用 imageio-ffmpeg 0.8.2 自带的 FFmpeg。


Blender 5.2.5 LTS 已独立安装在 C:/Users/16776/AppData/Local/Programs/BlenderLTS/blender-5.2.5-windows-x64/blender.exe，构建 5f2fd03c4701。5.2.5 的 Cycles 日志确认使用 RTX 4080 Laptop CUDA，见 Verification/Art/Blender-CUDA-smoke.log。5.3 的 Cycles 在本机驱动上回退 CPU。Unity 原生 Windows 播放器使用 Direct3D 11 与 RTX 4080 Laptop GPU。Unity Pipeline 实际版本由 UnityRemake/Packages/packages-lock.json 锁定，本次为 1.0.1；安装在 UnityRemake/Library/PackageCache/com.unity.pipeline@c0af79690db1。未更改显卡驱动。
