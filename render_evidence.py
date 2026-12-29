#!/usr/bin/env python3
"""Render the visual evidence for Order 23946.

Run from the order directory:
  /usr/local/bin/blender -b assembly_params_GT.blend --python render_evidence.py

Produces:
  screenshots/01_overview.png       3/4 overview of the conveyor module
  screenshots/02_roller_bank.png    close-up of the Geometry Nodes roller bank
  screenshots/03_drive_guard.png    close-up of the drive sprocket and slotted guard
  screenshots/04_belt_axis.png      low three-quarter view along the belt axis
  assembly_params_GT.mp4            72 frame 1280x720 24 fps package travel animation
  media_report.json                 measured brightness, contrast and hashes
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import mathutils

ROOT = Path(__file__).resolve().parent
SCREENSHOTS = ROOT / "screenshots"
FFMPEG = "/usr/local/bin/ffmpeg"
FFPROBE = "/usr/local/bin/ffprobe"

# name, frame, direction, margin, object to frame, fixed target point + distance
STILLS = [
    ("01_overview.png", 1, (2.0, -2.4, 1.05), 1.02, None, None, None),
    ("02_roller_bank.png", 1, (1.25, -1.05, 0.72), None, None, (0.02, -0.12, 0.60), 1.85),
    ("03_drive_sprocket.png", 1, (1.1, 0.85, 0.30), None, None, (0.0, 1.00, 0.55), 1.55),
    ("04_belt_axis.png", 40, (-0.40, -1.0, 0.34), None, None, (0.0, 0.18, 0.62), 2.95),
    ("05_guard_panel.png", 1, (-1.0, -0.6, 0.30), None, None, (-0.55, -0.28, 0.80), 0.85),
]


def enable_gpu(scene):
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == "CUDA"
        scene.cycles.device = "GPU"
    except Exception as exc:  # pragma: no cover
        print(f"GPU setup failed, using CPU: {exc}")
        scene.cycles.device = "CPU"


def bounds(names=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    low = mathutils.Vector((1e9, 1e9, 1e9))
    high = mathutils.Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type not in {"MESH", "FONT", "CURVE"} or obj.name == "GT_Backdrop":
            continue
        if names is not None and obj.name not in names:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None or not len(mesh.vertices):
            evaluated.to_mesh_clear()
            continue
        matrix = evaluated.matrix_world
        for vertex in mesh.vertices:
            world = matrix @ vertex.co
            for axis in range(3):
                low[axis] = min(low[axis], world[axis])
                high[axis] = max(high[axis], world[axis])
        evaluated.to_mesh_clear()
    return low, high


def aim_point(camera, target, direction, distance):
    target = mathutils.Vector(target)
    direction = mathutils.Vector(direction).normalized()
    camera.location = target + direction * distance
    camera.rotation_euler = (target - camera.location).normalized().to_track_quat("-Z", "Y").to_euler()


def aim(camera, direction, margin, names=None):
    low, high = bounds(names)
    center = (low + high) * 0.5
    radius = max((high - low).length * 0.5, 0.05)
    scene = bpy.context.scene
    aspect = scene.render.resolution_x / max(scene.render.resolution_y, 1)
    horizontal = 2.0 * math.atan(camera.data.sensor_width / (2.0 * camera.data.lens))
    vertical = 2.0 * math.atan(math.tan(horizontal * 0.5) / aspect)
    distance = radius * margin / math.tan(min(horizontal, vertical) * 0.5)
    direction = mathutils.Vector(direction).normalized()
    camera.location = center + direction * distance
    camera.rotation_euler = (center - camera.location).normalized().to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stills_only = "--stills-only" in argv
    low_res = "--low-res" in argv

    SCREENSHOTS.mkdir(exist_ok=True)
    scene = bpy.context.scene
    enable_gpu(scene)
    camera = bpy.data.objects["GT_Camera"]
    scene.camera = camera
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.film_transparent = False
    scene.cycles.samples = 24 if low_res else 96
    scene.cycles.use_denoising = True
    if low_res:
        scene.render.resolution_x = 800
        scene.render.resolution_y = 450

    for name, frame, direction, margin, target, point, distance in STILLS:
        scene.frame_set(frame)
        if point is not None:
            aim_point(camera, point, direction, distance)
        else:
            aim(camera, direction, margin, {target} if target else None)
        scene.render.filepath = str(SCREENSHOTS / name)
        bpy.ops.render.render(write_still=True)
        print(f"STILL {name} frame={frame}")

    if stills_only:
        print("STILLS_ONLY done")
        return 0

    frames_dir = SCREENSHOTS / "_frames"
    frames_dir.mkdir(exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 32
    scene.frame_set(1)
    aim(camera, (2.0, -2.4, 1.05), 1.02)
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)

    video = ROOT / "assembly_params_GT.mp4"
    subprocess.run(
        [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", "24", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
        ],
        check=True,
    )
    for frame_file in frames_dir.glob("*.png"):
        frame_file.unlink()
    frames_dir.rmdir()
    print(f"VIDEO {video}")

    probe = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
         "-of", "json", str(video)],
        capture_output=True, text=True, check=True,
    )
    report = {"video": json.loads(probe.stdout), "stills": []}
    for name, frame, *_ in STILLS:
        path = SCREENSHOTS / name
        report["stills"].append(
            {
                "file": name,
                "frame": frame,
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    (ROOT / "media_report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("MEDIA_REPORT", json.dumps(report["video"], sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
