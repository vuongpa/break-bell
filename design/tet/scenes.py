import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "christmas"))

import bpy
from mathutils import Matrix, Quaternion, Vector

from render import add_mesh, box, camera, cylinder, lights, material, reset, sphere, tube

OUT = ROOT / "assets"
FRONT = Vector((0, -1, 0))
FONT = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
MAI = ("ffc61a", "e8870c")
DAO = ("ff8aa6", "c81f5a")


def shoot(name):
    bpy.context.scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def instance(mesh, location, rotation, scale):
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rotation
    obj.scale = (scale, scale, scale)
    return obj


def petal_grid(angle, width, cup, notch):
    rows, cols = 9, 7
    verts, faces = [], []
    for row in range(rows):
        t = row / (rows - 1)
        half = width * max(math.sin(math.pi * min(t * 0.86 + 0.04, 1.0)), 0.05) ** 0.55
        for col in range(cols):
            s = col / (cols - 1) * 2 - 1
            u = t * (1 - notch * (1 - abs(s)) * t**6) * (1 - 0.14 * s * s * t**3)
            v = s * half
            z = cup * t * t + 0.07 * s * s
            verts.append((u * math.cos(angle) - v * math.sin(angle), u * math.sin(angle) + v * math.cos(angle), z))
    for row in range(rows - 1):
        for col in range(cols - 1):
            a = row * cols + col
            faces.append((a, a + cols, a + cols + 1, a + 1))
    return verts, faces


def flower_mesh(kind):
    name = f"flower-{kind[0]}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    petal = material(kind[0], 0.5, glow=0.16)
    verts, faces = [], []
    for index in range(5):
        points, quads = petal_grid(index / 5 * math.tau, 0.44, 0.26, 0.14)
        offset = len(verts)
        verts.extend((x, y, z + index * 0.004) for x, y, z in points)
        faces.extend(tuple(value + offset for value in quad) for quad in quads)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.materials.append(petal)
    return mesh


def blossom(center, radius, kind, facing=FRONT):
    center = Vector(center)
    normal = Vector(facing).normalized()
    rotation = normal.to_track_quat("Z", "Y")
    turn = random.uniform(0, math.tau)
    instance(flower_mesh(kind), center, rotation @ Quaternion((0, 0, 1), turn), radius)
    heart = material(kind[1], 0.4, glow=0.25)
    sphere(center + normal * radius * 0.1, radius * 0.17, heart)
    tip = material("ffe9a8", 0.4, glow=0.6)
    side = normal.orthogonal().normalized()
    for index in range(9):
        direction = side.copy()
        direction.rotate(Quaternion(normal, turn + index / 9 * math.tau))
        end = center + normal * radius * random.uniform(0.3, 0.42) + direction * radius * random.uniform(0.2, 0.34)
        cylinder(tuple(center + normal * radius * 0.1), tuple(end), radius * 0.014, heart)
        sphere(end, radius * 0.045, tip)


def bud(center, radius, kind):
    center = Vector(center)
    sphere(center, radius, material(kind[0], 0.45, glow=0.12), (0.85, 0.85, 1.1))
    sphere(center - Vector((0, 0, radius * 0.75)), radius * 0.62, material("5f7a2a", 0.6))


def leaf_mesh(code):
    name = f"leaf-{code}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    verts, faces = petal_grid(0, 0.24, 0.12, 0.0)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.materials.append(material(code, 0.5))
    return mesh


def leaf(base, direction, length, code="6f9b2d"):
    direction = Vector(direction).normalized()
    normal = (FRONT - direction * FRONT.dot(direction)).normalized()
    side = normal.cross(direction)
    rotation = Matrix((direction, side, normal)).transposed().to_quaternion()
    instance(leaf_mesh(code), Vector(base), rotation, length)


def wood(points, start, end, mat):
    for index, (a, b) in enumerate(zip(points, points[1:])):
        count = len(points) - 1
        first = start + (end - start) * index / count
        second = start + (end - start) * (index + 1) / count
        cylinder(tuple(a), tuple(b), first, mat, second)
        sphere(b, second, mat)


def wander(start, direction, length, steps, jitter, pull=Vector((0, 0, 0))):
    points = [Vector(start)]
    heading = Vector(direction).normalized()
    for _ in range(steps):
        heading = (heading + Vector((random.uniform(-1, 1), random.uniform(-0.35, 0.35), random.uniform(-1, 1))) * jitter + pull).normalized()
        points.append(points[-1] + heading * length / steps)
    return points


def twig(start, direction, length, radius, kind, flower, pull=Vector((0, 0, 0))):
    bark = material("4a2c1c", 0.85)
    points = wander(start, direction, length, 4, 0.38, pull)
    wood(points, radius, radius * 0.35, bark)
    for index, point in enumerate(points[1:], 1):
        jitter = Vector((random.uniform(-1, 1), 0, random.uniform(-1, 1))) * flower * 0.8
        facing = Vector((random.uniform(-0.6, 0.6), -1, random.uniform(-0.4, 0.6)))
        roll = random.random()
        if roll < 0.72 or index == len(points) - 1:
            blossom(point + jitter + Vector((0, -radius - 0.08, 0)), flower * random.uniform(0.7, 1.1), kind, facing)
        if random.random() < 0.7:
            bud(point - jitter * 1.2 + Vector((0, -radius, 0)), flower * random.uniform(0.2, 0.32), kind)
        if random.random() < 0.45:
            leaf(point, (random.uniform(-1, 1), -0.2, random.uniform(-0.6, 1)), flower * random.uniform(1.0, 1.5))
    return points


def spring_kind(x):
    return (MAI, DAO)[int((x + 7.6) % 15.2 / (15.2 / 6)) % 2]


def strip(name):
    reset(2000, 520, 64)
    random.seed(21)
    bark = material("4a2c1c", 0.85)
    path = [Vector((-7.6 + i * 15.2 / 30, 0.1, 1.62 + math.sin(i / 30 * math.tau * 3) * 0.14)) for i in range(31)]
    wood(path, 0.13, 0.13, bark)
    fixed = set(bpy.context.collection.objects)
    for index in range(26):
        x = -7.3 + index * 0.585 + random.uniform(-0.2, 0.2)
        base = Vector((x, random.uniform(-0.1, 0.1), 1.6))
        direction = (random.choice([-1, 1]) * random.uniform(0.4, 1.2), random.uniform(-0.3, 0.1), random.uniform(-1.0, -0.25))
        twig(base, direction, random.uniform(0.7, 2.0) if index % 3 else random.uniform(1.6, 2.4), 0.06, spring_kind(x), 0.25)
    for index in range(34):
        x = -7.6 + index * 0.46
        blossom((x + random.uniform(-0.15, 0.15), -0.3, random.uniform(1.25, 1.85)), random.uniform(0.2, 0.3), spring_kind(x), (random.uniform(-0.5, 0.5), -1, random.uniform(-0.3, 0.5)))
    for obj in set(bpy.context.collection.objects) - fixed:
        for shift in (-15.2, 15.2):
            twin = obj.copy()
            twin.location.x += shift
            bpy.context.collection.objects.link(twin)
    lights()
    camera(15.2, (0, 0, 0.0))
    shoot(name)


def corner(kind, name):
    reset(900, 760, 72)
    random.seed(8 if kind == DAO else 5)
    bark = material("3f2418", 0.85)
    trunk = [Vector(p) for p in ((-4.4, 0, 3.5), (-3.1, 0, 2.55), (-2.0, 0, 2.35), (-0.9, 0, 1.55), (0.3, 0, 1.6), (1.4, 0, 0.9), (2.6, 0, 1.15))]
    wood(trunk, 0.3, 0.05, bark)
    for base, direction, length in (
        (trunk[1], (0.2, -0.1, -1), 2.6),
        (trunk[2], (1, 0, 0.6), 1.9),
        (trunk[2], (0.1, -0.1, -1), 2.2),
        (trunk[3], (-0.3, 0, -1), 2.3),
        (trunk[3], (0.8, 0, 0.8), 1.5),
        (trunk[4], (0.3, -0.1, -1), 2.0),
        (trunk[4], (1, 0, 0.3), 1.6),
        (trunk[5], (0.5, -0.1, -0.9), 1.6),
        (trunk[5], (1, 0, 0.7), 1.4),
        (trunk[1], (1, -0.2, 0.3), 1.5),
        (trunk[6], (1, 0, -0.4), 0.9),
    ):
        twig(base, direction, length, 0.09, kind, 0.3)
    for point in trunk[1:]:
        blossom(point + Vector((random.uniform(-0.25, 0.25), -0.35, random.uniform(-0.2, 0.25))), 0.34, kind)
    lights()
    camera(8.2, (-0.35, 0, 0.45))
    shoot(name)


def lathe(profile, sides, mat, center=(0, 0, 0), ribs=0.0, rib_count=16, smooth=True):
    cx, cy, cz = center
    verts, faces = [], []
    for radius, z in profile:
        for side in range(sides):
            angle = side / sides * math.tau
            r = radius * (1 - ribs * (0.5 - 0.5 * math.cos(angle * rib_count)) ** 3)
            verts.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r, cz + z))
    for row in range(len(profile) - 1):
        for side in range(sides):
            a = row * sides + side
            b = row * sides + (side + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    return add_mesh("lathe", verts, faces, mat, smooth=smooth)


def ring(center, radius, thickness, mat):
    cx, cy, cz = center
    tube([(cx + math.cos(i / 48 * math.tau) * radius, cy + math.sin(i / 48 * math.tau) * radius, cz) for i in range(49)], thickness, mat)


def text(body, location, size, mat, extrude=0.02, tilt=0.0):
    curve = bpy.data.curves.new("text", "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = extrude
    curve.font = bpy.data.fonts.load(FONT, check_existing=True)
    curve.materials.append(mat)
    obj = bpy.data.objects.new("text", curve)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.pi / 2, tilt, 0)
    return obj


GOLD = ("f0c35a", 0.24, 1.0)


def tassel(top, length, mat):
    top = Vector(top)
    sphere(top, 0.09, material(*GOLD))
    for index in range(26):
        angle = index / 26 * math.tau
        end = top + Vector((math.cos(angle) * 0.16, math.sin(angle) * 0.16, -length * random.uniform(0.9, 1.05)))
        tube([tuple(top), tuple(top.lerp(end, 0.45) + Vector((math.cos(angle) * 0.04, 0, 0))), tuple(end)], 0.014, mat)


def lantern(center, radius, word=None):
    center = Vector(center)
    red = material("d4141f", 0.35, glow=0.22)
    gold = material(*GOLD)
    profile = [(radius * (0.42 + 0.58 * math.sin(math.pi * i / 20) ** 0.7), radius * 0.82 * (i / 10 - 1)) for i in range(21)]
    lathe(profile, 128, red, tuple(center), ribs=0.07, rib_count=14)
    for sign in (-1, 1):
        cylinder(tuple(center + Vector((0, 0, sign * radius * 0.78))), tuple(center + Vector((0, 0, sign * radius * 0.98))), radius * 0.45, gold)
    if word:
        text(word, tuple(center + Vector((0, -radius * 1.03, 0))), radius * 0.62, gold, 0.03)
    tassel(center - Vector((0, 0, radius * 1.05)), radius * 1.0, material("e8a21c", 0.6))


def lanterns():
    reset(2000, 520, 64)
    random.seed(2)
    cord = material("e7c873", 0.3, 1.0)

    def path(x):
        span = (x + 7.6) / 15.2 * 4 % 1
        return Vector((x, 0, 1.85 - math.sin(span * math.pi) * 0.45))

    tube([tuple(path(-7.8 + i * 0.1)) for i in range(157)], 0.03, cord)
    for x, radius, drop, word in (
        (-6.65, 0.48, 0.35, None),
        (-4.75, 0.58, 0.55, "Phúc"),
        (-2.85, 0.44, 0.3, None),
        (-0.95, 0.56, 0.6, "Lộc"),
        (0.95, 0.44, 0.3, None),
        (2.85, 0.58, 0.55, "Thọ"),
        (4.75, 0.46, 0.3, None),
        (6.65, 0.54, 0.45, "Tết"),
    ):
        top = path(x)
        center = top - Vector((0, 0.2, drop + radius * 0.6))
        tube([tuple(top), tuple(center + Vector((0, 0, radius)))], 0.015, cord)
        lantern(center, radius, word)
    for index in range(17):
        x = -7.6 + index * 0.95
        sphere(path(x) + Vector((0, -0.1, -0.04)), 0.075, material("ffd27a", glow=4.0))
    lights()
    camera(15.2, (0, 0, 0.0))
    shoot("lanterns")


def lantern_single():
    reset(420, 640, 96)
    random.seed(4)
    lantern((0, 0, 0), 1.0, "Lộc")
    tube([(0, 0, 0.95), (0, 0, 1.6)], 0.025, material(*GOLD))
    lights()
    camera(3.9, (0, 0, -0.35))
    shoot("lantern")


def firecrackers():
    reset(360, 760, 96)
    random.seed(9)
    red = material("cf101c", 0.4, glow=0.1)
    gold = material(*GOLD)
    tube([(0, 0, 2.6), (0, 0, -2.0)], 0.04, gold)
    for row in range(11):
        z = 1.9 - row * 0.34
        for side in (-1, 1):
            angle = side * (1.05 + random.uniform(-0.12, 0.12))
            end = Vector((math.sin(angle) * 0.78, random.uniform(-0.2, 0.2), z - math.cos(angle) * 0.62))
            start = Vector((0, 0, z))
            a, b = start.lerp(end, 0.22), end
            cylinder(tuple(a), tuple(b), 0.13, red)
            for t in (0.02, 0.98):
                cylinder(tuple(a.lerp(b, t - 0.02)), tuple(a.lerp(b, t + 0.02)), 0.145, gold)
            tube([tuple(start), tuple(a)], 0.018, gold)
    box((0, -0.05, 2.45), (0.62, 0.2, 0.62), material("cf101c", 0.4), 0.05)
    text("Phúc", (0, -0.18, 2.45), 0.24, gold)
    tassel((0, 0, -2.0), 0.8, red)
    lights()
    camera(6.0, (0, 0, -0.05))
    shoot("firecrackers")


def envelope(center, width, angle=0.0, depth=0.1):
    x, y, z = center
    height = width * 1.45
    red = material("cc0f1f", 0.45, glow=0.08)
    gold = material(*GOLD)
    holder = bpy.data.objects.new("envelope", None)
    bpy.context.collection.objects.link(holder)
    before = set(bpy.context.collection.objects)
    box((0, 0, 0), (width, depth, height), red, 0.03)
    flap = [(-width / 2, -depth / 2 - 0.005, height / 2), (width / 2, -depth / 2 - 0.005, height / 2), (0, -depth / 2 - 0.01, height * 0.16)]
    add_mesh("flap", flap, [(0, 1, 2)], material("a80a18", 0.4))
    tube([flap[0], flap[2], flap[1]], width * 0.014, gold)
    cylinder((0, -depth / 2, height * 0.14), (0, -depth / 2 - 0.05, height * 0.14), width * 0.19, gold)
    text("Lộc", (0, -depth / 2 - 0.08, height * 0.14), width * 0.17, red)
    for side in (-1, 1):
        sphere((side * width * 0.3, -depth / 2, -height * 0.3), width * 0.05, gold)
    text("Đinh Mùi", (0, -depth / 2 - 0.03, -height * 0.18), width * 0.17, gold)
    text("2027", (0, -depth / 2 - 0.03, -height * 0.34), width * 0.15, gold)
    for obj in set(bpy.context.collection.objects) - before:
        obj.parent = holder
    holder.location = (x, y, z + height / 2)
    holder.rotation_euler = (0, angle, 0)


def ingot(center, size):
    x, y, z = center
    gold = material("ffca3a", 0.2, 1.0, 0.06)
    rows, cols = 14, 48
    verts, faces = [], []
    for row in range(rows + 1):
        t = row / rows
        for col in range(cols):
            angle = col / cols * math.tau
            c = math.cos(angle)
            radius_x = size * (0.55 + 0.45 * t**0.7)
            radius_y = size * (0.3 + 0.2 * t)
            lift = size * 0.3 * abs(c) ** 3 * t**2
            verts.append((x + c * radius_x, y + math.sin(angle) * radius_y, z + size * 0.55 * t + lift))
    for row in range(rows):
        for col in range(cols):
            a = row * cols + col
            b = row * cols + (col + 1) % cols
            faces.append((a, b, b + cols, a + cols))
    faces.append(tuple(range(cols))[::-1])
    faces.append(tuple(rows * cols + col for col in range(cols)))
    add_mesh("ingot", verts, faces, gold, smooth=True)
    sphere((x, y, z + size * 0.55), size * 0.3, gold, (1.1, 0.95, 0.75))


def coin(center, radius, tilt=0.0):
    x, y, z = center
    gold = material("ffc93c", 0.25, 1.0)
    cylinder((x, y, z), (x + tilt * 0.05, y - 0.07, z), radius, gold)
    box((x, y - 0.085, z), (radius * 0.45, 0.02, radius * 0.45), material("9a6a10", 0.4, 0.8), 0.01)


def fortune():
    reset(720, 600, 96)
    random.seed(12)
    envelope((-0.75, 0.5, 0.0), 1.15, -0.28)
    envelope((0.2, 0.7, 0.1), 1.2, 0.06)
    envelope((1.1, 0.45, 0.0), 1.05, 0.34)
    ingot((-0.95, -0.55, 0.0), 0.62)
    ingot((0.95, -0.7, 0.0), 0.5)
    ingot((0.05, -0.35, 0.05), 0.55)
    for index in range(16):
        coin((random.uniform(-1.6, 1.6), random.uniform(-1.15, -0.8), random.uniform(0.08, 0.28)), 0.17, random.uniform(-1, 1))
    lights()
    camera(4.3, (0.05, 0, 0.95), tilt=0.3)
    shoot("fortune")


def pot(glaze, trim, name_word, radius=1.0):
    body = material(glaze, 0.15, 0.2)
    gold = material(*GOLD)
    profile = [(0.0, 0.0), (0.62, 0.0), (0.72, 0.1), (0.95, 0.55), (1.0, 0.9), (0.92, 1.25), (1.02, 1.38), (0.86, 1.4), (0.0, 1.36)]
    lathe([(r * radius, z * radius) for r, z in profile], 72, body, smooth=True)
    for r, z in ((0.79, 0.22), (1.0, 1.02), (0.99, 1.37)):
        ring((0, 0, z * radius), r * radius, 0.035, gold)
    box((0, -radius * 0.99, radius * 0.66), (0.62 * radius, 0.08, 0.62 * radius), material(trim, 0.4), 0.03)
    text(name_word, (0, -radius * 0.99 - 0.07, radius * 0.66), 0.27 * radius, gold)


def tree(kind, name, glaze, trim, word):
    reset(800, 1000, 64)
    random.seed(17 if kind == MAI else 29)
    pot(glaze, trim, word)
    bark = material("4a2c1c", 0.85)
    trunk = [Vector(p) for p in ((0, 0, 1.3), (-0.22, 0, 2.1), (0.2, 0, 2.9), (-0.08, 0, 3.7), (0.14, 0, 4.5), (0, 0, 5.3))]
    wood(trunk, 0.27, 0.05, bark)
    for height, side, length in ((1, -1, 2.3), (1, 1, 2.0), (2, -1, 1.9), (2, 1, 2.3), (3, -1, 1.8), (3, 1, 1.5), (4, -1, 1.1), (4, 1, 1.2)):
        limb = wander(trunk[height], (side, random.uniform(-0.3, 0.3), 0.55), length, 4, 0.22, Vector((0, 0, 0.1)))
        wood(limb, 0.11, 0.035, bark)
        for point in limb[1:]:
            for _ in range(2):
                twig(point, (side * random.uniform(-0.3, 1), random.uniform(-0.7, 0.2), random.uniform(-0.3, 1)), random.uniform(0.35, 0.75), 0.03, kind, 0.2)
    twig(trunk[-1], (0, -0.2, 1), 0.7, 0.04, kind, 0.22)
    for index, (x, z) in enumerate(((-1.35, 2.5), (1.55, 3.0), (-0.95, 3.75), (0.8, 4.2), (0.35, 2.25))):
        top = Vector((x, -0.75, z + 0.5))
        tube([tuple(top), (x, -0.8, z + 0.22)], 0.012, material(*GOLD))
        envelope((x, -0.8, z - 0.3), 0.36, random.uniform(-0.18, 0.18), 0.04)
    for index in range(14):
        blossom((random.uniform(-1.5, 1.5), random.uniform(-1.3, -0.9), 0.06), 0.14, kind, (0, -0.35, 1))
    lights()
    camera(6.6, (0, 0, 2.85), tilt=0.12)
    shoot(name)


def leafy(code, rough=0.55):
    return material(code, rough)


def banh_chung(center, size, angle):
    x, y, z = center
    height = size * 0.5
    box((x, y, z + height / 2), (size, size, height), leafy("3f6b22"), size * 0.09, angle)
    random.seed(int(size * 100))
    turn = Vector((math.cos(angle), math.sin(angle), 0))
    across = Vector((-math.sin(angle), math.cos(angle), 0))
    mid = Vector((x, y, z + height / 2))
    for index in range(46):
        offset = turn * random.uniform(-0.47, 0.47) * size
        half = across * random.uniform(0.2, 0.46) * size
        top = mid + Vector((0, 0, height / 2 + 0.004)) + offset
        tube([tuple(top - half), tuple(top + half)], size * 0.004, leafy(random.choice(["35601c", "527f2e", "2f5418"])))
    tie = material("e9dca0", 0.6)
    for axis, other in ((turn, across), (across, turn)):
        for offset in (-0.17, 0.17):
            base = mid + axis * offset * size
            reach = size * 0.515
            loop = [base - other * reach + Vector((0, 0, -height * 0.51)), base - other * reach + Vector((0, 0, height * 0.525)), base + other * reach + Vector((0, 0, height * 0.525)), base + other * reach + Vector((0, 0, -height * 0.51))]
            tube([tuple(point) for point in loop], size * 0.022, tie)


def banh_tet(center, radius, length, angle):
    center = Vector(center)
    axis = Vector((math.cos(angle), math.sin(angle), 0))
    a, b = center - axis * length / 2, center + axis * length / 2
    cylinder(tuple(a), tuple(b), radius, leafy("4c7a27"))
    for end in (a, b):
        sphere(end, radius * 0.98, leafy("3f6b22"), (0.45, 0.45, 1))
    tie = material("e9dca0", 0.6)
    side = Vector((-axis.y, axis.x, 0))
    for t in (0.16, 0.38, 0.62, 0.84):
        middle = a.lerp(b, t)
        tube([tuple(middle + side * math.cos(i / 40 * math.tau) * radius * 1.03 + Vector((0, 0, math.sin(i / 40 * math.tau) * radius * 1.03))) for i in range(41)], radius * 0.07, tie)


def banh():
    reset(760, 520, 96)
    banh_chung((-0.55, 0.3, 0.0), 1.7, 0.42)
    banh_chung((-0.6, 0.25, 0.86), 1.35, -0.2)
    banh_tet((0.95, -0.55, 0.42), 0.42, 1.9, 0.5)
    for index in range(7):
        random.seed(index)
        blossom((random.uniform(-1.7, 1.9), -1.35, 0.1), 0.2, DAO, (0, -0.4, 1))
    lights()
    camera(4.6, (0.1, 0, 0.7), tilt=0.45)
    shoot("banh")


def melon(center, radius, word):
    center = Vector(center)
    sides, rows = 120, 60
    verts, faces, colors = [], [], []
    for row in range(rows + 1):
        polar = row / rows * math.pi
        for side in range(sides):
            angle = side / sides * math.tau
            verts.append(center + Vector((math.sin(polar) * math.cos(angle), math.sin(polar) * math.sin(angle), math.cos(polar) * 0.95)) * radius)
    for row in range(rows):
        for side in range(sides):
            a = row * sides + side
            b = row * sides + (side + 1) % sides
            faces.append((a, a + sides, b + sides, b))
            wave = side / sides * 13 + 0.16 * math.sin(row * 0.9 + side // 9)
            colors.append(1 if wave % 1 < 0.38 else 0)
    obj = add_mesh("melon", verts, faces, material("2f7d32", 0.25), smooth=True)
    obj.data.materials.append(material("0f4a1f", 0.25))
    for polygon, color in zip(obj.data.polygons, colors):
        polygon.material_index = color
    label = center + Vector((0, -radius * 1.01, 0.02))
    diamond = box(tuple(label), (radius * 0.82, 0.04, radius * 0.82), material("d4141f", 0.45, glow=0.1), 0.01)
    diamond.rotation_euler = (0, math.pi / 4, 0)
    text(word, tuple(label + Vector((0, -0.08, 0))), radius * 0.34, material(*GOLD))
    cylinder(tuple(center + Vector((0, 0, radius * 0.92))), tuple(center + Vector((0.08, 0, radius * 1.1))), radius * 0.05, material("5f7a2a", 0.7))


def banana(base, angle, mat):
    points = []
    for index in range(9):
        t = index / 8
        points.append(Vector((base[0] + math.sin(angle) * t * 1.25, base[1] - 0.15 * math.sin(math.pi * t), base[2] + math.cos(angle) * t * 0.55 + t * t * 0.55)))
    for index, (a, b) in enumerate(zip(points, points[1:])):
        first = 0.17 * math.sin(math.pi * (index + 0.6) / 9.4) ** 0.5
        second = 0.17 * math.sin(math.pi * (index + 1.6) / 9.4) ** 0.5
        cylinder(tuple(a), tuple(b), first, mat, second)
        sphere(b, second, mat)
    sphere(points[-1], 0.07, material("5a4a1c", 0.7))


def fruit():
    reset(760, 600, 96)
    random.seed(6)
    melon((-1.15, 0.2, 0.95), 0.95, "Lộc")
    gold = material(*GOLD)
    lathe([(0.0, 0.0), (0.45, 0.0), (0.3, 0.3), (1.15, 0.45), (1.22, 0.56), (0.0, 0.52)], 64, gold, (0.85, -0.1, 0))
    green = material("9cb52c", 0.6)
    for angle in (-1.25, -0.62, 0.0, 0.62, 1.25):
        banana((0.85, 0.05, 0.65), angle, green)
    sphere((0.85, -0.2, 1.15), 0.52, material("c9d63f", 0.55), (1, 1, 1.05))
    cylinder((0.85, -0.2, 1.65), (0.9, -0.2, 1.82), 0.045, material("5b3a21", 0.8))
    leaf((0.9, -0.3, 1.74), (1, -0.1, 0.5), 0.5)
    orange = material("ff8c00", 0.45, glow=0.08)
    for x, y, z, r in ((0.18, -0.55, 0.82, 0.27), (1.5, -0.55, 0.82, 0.27), (0.58, -0.82, 0.78, 0.23), (1.12, -0.82, 0.78, 0.23), (0.86, -0.92, 0.74, 0.19)):
        sphere((x, y, z), r, orange)
        leaf((x, y - r * 0.5, z + r * 0.85), (random.uniform(-1, 1), -0.3, 0.6), r * 1.1, "3f6b22")
    sphere((1.75, -0.3, 0.9), 0.3, material("e0326b", 0.4), (0.9, 0.9, 1.15))
    for index in range(9):
        angle = index / 9 * math.tau
        leaf((1.75 + math.cos(angle) * 0.22, -0.3 + math.sin(angle) * 0.22, 0.92), (math.cos(angle) * 0.5, math.sin(angle) * 0.5, 1), 0.36, "8db33a")
    for index in range(6):
        blossom((random.uniform(-2.0, 2.1), -1.25, 0.08), 0.18, MAI, (0, -0.4, 1))
    lights()
    camera(4.6, (0.1, 0, 0.98), tilt=0.28)
    shoot("fruit")


def cluster(kind, name):
    reset(420, 360, 96)
    random.seed(13)
    leaf((-0.2, 0.1, -0.2), (-1, 0, -0.35), 1.2)
    leaf((0.2, 0.1, -0.1), (1, 0, 0.5), 1.1)
    blossom((-0.25, -0.2, -0.05), 0.85, kind)
    blossom((0.7, 0.0, 0.35), 0.55, kind, (0.4, -1, 0.3))
    bud((0.45, -0.1, -0.55), 0.2, kind)
    lights()
    camera(2.7, (0.12, 0, 0.02))
    shoot(name)


def pair(name):
    reset(420, 360, 96)
    random.seed(13)
    leaf((-0.2, 0.1, -0.2), (-1, 0, -0.35), 1.2)
    leaf((0.2, 0.1, -0.1), (1, 0, 0.5), 1.1)
    blossom((-0.3, -0.2, -0.05), 0.82, MAI)
    blossom((0.65, -0.25, 0.3), 0.66, DAO, (0.4, -1, 0.3))
    bud((0.45, -0.1, -0.55), 0.2, DAO)
    lights()
    camera(2.7, (0.12, 0, 0.02))
    shoot(name)


def single(kind, name):
    reset(200, 200, 96)
    random.seed(1)
    blossom((0, 0, 0), 1.0, kind)
    lights()
    camera(2.15, (0, 0, 0))
    shoot(name)


def petal(kind, name):
    reset(120, 120, 64)
    verts, faces = petal_grid(math.pi / 2, 0.46, 0.3, 0.14)
    add_mesh("petal", [(x, -z, y - 0.5) for x, y, z in verts], faces, material(kind, 0.5, glow=0.2), smooth=True)
    lights()
    camera(1.15, (0, 0, 0))
    shoot(name)


SCENES = {
    "petal-mai": lambda: petal(MAI[0], "petal-mai"),
    "petal-dao": lambda: petal(DAO[0], "petal-dao"),
    "petal-gold": lambda: petal("ffcf55", "petal-gold"),
    "spring-strip": lambda: strip("spring-strip"),
    "dao-corner": lambda: corner(DAO, "dao-corner"),
    "lanterns": lanterns,
    "lantern": lantern_single,
    "firecrackers": firecrackers,
    "fortune": fortune,
    "mai-tree": lambda: tree(MAI, "mai-tree", "1f4f9a", "c4121f", "Phúc"),
    "dao-tree": lambda: tree(DAO, "dao-tree", "f2ead8", "c4121f", "Lộc"),
    "banh": banh,
    "fruit": fruit,
    "mai": lambda: cluster(MAI, "mai"),
    "dao": lambda: cluster(DAO, "dao"),
    "maidao": lambda: pair("maidao"),
    "mai-one": lambda: single(MAI, "mai-one"),
    "dao-one": lambda: single(DAO, "dao-one"),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or SCENES:
        SCENES[name]()
