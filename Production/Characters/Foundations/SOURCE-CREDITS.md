# Character foundations and art sources

The 14 production characters have editable Blender scenes, scene-specific costume meshes, UVs, rigs and materials. The project retains the earlier Blender Studio realistic human body foundation, including the female anatomy used for A-He, the Milan barista and the Seattle visitor. Blender Studio released the Human Base Meshes under CC0. [Blender Studio Human Base Meshes](https://studio.blender.org/projects/human-base-meshes/)

The face models use the MakeHuman hm08 base and macrodetail targets. The base asset header names Data Collection AB, Joel Palmius and Jonas Hauquier as its copyright holders at its release under CC0 in 2020. The source texture contributors are identified in the official system-asset catalogue. MakeHuman releases the core mesh, targets and skins under CC0. [MakeHuman asset licence](https://static.makehumancommunity.org/about/license.html) · [System asset catalogue](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

The source OBJ is pinned to commit `3c701a8e52f09e69922e8b598d23be2d7dfc49e3`. The macrodetail directory used for the heads is available at commit `024efe1f778236c4c8592103f897c8249b277b3b`. The two provenance JSON files record the SHA-256 of the exact OBJ, ZIP, individual target files and source skin pixels used in this production. [Base OBJ](https://github.com/makehumancommunity/makehuman/blob/3c701a8e52f09e69922e8b598d23be2d7dfc49e3/makehuman/data/3dobjs/base.obj) · [Macrodetail targets](https://github.com/makehumancommunity/mpfb2/tree/024efe1f778236c4c8592103f897c8249b277b3b/src/mpfb/data/targets/macrodetails) · [System asset pack](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

For every character the project crops only the head and neck from the source skin, removes low-frequency baked lighting and fits the eye registration. Each historical-room character has a separate combination of jaw, cheek, chin, nose, lips and ears stored in `cast_profiles.py`. The working-hand atlas, nail beds, palm creases, headcloth and hair, cloth weave, glaze, ornament, normal and smoothness maps are project artwork. The Kyoto shopkeeper, participants, clothes and ceramics are interpretive reconstructions. The Kyoto source of the portable tea-seller setting is the Suntory exhibition on Baisao and sencha, section 2. [Suntory Museum of Art](https://www.suntory.com/sma/exhibition/2023_1/display.html?ke=hd)

## Rebuilding the face data

The two `.npz` files contain the registered editable surface control cages, polygon loops and UV coordinates. Production Blender scenes and FBXs can be regenerated from them offline. Source atlases, hand and cloth maps are packed in the native scenes and also supplied as Unity textures.

To repeat the upstream derivation, put the official OBJ under the local name `makehuman-base.obj`, the system ZIP and the six macrodetail target files referenced by `cast_profiles.py` in one temporary directory. Use the exact hashes from `WorkshopPortraits-origin.json` and `StationPortraits-origin.json`. Run the following from that directory with Python, NumPy and Pillow, supplying the absolute checkout path in place of WORKTREE.

```text
python WORKTREE/Production/Characters/Foundations/prepare_workshop_portraits.py WORKTREE
python WORKTREE/Production/Characters/Foundations/prepare_workshop_portraits.py WORKTREE --stations
python WORKTREE/Production/TeaService/Scripts/workshop_materials.py WORKTREE
python WORKTREE/Production/Characters/Stations/Scripts/station_surface_maps.py WORKTREE
```

The texture producers compare encoded PNG bytes before publishing a new revision and use atomic replacement for changed outputs.

