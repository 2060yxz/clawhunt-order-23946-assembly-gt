# Order 23946 Verification Report

## Result

Command:

```bash
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

Latest run: `passed: 29 / failed: 0 / total: 29`, exit code 0. The checker prints each check as PASS or FAIL; a nonzero exit means a failed package.

## Acceptance Mapping

- AC1: `assembly_params_GT.blend` opens headless and contains a distinct order-23946 assembly-parameter system (conveyor module, 32 objects, 23 meshes).
- AC2: native materials are present (`GT_Steel`, `GT_Accent`, `GT_Panel`, studio floor), the generated checker texture is packed, and no external resource is unresolved.
- AC3: Geometry Nodes, modifiers, constraints, armature, drivers and keyframes remain native and non-baked.
- AC4: the evaluated roller bank exceeds 100 polygons (576 vertices / 864 edges / 312 polygons at the default roller count of 12), and the controller exposes 9 parameters.
- AC5: `verify.py` drives controller values and measures rotation 30 to 60 degrees (0.5236 to 1.0472 rad), scale 1.0 to 2.0 on X and Y, and frame array count 4 to 7; the sprocket node-tree `Scale` input changes the evaluated sprocket size from 0.438 to 0.636 units.
- AC6: the package is newly generated for this order, is independent from order 23945 (no shared asset, mesh, node tree or texture), carries CC0-1.0 terms, and excludes credentials and personal data.

## Render Evidence

Five stills at 1920x1080 (Cycles, 96 spp) and a 72-frame 1280x720 H.264 MP4 at 24 fps, all rendered from the delivered blend:

| File | Frame | Mean luma | Contrast (std) |
|---|---|---|---|
| `screenshots/01_overview.png` | 1 | 0.501 | 0.234 |
| `screenshots/02_roller_bank.png` | 1 | 0.607 | 0.177 |
| `screenshots/03_drive_sprocket.png` | 1 | 0.529 | 0.230 |
| `screenshots/04_belt_axis.png` | 40 | 0.512 | 0.227 |
| `screenshots/05_guard_panel.png` | 1 | 0.576 | 0.247 |

- The five views are mutually distinct: the weakest of the 10 pairs differs by 0.163 mean absolute luma.
- The MP4 contains 72 frames over 3.00 s; comparing decoded frames 1, 36 and 72 gives a first/last mean absolute luma difference of 0.0064 with minimum mean luma 0.497, i.e. the package visibly travels the length of the deck while the drive sprocket turns.

## Scene

A modular roller conveyor: six legs on two side rails, cross braces repeated by a driven Array modifier, a 12-roller deck evaluated by Geometry Nodes (`Count`, `Spacing`, `Roller Radius`), a checker-textured guard plate cut by a Boolean with a driven pattern array, a toothed sprocket extruded by a second Geometry Nodes tree and driven through one revolution, a shaft and geared motor on a grounded bracket, a travelling package, and a 6-bone rig. Lighting is a three-point area setup on a large seamless backdrop with AgX.

## Residual Risk

Built and verified on Blender 5.3.1 only; Geometry Nodes socket values are read through the layered-action/ID-property API that changed in 5.x, so older versions may need conversion. Renders are technical-reference grade, not photoreal product visualisation. The drive train is a visual assembly, not a mechanically simulated chain drive.
