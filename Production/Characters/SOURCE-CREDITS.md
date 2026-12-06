# Kyoto character and tea service sources

The roadside seller is an artistic reconstruction. The body and eyes derive from the editable **Body Male – Realistic** mesh in Blender Studio and community contributors’ **Human Base Meshes v1.4.1**, released under CC0. The upstream bundle SHA-256 is `811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`. The project keeps the selected anatomical objects in `HumanFoundation.blend`. A-He, the Milan barista and the Seattle guest use the separate **Body Female – Realistic** mesh from the same CC0 collection, retained in `WomanFoundation.blend`. The host rig, garment panels, weights, facial treatment, textiles, ceramic profiles, brushwork, joinery, choreography and presentation lighting were made for this project. [Official collection and license](https://www.blender.org/download/demo-files/) · [Original archive](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip) · [CC0 dedication](https://creativecommons.org/publicdomain/zero/1.0/)

## Reproduce

Use Blender 5.2.5 LTS. Run the following from the remake worktree after setting `$blender` to the installation’s blender.exe. Python with NumPy and Pillow regenerates the supplied texture maps.

```powershell
$worktree=(Get-Location).Path
$scripts=Join-Path $worktree 'Production/TeaService/Scripts'
$mapDir=Join-Path $worktree 'UnityRemake/Assets/Art/Kyoto/TeaService/Textures'
python (Join-Path $scripts 'weave.py') $mapDir
& $blender -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'export_vessels.py') -- $worktree
& $blender -b --factory-startup --debug-cycles --python-exit-code 2 -P (Join-Path $scripts 'build_performer.py') -- $worktree
```

The compiled animation covers Blender frames 1–145 at 24 fps. Spout, lid, side handle, and both bowl surfaces have explicit markers. The Unity sequence owns pouring, liquid surfaces, the guest exchange and gameplay progression. The Blender contact render is an inspection image by itself. Final quality review also requires the rendered Unity sequence at normal speed.
