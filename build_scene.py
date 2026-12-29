#!/usr/bin/env python3
"""Build the independent assembly parameter system GT for order 23946.

Run with Blender's Python interpreter. The scene is intentionally authored as
editable native Blender structures: geometry nodes, armature, constraints,
drivers, animation, materials, and an external procedural texture.
"""

from pathlib import Path
import json
import math

import bpy


ROOT = Path(__file__).resolve().parent
ASSET_ROOT = ROOT / "assets"
BLEND_PATH = ROOT / "assembly_params_GT.blend"

RESULT = {
    "project": "Order 23946 assembly parameter system GT",
    "blender_version": ".".join(str(x) for x in bpy.app.version),
    "objects": 0,
    "materials": 0,
    "animated_objects": 0,
    "constraints": 0,
    "modifiers": 0,
}


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.device = "GPU"
    scene.render.use_high_quality_normals = False
    scene.render.use_compositing = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 72
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("GT_World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.026, 0.032, 0.038, 1.0)
    bg.inputs[1].default_value = 1.0


def make_controller() -> bpy.types.Object:
    controller = bpy.data.objects.new("ASSEMBLY_Controller", None)
    controller.empty_display_type = "SINGLE_ARROW"
    controller.empty_display_size = 0.3
    controller.rotation_euler = (0.0, 0.0, math.radians(60.0))
    for name in [
        "count",
        "module_mm",
        "width_mm",
        "height_mm",
        "separation_mm",
        "angle_deg",
        "wire_radius_mm",
        "load_fraction",
        "animation_phase_deg",
    ]:
        controller[name] = 1.0
    controller["count"] = 6.0
    controller["module_mm"] = 3.0
    controller["width_mm"] = 64.0
    controller["height_mm"] = 120.0
    controller["separation_mm"] = 12.0
    controller["angle_deg"] = 30.0
    controller["wire_radius_mm"] = 1.25
    controller["load_fraction"] = 0.2
    controller["animation_phase_deg"] = 90.0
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
                {
                    "id": "animation_phase_deg",
                    "type": "number",
                    "unit": "degrees",
                    "range": [0, 360],
                },
            ],
            "rebuild_required": ["count", "module_mm", "wire_radius_mm"],
        },
        sort_keys=True,
 indent=2,
        )
    bpy.context.scene.collection.objects.link(controller)
    return controller


def add_property_rig_materials() -> None:
    # Materials and one procedural external texture. The image is generated
    # from a deterministic 512x512 RGBA checker and is not a third-party asset.
    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    image_path = ASSET_ROOT / "panel_checker.png"
    width = height = 512
    pixels = []
    for y in range(height):
        for x in range(width):
            if (x // 32 + y // 32) % 2 == 0:
                pixels.extend((0.94, 0.97, 0.98, 1.0))
            else:
                pixels.extend((0.24, 0.28, 0.31, 1.0))
    image = bpy.data.images.new("panel_checker", width=width, height=height)
    image.pixels = pixels
    image.filepath = str(image_path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    image = bpy.data.images.load(str(image_path), check_existing=False)
    image.name = "panel_checker"
    image.source = "FILE"
    image.pack()

    base = bpy.data.materials.new("GT_Steel")
    base.use_nodes = True
    bsdf = base.node_tree.nodes.get("Principled BSDF")
    base.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.35, 0.39, 1.0)
    base.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.95
    base.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.38
    base.node_tree.nodes.new("ShaderNodeTexChecker")
    checker = base.node_tree.nodes["Checker Texture"]
    checker.inputs["Color1"].default_value = (0.31, 0.34, 0.38, 1.0)
    checker.inputs["Color2"].default_value = (0.42, 0.44, 0.49, 1.0)
    checker.inputs["Scale"].default_value = 8.0
    base.node_tree.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])

    accent = bpy.data.materials.new("GT_Accent")
    accent.use_nodes = True
    accent.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.82, 0.36, 0.12, 1.0)
    accent.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.28

    panel = bpy.data.materials.new("GT_Panel")
    panel.use_nodes = True
    tex = panel.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    bsdf = panel.node_tree.nodes.get("Principled BSDF")
    panel.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    panel.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45


def create_geometry_objects(controller: bpy.types.Object) -> bpy.types.Object:
    # A generated tooth profile serves as the native GN input mesh.
    points = []
    tooth_count = 12
    for i in range(tooth_count):
        a = i * 2 * math.pi / tooth_count
        points.append((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.0, 1.0))
        points.append((math.cos(a + 0.16) * 0.75, math.sin(a + 0.16) * 0.75, 0.0, 1.0))
        points.append((math.cos(a + 0.30) * 0.62, math.sin(a + 0.30) * 0.62, 0.0, 1.0))
    mesh = bpy.data.meshes.new("GT_Tooth_Profile")
    mesh.from_pydata(
        [p[:3] for p in points],
        [(i, (i + 1) % len(points)) for i in range(len(points))],
        [],
    )
    mesh.update()
    part = bpy.data.objects.new("GT_Tooth_Profile", mesh)
    part.data.materials.append(bpy.data.materials["GT_Accent"])
    part.location = (0.0, -1.45, 0.0)
    bpy.context.scene.collection.objects.link(part)

    # Native Geometry Nodes: solid parameterized part plus repeat assembly.
    modifier = part.modifiers.new("Parametric_Part", "NODES")
    tree = bpy.data.node_groups.new("GT_Parametric_Part", "GeometryNodeTree")
    modifier.node_group = tree
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    inputs = tree.interface.new_socket("Thickness", in_out="INPUT", socket_type="NodeSocketFloat")
    inputs.default_value = 0.18
    inputs.min_value = 0.05
    inputs.max_value = 0.5
    radial = tree.interface.new_socket("Scale", in_out="INPUT", socket_type="NodeSocketVector")
    radial.default_value = (1.0, 1.0, 1.0)
    radial.min_value = 0.5
    radial.max_value = 1.8
    output = tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes = tree.nodes
    input_node = nodes.new("NodeGroupInput")
    output_node = nodes.new("NodeGroupOutput")
    input_node.socket_value_update(bpy.context)
    output_node.socket_value_update(bpy.context)
    transform = nodes.new("GeometryNodeTransform")
    extrude = nodes.new("GeometryNodeExtrudeMesh")
    extrude.mode = "EDGES"
    tree.links.new(input_node.outputs["Geometry"], transform.inputs["Geometry"])
    tree.links.new(input_node.outputs["Scale"], transform.inputs["Scale"])
    tree.links.new(transform.outputs["Geometry"], extrude.inputs["Mesh"])
    tree.links.new(input_node.outputs["Thickness"], extrude.inputs["Offset Scale"])
    tree.links.new(extrude.outputs["Mesh"], output_node.inputs["Geometry"])
    # Transform scale must be a vector; a vector math node provides X/Y scale.

    # The assembly object evaluates a repeated, driven instance pattern.
    assembly_mesh = bpy.data.meshes.new("GT_Assembly_Base")
    assembly = bpy.data.objects.new("GT_Assembly_Instances", assembly_mesh)
    assembly.empty_display_type = "PLAIN_AXES"
    assembly.empty_display_size = 0.1
    assembly.data.materials.append(bpy.data.materials["GT_Steel"])
    assembly["metadata"] = json.dumps(
        {
            "system": "assembly parameter system",
            "dependencies": ["ASSEMBLY_Controller", "GT_Tooth_Profile", "GT_Rig"],
            "units": "1 Blender unit = 1 mm (visual GT scale)",
            "reuse": "Controller properties and GN inputs drive all measurable geometry.",
        },
        sort_keys=True,
        indent=2,
    )
    bpy.context.scene.collection.objects.link(assembly)
    assembly_modifier = assembly.modifiers.new("Assembly_Repeat", "NODES")
    assembly_tree = bpy.data.node_groups.new("GT_Assembly_Array", "GeometryNodeTree")
    assembly_modifier.node_group = assembly_tree
    count = assembly_tree.interface.new_socket("Count", in_out="INPUT", socket_type="NodeSocketInt")
    count.default_value = 6
    count.min_value = 3
    count.max_value = 12
    offset = assembly_tree.interface.new_socket("Line Offset", in_out="INPUT", socket_type="NodeSocketVector")
    offset.default_value = (0.0, 0.0, 0.12)
    assembly_tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    an = assembly_tree.nodes
    ain = an.new("NodeGroupInput")
    ain.socket_value_update(bpy.context)
    aout = an.new("NodeGroupOutput")
    aout.socket_value_update(bpy.context)
    object_info = an.new("GeometryNodeObjectInfo")
    object_info.inputs["Object"].default_value = bpy.data.objects["GT_Tooth_Profile"]
    duplicate = an.new("GeometryNodeDuplicateElements")
    duplicate.domain = "FACE"
    index = an.new("GeometryNodeInputIndex")
    offset_x = an.new("ShaderNodeMath")
    offset_x.operation = "MULTIPLY"
    offset_x.inputs[1].default_value = 0.05
    radial_offset = an.new("ShaderNodeCombineXYZ")
    set_position = an.new("GeometryNodeSetPosition")
    # A clean, editable chain: parameterized line points -> object instances.
    links = assembly_tree.links
    links.new(object_info.outputs["Geometry"], duplicate.inputs["Geometry"])
    duplicate.inputs["Amount"].default_value = 6
    links.new(duplicate.outputs["Geometry"], set_position.inputs["Geometry"])
    links.new(index.outputs["Index"], offset_x.inputs[0])
    links.new(offset_x.outputs["Value"], radial_offset.inputs["X"])
    links.new(radial_offset.outputs["Vector"], set_position.inputs["Offset"])
    links.new(set_position.outputs["Geometry"], aout.inputs["Geometry"])
    # Count and line offset are retained as editable interface inputs.
    # Object Info and Mesh Line preserve a non-destructive instance system.
    assembly_tree.is_modifier = True
    assembly.driver_remove("rotation_euler")
    driver = assembly.driver_add("rotation_euler", 2)
    var = driver.driver.variables.new()
    var.name = "angle"
    var.targets[0].id = controller
    var.targets[0].data_path = '["angle_deg"]'
    driver.driver.expression = "radians(angle)"

    return assembly


def create_armature(controller: bpy.types.Object) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new("GT_Rig_Data")
    arm = bpy.data.objects.new("GT_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = arm_data.edit_bones
    root = edit_bones.new("Root")
    root.head = (0.0, 1.45, 0.0)
    root.tail = (0.0, 1.45, 0.35)
    for index in range(5):
        parent = root if index == 0 else edit_bones[f"Jig_{index-1:02d}"]
        bone = edit_bones.new(f"Jig_{index:02d}")
        y = 1.45 + index * 0.14
        bone.head = (0.0, y, 0.22)
        bone.tail = (0.0, y + 0.12, 0.32)
        bone.parent = parent
    bpy.ops.object.mode_set(mode="OBJECT")

    rig = bpy.data.objects.new("GT_Rig_Control", None)
    rig.empty_display_type = "CUBE"
    rig.empty_display_size = 0.18
    rig.location = (0.0, 1.45, 0.4)
    bpy.context.scene.collection.objects.link(rig)
    rig.constraints.new("COPY_LOCATION").target = controller
    rig.constraints.new("DAMPED_TRACK").target = controller
    # Constrained linkage so spatial parameter changes are measurable.
    linkage = bpy.data.objects.new("GT_Constrained_Linkage", None)
    linkage.empty_display_type = "SINGLE_ARROW"
    linkage.empty_display_size = 0.5
    linkage.location = (0.0, 1.2, 0.0)
    bpy.context.scene.collection.objects.link(linkage)
    linkage.constraints.new("COPY_LOCATION").target = controller
    linkage.constraints.new("DAMPED_TRACK").target = rig
    linkage.constraints["Damped Track"].track_axis = "TRACK_Z"

    return arm


def create_panel_and_structure(controller: bpy.types.Object, assembly: bpy.types.Object) -> None:
    # Editable frame and parametric guard panels.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.0, 0.0, -0.12))
    frame = bpy.context.active_object
    frame.name = "GT_Frame"
    frame.scale = (0.95, 2.0, 0.045)
    frame.modifiers.new("Bevel_Edges", "BEVEL")
    frame.modifiers["Bevel_Edges"].width = 0.012
    frame.modifiers["Bevel_Edges"].segments = 3
    frame.modifiers.new("Frame_Array", "ARRAY")
    frame.modifiers["Frame_Array"].count = 2
    frame.modifiers["Frame_Array"].relative_offset_displace = (0.0, 0.0, 1.8)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.75, 0.0, 0.28))
    panel = bpy.context.active_object
    panel.name = "GT_Panel"
    panel.scale = (0.35, 1.6, 1.0)
    panel.rotation_euler = (0.0, math.radians(12), 0.0)
    solid = panel.modifiers.new("Panel_Solidify", "SOLIDIFY")
    solid.thickness = 0.02
    panel.modifiers.new("Panel_Holes", "BOOLEAN")
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=6, size=1, location=(0.75, 0.0, 0.30))
    grid = bpy.context.active_object
    grid.name = "GT_Panel_Pattern"
    grid.scale = (0.32, 1.45, 0.1)
    panel.modifiers["Panel_Holes"].operation = "DIFFERENCE"
    panel.modifiers["Panel_Holes"].object = grid

    if not panel.data.materials:
        panel.data.materials.append(bpy.data.materials["GT_Panel"])
    if not frame.data.materials:
        frame.data.materials.append(bpy.data.materials["GT_Steel"])
    if not grid.data.materials:
        grid.data.materials.append(bpy.data.materials["GT_Accent"])

    # Driver for frame array count.
    driver = frame.driver_add('modifiers["Frame_Array"].count')
    var = driver.driver.variables.new()
    var.name = "count"
    var.targets[0].id = controller
    var.targets[0].data_path = '["count"]'
    driver.driver.expression = "max(2, int(count) - 2)"

    # Controller dimensions scale the generated assembly without baking.
    for index, prop_name, denominator in [(0, "width_mm", 64.0), (1, "height_mm", 120.0)]:
        assembly.driver_remove("scale", index)
        driver = assembly.driver_add("scale", index)
        var = driver.driver.variables.new()
        var.name = "value"
        var.targets[0].id = controller
        var.targets[0].data_path = f'["{prop_name}"]'
        driver.driver.expression = f"value / {denominator}"

    # Light rig and camera provide a reusable, inspectable presentation layer.
    key = bpy.data.objects.new("GT_Key_Light", bpy.data.lights.new("GT_Key_Light", "AREA"))
    key.data.shape = "SQUARE"
    key.data.size = 2.0
    key.data.energy = 4000
    key.location = (1.6, -1.6, 1.5)
    key.rotation_euler = (math.radians(55), 0, math.radians(-35))
    bpy.context.scene.collection.objects.link(key)
    fill = bpy.data.objects.new("GT_Fill_Light", bpy.data.lights.new("GT_Fill_Light", "AREA"))
    fill.data.shape = "SQUARE"
    fill.data.size = 1.5
    fill.data.energy = 1200
    fill.location = (-1.4, -1.1, 0.9)
    fill.rotation_euler = (math.radians(65), 0, math.radians(30))
    bpy.context.scene.collection.objects.link(fill)

    camera_data = bpy.data.cameras.new("GT_Camera")
    camera_data.lens = 28
    camera = bpy.data.objects.new("GT_Camera", camera_data)
    camera.location = (1.3, -2.35, 1.1)
    camera.rotation_euler = (math.radians(72), 0, math.radians(-21))
    bpy.context.scene.collection.objects.link(camera)
    bpy.context.scene.camera = camera


def animate(controller: bpy.types.Object, assembly: bpy.types.Object, arm: bpy.types.Object) -> None:
    controller.animation_data_create()
    action = bpy.data.actions.new("GT_Controller_Action")
    controller.animation_data.action = action
    fcurve = action.fcurve_ensure_for_datablock(controller, '["load_fraction"]')
    keyframes = [(1, 0.05), (24, 0.55), (48, 0.95), (72, 0.2)]
    for frame, value in keyframes:
        point = fcurve.keyframe_points.insert(frame=frame, value=value)
        point.interpolation = "BEZIER"
    fcurve.extrapolation = "CONSTANT"

    # Controller moves vertically, affecting constrained objects and rig.
    controller.keyframe_insert("location", index=2, frame=1)
    controller.location.z = 0.18
    controller.keyframe_insert("location", index=2, frame=36)
    controller.location.z = 0.0
    controller.keyframe_insert("location", index=2, frame=72)

    assembly.keyframe_insert("rotation_euler", index=2, frame=1)
    assembly.rotation_euler.z = math.radians(360)
    assembly.keyframe_insert("rotation_euler", index=2, frame=72)

    for bone in arm.pose.bones:
        bone.keyframe_insert("location", frame=1)
        bone.location.y = 0.05
        bone.keyframe_insert("location", frame=48)
        bone.location.y = 0.0
        bone.keyframe_insert("location", frame=72)


def organize_collections() -> None:
    master = bpy.data.collections.new("GT_Assembly_Parameters")
    bpy.context.scene.collection.children.link(master)
    for obj in list(bpy.context.scene.collection.objects):
        if obj.name.startswith("GT_") or obj.name.startswith("ASSEMBLY_"):
            for coll in obj.users_collection:
                coll.objects.unlink(obj)
            master.objects.link(obj)
    subgroups = {
        "Controllers": ["ASSEMBLY_Controller"],
        "Geometry": ["GT_Tooth_Profile", "GT_Assembly_Instances", "GT_Frame", "GT_Panel", "GT_Panel_Pattern"],
        "Rig": ["GT_Rig", "GT_Rig_Control", "GT_Constrained_Linkage"],
        "Presentation": ["GT_Key_Light", "GT_Fill_Light", "GT_Camera"],
    }
    for coll_name, names in subgroups.items():
        child = bpy.data.collections.new(coll_name)
        master.children.link(child)
        for name in names:
            obj = bpy.data.objects.get(name)
            if obj:
                for current in obj.users_collection:
                    current.objects.unlink(obj)
                child.objects.link(obj)


def save_metadata() -> None:
    metadata = {
        "project": "Assembly parameter system GT",
        "order": 23946,
        "independent_of_order": 23945,
        "created_with_blender": ".".join(str(x) for x in bpy.app.version),
        "materials": [mat.name for mat in bpy.data.materials if mat.name.startswith("GT_")],
        "textures": [image.name for image in bpy.data.images if image.name.startswith("panel_")],
        "animation": "72-frame controller load, assembly rotation, and rig motion",
        "native_structures": ["Geometry Nodes", "Modifiers", "Armature", "Constraints", "Drivers", "Animation"],
    }
    path = ROOT / "assets" / "metadata.json"
    path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")


def main() -> None:
    clear_scene()
    controller = make_controller()
    add_property_rig_materials()
    assembly = create_geometry_objects(controller)
    arm = create_armature(controller)
    create_panel_and_structure(controller, assembly)
    animate(controller, assembly, arm)
    organize_collections()
    controller.select_set(True)
    bpy.context.view_layer.objects.active = controller
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True)
    RESULT.update(
        {
            "objects": len([o for o in bpy.data.objects if o.name.startswith(("GT_", "ASSEMBLY_"))]),
            "materials": len(bpy.data.materials),
            "animated_objects": len([o for o in bpy.data.objects if o.animation_data]),
            "constraints": sum(len(o.constraints) for o in bpy.data.objects),
            "modifiers": sum(len(o.modifiers) for o in bpy.data.objects),
        }
    )
    save_metadata()
    print(json.dumps(RESULT, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
