# Order 23946 - Parametric Assembly GT

## Deliverable

This is an independent Blender 5.3.1 assembly-parameter GT for order 23946. It keeps native Geometry Nodes, modifiers, armature, constraints, drivers, animation and packed procedural texture data editable; it is not a merged final mesh.

## Files

- `assembly_params_GT.blend`: main editable Blender project.
- `build_scene.py`: deterministic scene builder.
- `verify.py`: headless acceptance checker; prints PASS/FAIL and exits nonzero on failure.
- `screenshots/01_viewport.png`: key viewport evidence.
- `assembly_params_GT.mp4`: 72-frame H.264 animation.
- `README.md`, `REPORT.md`, `DELIVERY_TEXT.md`: usage, evidence and draft delivery text.
- `LICENSE.txt`: CC0-1.0 source and use terms.
- `SHA256SUMS.txt`: integrity hashes.

## Run

From this directory:

```bash
/usr/local/bin/blender -b --python build_scene.py
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

The project uses Cycles with the local NVIDIA CUDA device (`Tesla P4`) for the rendered animation.

## Source And License

All geometry, materials, texture, Python code and animation were generated specifically for order 23946 on 2026-12-29. No production data, credentials, personal data or third-party restricted assets are included. The project is released as CC0-1.0 and permits AI internal evaluation, analysis, adaptation and derivative task construction.

## Suggested Executable Task

Open `assembly_params_GT.blend`, set `ASSEMBLY_Controller > angle_deg` from 30 to 60, and evaluate frame 3. Acceptance: `GT_Assembly_Instances.rotation_euler.z` changes to approximately 60 degrees, `scale_x` and `scale_y` reach 2.0, and `GT_Frame > Frame_Array.count` reaches 4. `verify.py` checks these exact values.
