#!/usr/bin/env python3
"""Build the independent conveyor parameter system GT for order 23946.

Run with:
  /usr/local/bin/blender -b --python build_scene.py

The scene is authored as editable native Blender structures: Geometry Nodes,
modifiers, armature, constraints, drivers, animation, materials and an external
procedural texture. Rendering is handled by render_evidence.py.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import mathutils


ROOT = Path(__file__).resolve().parent
ASSET_ROOT = ROOT / "assets"
BLEND_PATH = ROOT / "assembly_params_GT.blend"

ROLL_TOP = 0.66
ROLL_AXIS_Z = 0.605
ROLL_HALF_Y = 1.00
ROLL_HALF_X = 0.46
RAIL_X = 0.50
LEG_TOP = 0.56

RESULT = {
    "project": "Order 23946 conveyor parameter system GT",
    "blender_version": ".".join(str(x) for x in bpy.app.version),
    "objects": 0,
    "materials": 0,
    "animated_objects": 0,
    "constraints": 0,
    "modifiers": 0,
}


def _clean_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _box(name, size, location, material, collection=None, bevel=0.0):
    import bmesh

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(
            bm,
            matrix=mathutils.Matrix.Diagonal((size[0], size[1], size[2], 1.0)).to_4x4(),
            verts=bm.verts,
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    if material is not None:
        obj.data.materials.append(material)
    (collection or bpy.context.scene.collection).objects.link(obj)
    if bevel > 0.0:
        modifier = obj.modifiers.new("Edge_Bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        modifier.limit_method = "ANGLE"
    return obj


def _cylinder(name, radius, depth, location, material, rotation=(0, 0, 0), segments=32):
    import bmesh

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm = bmesh.new()
    try:
        bmesh.ops.create_cone(
            bm, cap_tris=False, cap_ends=True, segments=segments,
            radius1=radius, radius2=radius, depth=depth,
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if material is not None:
        obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_controller() -> bpy.types.Object:
    controller = bpy.data.objects.new("ASSEMBLY_Controller", None)
    controller.empty_display_type = "SINGLE_ARROW"
    controller.empty_display_size = 0.25
    controller.rotation_euler = (0.0, 0.0, 0.0)
    props = {
        "count": 6.0,
        "module_mm": 3.0,
        "width_mm": 64.0,
        "height_mm": 120.0,
        "separation_mm": 12.0,
        "angle_deg": 0.0,
        "wire_radius_mm": 1.25,
        "load_fraction": 0.2,
        "animation_phase_deg": 90.0,
    }
    for name, value in props.items():
        controller[name] = value
    controller["ui_metadata"] = json.dumps(
        {
            "controls": [
                {"id": "count", "type": "number", "range": [3, 12]},
                {"id": "module_mm", "type": "number", "unit": "mm", "range": [2, 6]},
                {"id": "width_mm", "type": "number", "unit": "mm", "range": [40, 180]},
                {"id": "height_mm", "type": "number", "unit": "mm", "range": [60, 220]},
                {"id": "separation_mm", "type": "number", "unit": "mm", "range": [4, 30]},
                {"id": "angle_deg", "type": "number", "unit": "degrees", "range": [0, 45]},
                {"id": "wire_radius_mm", "type": "number", "unit": "mm", "range": [0.5, 2.5]},
                {"id": "load_fraction", "type": "number", "range": [0, 1]},
                {"id": "animation_phase_deg", "type": "number", "unit": "degrees", "range": [0, 360]},
            ],
            "rebuild_required": ["count", "module_mm", "wire_radius_mm"],
        },
        sort_keys=True,
        indent=2,
    )
    bpy.context.scene.collection.objects.link(controller)
    return controller


def _write_png(path, width, height, rows) -> None:
    """Minimal 8-bit RGB PNG writer (Blender 5 image.save drops generated buffers)."""
    import struct
    import zlib

    raw = b"".join(b"\x00" + bytes(row) for row in rows)

    def chunk(tag, data):
        body = struct.pack(">I", len(data)) + tag + data
        return body + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    Path(path).write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def make_materials() -> bpy.types.Image:
    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    image_path = ASSET_ROOT / "panel_checker.png"
    width = height = 256
    rows = []
    for y in range(height):
        row = bytearray()
        for x in range(width):
            light = (x // 32 + y // 32) % 2 == 0
            value = 200 if light else 118
            row.extend((value, value + 2, value + 6))
        rows.append(row)
    _write_png(image_path, width, height, rows)
    image = bpy.data.images.load(str(image_path), check_existing=False)
    image.name = "panel_checker"
    image.source = "FILE"
    image.pack()

    steel = bpy.data.materials.new("GT_Steel")
    steel.use_nodes = True
    bsdf = steel.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.24, 0.27, 0.31, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.34

    accent = bpy.data.materials.new("GT_Accent")
    accent.use_nodes = True
    accent_bsdf = accent.node_tree.nodes["Principled BSDF"]
    accent_bsdf.inputs["Base Color"].default_value = (0.72, 0.30, 0.05, 1.0)
    accent_bsdf.inputs["Roughness"].default_value = 0.32

    panel = bpy.data.materials.new("GT_Panel")
    panel.use_nodes = True
    tex = panel.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    panel_bsdf = panel.node_tree.nodes["Principled BSDF"]
    panel.node_tree.links.new(tex.outputs["Color"], panel_bsdf.inputs["Base Color"])
    panel_bsdf.inputs["Roughness"].default_value = 0.45

    belt = bpy.data.materials.new("GT_Belt")
    belt.use_nodes = True
    belt_bsdf = belt.node_tree.nodes["Principled BSDF"]
    belt_bsdf.inputs["Base Color"].default_value = (0.06, 0.065, 0.07, 1.0)
    belt_bsdf.inputs["Roughness"].default_value = 0.75
    return image



def set_modifier_inputs(modifier, values):
    """Assign modifier socket values by socket name.

    Blender 5 zeroes modifier inputs when a node group is first assigned, so
    every socket the scene depends on is written explicitly here.
    """
    tree = modifier.node_group
    for item in tree.interface.items_tree:
        if getattr(item, "in_out", "") != "INPUT" or item.item_type != "SOCKET":
            continue
        if item.name in values:
            modifier.properties.inputs[item.identifier]["value"] = values[item.name]


def create_tooth_profile() -> bpy.types.Object:
    """A sprocket profile: one closed ngon face that Geometry Nodes extrudes."""
    teeth = 12
    points = []
    for index in range(teeth):
        base = index * 2.0 * math.pi / teeth
        for offset, radius in ((0.00, 0.62), (0.16, 0.74), (0.30, 0.60)):
            points.append((math.cos(base + offset) * radius, math.sin(base + offset) * radius, 0.0))
    points = [(x * 0.30, y * 0.30, 0.0) for x, y, z in points]
    mesh = bpy.data.meshes.new("GT_Tooth_Profile_mesh")
    mesh.from_pydata(points, [], [list(range(len(points)))])
    mesh.validate()
    mesh.update()
    # Stand the sprocket upright so its face plane is XZ and its axis is Y.
    mesh.transform(mathutils.Matrix.Rotation(math.pi / 2.0, 4, "X"))
    part = bpy.data.objects.new("GT_Tooth_Profile", mesh)
    part.data.materials.append(bpy.data.materials["GT_Accent"])
    part.location = (0.0, ROLL_HALF_Y + 0.24, ROLL_TOP + 0.02)
    part.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(part)

    modifier = part.modifiers.new("Parametric_Part", "NODES")
    tree = bpy.data.node_groups.new("GT_Parametric_Part", "GeometryNodeTree")
    modifier.node_group = tree
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    thickness = tree.interface.new_socket("Thickness", in_out="INPUT", socket_type="NodeSocketFloat")
    thickness.default_value = 0.06
    thickness.min_value = 0.02
    thickness.max_value = 0.15
    scale = tree.interface.new_socket("Scale", in_out="INPUT", socket_type="NodeSocketVector")
    scale.default_value = (1.0, 1.0, 1.0)
    scale.min_value = 0.5
    scale.max_value = 1.8
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = tree.nodes
    links = tree.links
    group_in = nodes.new("NodeGroupInput")
    group_out = nodes.new("NodeGroupOutput")
    transform = nodes.new("GeometryNodeTransform")
    extrude = nodes.new("GeometryNodeExtrudeMesh")
    extrude.mode = "FACES"
    links.new(group_in.outputs["Geometry"], transform.inputs["Geometry"])
    links.new(group_in.outputs["Scale"], transform.inputs["Scale"])
    links.new(transform.outputs["Geometry"], extrude.inputs["Mesh"])
    links.new(group_in.outputs["Thickness"], extrude.inputs["Offset Scale"])
    links.new(extrude.outputs["Mesh"], group_out.inputs["Geometry"])
    set_modifier_inputs(modifier, {"Thickness": 0.06, "Scale": (1.0, 1.0, 1.0)})
    return part


def create_assembly_instances(controller: bpy.types.Object) -> bpy.types.Object:
    """Native GN roller bank: a parametric row of rollers under the belt."""
    mesh = bpy.data.meshes.new("GT_Assembly_Base")
    assembly = bpy.data.objects.new("GT_Assembly_Instances", mesh)
    assembly.location = (0.0, 0.0, 0.0)
    assembly["metadata"] = json.dumps(
        {
            "system": "conveyor roller bank",
            "dependencies": ["ASSEMBLY_Controller", "GT_Tooth_Profile", "GT_Rig"],
            "units": "1 Blender unit = 1 m",
            "reuse": "Controller properties drive roller count, bank scale and bank angle.",
        },
        sort_keys=True,
        indent=2,
    )
    bpy.context.scene.collection.objects.link(assembly)

    modifier = assembly.modifiers.new("Assembly_Repeat", "NODES")
    tree = bpy.data.node_groups.new("GT_Assembly_Array", "GeometryNodeTree")
    modifier.node_group = tree
    count = tree.interface.new_socket("Count", in_out="INPUT", socket_type="NodeSocketInt")
    count.default_value = 12
    count.min_value = 3
    count.max_value = 24
    spacing = tree.interface.new_socket("Spacing", in_out="INPUT", socket_type="NodeSocketFloat")
    spacing.default_value = 0.17
    spacing.min_value = 0.08
    spacing.max_value = 0.30
    radius = tree.interface.new_socket("Roller Radius", in_out="INPUT", socket_type="NodeSocketFloat")
    radius.default_value = 0.045
    radius.min_value = 0.02
    radius.max_value = 0.10
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = tree.nodes
    links = tree.links
    group_in = nodes.new("NodeGroupInput")
    group_out = nodes.new("NodeGroupOutput")

    roller = nodes.new("GeometryNodeMeshCylinder")
    roller.inputs["Vertices"].default_value = 24
    roller.inputs["Depth"].default_value = ROLL_HALF_X * 2.0
    roller.fill_type = "NGON"

    orient = nodes.new("ShaderNodeCombineXYZ")
    orient.inputs["Y"].default_value = math.pi / 2.0

    line = nodes.new("GeometryNodeMeshLine")
    line.inputs["Start Location"].default_value = (0.0, -ROLL_HALF_Y + 0.10, ROLL_AXIS_Z)
    line.inputs["Offset"].default_value = (0.0, 0.17, 0.0)

    spacing_xyz = nodes.new("ShaderNodeCombineXYZ")
    instance = nodes.new("GeometryNodeInstanceOnPoints")
    realize = nodes.new("GeometryNodeRealizeInstances")
    set_material = nodes.new("GeometryNodeSetMaterial")
    set_material.inputs["Material"].default_value = bpy.data.materials["GT_Steel"]

    links.new(group_in.outputs["Roller Radius"], roller.inputs["Radius"])
    links.new(group_in.outputs["Count"], line.inputs["Count"])
    links.new(group_in.outputs["Spacing"], spacing_xyz.inputs["Y"])
    links.new(spacing_xyz.outputs["Vector"], line.inputs["Offset"])
    links.new(line.outputs["Mesh"], instance.inputs["Points"])
    links.new(roller.outputs["Mesh"], instance.inputs["Instance"])
    links.new(orient.outputs["Vector"], instance.inputs["Rotation"])
    links.new(instance.outputs["Instances"], realize.inputs["Geometry"])
    links.new(realize.outputs["Geometry"], set_material.inputs["Geometry"])
    links.new(set_material.outputs["Geometry"], group_out.inputs["Geometry"])
    tree.is_modifier = True
    set_modifier_inputs(modifier, {"Count": 12, "Spacing": 0.17, "Roller Radius": 0.055})

    def driver(data_path, prop, expression, index=0):
        fcurve = assembly.driver_add(data_path, index)
        if isinstance(fcurve, list):
            fcurve = fcurve[0]
        variable = fcurve.driver.variables.new()
        variable.name = "value"
        variable.targets[0].id = controller
        variable.targets[0].data_path = f'["{prop}"]'
        fcurve.driver.expression = expression

    assembly.driver_remove("rotation_euler", 2)
    driver("rotation_euler", "angle_deg", "radians(value)", index=2)
    driver("scale", "width_mm", "value / 64.0", index=0)
    driver("scale", "height_mm", "value / 120.0", index=1)
    return assembly


def create_armature(controller: bpy.types.Object) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new("GT_Rig_Data")
    arm = bpy.data.objects.new("GT_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm_data.edit_bones.new("Root")
    root.head = (0.0, -ROLL_HALF_Y, 0.0)
    root.tail = (0.0, -ROLL_HALF_Y, 0.40)
    for index in range(5):
        parent = root if index == 0 else arm_data.edit_bones[f"Jig_{index - 1:02d}"]
        y = -ROLL_HALF_Y + index * 0.34
        bone = arm_data.edit_bones.new(f"Jig_{index:02d}")
        bone.head = (RAIL_X + 0.12, y, 0.24)
        bone.tail = (RAIL_X + 0.12, y + 0.18, 0.40)
        bone.parent = parent
    bpy.ops.object.mode_set(mode="OBJECT")

    rig_control = bpy.data.objects.new("GT_Rig_Control", None)
    rig_control.empty_display_type = "CUBE"
    rig_control.empty_display_size = 0.16
    rig_control.location = (RAIL_X + 0.12, -ROLL_HALF_Y, 0.40)
    bpy.context.scene.collection.objects.link(rig_control)
    rig_control.constraints.new("COPY_LOCATION").target = controller
    rig_control.constraints.new("DAMPED_TRACK").target = controller

    linkage = bpy.data.objects.new("GT_Constrained_Linkage", None)
    linkage.empty_display_type = "SINGLE_ARROW"
    linkage.empty_display_size = 0.4
    linkage.location = (RAIL_X + 0.12, 0.0, 0.36)
    bpy.context.scene.collection.objects.link(linkage)
    linkage.constraints.new("COPY_LOCATION").target = controller
    track = linkage.constraints.new("DAMPED_TRACK")
    track.target = rig_control
    track.track_axis = "TRACK_Z"
    return arm


def create_structure(controller: bpy.types.Object, arm: bpy.types.Object) -> dict:
    steel = bpy.data.materials["GT_Steel"]
    accent = bpy.data.materials["GT_Accent"]
    parts = {}

    # Cross braces under the rails, repeated by a native Array modifier.
    frame = _box("GT_Frame", (RAIL_X * 2.0 - 0.06, 0.04, 0.04),
                 (0.0, -ROLL_HALF_Y + 0.32, 0.44), steel, bevel=0.006)
    frame.modifiers.new("Frame_Array", "ARRAY")
    frame.modifiers["Frame_Array"].count = 2
    frame.modifiers["Frame_Array"].relative_offset_displace = (0.0, 0.0, 0.0)
    frame.modifiers["Frame_Array"].constant_offset_displace = (0.0, 0.62, 0.0)
    fcurve = frame.driver_add('modifiers["Frame_Array"].count')
    if isinstance(fcurve, list):
        fcurve = fcurve[0]
    variable = fcurve.driver.variables.new()
    variable.name = "count"
    variable.targets[0].id = controller
    variable.targets[0].data_path = '["count"]'
    fcurve.driver.expression = "max(2, int(count) - 2)"
    parts["frame"] = frame

    for sign, name in ((1.0, "GT_Rail_Right"), (-1.0, "GT_Rail_Left")):
        _box(name, (0.06, ROLL_HALF_Y * 2.0 + 0.16, 0.10),
             (sign * RAIL_X, 0.0, ROLL_TOP - 0.12), steel, bevel=0.006)

    for index, y in enumerate((-0.82, 0.0, 0.82)):
        for sign in (1.0, -1.0):
            _box(f"GT_Leg_{index}_{'R' if sign > 0 else 'L'}", (0.07, 0.07, LEG_TOP),
                 (sign * RAIL_X, y, LEG_TOP * 0.5), steel, bevel=0.004)

    # Side guide panel with boolean slots, above the right rail.
    # Guard plate: a flat quad so Solidify gives clean, correctly facing shells.
    panel_mesh = bpy.data.meshes.new("GT_Panel_mesh")
    half_y, half_z = 0.31, 0.085
    panel_mesh.from_pydata(
        [(-half_z, -half_y, 0.0), (half_z, -half_y, 0.0), (half_z, half_y, 0.0), (-half_z, half_y, 0.0)],
        [],
        [(0, 1, 2, 3)],
    )
    panel_mesh.validate()
    panel_mesh.uv_layers.new(name="UVMap")
    uv = panel_mesh.uv_layers["UVMap"].data
    for loop_index, coordinate in enumerate(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        uv[loop_index].uv = coordinate
    panel = bpy.data.objects.new("GT_Panel", panel_mesh)
    panel.location = (-RAIL_X - 0.055, -0.28, ROLL_TOP + 0.15)
    panel.rotation_euler = (0.0, math.radians(90.0), 0.0)
    panel.data.materials.append(bpy.data.materials["GT_Panel"])
    bpy.context.scene.collection.objects.link(panel)
    solidify = panel.modifiers.new("Panel_Solidify", "SOLIDIFY")
    solidify.thickness = 0.010
    pattern = _box("GT_Panel_Pattern", (0.06, 0.070, 0.09),
                   (-RAIL_X - 0.055, -0.51, ROLL_TOP + 0.15), accent, bevel=0.002)
    pattern.modifiers.new("Pattern_Array", "ARRAY")
    pattern.modifiers["Pattern_Array"].count = 3
    pattern.modifiers["Pattern_Array"].relative_offset_displace = (0.0, 0.0, 0.0)
    pattern.modifiers["Pattern_Array"].constant_offset_displace = (0.0, 0.19, 0.0)
    # The cutter drives the boolean only; it is never rendered.
    pattern.hide_render = True
    for offset in (-0.30, 0.30):
        _box("GT_Panel_Post", (0.03, 0.03, 0.14),
             (-RAIL_X - 0.02, -0.28 + offset, ROLL_TOP + 0.06), steel, bevel=0.003)
    boolean = panel.modifiers.new("Panel_Holes", "BOOLEAN")
    boolean.operation = "DIFFERENCE"
    boolean.object = pattern
    parts["panel"] = panel

    # Travelling load on the roller deck.
    package = _box("GT_Package", (0.40, 0.32, 0.24), (0.0, -0.90, ROLL_TOP + 0.12), accent, bevel=0.010)
    parts["package"] = package

    _cylinder("GT_Drive_Cap", 0.075, 0.14, (0.0, ROLL_HALF_Y + 0.16, ROLL_TOP - 0.28), steel,
              rotation=(math.pi / 2.0, 0.0, 0.0), segments=24)

    text_data = bpy.data.curves.new("GT_Info_Text", type="FONT")
    text_data.body = "GT 23946  MODULAR ROLLER CONVEYOR"
    text_data.align_x = "CENTER"
    text_data.align_y = "CENTER"
    text_data.size = 0.030
    text_data.extrude = 0.0015
    plate = _box("GT_Nameplate", (0.60, 0.02, 0.09), (0.0, -1.105, 0.36), steel, bevel=0.004)
    text = bpy.data.objects.new("GT_Info_Text", text_data)
    text.location = (0.0, -1.118, 0.362)
    text.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    text.data.materials.append(accent)
    bpy.context.scene.collection.objects.link(text)
    parts["text"] = text

    # Drive package: shaft through the last roller and a geared motor block.
    _cylinder("GT_Drive_Shaft", 0.018, 0.40, (0.0, ROLL_HALF_Y + 0.24, ROLL_TOP + 0.02), steel,
              rotation=(math.pi / 2.0, 0.0, 0.0), segments=16)
    _box("GT_Drive_Bracket", (0.11, 0.11, ROLL_TOP + 0.02), (0.0, ROLL_HALF_Y + 0.44, (ROLL_TOP + 0.02) * 0.5),
         steel, bevel=0.006)
    _box("GT_Drive_Motor", (0.17, 0.19, 0.16), (0.0, ROLL_HALF_Y + 0.44, ROLL_TOP + 0.02), steel, bevel=0.012)
    _box("GT_Drive_Motor_Box", (0.10, 0.08, 0.06), (0.0, ROLL_HALF_Y + 0.44, ROLL_TOP + 0.13), accent, bevel=0.005)
    return parts


def create_studio() -> bpy.types.Object:
    scene = bpy.context.scene
    backdrop = _box("GT_Backdrop", (40.0, 40.0, 0.06), (0.0, 0.0, -0.035), None)
    floor = bpy.data.materials.new("GT_Studio_Floor")
    floor.use_nodes = True
    bsdf = floor.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.13, 0.14, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    backdrop.data.materials.append(floor)

    world = bpy.data.worlds.new("GT_World")
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.20, 0.23, 0.27, 1.0)
    background.inputs["Strength"].default_value = 0.80
    scene.world = world

    key_data = bpy.data.lights.new("GT_Key_Light", "AREA")
    key_data.shape = "RECTANGLE"
    key_data.size = 2.6
    key_data.size_y = 1.8
    key_data.energy = 700.0
    key = bpy.data.objects.new("GT_Key_Light", key_data)
    key.location = (2.4, -2.6, 2.6)
    key.rotation_euler = (math.radians(48.0), 0.0, math.radians(42.0))
    scene.collection.objects.link(key)

    fill_data = bpy.data.lights.new("GT_Fill_Light", "AREA")
    fill_data.size = 3.0
    fill_data.energy = 340.0
    fill = bpy.data.objects.new("GT_Fill_Light", fill_data)
    fill.location = (-2.8, -2.0, 1.5)
    fill.rotation_euler = (math.radians(76.0), 0.0, math.radians(-54.0))
    scene.collection.objects.link(fill)

    rim_data = bpy.data.lights.new("GT_Rim_Light", "AREA")
    rim_data.size = 2.0
    rim_data.energy = 360.0
    rim = bpy.data.objects.new("GT_Rim_Light", rim_data)
    rim.location = (-1.2, 3.0, 2.4)
    rim.rotation_euler = (math.radians(118.0), 0.0, math.radians(-160.0))
    scene.collection.objects.link(rim)

    camera_data = bpy.data.cameras.new("GT_Camera")
    camera_data.lens = 50.0
    camera_data.clip_start = 0.02
    camera_data.clip_end = 100.0
    camera = bpy.data.objects.new("GT_Camera", camera_data)
    camera["gt_camera_purpose"] = "hero view of the conveyor module"
    scene.collection.objects.link(camera)
    scene.camera = camera

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.device = "GPU"
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 72
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.1
    return camera


def animate(controller, assembly, arm, parts):
    frame_start, frame_end = 1, 72

    controller.animation_data_create()
    action = bpy.data.actions.new("GT_Controller_Action")
    controller.animation_data.action = action
    fcurve = action.fcurve_ensure_for_datablock(controller, '["load_fraction"]')
    for frame, value in ((1, 0.05), (24, 0.55), (48, 0.95), (72, 0.20)):
        point = fcurve.keyframe_points.insert(frame=frame, value=value)
        point.interpolation = "BEZIER"

    for frame, z in ((frame_start, 0.0), (36, 0.10), (frame_end, 0.0)):
        controller.location.z = z
        controller.keyframe_insert("location", index=2, frame=frame)

    # Drive sprocket rotates once over the clip.
    sprocket = bpy.data.objects["GT_Tooth_Profile"]
    sprocket.keyframe_insert("rotation_euler", index=1, frame=frame_start)
    sprocket.rotation_euler.y = math.radians(360.0)
    sprocket.keyframe_insert("rotation_euler", index=1, frame=frame_end)

    # The package travels along the belt.
    package = parts["package"]
    package.keyframe_insert("location", index=1, frame=frame_start)
    package.location.y = 0.92
    package.keyframe_insert("location", index=1, frame=frame_end)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for bone in arm.pose.bones:
        bone.keyframe_insert("location", frame=frame_start)
        bone.location.z = 0.03
        bone.keyframe_insert("location", frame=36)
        bone.location.z = 0.0
        bone.keyframe_insert("location", frame=frame_end)
    bpy.ops.object.mode_set(mode="OBJECT")
    return action


def organize_collections() -> None:
    master = bpy.data.collections.new("GT_Assembly_Parameters")
    bpy.context.scene.collection.children.link(master)
    for obj in list(bpy.context.scene.collection.objects):
        if obj.name.startswith(("GT_", "ASSEMBLY_")):
            for collection in obj.users_collection:
                collection.objects.unlink(obj)
            master.objects.link(obj)
    subgroups = {
        "Controllers": ["ASSEMBLY_Controller"],
        "Geometry": ["GT_Tooth_Profile", "GT_Assembly_Instances", "GT_Frame", "GT_Panel",
                     "GT_Panel_Pattern", "GT_Rail_Left", "GT_Rail_Right", "GT_Package", "GT_Info_Text",
                     "GT_Nameplate", "GT_Drive_Shaft", "GT_Drive_Motor", "GT_Drive_Motor_Box", "GT_Drive_Bracket",
                     "GT_Drive_Cap"],
        "Rig": ["GT_Rig", "GT_Rig_Control", "GT_Constrained_Linkage"],
        "Presentation": ["GT_Key_Light", "GT_Fill_Light", "GT_Rim_Light", "GT_Camera", "GT_Backdrop"],
    }
    for name, objects in subgroups.items():
        child = bpy.data.collections.new(name)
        master.children.link(child)
        for object_name in objects:
            obj = bpy.data.objects.get(object_name)
            if obj:
                for collection in obj.users_collection:
                    collection.objects.unlink(obj)
                child.objects.link(obj)


def save_metadata() -> None:
    metadata = {
        "project": "Conveyor parameter system GT",
        "order": 23946,
        "independent_of_order": 23945,
        "created_with_blender": ".".join(str(x) for x in bpy.app.version),
        "materials": [mat.name for mat in bpy.data.materials if mat.name.startswith("GT_")],
        "textures": [image.name for image in bpy.data.images if image.name.startswith("panel_")],
        "animation": "72 frame package travel, drive sprocket rotation and rig motion",
        "native_structures": ["Geometry Nodes", "Modifiers", "Armature", "Constraints", "Drivers", "Animation"],
    }
    (ASSET_ROOT / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")


def main() -> None:
    _clean_scene()
    make_materials()
    controller = make_controller()
    assembly = create_assembly_instances(controller)
    create_tooth_profile()
    arm = create_armature(controller)
    parts = create_structure(controller, arm)
    create_studio()
    animate(controller, assembly, arm, parts)
    organize_collections()
    bpy.context.view_layer.objects.active = controller
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True)
    save_metadata()
    RESULT.update(
        {
            "objects": len([o for o in bpy.data.objects if o.name.startswith(("GT_", "ASSEMBLY_"))]),
            "materials": len(bpy.data.materials),
            "animated_objects": len([o for o in bpy.data.objects if o.animation_data]),
            "constraints": sum(len(o.constraints) for o in bpy.data.objects),
            "modifiers": sum(len(o.modifiers) for o in bpy.data.objects),
        }
    )
    print(json.dumps(RESULT, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
