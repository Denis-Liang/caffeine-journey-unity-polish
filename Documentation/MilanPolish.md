# Milan bar polish (Unity Polish round, 2026-12-06)

Starting point: the working tree of `CaffeineJourney-UnityRemake` (`codex/kyoto-contact-0.3.9` @ `c8b96a1` plus its uncommitted changes), Unity 6000.3.30f1, URP 17.3.0. Commit 1 of this repository is that copy unchanged.

## What actually drives the Milan barista

- The stage is `Assets/Resources/World/milan.prefab`, rebuilt by `HistoricalStageFactory.Bake()` on every `JourneyProduction.BuildWindows()`. Edits made only to the prefab are lost on build.
- The barista is the `MilanBaristaLock` take (Blender FBX under `Assets/Art/Stations/Performers`), played by `HistoricalPerformer` through a manual PlayableGraph. `HistoricalToolArms` then re-solves the right arm onto `ServiceGripR` each frame; the left palm is braced on the counter (`BraceMilanCounter`). Between actions `BarService.AttendMachine` poses her head and hands, and `BarService` performs cup and pump actions with `WorkTool`.
- The problem seen in the 0.3.9 build was not the skin or rig: the hand already reached the grip. It was runtime staging. During `lockPortafilter` the camera sat behind her right shoulder, so the shoulder, elbow and contact were hidden by her back; her head kept the authored pose instead of following the handle; the arm was nearly straight through the bayonet turn; and the lock sound played when the action started, not when the handle locked.

## Changes

- `HistoricalPerformer`: a 0.46 s look at the handle before the reach, then gaze handle → group head → cup. `GroupLock` plays at frame 84 (seat) and 118 (lock), not at action start. A new side-front medium shot (`MilanWorkEye/MilanWorkFocus`) holds the whole reach, turn and release. `-journey-legacy-bar-view` restores the 0.3.9 framing, for same-camera stills only.
- `HistoricalToolArms`: during frames 78–133 the spine leans about 5° into the machine, the right clavicle protracts, and the elbow pole lifts slightly, so the elbow bends and the upper body takes the load. The left arm is re-solved so the braced palm stays put on the counter. The offsets are additive and undo themselves, whether or not the clip keys those bones.
- `BarService`: the same camera for `placeCup`; a spout close-up for `startPump`/`stopPump` and while the shot runs. The porcelain clink plays when the cup lands, not at action start. The machine's enamel panels are green in the Milan room only, as a runtime material instance on its merged architecture. The shared `EnamelRed` asset is unchanged.
- `JourneySound.Play` is a static entry point for contact sounds inside a take.
- Validation only: `PlayerFilm` captures 1920×1080 at 30 fps for `-journey-film-route milan`. `NativeRouteReplay` paces that route for viewers and, with `-journey-repeat-lock`, reloads the untouched `milanDosed` slot after the first lock and performs the lock a second time in the same session.

## Reproduce

```powershell
# build (Editor open on UnityRemake)
unity command script run --file AgentScripts/QueueBuild.cs --entry QueueBuild.Go --project-path UnityRemake
# film: natural milanDosed save, pointer-drag input, English UI
pwsh Verification/MilanFilm/Run-MilanFilm.ps1 -Player <exe> -Out Captures/Final -Route milan
python Verification/MilanFilm/encode_milan.py Captures/Final/Film Delivery/out.mp4 0.8 30.25
# two locks in one session, old framing for comparison
& Verification/MilanFilm/Run-MilanFilm.ps1 -Player <exe> -Out Captures/Repeat -Route milan -Extra @('-journey-legacy-bar-view','-journey-repeat-lock')
```

Results are in `Evidence/MilanPolish`.
