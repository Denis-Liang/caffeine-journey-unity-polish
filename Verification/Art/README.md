# Character and service verification

The ten actor FBXs in this worktree were each reopened in a fresh Blender scene using Blender 5.2.5 LTS. All ten contain the expected hand, finger, leg and head joints, 47 bones in total, and two separate upper lids with an authored `Blink` shape. All six active takes have the expected duration and move their physical driver. Across the ten exported hair shells, all 5,236 qualifying posterior faces point outwards. Each result records its SHA-256 hash. [FBX reimport results](Cast-FBX-audit.json)

| Interaction | Measured result |
| --- | --- |
| Kyoto seller supports the pot with both hands | At eleven frames during handling, closest sampled skin to handle was 0.21 mm and closest sampled skin to lid was 0.10 mm. The right hand follows the handle and the left fingers follow the lid. [Pour measurements](kyoto-pour-contact.json) |
| A-He picks a bud | At six frames the signed distance from stem centre to deformed thumb skin ranged from −0.454 to +0.367 mm and to index skin from +2.085 to +2.590 mm. The left hand supports the stem below the tip. [Finger surface measurements](Garden-fingertip-surfaces.json) |
| Jiangnan maker removes the browned pinch | The same six-frame measurement ranged from −0.017 to +0.547 mm at the thumb and from +0.769 to +1.521 mm at the index. [Finger surface measurements](Garden-fingertip-surfaces.json) |
| London keeper, London reader and Milan barista | Per-take reports describe the interval when the original station object follows `ServicePropDrive`, the frame that completes the action and the baseline prop transforms. [Keeper](LondonKeeperPour-timing.json) · [Reader](LondonReaderPost-timing.json) · [Barista](MilanBaristaLock-timing.json) |

A negative fingertip reading means the central reference point lies inside the local oriented skin surface. The tea stem and rolled leaves have real thickness. Read the distances together with the Cycles hand images and the corresponding Windows player shots.

The Kyoto robe has outward-facing mirrored sleeves and front-facing collar pieces. A ray check through five heights on each eye confirms that the pupil appears on the open eye and both lids cover the eye pigment in the closed pose. [Cloth and eye geometry checks](Kyoto-cloth-and-eyes.json) · [Native Cycles portrait](Kyoto-face-and-garment.jpg)

In the travelling observer’s neutral pose, 55 centreline samples from the leather back strap lie between 7.00 and 8.01 mm outside the evaluated jacket. [Harness check](Observer-back-strap.json) · [Rear jacket render](Observer-jacket-back.jpg)

## Rendering and export

The graphical Blender application opened `KyotoHost.blend` using OpenGL 4.6 on the NVIDIA GeForce RTX 4080 Laptop GPU. Blender 5.2.5 also completed an independent Cycles CUDA render on that GPU. The ordinary 5.3.0 installation fell back to the CPU with driver 551.23, so the production tools use the verified separate 5.2.5 installation. Source scenes retain packed textures, separate garment layers and editable anatomy. [Window and graphics-device record](Blender-window-backend.json) · [CUDA device result](Blender-CUDA-smoke.log)

All 34 production `.blend` files were copied to a new temporary root and reopened with Blender 5.2.5, with automatic scripts disabled. Blender decoded all 189 packed file images. The sources required zero external images or linked libraries. Five action files carry absolute append-provenance labels from their authoring session. Their meshes and materials reside inside the saved scenes. The audit lists every file hash and distinguishes these labels from required inputs. [Complete portable-source audit](Portable-Blender-source-audit.json)

A separate character and service inspection covers active materials on fourteen scenes. [Character dependency results](Native-source-dependencies.json)

The export process compiles garment meshes by material. In the recorded reader comparison, the original and compiled FBXs had identical sampled skin points and object and joint transforms at six frames. This check measures deformation parity. Shipping frame times are recorded by the Windows player. [Export comparison](FBX-render-batching.json)

The Cycles images are rendered from the authored Blender files. Windows candidates B and C both show the first pour, both eyelids closing and reopening, and the continuous back strap during carriage. Native pixels, capture times and source hashes are preserved in the [release candidate C check](Windows-C/README.md) and the [earlier B check](Windows-B/README.md). Further Unity camera and interaction evidence is in [the performer captures](../../Evidence/Performers). Additional notes cover [editable actor files and reproduction commands](../../Production/Characters/CAST_REGISTER.md).

