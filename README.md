# Order 23946 - Parametric Assembly GT

## Deliverable

An independent Blender 5.3.1 assembly-parameter GT for order 23946: a modular roller conveyor whose geometry, layout and animation are driven from one controller empty. Native Geometry Nodes, modifiers, armature, constraints, drivers, keyframes and a packed procedural texture all remain editable; nothing is a merged final mesh.

## Files

- `assembly_params_GT.blend`: main editable Blender project.
- `build_scene.py`: deterministic scene builder (the single source of truth for the blend).
- `render_evidence.py`: renders the five stills and the MP4, then writes `media_report.json`.
- `verify.py`: headless acceptance checker; prints PASS/FAIL and exits nonzero on failure.
- `screenshots/01_overview.png`: 3/4 overview of the whole module at frame 1.
- `screenshots/02_roller_bank.png`: close-up of the Geometry Nodes roller bank.
- `screenshots/03_drive_sprocket.png`: close-up of the drive sprocket, shaft and geared motor.
- `screenshots/04_belt_axis.png`: low view along the conveying axis at frame 40.
- `screenshots/05_guard_panel.png`: close-up of the slotted guard panel.
- `assembly_params_GT.mp4`: 72 frame, 1280x720, 24 fps H.264 animation (3.0 s).
- `assets/panel_checker.png`: generated checker texture, packed in the blend.
- `assets/metadata.json`: machine-readable scene description written by the builder.
- `README.md`, `REPORT.md`, `DELIVERY_TEXT.md`: usage, evidence and draft delivery text.
- `LICENSE.txt`: CC0-1.0 source and use terms.
- `SHA256SUMS.txt`: integrity hashes.

## Scene contents

- 32 objects (23 meshes) in four collections: controllers, geometry, rig and presentation.
- `ASSEMBLY_Controller` with 9 parameters: `count`, `module_mm`, `width_mm`, `height_mm`, `separation_mm`, `angle_deg`, `wire_radius_mm`, `load_fraction`, `animation_phase_deg`.
- `GT_Assembly_Instances`: a Geometry Nodes roller bank (`Count`, `Spacing`, `Roller Radius` inputs) instancing a cylinder along a mesh line, realised and material-assigned in the node tree.
- `GT_Tooth_Profile`: a 36-point sprocket profile extruded by a second Geometry Nodes modifier (`Thickness`, `Scale`).
- Modifiers kept live: Geometry Nodes ×2, Array ×2, Solidify, Boolean, Bevel on the structural parts.
- Constraints: `COPY_LOCATION` and `DAMPED_TRACK` on the rig control and linkage.
- `GT_Rig`: 6 bones (root plus five jig bones) with a 72-frame pose animation.
- Drivers: rotation and non-uniform scale of the roller bank follow `angle_deg`, `width_mm` and `height_mm`; the frame array count follows `count`.
- 72-frame animation at 24 fps: the package travels the length of the deck, the drive sprocket turns one revolution and the jig bones lift.
- Cycles + CUDA rendering, three-point area lighting, AgX view transform.

## Run

From this directory:

```bash
/usr/local/bin/blender -b --python build_scene.py
/usr/local/bin/blender -b assembly_params_GT.blend --python render_evidence.py
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

The builder overwrites the blend and assets; the renderer overwrites `screenshots/` and the MP4. Rendering uses Cycles on the local NVIDIA CUDA device (`Tesla P4`). Verification does not write the blend.

## Source And License

All geometry, materials, texture, Python code and animation were generated specifically for order 23946 on 2026-12-29. No production data, credentials, personal data or third-party restricted assets are included. No asset, mesh or texture is shared with order 23945: the conveyor, its node trees and its driver expressions were authored separately for this order. The project is released as CC0-1.0 and permits AI internal evaluation, analysis, adaptation and derivative task construction.

## Suggested Executable Task

Open `assembly_params_GT.blend`, set `ASSEMBLY_Controller > angle_deg` from 30 to 60 and `width_mm`/`height_mm` from 64/120 to 128/240, then evaluate frame 3.

Acceptance: `GT_Assembly_Instances.rotation_euler.z` becomes π/3, `scale_x` and `scale_y` become 2.0, `GT_Frame > Frame_Array.count` becomes 7, and the roller bank still frames the package without intersecting the guard panel. `verify.py` checks these exact values.
