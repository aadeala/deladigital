"""Builds a flower vase scene in Blender and renders it.
Run with:  python3 make_vase.py
Outputs (next to this file): vase.blend, vase.glb, vase_render.png
"""
import bpy, bmesh, math, os, random
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, color, rough=0.4, metal=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = transmission
    return m


def link(obj):
    scene.collection.objects.link(obj)
    return obj


# ---------- Vase: revolve a side profile (radius, height) ----------
profile = [(0.00, 0.00), (0.55, 0.00), (0.75, 0.25), (0.90, 0.60), (0.88, 1.00),
           (0.70, 1.40), (0.42, 1.80), (0.32, 2.10), (0.34, 2.30), (0.48, 2.50)]
SEG = 96
bm = bmesh.new()
rings = []
for r, z in profile:
    ring = [bm.verts.new((r * math.cos(2 * math.pi * i / SEG),
                          r * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)]
    rings.append(ring)
for a, b in zip(rings, rings[1:]):
    for i in range(SEG):
        j = (i + 1) % SEG
        bm.faces.new((a[i], a[j], b[j], b[i]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
vase_me = bpy.data.meshes.new("Vase")
bm.to_mesh(vase_me)
bm.free()
vase = link(bpy.data.objects.new("Vase", vase_me))
vase.modifiers.new("Thickness", "SOLIDIFY").thickness = 0.05
sub = vase.modifiers.new("Smooth", "SUBSURF")
sub.levels = sub.render_levels = 2
for p in vase_me.polygons:
    p.use_smooth = True
vase.data.materials.append(mat("Ceramic", (0.10, 0.32, 0.55), rough=0.15))
vase.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.10, 0.35, 1)

# ---------- Flowers ----------
stem_mat = mat("Stem", (0.03, 0.15, 0.02), rough=0.6)
centre_mat = mat("Centre", (0.90, 0.45, 0.01), rough=0.7)
petal_colors = [(0.85, 0.03, 0.08), (0.95, 0.60, 0.70), (0.95, 0.25, 0.01), (0.40, 0.06, 0.70)]


def add_flower(top, petal_col, idx):
    # Stem: curve from inside vase up to the flower head
    cu = bpy.data.curves.new(f"Stem{idx}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.025
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(2)
    base = Vector((top.x * 0.05, top.y * 0.05, 0.3))
    neck = Vector((top.x * 0.12, top.y * 0.12, 2.3))  # pass through the vase opening
    for bp, co in zip(sp.bezier_points, (base, neck, top)):
        bp.co = co
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    stem = link(bpy.data.objects.new(f"Stem{idx}", cu))
    stem.data.materials.append(stem_mat)

    # Flower centre
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=top, segments=24, ring_count=12)
    c = bpy.context.active_object
    c.name = f"FlowerCentre{idx}"
    c.scale.z = 0.6
    c.data.materials.append(centre_mat)
    bpy.ops.object.shade_smooth()

    # Petals: flattened spheres arranged in a ring
    pm = mat(f"Petal{idx}", petal_col, rough=0.5)
    n = 8
    tilt = math.atan2(top.x, top.z) * 0.6, math.atan2(top.y, top.z) * 0.6
    for k in range(n):
        ang = 2 * math.pi * k / n
        off = Vector((math.cos(ang) * 0.26, math.sin(ang) * 0.26, 0))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=top + off, segments=16, ring_count=8)
        p = bpy.context.active_object
        p.name = f"Petal{idx}_{k}"
        p.scale = (1.0, 0.5, 0.12)
        p.rotation_euler = (tilt[1] * -1, tilt[0], ang)
        p.data.materials.append(pm)
        bpy.ops.object.shade_smooth()


heads = [Vector((0.0, 0.0, 4.0)), Vector((0.9, 0.3, 3.5)), Vector((-0.8, 0.5, 3.6)),
         Vector((0.3, -0.9, 3.3)), Vector((-0.4, -0.6, 3.9))]
for i, h in enumerate(heads):
    add_flower(h, petal_colors[i % len(petal_colors)], i)

# Leaves
leaf_mat = mat("Leaf", (0.03, 0.18, 0.03), rough=0.5)
for i, (x, y, z, rz) in enumerate([(0.30, 0.05, 2.9, 0.1), (-0.28, 0.15, 3.0, 2.9), (0.05, -0.32, 2.85, 4.6)]):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x, y, z), segments=16, ring_count=8)
    lf = bpy.context.active_object
    lf.name = f"Leaf{i}"
    lf.scale = (1.0, 0.35, 0.06)
    lf.rotation_euler = (0, -0.5, rz)
    lf.data.materials.append(leaf_mat)
    bpy.ops.object.shade_smooth()

# ---------- Table, lights, camera ----------
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
table = bpy.context.active_object
table.name = "Table"
table.data.materials.append(mat("Wood", (0.20, 0.09, 0.04), rough=0.5))

key = bpy.data.lights.new("Key", "AREA")
key.energy = 1500
key.size = 4
k = link(bpy.data.objects.new("Key", key))
k.location = (4, -4, 6)
k.rotation_euler = (math.radians(50), 0, math.radians(45))
fill = bpy.data.lights.new("Fill", "AREA")
fill.energy = 400
fill.size = 5
f = link(bpy.data.objects.new("Fill", fill))
f.location = (-5, -2, 3)
f.rotation_euler = (math.radians(70), 0, math.radians(-65))

world = bpy.data.worlds.new("World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.88, 0.92, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
scene.world = world

cam = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
cam.location = (0, -8.5, 5.6)
cam.rotation_euler = (math.radians(68), 0, 0)
cam.data.lens = 50
scene.camera = cam

# ---------- Render ----------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.filepath = os.path.join(OUT, "vase_render.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "vase.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "vase.glb"), export_apply=True)
bpy.ops.render.render(write_still=True)
print("DONE")
