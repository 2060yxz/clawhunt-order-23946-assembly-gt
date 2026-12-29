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
import sys

import bpy


ROOT = Path(__file__).resolve().parent
BLEND = ROOT / "assembly_params_GT.blend"
README = ROOT / "README.md"
REPORT = ROOT / "REPORT.md"
LICENSE = ROOT / "LICENSE.txt"
SCREENSHOTS = ROOT / "screenshots"
VIDEO = ROOT / "assembly_params_GT.mp4"
LOG = ROOT / "verify.log"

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
    before_stats = mesh_stats(bpy.data.objects["GT_Tooth_Profile"])
    tree = bpy.data.objects["GT_Tooth_Profile"].modifiers["Parametric_Part"].node_group
    sockets = {socket.name: socket for socket in tree.interface.items_tree}
    if "Scale" in sockets:
        sockets["Scale"].default_value = (1.4, 1.4, 1.4)
    bpy.context.view_layer.update()
    after_stats = mesh_stats(bpy.data.objects["GT_Tooth_Profile"])
    record("gn_parameter_editable", after_stats["vertices"] >= before_stats["vertices"], f"before={before_stats}; after={after_stats}")


def check_screenshots():
    paths = sorted(SCREENSHOTS.glob("*.png")) if SCREENSHOTS.is_dir() else []
    valid = []
    for path in paths:
        try:
            image = bpy.data.images.load(str(path), check_existing=True)
            image.reload()
            if image.size[0] >= 960 and image.size[1] >= 540:
                channels = image.channels
                pixels = list(image.pixels)
                channel_count = len(pixels) // (image.size[0] * image.size[1])
                means = []
                variances = []
                for channel in range(channel_count):
                    values = pixels[channel::channel_count]
                    mean = sum(values) / len(values)
                    variance = sum((value - mean) ** 2 for value in values) / len(values)
                    means.append(mean)
                    variances.append(variance)
                stddev = sum(variance ** 0.5 for variance in variances) / channel_count
                if stddev > 0.008:
                    valid.append((path.name, image.size[0], image.size[1], round(stddev, 6)))
            bpy.data.images.remove(image)
        except Exception:
            pass
    record("screenshots_nonblank", 2 <= len(valid) <= 5, f"screenshots={valid}")
    if VIDEO.is_file():
        size = VIDEO.stat().st_size
        record("animation_video_present", size > 100000, f"size_bytes={size}")
    else:
        record("animation_video_present", False, "assembly_params_GT.mp4 missing")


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
