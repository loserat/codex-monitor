"""Render the dashboard scale and application icon in a clean, headless Blender scene."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

if not bpy.app.background or '--factory-startup' not in sys.argv:
    raise RuntimeError('Run blender --background --factory-startup --python design/dial.py')

root = Path(__file__).resolve().parents[1] / 'ui/public'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.film_transparent = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.compression = 85
scene.view_settings.view_transform = 'AgX'
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.30, .33, .39)

bpy.ops.object.camera_add(location=(0, 0, 5))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 2
for loc, power, size, tint in [
    ((-3.5, 4.5, 5), 650, 4.5, (.91, .97, 1)),
    ((3, -1.5, 3.5), 160, 2, (.68, .84, 1)),
    ((1, 4, 1), 110, 3, (.72, 1, .97)),
    ((-2, -3, 1), 80, 2, (1, .96, .91)),
]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    ob = bpy.context.object
    ob.data.energy = power
    ob.data.shape = 'DISK'
    ob.data.size = size
    ob.data.color = tint
    ob.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def material(name, color, metal, rough, glow=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Metallic'].default_value = metal
    node.inputs['Roughness'].default_value = rough
    node.inputs['Base Color'].default_value = (*color, 1)
    if glow:
        node.inputs['Emission Color'].default_value = (*color, 1)
        node.inputs['Emission Strength'].default_value = glow
    return m


def mesh(name, verts, faces, mat, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new('Rolled edge', 'BEVEL')
        edge.width, edge.segments = bevel, 5
        obj.modifiers.new('Surface normals', 'WEIGHTED_NORMAL')
    return obj


def lathe(name, profile, mat):
    verts, faces, steps = [], [], 384
    for radius, z in profile:
        for i in range(steps):
            angle = math.tau*i/steps
            verts.append((radius*math.cos(angle), radius*math.sin(angle), z))
    for j in range(len(profile)-1):
        for i in range(steps):
            a, b = steps*j+i, steps*j+(i+1)%steps
            faces.append((a, b, b+steps, a+steps))
    for face in mesh(name, verts, faces, mat).data.polygons:
        face.use_smooth = True


def extrude(name, outline, start, end, mat, bevel):
    n = len(outline)
    verts = [(x, y, z) for z in (start, end) for x, y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i, j, j+n, i+n))
    mesh(name, verts, faces, mat, bevel)


def still(name, size):
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = str(root / (name+'.png'))
    bpy.ops.render.render(write_still=True)


steel = material('Polished edge', (.38,.51,.60), .88,.21)
aqua = material('Aqua enamel', (.015,.80,.62), .1,.28,.65)
graphite = material('Graphite', (.012,.023,.040), .42,.38)
ivory = material('Porcelain', (.90,.96,1), .08,.26,.4)
for mode, color, rim, mark, index in [
    ('light', (.58,.67,.73), steel, graphite, material('Deep teal',(.002,.16,.135),.18,.32)),
    ('dark', (.022,.043,.063), steel, ivory, aqua),
]:
    plate = material(mode+' satin', color, .30,.46)
    lathe('Case', [(.978,-.04),(.978,.001),(.971,.017),(.962,.025),(.947,.027),
                   (.936,.021),(.922,.020),(.818,.019),(.800,.010),(.798,-.04)], plate)
    lathe('Outer lip', [(.98,-.015),(.98,.004),(.973,.018),(.965,.024),(.952,.028),(.945,.027)], rim)
    lathe('Channel', [(.947,.024),(.941,.025),(.932,.023),(.929,.021)], graphite)
    lathe('Inset', [(.826,.02),(.814,.018),(.802,.011),(.794,.002),(.793,-.02)], rim)
    for i in range(100):
        a = -math.tau*i/100
        strong = i%5 == 0
        w, inner = (.013,.835) if strong else (.005,.884)
        outline = [(-w,inner),(w,inner),(w,.925),(-w,.925)]
        if i%25 == 0:
            outline = [(0,.827),(.036,.924),(-.036,.924)]
        points = [(x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)) for x,y in outline]
        extrude('Minute index', points, .018,.026, index if i%25==0 else mark, .002)
    still('dial-'+mode, 480)
    for obj in list(scene.objects):
        if obj.type == 'MESH':
            bpy.data.objects.remove(obj, do_unlink=True)


def rounded(x, y, width, height, radius):
    points = []
    for i, (sx, sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for j in range(17):
            a = (i+j/16)*math.pi/2
            points.append((x+sx*(width/2-radius)+radius*math.cos(a),
                           y+sy*(height/2-radius)+radius*math.sin(a)))
    return points


# A terminal prompt and an ascending histogram on a machined keycap.
edge = material('Titanium blue', (.068,.135,.18), .75,.25)
extrude('Shell', rounded(0,0,1.96,1.96,.5), -.2,.08, edge,.065)
extrude('Cap', rounded(0,0,1.89,1.89,.47), .06,.19, graphite,.065)
extrude('Prompt', [(-.68,-.29),(-.37,.02),(-.68,.33),(-.53,.48),(-.07,.02),(-.53,-.44)],
        .17,.258,ivory,.027)
for i, h in enumerate([.33,.68,1.03]):
    extrude('Meter',rounded(.07+i*.254,h/2-.49,.18,h,.066), .18,.26,aqua,.02)
for pixels in [192,512]:
    still('icon-'+str(pixels),pixels)
