import math
import random
import sys
from pathlib import Path

from scenes import MAI, DAO, blossom, text

import dance as base
import bmesh
import bpy
from mathutils import Matrix, Vector

from dance import ANGRY_FRAMES, FRAMES, anger_mark, group, tremble
from render import add_bm, add_mesh, camera, linear, material, reset, sphere, tube

OUT = Path(__file__).parent / "data" / "frames"
SIZE = (540, 636)


def paint(code, rough=0.42, metal=0.0, coat=0.25, sheen=0.0, glow=0.0):
    name = f"paint-{code}-{rough}-{metal}-{coat}-{sheen}-{glow}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes["Principled BSDF"]
    color = tuple(linear(int(code[i : i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)
    node.inputs["Base Color"].default_value = color
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    node.inputs["Coat Weight"].default_value = coat
    node.inputs["Coat Roughness"].default_value = 0.2
    node.inputs["Sheen Weight"].default_value = sheen
    node.inputs["Emission Color"].default_value = color
    node.inputs["Emission Strength"].default_value = glow
    return mat


def gold():
    return paint("ffc445", 0.26, 1.0, 0.4)


def wool():
    return paint("fff4e2", 0.75, 0.0, 0.0, 0.6, 0.04)


def ball(center, radii, turn=None):
    cx = Vector(center)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    points = []
    for vert in bm.verts:
        point = Vector((vert.co.x * radii[0], vert.co.y * radii[1], vert.co.z * radii[2]))
        if turn:
            point = turn @ point
        points.append(cx + point)
    bm.free()
    return points


def capsule(a, b, first, second=None):
    second = first if second is None else second
    return ball(a, (first,) * 3) + ball(b, (second,) * 3)


def block(center, half, round_):
    x, y, z = center
    hx, hy, hz = (max(value - round_, 0.01) for value in half)
    return [point for sx in (-hx, hx) for sy in (-hy, hy) for sz in (-hz, hz) for point in ball((x + sx, y + sy, z + sz), (round_,) * 3)]


def soft(mat, *parts, voxel=0.035, smooth=8):
    bm = bmesh.new()
    for points in parts:
        verts = [bm.verts.new(point) for point in points]
        result = bmesh.ops.convex_hull(bm, input=verts)
        unused = {item for key in ("geom_interior", "geom_unused") for item in result[key] if isinstance(item, bmesh.types.BMVert)}
        bmesh.ops.delete(bm, geom=list(unused), context="VERTS")
    obj = add_bm("soft", bm, mat)
    remesh = obj.modifiers.new("remesh", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = voxel
    remesh.use_smooth_shade = True
    if smooth:
        modifier = obj.modifiers.new("smooth", "SMOOTH")
        modifier.factor = 0.5
        modifier.iterations = smooth
    return obj


def chain(mat, points, radii, voxel=0.025, smooth=5):
    return soft(mat, *[capsule(a, b, ra, rb) for a, b, ra, rb in zip(points, points[1:], radii, radii[1:])], voxel=voxel, smooth=smooth)


def fluff(mat, center, spread, size, count, seed):
    pick = random.Random(seed)
    parts = []
    for _ in range(count):
        offset = Vector((pick.uniform(-1, 1) * spread[0], pick.uniform(-1, 1) * spread[1], pick.uniform(-1, 1) * spread[2]))
        parts.append(ball(Vector(center) + offset, (size * pick.uniform(0.8, 1.2),) * 3))
    return soft(mat, *parts, voxel=0.03, smooth=2)


def on_ball(center, radii):
    center = Vector(center)

    def surface(dx, dz, lift=0.0):
        rest = max(0.03, 1 - (dx / radii[0]) ** 2 - (dz / radii[2]) ** 2)
        y = -radii[1] * math.sqrt(rest)
        normal = Vector((dx / radii[0] ** 2, y / radii[1] ** 2, dz / radii[2] ** 2)).normalized()
        return center + Vector((dx, y, dz)) + normal * lift

    return surface


def on_plane(center):
    center = Vector(center)

    def surface(dx, dz, lift=0.0):
        return center + Vector((dx, -lift, dz))

    return surface


def patch(surface, rows, mat, lift):
    verts, faces = [], []
    cols = len(rows[0])
    for row in rows:
        verts.extend(surface(dx, dz, lift) for dx, dz in row)
    for index in range(len(rows) - 1):
        for col in range(cols - 1):
            a = index * cols + col
            faces.append((a, a + cols, a + cols + 1, a + 1))
    add_mesh("patch", verts, faces, mat, smooth=True)


def oval(surface, x, z, rx, rz, mat, lift):
    rows = [
        [(x + math.cos(a) * rx * r, z + math.sin(a) * rz * r) for a in [i / 40 * math.tau for i in range(41)]]
        for r in [j / 8 for j in range(9)]
    ]
    patch(surface, rows, mat, lift)


def stroke(surface, points, thickness, mat, lift=0.03):
    path = [surface(dx, dz, lift) for dx, dz in points]
    tube([tuple(point) for point in path], thickness, mat)
    for point in (path[0], path[-1]):
        sphere(tuple(point), thickness, mat)


def curve(x, z, width, height, start=0.0, end=math.pi):
    return [(x + math.cos(a) * width, z + math.sin(a) * height) for a in [start + (end - start) * i / 20 for i in range(21)]]


def smile(surface, x, z, width, height, lift=0.02):
    def band(top, bottom):
        rows = []
        for j in range(9):
            row = []
            for i in range(33):
                u = i / 32 * 2 - 1
                edge = math.sqrt(max(0.0, 1 - u * u))
                high, low = top(u, edge), bottom(u, edge)
                row.append((x + u * width, z + high + (low - high) * j / 8))
            rows.append(row)
        return rows

    lip = lambda u, edge: 0.12 * height * u * u
    patch(surface, band(lip, lambda u, edge: lip(u, edge) - height * edge**0.8), paint("7a1020", 0.5, 0, 0), lift)
    patch(surface, band(lambda u, edge: -height * (0.55 + 0.45 * u * u) * edge**0.3, lambda u, edge: lip(u, edge) - height * edge**0.8), paint("ff7d8d", 0.45), lift + 0.012)


def eyes(surface, gap, z, rx, rz, angry, lift=0.02):
    ink = paint("23131a", 0.12, 0, 0.8)
    white = paint("ffffff", 0.3, 0, 0, 0, 1.4)
    for side in (-1, 1):
        x = side * gap
        if angry:
            oval(surface, x, z, rx * 0.72, rz * 0.62, ink, lift)
            stroke(surface, [(x + side * rx * 1.25, z + rz * 1.35), (x - side * rx * 0.85, z + rz * 0.72)], 0.055, ink, 0.05)
        else:
            oval(surface, x, z, rx, rz, ink, lift)
            oval(surface, x - rx * 0.3, z + rz * 0.34, rx * 0.36, rz * 0.3, white, lift + 0.014)
            oval(surface, x + rx * 0.32, z - rz * 0.38, rx * 0.16, rz * 0.14, white, lift + 0.014)


def happy_eyes(surface, gap, z, width, angry):
    ink = paint("23131a", 0.2)
    if angry:
        eyes(surface, gap, z, width * 0.85, width * 0.9, True)
        return
    for side in (-1, 1):
        stroke(surface, curve(side * gap, z - width * 0.35, width, width * 0.8), 0.052, ink)


def blush(surface, gap, z, rx=0.19, lift=0.012):
    for side in (-1, 1):
        oval(surface, side * gap, z, rx, rx * 0.56, paint("ff8f9a", 0.7, 0, 0, 0, 0.12), lift)


def pout(surface, x, z, width, lift=0.035):
    stroke(surface, curve(x, z - width * 0.5, width, width * 0.6), 0.042, paint("7a1020", 0.4), lift)


def pulse(t, angry):
    if angry:
        return 0.0, 0.0
    swing = math.sin(math.tau * t * 2)
    return swing, abs(swing)


def feet(t, angry, gap, hip, leg, shoe, width=0.24):
    swing, _ = pulse(t, angry)
    for side in (-1, 1):
        lift = 0.26 * max(0.0, math.sin(math.tau * t * 2)) if angry and side == 1 else 0.3 * max(0.0, -side * swing)
        foot = Vector((side * (gap + lift * 0.4), -0.08, 0.2 + lift))
        soft(leg, capsule((side * gap * 0.75, 0, hip), (foot.x, 0, foot.z + 0.12), width, width * 0.92))
        soft(shoe, ball((foot.x, foot.y - 0.06, foot.z), (width * 1.28, width * 1.55, width * 0.8)))


def arm_pose(t, angry, side, shoulder, rest):
    swing, _ = pulse(t, angry)
    shoulder = Vector(shoulder)
    if angry:
        elbow = shoulder + Vector((side * 0.55, -0.1, -0.34))
        hand = shoulder + Vector((side * 0.14, -0.5, -0.6))
    else:
        up = (side * swing + 1) / 2
        elbow = shoulder + Vector((side * 0.42, -0.12, -0.2 + 0.3 * up))
        hand = shoulder + Vector((side * (0.62 + 0.16 * up), -0.28, rest + 0.95 * up))
    return shoulder, elbow, hand


def tag(position, size, angle):
    center = Vector(position)
    turn = Matrix.Rotation(angle, 3, "Y")
    soft(paint("e3121f", 0.4, 0, 0.3, 0, 0.1), [turn @ (point - center) + center for point in block(tuple(center), (size * 0.34, 0.07, size * 0.48), 0.06)], voxel=0.02, smooth=3)
    seal = center + turn @ Vector((0, -0.09, size * 0.12))
    soft(gold(), ball(tuple(seal), (size * 0.17, 0.05, size * 0.17)), voxel=0.015, smooth=2)
    tube([tuple(center + turn @ Vector((sx * size * 0.3, -0.085, sz * size * 0.43))) for sx, sz in ((-1, 1), (0, 0.45), (1, 1))], 0.018, gold())


def goat(t, angry=False):
    swing, bounce = pulse(t, angry)
    hx = tremble(t) if angry else 0.16 * swing
    hz = 0.14 * bounce
    red = paint("e0151f", 0.38, 0, 0.3, 0.2)
    hoof = paint("8a5638", 0.35)
    pink = paint("ffb7a8", 0.55)
    horn = paint("f0b35a", 0.32, 0.15, 0.6)
    feet(t, angry, 0.34, 0.72 + hz, wool(), hoof)
    soft(red, capsule((hx, 0, 1.45 + hz), (hx * 0.6, 0, 0.9 + hz), 0.46, 0.68))
    tube([(hx * 0.6 + math.cos(a) * 0.66, math.sin(a) * 0.66, 0.6 + hz) for a in [i / 48 * math.tau for i in range(49)]], 0.05, gold())
    neck = (hx, 0, 1.68 + hz)
    tube([(neck[0] + math.cos(a) * 0.44, math.sin(a) * 0.42, neck[2]) for a in [i / 48 * math.tau for i in range(49)]], 0.085, gold())
    for x, z, lift in ((0.02, 1.48, 0.47), (0.18, 1.3, 0.55), (0.3, 1.1, 0.6), (0.33, 0.88, 0.62)):
        sphere((hx + x, -lift, z + hz), 0.062, gold())
    for side in (-1, 1):
        shoulder, elbow, hand = arm_pose(t, angry, side, (hx + side * 0.4, 0, 1.45 + hz), -0.42)
        chain(red, [shoulder, elbow, shoulder.lerp(hand, 0.88)], [0.2, 0.2, 0.25])
        soft(wool(), ball(tuple(hand), (0.21, 0.2, 0.2)))
        soft(hoof, ball((hand.x + side * 0.03, hand.y - 0.04, hand.z + 0.14), (0.12, 0.12, 0.1)))
        if side == 1 and not angry:
            tag((hand.x + 0.06, hand.y - 0.25, hand.z + 0.02), 0.62, 0.28)

    def head():
        center = Vector((hx, 0, 2.66 + hz))
        skin = paint("ffb9ad", 0.6) if angry else wool()
        soft(skin, ball(tuple(center), (1.12, 0.94, 0.98)), ball(tuple(center + Vector((0, -0.05, -0.28))), (1.18, 0.86, 0.72)))
        face = on_ball(tuple(center + Vector((0, -0.05, -0.1))), (1.16, 0.93, 0.96))
        fluff(wool(), center + Vector((0, -0.28, 0.92)), (0.42, 0.22, 0.12), 0.24, 16, 4)
        muzzle = center + Vector((0, -0.78, -0.4))
        soft(paint("ffdcc0", 0.6, 0, 0.1), ball(tuple(muzzle), (0.46, 0.3, 0.31)))
        snout = on_ball(tuple(muzzle), (0.46, 0.3, 0.31))
        oval(snout, 0, 0.12, 0.13, 0.085, paint("e8707a", 0.35, 0, 0.6), 0.02)
        stroke(snout, [(0, 0.06), (0, -0.03)], 0.022, paint("7a1020", 0.4), 0.02)
        if angry:
            pout(snout, 0, -0.08, 0.15)
        else:
            smile(snout, 0, -0.03, 0.19, 0.19 + 0.06 * bounce)
        eyes(face, 0.5, 0.06, 0.17, 0.22, angry, 0.035)
        blush(face, 0.77, -0.25, 0.2, 0.03)
        for side in (-1, 1):
            flap = 0.1 * side * swing
            root = center + Vector((side * 0.98, 0.05, 0.14))
            tip = center + Vector((side * 1.56, 0.0, -0.3 + flap))
            chain(skin, [root, root.lerp(tip, 0.55), tip], [0.2, 0.27, 0.11])
            chain(pink, [root.lerp(tip, 0.3) + Vector((0, -0.2, -0.01)), root.lerp(tip, 0.82) + Vector((0, -0.17, 0))], [0.1, 0.075], 0.018, 3)
            spine = [center + Vector((side * (0.5 + 0.56 * math.sin(a * 0.66)), 0.02, 0.86 + 0.44 * math.sin(a))) for a in [i / 14 * 3.9 for i in range(15)]]
            chain(horn, spine, [0.27 - i * 0.0145 for i in range(15)], 0.022, 9)
            for index, (a, b) in enumerate(zip(spine[3:12:3], spine[4:13:3])):
                axis = (b - a).normalized()
                across = axis.orthogonal().normalized()
                other = axis.cross(across)
                radius = 0.232 - index * 0.044
                tube([tuple(a + (across * math.cos(v) + other * math.sin(v)) * radius) for v in [i / 32 * math.tau for i in range(33)]], 0.02, paint("d28f3a", 0.35, 0.1))
        blossom(tuple(center + Vector((-0.62, -0.72, 0.7))), 0.27, MAI)

    group(head, rotation=(0, -0.14 * swing, 0), pivot=(hx, 0, 1.85 + hz))
    if angry:
        anger_mark((1.3, -0.9, 3.75), t)


def lion(t, angry=False):
    swing, bounce = pulse(t, angry)
    hx = tremble(t) if angry else 0.2 * swing
    hz = 0.18 * bounce
    red = paint("e0151f", 0.34, 0, 0.45)
    yellow = paint("ffc21f", 0.4, 0, 0.3)
    white = paint("fff6e6", 0.7, 0, 0, 0.6, 0.05)
    green = paint("19a06a", 0.35, 0, 0.45)
    feet(t, angry, 0.38, 0.75 + hz, yellow, red, 0.25)
    for side in (-1, 1):
        fluff(white, (side * 0.38, -0.02, 0.42 + (0.3 * max(0.0, -side * swing))), (0.2, 0.2, 0.03), 0.1, 22, 7)
    soft(red, capsule((hx, 0.05, 1.35 + hz), (hx * 0.6, 0.05, 0.9 + hz), 0.5, 0.64))
    for row, (z, radius) in enumerate(((0.86, 0.66), (1.14, 0.6))):
        for index in range(9):
            a = math.pi * (1.08 + index * 0.105)
            soft(yellow if (index + row) % 2 else green, ball((hx * 0.7 + math.cos(a) * radius, 0.05 + math.sin(a) * radius, z + hz), (0.13, 0.08, 0.13)), voxel=0.025, smooth=2)
    for side in (-1, 1):
        shoulder, elbow, hand = arm_pose(t, angry, side, (hx + side * 0.45, -0.05, 1.3 + hz), -0.45)
        chain(yellow, [shoulder, elbow, hand], [0.18, 0.18, 0.19])
        soft(white, ball(tuple(hand), (0.24, 0.23, 0.23)))

    def head():
        center = Vector((hx, 0, 2.62 + hz))
        fluff_colors = (yellow, white)
        for index in range(18):
            a = -0.35 + index / 17 * (math.pi + 0.7)
            point = center + Vector((math.cos(a) * 1.3, 0.22, math.sin(a) * 1.08))
            soft(fluff_colors[index % 2], ball(tuple(point), (0.27, 0.22, 0.27)), voxel=0.03, smooth=3)
        soft(red, ball(tuple(center), (1.28, 0.92, 1.05)), ball(tuple(center + Vector((0, -0.12, -0.32))), (1.32, 0.9, 0.72)))
        face = on_ball(tuple(center + Vector((0, -0.12, -0.16))), (1.3, 0.93, 1.0))
        if angry:
            stroke(face, curve(0, -0.74, 0.42, 0.14), 0.06, paint("5a0810", 0.4), 0.06)
        else:
            open_by = 0.34 + 0.14 * bounce
            smile(face, 0, -0.34, 0.66, open_by, 0.045)
            for index in range(7):
                u = (index - 3) / 3.7
                sphere(tuple(face(u * 0.66, -0.34 + 0.12 * open_by * u * u - 0.045, 0.085)), 0.075, paint("ffffff", 0.3, 0, 0.3, 0, 0.1))
        for side in (-1, 1):
            eye = center + Vector((side * 0.52, -0.82, 0.22))
            soft(gold(), ball(tuple(eye + Vector((0, 0.12, 0))), (0.45, 0.22, 0.45)))
            soft(paint("fffdf8", 0.2, 0, 0.6, 0, 0.12), ball(tuple(eye), (0.37, 0.3, 0.37)))
            lens = on_ball(tuple(eye), (0.37, 0.3, 0.37))
            look = 0.05 * swing
            size = 0.19 if angry else 0.24
            oval(lens, look, -0.02, size, size, paint("23131a", 0.1, 0, 0.8), 0.015)
            oval(lens, look - 0.08, 0.08, 0.075, 0.07, paint("ffffff", 0.3, 0, 0, 0, 1.5), 0.03)
            oval(lens, look + 0.08, -0.11, 0.035, 0.032, paint("ffffff", 0.3, 0, 0, 0, 1.5), 0.03)
            tilt = -0.2 if angry else 0.05 * bounce
            brow = [center + Vector((side * x, y, z)) for x, y, z in ((0.16, -1.02, 0.6 + tilt), (0.5, -1.05, 0.74 + tilt * 0.2), (0.88, -0.88, 0.68 - tilt * 0.3))]
            chain(white, brow, [0.13, 0.17, 0.08])
            ear = center + Vector((side * 1.22, 0.0, 0.66 + 0.08 * side * swing))
            chain(red, [center + Vector((side * 0.9, 0.05, 0.6)), ear], [0.24, 0.17])
            soft(white, ball(tuple(ear + Vector((side * 0.16, -0.05, 0.14))), (0.2, 0.2, 0.2)))
            fluff(white, center + Vector((side * 0.98, -0.52, -0.56)), (0.16, 0.08, 0.16), 0.15, 9, 3 + side)
        soft(green, ball(tuple(center + Vector((0, -1.02, -0.1))), (0.27, 0.2, 0.19)), capsule(tuple(center + Vector((-0.16, -1.02, -0.13))), tuple(center + Vector((0.16, -1.02, -0.13))), 0.14))
        mirror = center + Vector((0, -0.86, 0.72))
        soft(gold(), ball(tuple(mirror), (0.22, 0.1, 0.22)))
        soft(paint("dff3ff", 0.05, 1.0, 0.8), ball(tuple(mirror + Vector((0, -0.08, 0))), (0.13, 0.07, 0.13)), voxel=0.018)
        chain(gold(), [center + Vector((0, -0.2, 0.98)), center + Vector((0, -0.34, 1.34))], [0.17, 0.08])
        soft(red, ball(tuple(center + Vector((0, -0.37, 1.48))), (0.17, 0.17, 0.17)))
        if not angry:
            fluff(white, center + Vector((0, -0.62, -1.02 - 0.08 * bounce)), (0.55, 0.08, 0.05), 0.15, 20, 11)
        else:
            fluff(white, center + Vector((0, -0.62, -1.0)), (0.55, 0.08, 0.05), 0.15, 20, 11)

    group(head, rotation=(0.1 * bounce, 0.19 * swing, 0), pivot=(hx, 0, 1.75 + hz))
    if angry:
        anger_mark((1.4, -0.95, 3.95), t)


def ongdia(t, angry=False):
    swing, bounce = pulse(t, angry)
    hx = tremble(t) if angry else 0.17 * swing
    hz = 0.12 * bounce
    skin = paint("ffc39a", 0.45, 0, 0.2, 0.2, 0.03)
    shirt = paint("14905c", 0.45, 0, 0.2, 0.3)
    pant = paint("e0151f", 0.45)
    hair = paint("2a1a1c", 0.35)
    feet(t, angry, 0.4, 0.65 + hz, pant, paint("2a1a1c", 0.25, 0, 0.6), 0.25)
    belly = Vector((hx, 0, 1.18 + hz))
    soft(shirt, ball(tuple(belly), (0.82, 0.66, 0.7)), ball(tuple(belly + Vector((0, 0, 0.3))), (0.62, 0.52, 0.5)))
    paunch = belly + Vector((0.03 * swing, -0.34, -0.06))
    soft(skin, ball(tuple(paunch), (0.56, 0.42, 0.55)))
    oval(on_ball(tuple(paunch), (0.56, 0.42, 0.55)), 0, -0.12, 0.05, 0.06, paint("b86a48", 0.6), 0.012)
    for side in (-1, 1):
        chain(gold(), [belly + Vector((side * 0.3, -0.53, 0.56)), belly + Vector((side * 0.58, -0.5, 0.14)), belly + Vector((side * 0.5, -0.48, -0.4))], [0.045] * 3, 0.018, 2)
    tube([(hx + math.cos(a) * 0.72, math.sin(a) * 0.62, 0.7 + hz) for a in [i / 48 * math.tau for i in range(49)]], 0.11, gold())
    for side in (-1, 1):
        shoulder, elbow, hand = arm_pose(t, angry, side, (hx + side * 0.6, 0, 1.55 + hz), -0.38)
        chain(shirt, [shoulder, elbow, shoulder.lerp(hand, 0.85)], [0.23, 0.22, 0.22])
        soft(skin, ball(tuple(hand), (0.21, 0.2, 0.2)))
        if side == 1 and not angry:
            fan = hand + Vector((-0.02, -0.08, 0.72))
            straw = paint("f2cf86", 0.55, 0, 0.1)
            soft(straw, ball(tuple(fan), (0.55, 0.09, 0.57)), capsule(tuple(fan + Vector((0, 0, -0.42))), tuple(fan + Vector((0, 0, -0.56))), 0.12))
            leafface = on_ball(tuple(fan), (0.55, 0.09, 0.57))
            vein = paint("b9873f", 0.6)
            for spoke in range(-3, 4):
                stroke(leafface, [(0, -0.42), (spoke * 0.07, -0.1), (spoke * 0.13, 0.34 - abs(spoke) * 0.04)], 0.016, vein, 0.012)
            chain(paint("9a632f", 0.5), [hand, fan + Vector((0, -0.04, -0.46))], [0.065, 0.06], 0.018, 2)

    def head():
        center = Vector((hx, 0, 2.66 + hz))
        tone = paint("ff8d78", 0.5) if angry else skin
        soft(tone, ball(tuple(center), (1.06, 0.92, 0.96)), ball(tuple(center + Vector((0, -0.06, -0.28))), (1.12, 0.86, 0.7)))
        face = on_ball(tuple(center + Vector((0, -0.06, -0.1))), (1.1, 0.92, 0.94))
        for side in (-1, 1):
            soft(tone, ball(tuple(center + Vector((side * 1.12, 0.02, -0.12))), (0.2, 0.18, 0.3)))
            soft(paint("ff9d86", 0.6), ball(tuple(center + Vector((side * 1.17, -0.14, -0.12))), (0.08, 0.05, 0.15)), voxel=0.018)
            fluff(hair, center + Vector((side * 0.98, 0.08, 0.28)), (0.07, 0.2, 0.22), 0.17, 12, 5 + side)
        soft(hair, ball(tuple(center + Vector((0, -0.04, 1.14))), (0.2, 0.2, 0.19)))
        band = [(center.x + math.cos(a) * 0.78, center.y + math.sin(a) * 0.68 - 0.04, center.z + 0.7) for a in [i / 64 * math.tau for i in range(65)]]
        tube(band, 0.14, pant)
        sphere((center.x, center.y - 0.84, center.z + 0.7), 0.11, gold())
        happy_eyes(face, 0.45, 0.07, 0.2, angry)
        for side in (-1, 1):
            if not angry:
                stroke(face, curve(side * 0.45, 0.25, 0.22, 0.12, math.pi * 0.2, math.pi * 0.8), 0.04, hair)
        soft(tone, ball(tuple(face(0, -0.15, 0.04)), (0.19, 0.15, 0.14)))
        if angry:
            pout(face, 0, -0.38, 0.22)
        else:
            smile(face, 0, -0.33, 0.46, 0.36 + 0.08 * bounce, 0.03)
            patch(face, [[(u * 0.4, -0.34 + 0.043 * u * u - d) for u in [i / 16 - 1 for i in range(33)]] for d in (0.0, 0.03, 0.085)], paint("ffffff", 0.3, 0, 0.3, 0, 0.1), 0.055)
        blush(face, 0.72, -0.22, 0.21, 0.025)

    group(head, rotation=(0, -0.15 * swing, 0), pivot=(hx, 0, 1.85 + hz))
    if angry:
        anger_mark((1.3, -0.9, 3.75), t)


def chung(t, angry=False):
    swing, bounce = pulse(t, angry)
    hx = tremble(t) if angry else 0.16 * swing
    hz = 0.24 * bounce
    green = paint("e0574a", 0.5) if angry else paint("4f9d2f", 0.5, 0, 0.2, 0.3, 0.03)
    limb_green = paint("6db83c", 0.45)
    straw = paint("ffe9a6", 0.5, 0, 0.1)
    feet(t, angry, 0.5, 0.95 + hz, limb_green, paint("e0151f", 0.3, 0, 0.5), 0.29)
    z = 2.18 + hz
    for side in (-1, 1):
        shoulder, elbow, hand = arm_pose(t, angry, side, (hx + side * 1.1, 0, z - 0.2), -0.42)
        chain(limb_green, [shoulder, elbow, hand], [0.26, 0.23, 0.22])
        soft(wool(), ball(tuple(hand), (0.3, 0.28, 0.28)))

    def body():
        soft(green, block((hx, 0, z), (1.25, 0.6, 1.22), 0.42))
        for side in (-1, 1):
            for offset in (0.82, 1.0):
                soft(straw, block((hx + side * offset, 0, z), (0.055, 0.63, 1.23), 0.05), voxel=0.022, smooth=2)
                soft(straw, block((hx, 0, z + side * offset * 0.98), (1.27, 0.63, 0.055), 0.05), voxel=0.022, smooth=2)
        face = on_plane((hx, -0.6, z))
        vein = paint("3d8423", 0.5)
        if not angry:
            for x, high in ((-0.62, 0.62), (0.62, -0.62), (0.56, 0.6), (-0.56, -0.64)):
                stroke(face, [(x - 0.14, high - 0.14), (x + 0.14, high + 0.14)], 0.018, vein, 0.0)
        eyes(face, 0.34, 0.14, 0.17, 0.22, angry)
        blush(face, 0.54, -0.18, 0.18)
        if angry:
            pout(face, 0, -0.26, 0.2)
        else:
            smile(face, 0, -0.2, 0.27, 0.27 + 0.08 * bounce)
        blossom((hx + 0.86, -0.82, z + 1.02), 0.38, DAO)
        blossom((hx + 0.44, -0.8, z + 1.2), 0.22, DAO)

    group(body, rotation=(0, 0.15 * swing, 0), pivot=(hx, 0, z - 1.1))
    if angry:
        anger_mark((1.5, -0.9, 3.8), t)


def lixi(t, angry=False):
    swing, bounce = pulse(t, angry)
    jumping = not angry and t >= 0.5
    phase = (t - 0.5) * 2 if jumping else 0.0
    height = 0.45 * math.sin(math.pi * phase)
    spin = math.tau * (phase * phase * (3 - 2 * phase))
    hx = tremble(t) if angry else (0.0 if jumping else 0.16 * swing)
    red = paint("a80d18", 0.45) if angry else paint("e8121f", 0.36, 0, 0.45, 0, 0.06)
    feet(t if not jumping else 0.0, angry, 0.4, 0.95 + height, gold(), gold(), 0.28)
    z = 2.22 + height
    for side in (-1, 1):
        shoulder, elbow, hand = arm_pose(t if not jumping else 0.125 * side % 1, angry, side, (hx + side * 0.86, 0, z - 0.3), -0.4)
        chain(red, [shoulder, elbow, hand], [0.25, 0.22, 0.21])
        soft(wool(), ball(tuple(hand), (0.3, 0.28, 0.28)))

    def body():
        soft(red, block((hx, 0, z), (0.98, 0.36, 1.34), 0.26))
        face = on_plane((hx, -0.36, z))
        border = [(x, y) for x, y in curve(0, 0, 1, 1, 0, math.tau)]
        frame_path = []
        for x, y in border:
            frame_path.append((math.copysign(min(abs(x) * 1.3, 1) * 0.83, x), math.copysign(min(abs(y) * 1.3, 1) * 1.18, y)))
        stroke(face, frame_path + [frame_path[0]], 0.028, gold(), 0.01)
        stroke(face, [(-0.83, 1.16), (-0.42, 0.82), (0, 0.66), (0.42, 0.82), (0.83, 1.16)], 0.045, gold(), 0.02)
        soft(gold(), ball((hx, -0.38, z + 0.66), (0.31, 0.1, 0.31)))
        text("Lộc", (hx, -0.51, z + 0.66), 0.25, paint("c00e1a", 0.3))
        eyes(face, 0.33, 0.02, 0.16, 0.21, angry)
        blush(face, 0.54, -0.28, 0.17)
        if angry:
            pout(face, 0, -0.34, 0.2)
        else:
            smile(face, 0, -0.3, 0.25, 0.26 + 0.08 * bounce)
        text("Tết", (hx, -0.4, z - 0.9), 0.38, gold())

    group(body, rotation=(0, 0.15 * swing if not jumping else 0, spin), pivot=(hx, 0, z))
    if angry:
        anger_mark((1.35, -0.8, 3.85), t)


DANCERS = {"goat": goat, "lion": lion, "ongdia": ongdia, "chung": chung, "lixi": lixi}


def studio():
    world = bpy.context.scene.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value = (1.0, 0.88, 0.8, 1)
    world.inputs["Strength"].default_value = 0.5
    for direction, energy, color, angle in (
        ((-0.55, -0.75, 0.65), 2.5, (1.0, 0.93, 0.83), 1.2),
        ((0.85, -0.55, 0.1), 0.65, (0.82, 0.88, 1.0), 1.6),
        ((0.55, 0.75, 0.55), 3.4, (1.0, 0.72, 0.45), 0.4),
        ((-0.75, 0.6, 0.3), 1.8, (1.0, 0.9, 0.75), 0.4),
    ):
        data = bpy.data.lights.new("sun", "SUN")
        data.energy = energy
        data.color = color
        data.angle = angle
        obj = bpy.data.objects.new("sun", data)
        bpy.context.collection.objects.link(obj)
        obj.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


def frame(name, index, angry):
    reset(*SIZE, 40)
    DANCERS[name](index / (ANGRY_FRAMES if angry else FRAMES), angry)
    studio()
    view = 5.85 if name == "chung" else 5.4
    camera(view, (0, 0, view / 2 - 0.3), tilt=0.1)
    folder = OUT / (f"{name}-angry" if angry else name)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(folder / f"{index:02d}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    angry = "angry" in sys.argv
    names = [value for value in sys.argv[1:] if value in DANCERS] or list(DANCERS)
    indexes = [int(value) for value in sys.argv[1:] if value.isdigit()] or range(ANGRY_FRAMES if angry else FRAMES)
    for name in names:
        for index in indexes:
            frame(name, index, angry)
