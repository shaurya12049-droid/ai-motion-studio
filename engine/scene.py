"""Executed inside Blender by studio.py. Arguments follow --."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

config, folder, mode, device, frame_list = sys.argv[sys.argv.index('--') + 1:]
data = json.loads(Path(config).read_text(encoding='utf-8'))
folder = Path(folder)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
if device != 'CPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = device
    prefs.refresh_devices()
    matching = [d for d in prefs.devices if d.type == device]
    if not matching:
        raise RuntimeError(f'No {device} render device detected by Blender')
    for d in prefs.devices:
        d.use = d.type == device
    scene.cycles.device = 'GPU'
    print('Render devices:', [d.name for d in matching])
scene.cycles.samples = 8 if mode == 'preview' else 32
scene.cycles.use_denoising = True
scene.render.resolution_x = data['width']
scene.render.resolution_y = data['height']
scene.render.resolution_percentage = 100
if mode == 'preview':
    # Keep H.264 preview dimensions even.
    scene.render.resolution_x = max(16, data['width'] // 4 * 2)
    scene.render.resolution_y = max(16, data['height'] // 4 * 2)
scene.render.image_settings.file_format = 'PNG'
scene.render.fps = data['fps']
scene.frame_start, scene.frame_end = 1, data['frames']
scene.world.color = (0.22, 0.22, 0.22)


def material(name, color, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = 0.3
    return mat


for item in data['objects']:
    shape = item['shape']
    if shape == 'cube':
        bpy.ops.mesh.primitive_cube_add()
        obj = bpy.context.object
        bevel = obj.modifiers.new('Soft edges', 'BEVEL')
        bevel.width = 0.12
        bevel.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    elif shape == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
        obj = bpy.context.object
        for face in obj.data.polygons:
            face.use_smooth = True
    elif shape == 'torus':
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.25, major_segments=48, minor_segments=12)
        obj = bpy.context.object
        for face in obj.data.polygons:
            face.use_smooth = True
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48)
        obj = bpy.context.object
        bevel = obj.modifiers.new('Soft edges', 'BEVEL')
        bevel.width = 0.08
        bevel.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    obj.name = item['name']
    obj.data.materials.append(material(item['name'], item['color'], 0.35))
    for key in item['keys']:
        obj.location = key['position']
        obj.rotation_euler = [math.radians(v) for v in key.get('rotation', [0, 0, 0])]
        obj.scale = key.get('scale', [1, 1, 1])
        for prop in ('location', 'rotation_euler', 'scale'):
            obj.keyframe_insert(data_path=prop, frame=key['frame'])

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -1.6))
bpy.context.object.data.materials.append(material('Backdrop', data.get('background', [0.035, 0.045, 0.08])))


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


bpy.ops.object.camera_add(location=(6, -9, 6))
camera = bpy.context.object
aim(camera, (0, 0, 0))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 9.5
scene.camera = camera
for loc, energy, size in [((2, -4, 7), 900, 5), ((-5, 1, 4), 700, 4), ((2, 5, 5), 1000, 3)]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    light = bpy.context.object
    light.data.energy = energy
    light.data.shape = 'DISK'
    light.data.size = size
    aim(light, (0, 0, 0))

for frame in map(int, frame_list.split(',')):
    scene.frame_set(frame)
    scene.render.filepath = str(folder / f'f_{frame:04d}.png')
    bpy.ops.render.render(write_still=True)
