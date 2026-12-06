# Character, wardrobe and action register

All positions use metres. Blender Z is up. Each runtime FBX uses Unity's Y-up axis. The neutral observer and supporting cast start at ground level. Action exports and their corresponding room sets share the same origin.

| Cast asset | Editable source | In-game purpose | Authored interaction |
| --- | --- | --- | --- |
| KyotoPour | `Production/TeaService/KyotoPour.blend` and neutral `Production/Characters/KyotoHost.blend` | Kyoto roadside seller | Side-handled pot, opposite fingers at the lid, two measured flow windows and one rest point |
| Observer | `Stations/Observer.blend` | Travelling player | Neutral skeleton for locomotion, travel jacket, journal satchel and laced shoes |
| LondonKeeperPour | `Stations/LondonKeeperPour.blend` | Button's keeper | Lift the copper pot by its insulated vertical handle, steady the lid, pour into the modelled cup and return the pot |
| LondonReaderPost | `Stations/LondonReaderPost.blend` | Reader with manuscript | Lift the trailing corner, rotate the narrower dimension towards the lion opening, slide the manuscript into the receptacle |
| LondonCompanion | `Stations/LondonCompanion.blend` | Other reader at the table | Neutral costume with its own russet coat, hair dressing and body proportions for native co-reading poses |
| MilanBaristaLock | `Stations/MilanBaristaLock.blend` | The woman operating the espresso counter in `milanArrival` | Female anatomical sculpt, secured service hair, folded scarf and apron. Lifts the portafilter, aligns the rim under the group and rotates the handle to seat it |
| SeattleBarista | `Stations/SeattleBarista.blend` | Counter worker | Neutral skeleton, chambray shirt and fir-coloured canvas apron for service poses |
| SeattleGuest | `Stations/SeattleGuest.blend` | Customer | Separate female anatomical sculpt, pinned hair, knitwear, trousers and satchel for the selected social situation |
| AHePick | `Stations/AHePick.blend` | A-He, the Jiangnan picker | The right thumb and index oppose at the bud while the other hand steadies the shoot. Only the picking tip separates |
| TeaMakerRoast | `Stations/TeaMakerRoast.blend` | Jiangnan maker | Picks out the browned pinch on `removePinch`, following the agency of the baseline line “这一撮我来挑” |

## Editable assets and licensing

Each performer retains labelled, weighted garment meshes, a 47-bone skeleton and mapped eye parts. The common anatomy contains the upstream multiresolution sculpt. The female versions retain the separately supplied female mesh and retarget the arm rest pose to the shared skeleton. Both anatomical bases come from Blender Studio's CC0 Human Base Meshes v1.4.1. Project-authored work includes the costumes, hair shapes, woodwork and ceramics, UV pigment and dye maps, skinning and contact choreography. See [source credits](SOURCE-CREDITS.md).

The DCC sources preserve their separate details. The FBX export compiles compatible skinned garment meshes by material, evaluates the upper-body sculpt once at bind pose, and leaves separate eyelid blend shapes, wrist bones, props and grip markers. The archived before/after comparison checks skin deformation and sampled motion. [FBX batching report](../../Verification/Art/FBX-render-batching.json)

## Rebuild the supporting cast

From the remake worktree, set `$blender` to the pinned Blender 5.2.5 executable. The station, Kyoto host and basket source assets are the same version as the actor.

```powershell
$worktree=(Get-Location).Path
$scripts=Join-Path $worktree 'Production/Characters/Stations/Scripts'
python (Join-Path $scripts 'dye_station_fabric.py') $worktree
foreach ($role in 'Observer','LondonKeeperPour','LondonReaderPost','LondonCompanion','MilanBaristaLock','SeattleBarista','SeattleGuest','AHePick','TeaMakerRoast') {
    & $blender -t 6 -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'build_station_people.py') -- $worktree $role
    if ($LASTEXITCODE -ne 0) { throw "Actor build failed for $role" }
}
& $blender -t 6 -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'audit_cast_fbx.py') -- $worktree
& $blender -t 6 -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'audit_picking_surfaces.py') -- $worktree
& $blender -t 6 -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'audit_observer_strap.py') -- $worktree
& $blender -t 6 -b --factory-startup --python-exit-code 2 -P (Join-Path $scripts 'render_cast_proofs.py') -- $worktree KyotoPour Observer AHePick TeaMakerRoast
```

For a CPU-only geometry update while the Windows player is being benchmarked, insert `--skip-preview` between `$worktree` and `$role` in `build_station_people.py`. Run the last command later for the changed roles. The final smoke tests and authored close-up images live together in the [art verification directory](../../Verification/Art/README.md).

## Physical bindings

Kyoto provides `PotRoot/HandleGrip`, `PotRoot/LidGrip`, `PotRoot/SpoutTip`, `CupA/CupA_Surface` and `CupB/CupB_Surface`. At 24 frames per second the authored streams occupy inclusive frames 49–68 and 87–108 inside a 145-frame take.

Other takes use `ServicePropDrive`. At the first sample, retain the visible item's existing transform relative to that driver. This matters for the browned leaf, whose source mesh has room-space coordinates. For an exported take starting at frame 1 the normalized sample is `(frame - 1) / (frameCount - 1)`. The per-role timing reports distinguish release, stable contact and free travel. [Art evidence](../../Verification/Art)

The Blender close-ups are inspection images. The standalone player's rendering, actual interactions, screen-space occlusion, checkpoint restoration and GPU timings have their own acceptance evidence.
