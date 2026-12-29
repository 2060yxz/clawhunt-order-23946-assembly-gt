# Order 23946 Verification Report

## Result

Command:

```bash
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

The acceptance checker prints each check as PASS or FAIL and exits with a nonzero code on failure. The final package must show zero FAIL entries.

## Acceptance Mapping

- AC1: `assembly_params_GT.blend` opens headless and contains a distinct order-23946 assembly-parameter system.
- AC2: native materials are present, the generated checker texture is packed, and `verify.py` reports no unresolved external resources.
- AC3: Geometry Nodes, modifiers, constraints, armature, drivers and animation remain native and non-baked.
- AC4: the evaluated assembly exceeds 100 polygons, contains multiple core objects, and exposes at least 9 controller parameters.
- AC5: `verify.py` changes controller values and confirms rotation 30 to 60 degrees, scale 1.0 to 2.0, and array count 4 to 7.
- AC6: the package is newly generated for this order, is independent from order 23945, includes CC0-1.0 terms, and excludes credentials and personal data.

## Render

The animation is rendered at 1920x1080, 24 fps, 72 frames with Cycles on the local NVIDIA CUDA device (`Tesla P4`). The MP4 is transcoded to H.264 with `/usr/local/bin/ffmpeg`.
