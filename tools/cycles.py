"""Isolated render process. Receives numeric model arrays and camera settings."""
import json
import math
import sys

import bpy
from mathutils import Vector
import numpy as np


def mesh(scene, data):
    obj = bpy.data.meshes.new("Home")
    faces = data["faces"]
    obj.vertices.add(len(data["pos"]))
    obj.vertices.foreach_set("co", data["pos"].ravel())
    obj.loops.add(faces.size)
    obj.loops.foreach_set("vertex_index", faces.ravel())
    obj.polygons.add(len(faces))
    obj.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i4"))
    obj.update(calc_edges=True)
    obj.uv_layers.new().data.foreach_set("uv", data["uv"][faces].ravel())
    obj.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    obj.normals_split_custom_set_from_vertices(data["normal"].tolist())
    images = {}
    for name, row in json.loads(str(data["materials"])).items():
        obj.materials.append(material(name, row, data, images))
    obj.polygons.foreach_set("material_index", data["slots"])
    scene.collection.objects.link(bpy.data.objects.new("Home", obj))


def image(name, rgb):
    h, w, _ = rgb.shape
    im = bpy.data.images.new(name, w, h, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    pixels = np.ones((h, w, 4), dtype="f4")
    pixels[:, :, :3] = rgb
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    return im


def material(name, row, data, images):
    tex, tint, gloss, metal = row
    color = [v/255 for v in bytes.fromhex(tint[1:])]
    rgba = (*(v**2.2 for v in color), 1.)
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    node, link = tree.nodes.new, tree.links.new
    shader = node("ShaderNodeBsdfPrincipled")
    inputs = shader.inputs
    inputs["Base Color"].default_value = rgba
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = .79-.72*gloss
    if tex:
        def texture(key):
            if key not in images:
                images[key] = image(key, data[key])
            n = node("ShaderNodeTexImage")
            n.image = images[key]
            return n.outputs[0]
        mix = node("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        mix.inputs[1].default_value = rgba
        link(texture("color_"+tex), mix.inputs[2])
        link(mix.outputs[0], inputs["Base Color"])
        relief = node("ShaderNodeNormalMap")
        relief.inputs["Strength"].default_value = .46
        link(texture("normal_"+tex), relief.inputs["Color"])
        link(relief.outputs[0], inputs["Normal"])
    if name in ("glow", "honey"):
        inputs["Emission Color"].default_value = (1, .74, .45, 1) if name == "glow" else rgba
        inputs["Emission Strength"].default_value = 6 if name == "glow" else 2
    if name in ("mirror", "glass"):
        inputs["Metallic"].default_value = 1
        inputs["Roughness"].default_value = .018
        if name == "glass":
            # Thin sheets transmit straight through, including shadow rays.
            mix = node("ShaderNodeMixShader")
            # Both sides of each pane see air. Avoid total internal reflection
            # on the back face of an undeviated ray.
            reflection = node("ShaderNodeMath")
            reflection.operation = "MULTIPLY_ADD"
            reflection.inputs[1].default_value = .22
            reflection.inputs[2].default_value = .016
            link(node("ShaderNodeLayerWeight").outputs["Facing"], reflection.inputs[0])
            link(reflection.outputs[0], mix.inputs[0])
            link(node("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
            link(shader.outputs[0], mix.inputs[2])
            shader = mix
    link(shader.outputs[0], node("ShaderNodeOutputMaterial").inputs[0])
    return mat


def lighting(scene, data, dusk, window_fill):
    scene.world = bpy.data.worlds.new("Sky")
    tree = scene.world.node_tree
    sky = tree.nodes.new("ShaderNodeTexEnvironment")
    colors = ([[.035,.035,.07], [1.6,.49,.21], [.39,.29,.58], [.044,.09,.29]] if dusk else
              [[.33,.37,.31], [1.6,1.87,2.02], [.45,.89,1.48], [.22,.55,1.18]])
    altitude = np.sin(np.linspace(-np.pi/2, np.pi/2, 512))
    gradient = np.stack([np.interp(altitude, [-.06,0,.15,.56], c) for c in zip(*colors)], axis=1)
    sky.image = image("Sky", np.repeat(gradient[:, None], 64, axis=1))
    tree.links.new(sky.outputs[0], tree.nodes["Background"].inputs["Color"])

    def source(kind, position, power, rgb):
        light = bpy.data.lights.new(kind, kind)
        light.energy, light.color = power, rgb
        obj = bpy.data.objects.new(kind, light)
        obj.location = position
        scene.collection.objects.link(obj)
        return obj

    if not dusk:
        sun = source("SUN", (0, 0, 0), 6.8, (1, .84, .65))
        sun.rotation_euler = Vector(data["sun"]).to_track_quat("Z", "Y").to_euler()
        sun.data.angle = .06
    if window_fill and not dusk:
        # Broad daylight fill just outside each window, directed into the room.
        for axis, a, b, wall, low, high, inward in data["windows"]:
            middle, z = (a+b)/2, (low+high)/2
            edge = wall-.22*inward
            pos = (edge, middle, z) if axis else (middle, edge, z)
            direction = (inward, 0, 0) if axis else (0, inward, 0)
            fill = source("AREA", pos, 37*(b-a)*(high-low), (.71,.84,1))
            fill.data.shape = "RECTANGLE"
            fill.data.size, fill.data.size_y = b-a, high-low
            fill.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
            fill.visible_glossy = False
    for x, y, z, power, lobe, radius in data["lights"]:
        lamp = source("POINT", (x,y,z-.035), 24*power, (1,.845,.69))
        lamp.data.shadow_soft_size = max(.06, radius)


def main(src, dst, settings):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = settings["threads"]
    cycles = scene.cycles
    cycles.device = "CPU"
    cycles.samples = settings["samples"]
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = .035
    cycles.adaptive_min_samples = min(8, cycles.samples)
    cycles.time_limit = 325
    cycles.use_denoising = True
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.max_bounces = 7
    cycles.diffuse_bounces = 4
    cycles.transparent_max_bounces = 16
    cycles.sample_clamp_indirect = 6
    with np.load(src) as data:
        mesh(scene, data)
        lighting(scene, data, settings.get("dusk", False), settings.get("window_fill", True))
    camera = bpy.data.cameras.new("View")
    camera.sensor_fit = "HORIZONTAL"
    camera.angle = math.radians(settings["fov"])
    camera.clip_start = .025
    obj = bpy.data.objects.new("View", camera)
    scene.collection.objects.link(obj)
    eye = Vector(settings["eye"])
    obj.location = eye + Vector((0, 0, settings["elevation"]))
    obj.rotation_euler = (Vector(settings["target"])-eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = settings.get("exposure", 0)
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = settings["width"]
    scene.render.resolution_y = settings["width"]*5//8
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = dst
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(*sys.argv[1:3], json.loads(sys.argv[3]))
