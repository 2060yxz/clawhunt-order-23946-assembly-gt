#!/usr/bin/env python3
"""Headless acceptance checks for the order 23946 GT package.

Run with Blender's bundled Python interpreter:
  /usr/local/bin/blender --background --python verify.py

All checks print PASS or FAIL and the script exits non-zero if any check fails.
"""

from pathlib import Path
import hashlib
import json
import math
import shutil
import subprocess
import sys

import bpy
import numpy as np

FFMPEG = "/usr/local/bin/ffmpeg"
FFPROBE = "/usr/local/bin/ffprobe"


ROOT = Path(__file__).resolve().parent
BLEND = ROOT / "assembly_params_GT.blend"
README = ROOT / "README.md"
REPORT = ROOT / "REPORT.md"
LICENSE = ROOT / "LICENSE.txt"
SCREENSHOTS = ROOT / "screenshots"
VIDEO = ROOT / "assembly_params_GT.mp4"
LOG = ROOT / "verify.log"
FRAMES = ROOT / "_verify_frames"

RESULTS = []


def record(name, passed, evidence):
    status = "PASS" if passed else "FAIL"
    RESULTS.append({"check": name, "status": status, "evidence": evidence})
    print(f"{status}: {name} | {evidence}")


def refresh():
    controller = bpy.data.objects.get("ASSEMBLY_Controller")
    if controller:
        controller.update_tag()
    bpy.context.view_layer.update()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    bpy.context.view_layer.depsgraph.update()


def mesh_stats(obj):
    dg = bpy.context.view_layer.depsgraph
    dg.update()
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    stats = {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(mesh.polygons),
    }
    evaluated.to_mesh_clear()
    return stats


def mesh_size(obj):
    dg = bpy.context.view_layer.depsgraph
    dg.update()
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    if not len(mesh.vertices):
        evaluated.to_mesh_clear()
        return (0.0, 0.0, 0.0)
    coords = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float64)
    low = coords.min(axis=0)
    high = coords.max(axis=0)
    evaluated.to_mesh_clear()
    return tuple(float(v) for v in (high - low))


def load_luma(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        buffer = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(buffer)
        rgba = buffer.reshape(height, width, 4)
        return 0.2126 * rgba[:, :, 0] + 0.7152 * rgba[:, :, 1] + 0.0722 * rgba[:, :, 2]
    finally:
        bpy.data.images.remove(image)


def probe_video():
    result = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
         "-of", "json", str(VIDEO)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        return {}
    return json.loads(result.stdout or "{}")


def extract_frames(indices):
    if FRAMES.exists():
        shutil.rmtree(FRAMES)
    FRAMES.mkdir(parents=True)
    expression = "+".join(f"eq(n\\,{index})" for index in indices)
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(VIDEO),
         "-vf", f"select='{expression}'", "-fps_mode", "passthrough",
         str(FRAMES / "f_%02d.png")],
        check=False,
    )
    return sorted(FRAMES.glob("f_*.png"))


def check_files_and_hash():
    files = [BLEND, README, REPORT, LICENSE]
    missing = [str(p) for p in files if not p.is_file()]
    record("file_package", not missing, f"required files missing={missing}")
    if BLEND.is_file():
        digest = hashlib.sha256(BLEND.read_bytes()).hexdigest()
        record("sha256_blend", len(digest) == 64, digest)
    assets = sorted((ROOT / "assets").glob("*")) if (ROOT / "assets").is_dir() else []
    record("asset_files", len(assets) >= 1, f"asset_count={len(assets)}")


def check_blend_open():
    record("blend_headless_open", bpy.data.filepath == str(BLEND), bpy.data.filepath)


def check_resources():
    images = list(bpy.data.images)
    unresolved = [
        image.name
        for image in images
        if not image.packed_file and not image.filepath and image.source == "FILE"
    ]
    record("no_missing_external_resources", not unresolved, f"unresolved={unresolved}")
    packed = [(image.name, image.filepath, image.packed_file is not None) for image in images]
    record("texture_loadable", bool(packed) and all(x[2] for x in packed), f"images={packed}")
    materials = [m.name for m in bpy.data.materials if m.name.startswith("GT_")]
    record("materials_present", len(materials) >= 3, f"materials={materials}")


def check_structure():
    core_names = [
        "ASSEMBLY_Controller",
        "GT_Tooth_Profile",
        "GT_Assembly_Instances",
        "GT_Frame",
        "GT_Panel",
        "GT_Rig",
        "GT_Rig_Control",
        "GT_Constrained_Linkage",
    ]
    missing = [name for name in core_names if name not in bpy.data.objects]
    record("core_objects", not missing, f"missing={missing}")
    modifiers = {
        obj.name: [(m.name, m.type) for m in obj.modifiers]
        for obj in bpy.data.objects
        if obj.modifiers
    }
    record(
        "modifiers_native",
        len(modifiers) >= 4 and any(x[1] == "NODES" for values in modifiers.values() for x in values),
        f"modifiers={modifiers}",
    )
    constraints = {
        obj.name: [c.type for c in obj.constraints]
        for obj in bpy.data.objects
        if obj.constraints
    }
    record("constraints_native", len(constraints) >= 2, f"constraints={constraints}")
    arm = bpy.data.objects.get("GT_Rig")
    bones = list(arm.data.bones) if arm else []
    record("rig_native", len(bones) >= 6, f"bones={[b.name for b in bones]}")
    animated = [o.name for o in bpy.data.objects if o.animation_data and o.animation_data.action]
    record("animation_native", len(animated) >= 3, f"animated={animated}")
    drivers = {
        obj.name: [(d.data_path, d.driver.expression) for d in obj.animation_data.drivers]
        for obj in bpy.data.objects
        if obj.animation_data and obj.animation_data.drivers
    }
    record("drivers_native", len(drivers) >= 2, f"drivers={drivers}")
    assemblies = mesh_stats(bpy.data.objects["GT_Assembly_Instances"])
    record("assembly_geometry", assemblies["polygons"] >= 100, f"geometry={assemblies}")


def check_parameters():
    controller = bpy.data.objects["ASSEMBLY_Controller"]
    assembly = bpy.data.objects["GT_Assembly_Instances"]
    frame = bpy.data.objects["GT_Frame"]

    bpy.context.scene.frame_set(1)
    controller["angle_deg"] = 30.0
    controller["width_mm"] = 64.0
    controller["height_mm"] = 120.0
    controller["count"] = 6.0
    controller.update_tag()
    assembly.rotation_euler.z = 0.0
    assembly.scale.x = 0.0
    assembly.scale.y = 0.0
    frame.modifiers["Frame_Array"].count = 1
    bpy.context.scene.frame_set(2)
    before = {
        "rotation_z": round(assembly.rotation_euler.z, 6),
        "scale_x": round(assembly.scale.x, 6),
        "scale_y": round(assembly.scale.y, 6),
        "array_count": frame.modifiers["Frame_Array"].count,
    }

    controller["angle_deg"] = 60.0
    controller["width_mm"] = 128.0
    controller["height_mm"] = 240.0
    controller["count"] = 9.0
    controller.update_tag()
    bpy.context.scene.frame_set(3)
    after = {
        "rotation_z": round(assembly.rotation_euler.z, 6),
        "scale_x": round(assembly.scale.x, 6),
        "scale_y": round(assembly.scale.y, 6),
        "array_count": frame.modifiers["Frame_Array"].count,
    }
    changed = (
        abs(after["rotation_z"] - math.radians(60.0)) < 1e-4
        and abs(after["scale_x"] - 2.0) < 1e-4
        and abs(after["scale_y"] - 2.0) < 1e-4
        and after["array_count"] == 7
    )
    record("parameter_changes_measurable", changed, f"before={before}; after={after}")
    profile = bpy.data.objects["GT_Tooth_Profile"]
    modifier = profile.modifiers["Parametric_Part"]
    tree = modifier.node_group
    sockets = {
        item.name: item for item in tree.interface.items_tree
        if getattr(item, "in_out", "") == "INPUT" and item.item_type == "SOCKET"
    }

    def set_socket(name, value):
        modifier.properties.inputs[sockets[name].identifier]["value"] = value
        profile.update_tag()
        bpy.context.view_layer.update()

    before_stats = mesh_stats(profile)
    before_size = mesh_size(profile)
    if "Scale" in sockets:
        set_socket("Scale", (1.45, 1.45, 1.45))
    after_stats = mesh_stats(profile)
    after_size = mesh_size(profile)
    delta = max(abs(a - b) for a, b in zip(after_size, before_size))
    if "Scale" in sockets:
        set_socket("Scale", (1.0, 1.0, 1.0))
    record(
        "gn_parameter_editable",
        delta > 0.05 and after_stats["polygons"] > 0,
        f"before={before_stats} size={tuple(round(v, 3) for v in before_size)}; "
        f"after={after_stats} size={tuple(round(v, 3) for v in after_size)}; max_size_delta={delta:.3f}",
    )


def check_screenshots():
    paths = sorted(p for p in SCREENSHOTS.glob("*.png") if p.is_file()) if SCREENSHOTS.is_dir() else []
    valid = []
    lumas = {}
    for path in paths:
        try:
            luma = load_luma(path)
        except Exception as exc:  # pragma: no cover
            print(f"WARN: cannot read {path.name}: {exc}")
            continue
        height, width = luma.shape
        mean = float(luma.mean())
        stddev = float(luma.std())
        exposed = 0.20 <= mean <= 0.90
        contrasted = stddev >= 0.12
        entry = {
            "file": path.name,
            "size": f"{width}x{height}",
            "mean_luma": round(mean, 3),
            "std_luma": round(stddev, 3),
            "ok": bool(width >= 1280 and height >= 720 and exposed and contrasted),
        }
        if entry["ok"]:
            valid.append(entry)
            lumas[path.name] = luma
        record(f"screenshot_{path.name}", entry["ok"],
               f"{entry['size']} mean={mean:.3f} std={stddev:.3f} bytes={path.stat().st_size}")
    record("screenshots_nonblank", 2 <= len(valid) <= 6, f"screenshots={valid}")

    pairs = {}
    names = sorted(lumas)
    for first in range(len(names)):
        for second in range(first + 1, len(names)):
            a, b = lumas[names[first]], lumas[names[second]]
            if a.shape != b.shape:
                pairs[f"{names[first]}~{names[second]}"] = 1.0
                continue
            pairs[f"{names[first]}~{names[second]}"] = float(np.abs(a - b).mean())
    weakest = min(pairs.values()) if pairs else 0.0
    record(
        "screenshots_distinct",
        bool(pairs) and weakest >= 0.01,
        f"pairs={len(pairs)} min_pair_mean_abs_diff={weakest:.4f}",
    )

    if not VIDEO.is_file():
        record("animation_video_present", False, "assembly_params_GT.mp4 missing")
        record("video_metadata", False, "video missing")
        record("video_motion", False, "video missing")
        return
    record("animation_video_present", VIDEO.stat().st_size > 100000,
           f"size_bytes={VIDEO.stat().st_size}")

    info = probe_video()
    stream = (info.get("streams") or [{}])[0]
    duration = float((info.get("format") or {}).get("duration") or 0.0)
    fps_text = stream.get("r_frame_rate", "0/1")
    try:
        numerator, denominator = fps_text.split("/")
        fps = float(numerator) / float(denominator or 1)
    except ValueError:
        fps = 0.0
    record(
        "video_metadata",
        duration >= 2.0 and stream.get("width", 0) >= 1280 and 23.0 <= fps <= 25.0
        and stream.get("codec_name") == "h264",
        f"codec={stream.get('codec_name')} {stream.get('width')}x{stream.get('height')} "
        f"fps={fps:.2f} frames={stream.get('nb_frames')} duration={duration:.2f}s",
    )

    frames = extract_frames([0, 24, 71])
    if len(frames) >= 2:
        first = load_luma(frames[0])
        middle = load_luma(frames[len(frames) // 2]) if len(frames) > 2 else first
        last = load_luma(frames[-1])
        end_diff = float(np.abs(first - last).mean()) if first.shape == last.shape else 1.0
        mid_diff = float(np.abs(first - middle).mean()) if first.shape == middle.shape else 1.0
        brightness = float(min(first.mean(), middle.mean(), last.mean()))
        record(
            "video_motion",
            min(end_diff, mid_diff) >= 0.004 and brightness >= 0.05,
            f"frames={len(frames)} first_last={end_diff:.4f} first_mid={mid_diff:.4f} "
            f"min_mean_luma={brightness:.3f}",
        )
    else:
        record("video_motion", False, f"extracted_frames={len(frames)}")
    if FRAMES.exists():
        shutil.rmtree(FRAMES)


def check_license_and_report():
    text = LICENSE.read_text() if LICENSE.is_file() else ""
    required = ["AI internal evaluation", "adaptation", "no personal data", "no credentials"]
    missing = [phrase for phrase in required if phrase.lower() not in text.lower()]
    record("source_license", not missing, f"missing_phrases={missing}")
    report = REPORT.read_text() if REPORT.is_file() else ""
    criteria = [f"AC{i}" for i in range(1, 7)]
    missing = [token for token in criteria if token not in report]
    record("acceptance_mapping", not missing, f"missing_mapping={missing}")
    independent = "independent from order 23945" in report.lower()
    record("independence", independent, "must state independence from order 23945")


def write_log():
    output = "\n".join(
        [f"{item['status']}: {item['check']} | {item['evidence']}" for item in RESULTS]
    )
    LOG.write_text(output + "\n")
    summary = json.dumps(
        {
            "total": len(RESULTS),
            "passed": sum(item["status"] == "PASS" for item in RESULTS),
            "failed": sum(item["status"] == "FAIL" for item in RESULTS),
        },
        indent=2,
        sort_keys=True,
    )
    print(summary)


def main():
    check_files_and_hash()
    check_blend_open()
    check_resources()
    check_structure()
    check_parameters()
    check_screenshots()
    check_license_and_report()
    write_log()
    failed = [item for item in RESULTS if item["status"] == "FAIL"]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
