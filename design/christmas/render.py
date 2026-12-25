import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

OUT = Path(__file__).parent / "assets"


def reset(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.8, 0.85, 1.0, 1)
    background.inputs["Strength"].default_value = 0.55


def linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def rgb(code):
    return tuple(linear(int(code[i : i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)


def material(code, rough=0.5, metal=0.0, glow=0.0):
    name = f"{code}-{rough}-{metal}-{glow}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = rgb(code)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    if glow:
        node.inputs["Emission Color"].default_value = rgb(code)
        node.inputs["Emission Strength"].default_value = glow
    return mat


def add_mesh(name, verts, faces, mat, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for polygon in mesh.polygons:
        polygon.use_smooth = smooth
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def add_bm(name, bm, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = smooth
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def sphere(center, radius, mat, scale=(1, 1, 1)):
    name = f"ball-{mat.name}"
    mesh = bpy.data.meshes.get(name)
    if mesh:
        obj = bpy.data.objects.new("sphere", mesh)
        bpy.context.collection.objects.link(obj)
    else:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
        obj = add_bm("sphere", bm, mat)
        obj.data.name = name
    obj.location = center
    obj.scale = tuple(radius * value for value in scale)
    return obj


def cylinder(start, end, radius, mat, radius_end=None):
    start, end = Vector(start), Vector(end)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=20,
        radius1=radius,
        radius2=radius if radius_end is None else radius_end,
        depth=(end - start).length,
    )
    obj = add_bm("cylinder", bm, mat)
    obj.location = (start + end) / 2
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (end - start).to_track_quat("Z", "Y")
    return obj


def tube(points, radius, mat):
    curve = bpy.data.curves.new("tube", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 8
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, value in zip(spline.points, points):
        point.co = (*value, 1)
    curve.materials.append(mat)
    obj = bpy.data.objects.new("tube", curve)
    bpy.context.collection.objects.link(obj)
    return obj


def box(center, size, mat, bevel=0.04, angle=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    obj = add_bm("box", bm, mat, smooth=False)
    obj.location = center
    obj.rotation_euler = (0, 0, angle)
    modifier = obj.modifiers.new("bevel", "BEVEL")
    modifier.width = bevel
    modifier.segments = 3
    return obj


class Needles:
    def __init__(self):
        self.groups = {}

    def add(self, base, direction, length, width, code):
        verts, faces = self.groups.setdefault(code, ([], []))
        direction = direction.normalized()
        side = direction.orthogonal().normalized()
        side.rotate(Matrix.Rotation(random.uniform(0, math.tau), 3, direction))
        other = direction.cross(side)
        middle = base + direction * length * 0.45
        start = len(verts)
        verts.extend(
            [base, middle + side * width, middle + other * width, middle - side * width, middle - other * width, base + direction * length]
        )
        for a, b in ((1, 2), (2, 3), (3, 4), (4, 1)):
            faces.append((start, start + a, start + b))
            faces.append((start + 5, start + b, start + a))

    def sprig(self, base, direction, length, count, size, code):
        direction = direction.normalized()
        droop = Vector((0, 0, -0.25))
        previous = base
        for index in range(count):
            t = index / count
            point = base + direction * length * t + droop * t * t * length
            lean = direction.orthogonal().normalized()
            lean.rotate(Matrix.Rotation(random.uniform(0, math.tau), 3, direction))
            self.add(point, direction * 0.8 + lean, size * random.uniform(0.75, 1.15), size * 0.055, code)
            previous = point
        self.add(previous, direction, size, size * 0.055, code)

    def build(self):
        for code, (verts, faces) in self.groups.items():
            add_mesh(f"needles-{code}", verts, faces, material(code, 0.55))


GREENS = ["14532d", "1b6b3a", "2a7d43", "0f4a2c", "3c8a4a"]


def camera(width, center, tilt=0.0, distance=30):
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = width
    obj = bpy.data.objects.new("cam", cam)
    bpy.context.collection.objects.link(obj)
    offset = Vector((0, -math.cos(tilt), math.sin(tilt))) * distance
    obj.location = Vector(center) + offset
    obj.rotation_euler = (math.pi / 2 - tilt, 0, 0)
    bpy.context.scene.camera = obj


def lights():
    for direction, energy, code, angle in (
        ((-0.5, -0.7, 0.8), 3.2, "fff2dc", 0.3),
        ((0.8, -0.5, 0.2), 1.1, "cfe0ff", 0.8),
        ((0.2, 0.8, 0.6), 2.0, "ffd9a0", 0.2),
    ):
        data = bpy.data.lights.new("sun", "SUN")
        data.energy = energy
        data.color = rgb(code)[:3]
        data.angle = angle
        obj = bpy.data.objects.new("sun", data)
        bpy.context.collection.objects.link(obj)
        obj.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


def shoot(name):
    bpy.context.scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def bauble(center, radius, code, string=0.0):
    center = Vector(center)
    sphere(center, radius, material(code, 0.16, 0.85))
    top = center + Vector((0, 0, radius * 0.94))
    cap = material("e7c873", 0.25, 1.0)
    cylinder(top, top + Vector((0, 0, radius * 0.22)), radius * 0.24, cap)
    loop = top + Vector((0, 0, radius * 0.33))
    tube([tuple(loop + Vector((math.cos(a) * radius * 0.11, 0, math.sin(a) * radius * 0.11))) for a in [i / 24 * math.tau for i in range(25)]], radius * 0.02, cap)
    if string:
        tube([tuple(loop), tuple(loop + Vector((0, 0, string)))], 0.012, cap)


def berries(center, count=3, radius=0.11):
    for _ in range(count):
        jitter = Vector((random.uniform(-1, 1), random.uniform(-0.5, 0.2), random.uniform(-1, 1))) * radius * 1.3
        sphere(Vector(center) + jitter, radius, material("c1121f", 0.18))


def garland():
    reset(2000, 520, 64)
    random.seed(7)
    needles = Needles()

    def path(x):
        span = (x + 7.6) / 15.2 * 3 % 1
        return Vector((x, 0, 1.25 - math.sin(span * math.pi) * 0.85))

    for index in range(520):
        x = -7.6 + index / 519 * 15.2
        base = path(x) + Vector((random.uniform(-0.1, 0.1), random.uniform(-0.3, 0.3), random.uniform(-0.18, 0.18)))
        direction = Vector((random.choice([-1, 1]) * random.uniform(0.4, 1), random.uniform(-0.55, 0.35), random.uniform(-0.75, 0.55)))
        needles.sprig(base, direction, random.uniform(0.45, 0.8), 34, 0.27, random.choice(GREENS))
    needles.build()

    for x, code, radius, drop in (
        (-7.0, "b3121f", 0.36, 0.35),
        (-5.05, "d9a441", 0.3, 0.55),
        (-2.55, "c1121f", 0.42, 0.45),
        (0.0, "e9e4d8", 0.3, 0.8),
        (2.55, "d9a441", 0.4, 0.45),
        (5.05, "b3121f", 0.3, 0.6),
        (7.0, "d9a441", 0.34, 0.35),
    ):
        top = path(x)
        center = top + Vector((0, -0.75, -drop - radius * 0.6))
        bauble(center, radius, code, string=top.z - center.z - radius * 1.2)
    for x in (-6.2, -3.8, -1.3, 1.3, 3.8, 6.2):
        berries(path(x) + Vector((0, -0.55, -0.05)))
    for index in range(34):
        x = -7.4 + index / 33 * 14.8
        sphere(path(x) + Vector((0, -0.62, random.uniform(-0.25, 0.25))), 0.055, material("ffd27a", glow=6.0))
    lights()
    camera(15.2, (0, 0, 0.0))
    shoot("garland")


def ornament(name, code):
    reset(420, 520, 96)
    bauble((0, 0, 0), 1.0, code)
    lights()
    camera(2.9, (0, 0, 0.22), tilt=0.08)
    shoot(name)


def hat_parts():
    random.seed(3)
    red = material("c1121f", 0.75)
    white = material("fbf7ef", 0.95)
    spine = [Vector((0, 0, 0)), Vector((0.05, 0, 0.75)), Vector((0.3, 0, 1.35)), Vector((0.75, 0, 1.65)), Vector((1.25, 0, 1.45)), Vector((1.5, 0, 1.0))]

    def along(t):
        position = t * (len(spine) - 1)
        index = min(int(position), len(spine) - 2)
        local = position - index
        p0 = spine[max(index - 1, 0)]
        p1, p2 = spine[index], spine[index + 1]
        p3 = spine[min(index + 2, len(spine) - 1)]
        return 0.5 * (2 * p1 + (p2 - p0) * local + (2 * p0 - 5 * p1 + 4 * p2 - p3) * local**2 + (3 * p1 - p0 - 3 * p2 + p3) * local**3)

    rings, sides = 48, 40
    verts, faces = [], []
    for ring in range(rings + 1):
        t = ring / rings
        center = along(t)
        tangent = (along(min(t + 0.02, 1)) - along(max(t - 0.02, 0))).normalized()
        normal = tangent.cross(Vector((0, 1, 0))).normalized()
        binormal = tangent.cross(normal)
        radius = 1.0 * (1 - t) ** 0.85 + 0.07
        for side in range(sides):
            angle = side / sides * math.tau
            verts.append(center + (normal * math.cos(angle) + binormal * math.sin(angle)) * radius)
    for ring in range(rings):
        for side in range(sides):
            a = ring * sides + side
            b = ring * sides + (side + 1) % sides
            faces.append((a, a + sides, b + sides, b))
    add_mesh("hat", verts, faces, red, smooth=True)
    for index in range(1100):
        angle = random.uniform(0, math.tau)
        around = random.uniform(0, math.tau)
        ring_radius = 1.06 + math.cos(around) * 0.2
        sphere(
            (math.cos(angle) * ring_radius, math.sin(angle) * ring_radius, 0.02 + math.sin(around) * 0.2),
            random.uniform(0.06, 0.1),
            white,
        )
    for _ in range(360):
        direction = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        sphere(spine[-1] + Vector((0.02, 0, -0.12)) + direction * random.uniform(0.18, 0.3), 0.075, white)


def hat():
    reset(640, 560, 96)
    hat_parts()
    lights()
    camera(3.5, (0.3, 0, 0.75), tilt=0.22)
    shoot("hat")


def gift(center, size, paper, ribbon, angle):
    x, y, z = center
    width, depth, height = size
    box((x, y, z + height / 2), size, material(paper, 0.4), angle=angle)
    box((x, y, z + height), (width * 1.07, depth * 1.07, height * 0.2), material(paper, 0.35), angle=angle)
    band = material(ribbon, 0.28, 0.7)
    box((x, y, z + height * 0.55), (width * 0.17, depth * 1.11, height * 1.14), band, 0.01, angle)
    box((x, y, z + height * 0.55), (width * 1.11, depth * 0.17, height * 1.14), band, 0.01, angle)
    top = Vector((x, y, z + height * 1.12))
    for side in (-1, 1):
        points = []
        for index in range(33):
            a = index / 32 * math.tau
            r = math.sin(a / 2)
            points.append(tuple(top + Vector((side * r * width * 0.34, math.sin(a) * depth * 0.1, abs(math.sin(a / 2)) * math.sin(a / 2 + 0.55) * height * 0.34))))
        tube(points, width * 0.04, band)
    sphere(top, width * 0.08, band)


def gifts():
    reset(720, 560, 96)
    gift((-0.55, 0.15, 0), (1.5, 1.3, 1.25), "b3121f", "e7c873", -0.35)
    gift((0.95, -0.25, 0), (1.05, 1.0, 0.8), "1b6b3a", "f2ead8", 0.3)
    gift((0.35, -1.15, 0), (0.65, 0.6, 0.5), "e9e4d8", "c1121f", -0.15)
    lights()
    camera(3.9, (0.1, 0, 0.9), tilt=0.38)
    shoot("gifts")


def tree():
    reset(800, 1000, 64)
    random.seed(11)
    needles = Needles()
    height = 6.2
    cylinder((0, 0, -0.2), (0, 0, 1.0), 0.34, material("5b3a21", 0.9))
    cylinder((0, 0, 0.6), (0, 0, height - 0.4), 0.16, material("3d2a18", 0.9), 0.03)

    def radius(z):
        return (1 - (z - 0.7) / (height - 0.7)) * 2.25 + 0.1

    for index in range(900):
        t = random.random() ** 1.35
        z = 0.75 + t * (height - 1.0)
        angle = random.uniform(0, math.tau)
        out = Vector((math.cos(angle), math.sin(angle), 0))
        reach = radius(z) * random.uniform(0.55, 1.0)
        base = Vector((0, 0, z)) + out * max(reach - 0.6, 0.02)
        needles.sprig(base, out + Vector((0, 0, random.uniform(-0.25, 0.3))), 0.65, 30, 0.24, random.choice(GREENS))
    needles.sprig(Vector((0, 0, height - 0.55)), Vector((0, 0, 1)), 0.45, 30, 0.2, GREENS[1])
    needles.build()
    codes = ["c1121f", "d9a441", "e9e4d8", "c1121f", "d9a441"]
    for index in range(30):
        z = 1.05 + index / 30 * (height - 2.0)
        angle = -math.pi / 2 + ((index * 2.4) % 3.2) - 1.6
        reach = radius(z) * 1.0
        bauble((math.cos(angle) * reach, math.sin(angle) * reach, z), 0.19, codes[index % len(codes)])
    for index in range(150):
        t = index / 149
        z = 0.95 + t * (height - 1.5)
        angle = t * math.tau * 4.5
        reach = radius(z) * 1.03
        sphere((math.cos(angle) * reach, math.sin(angle) * reach, z), 0.045, material("ffd27a", glow=7.0))
    points = []
    for index in range(10):
        angle = math.pi / 2 + index * math.pi / 5
        reach = 0.48 if index % 2 == 0 else 0.21
        points.append((math.cos(angle) * reach, math.sin(angle) * reach))
    top = height - 0.05
    verts = [(x, -0.02, top + y) for x, y in points] + [(0, -0.2, top), (0, 0.16, top)]
    faces = []
    for index in range(10):
        following = (index + 1) % 10
        faces.append((index, following, 10))
        faces.append((following, index, 11))
    add_mesh("star", verts, faces, material("f5c451", 0.2, 0.9, 0.35))
    lights()
    camera(6.9, (0, 0, 3.1), tilt=0.12)
    shoot("tree")


def cane():
    reset(360, 640, 96)
    path = [Vector((-0.55, 0, -2.2 + i / 60 * 3.0)) for i in range(61)]
    path += [Vector((math.cos(math.pi - i / 60 * math.pi) * 0.55, 0, 0.8 + math.sin(math.pi - i / 60 * math.pi) * 0.55)) for i in range(1, 61)]
    path += [Vector((0.55, 0, 0.8 - i / 20 * 0.55)) for i in range(1, 21)]
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    rings, sides = 420, 36
    verts, faces, stripes = [], [], []
    for ring in range(rings + 1):
        target = ring / rings * lengths[-1]
        index = 0
        while index < len(path) - 2 and lengths[index + 1] < target:
            index += 1
        local = (target - lengths[index]) / (lengths[index + 1] - lengths[index])
        center = path[index].lerp(path[index + 1], local)
        tangent = (path[index + 1] - path[index]).normalized()
        normal = tangent.cross(Vector((0, 1, 0))).normalized()
        binormal = tangent.cross(normal)
        for side in range(sides):
            angle = side / sides * math.tau
            verts.append(center + (normal * math.cos(angle) + binormal * math.sin(angle)) * 0.22)
    for ring in range(rings):
        for side in range(sides):
            a = ring * sides + side
            b = ring * sides + (side + 1) % sides
            faces.append((a, a + sides, b + sides, b))
            stripes.append(1 if (side / sides + ring / rings * 9) % 1 < 0.5 else 0)
    obj = add_mesh("cane", verts, faces, material("fbf7ef", 0.2), smooth=True)
    obj.data.materials.append(material("c1121f", 0.2))
    for polygon, stripe in zip(obj.data.polygons, stripes):
        polygon.material_index = stripe
    sphere(path[0], 0.22, material("fbf7ef", 0.2))
    sphere(path[-1], 0.22, material("c1121f", 0.2))
    lights()
    camera(3.9, (0, 0, -0.45))
    shoot("cane")


SCENES = {
    "garland": garland,
    "red": lambda: ornament("red", "c1121f"),
    "green": lambda: ornament("green", "1b6b3a"),
    "hat": hat,
    "gifts": gifts,
    "tree": tree,
    "cane": cane,
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or SCENES:
        SCENES[name]()
