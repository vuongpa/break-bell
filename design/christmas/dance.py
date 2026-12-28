import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from render import GREENS, Needles, bauble, box, camera, cylinder, hat_parts, lights, material, reset, sphere, tube

FRAMES = 24
ANGRY_FRAMES = 8
OUT = Path(__file__).parent / "data" / "frames"


def group(build, location=(0, 0, 0), rotation=(0, 0, 0), scale=1.0, pivot=(0, 0, 0)):
    collection = bpy.context.collection
    before = set(collection.objects)
    build()
    created = [obj for obj in collection.objects if obj not in before and obj.parent is None]
    empty = bpy.data.objects.new("group", None)
    collection.objects.link(empty)
    pivot = Vector(pivot)
    for obj in created:
        obj.parent = empty
        obj.matrix_parent_inverse = Matrix.Translation(-pivot)
    empty.location = pivot + Vector(location)
    empty.rotation_euler = rotation
    empty.scale = (scale, scale, scale)


def limb(points, radius, mat):
    tube([tuple(point) for point in points], radius, mat)
    for point in points:
        sphere(tuple(point), radius, mat)


def arc(center, width, height, mat, thickness, start=0.0, end=math.pi):
    cx, cy, cz = center
    steps = [start + (end - start) * i / 16 for i in range(17)]
    tube([(cx + math.cos(a) * width, cy, cz + math.sin(a) * height) for a in steps], thickness, mat)


def ellipse_ring(center, rx, ry, mat, thickness):
    cx, cy, cz = center
    steps = [i / 64 * math.tau for i in range(65)]
    tube([(cx + math.cos(a) * rx, cy + math.sin(a) * ry, cz) for a in steps], thickness, mat)


def fur(center, rx, ry, count, size, mat):
    cx, cy, cz = center
    for index in range(count):
        a = index / count * math.tau
        sphere((cx + math.cos(a) * rx, cy + math.sin(a) * ry, cz + random.uniform(-0.03, 0.03)), size * random.uniform(0.85, 1.15), mat)


def open_eye(center, radius, look=(0.0, 0.0)):
    x, y, z = center
    sphere((x, y, z), radius, material("fdfdfd", 0.2))
    sphere((x + look[0] * radius * 0.4, y - radius * 0.75, z + look[1] * radius * 0.4), radius * 0.55, material("14161c", 0.1))
    sphere((x + look[0] * radius * 0.4 + radius * 0.18, y - radius * 1.25, z + look[1] * radius * 0.4 + radius * 0.2), radius * 0.14, material("ffffff", 0.3, glow=2.0))


def beat(t):
    swing = math.sin(math.tau * t * 2)
    return swing, abs(swing)


def mix(a, b, k):
    return Vector(a).lerp(Vector(b), k)


def tremble(t):
    return 0.045 if round(t * ANGRY_FRAMES) % 2 else -0.045


def stomp(t):
    return 0.24 * max(0.0, math.sin(math.tau * t * 2))


def brows(x, y, z, spread, mat, thickness):
    for side in (-1, 1):
        tube([(x + side * (spread + 0.17), y, z + 0.13), (x + side * (spread - 0.11), y, z - 0.05)], thickness, mat)


def anger_mark(position, t):
    mat = material("e0001b", 0.3, glow=0.6)
    size = 1.15 if round(t * ANGRY_FRAMES) % 4 < 2 else 0.85
    x, y, z = position
    for sx in (-1, 1):
        for sz in (-1, 1):
            points = [(0.09, 0.34), (0.11, 0.17), (0.17, 0.11), (0.34, 0.09)]
            tube([(x + sx * px * size, y, z + sz * pz * size) for px, pz in points], 0.05 * size, mat)


def santa(t, angry=False):
    random.seed(5)
    swing, bounce = (0.0, 0.0) if angry else beat(t)
    hx, hz = tremble(t) if angry else 0.25 * swing, 0.1 * bounce
    red = material("c1121f", 0.55)
    white = material("fbf7ef", 0.9)
    black = material("17181d", 0.25)
    skin = material("f0b48f", 0.6)
    gold = material("e7c873", 0.25, 1.0)
    glove = material("1b6b3a", 0.6)
    for side in (-1, 1):
        lift = stomp(t) if angry and side == 1 else 0.32 * max(0.0, -side * swing)
        foot = Vector((side * 0.55 + side * lift * 0.5, -0.05, 0.17 + lift))
        limb([(hx + side * 0.34, 0, 0.95 + hz), (foot.x, 0, foot.z + 0.2)], 0.21, red)
        sphere(tuple(foot), 0.27, black, (1.05, 1.35, 0.68))
        fur((foot.x, 0, foot.z + 0.22), 0.2, 0.2, 14, 0.09, white)
    squash = 1 + 0.05 * math.sin(math.tau * t * 4)
    belly = Vector((hx, 0, 1.5 + hz))
    sphere(tuple(belly), 0.95, red, (1.06 / squash, 0.88, 0.98 * squash))
    fur((hx, 0, belly.z - 0.74 * squash), 0.68, 0.58, 30, 0.14, white)
    ellipse_ring((hx, 0, belly.z - 0.25), 0.95 / squash, 0.8, black, 0.07)
    box((hx, -0.9, belly.z - 0.25), (0.38, 0.12, 0.3), gold)
    box((hx, -0.96, belly.z - 0.25), (0.2, 0.08, 0.14), black, 0.02)
    tube([(hx, -0.88 * math.sqrt(max(0.0, 1 - (dz / 0.94) ** 2)) - 0.01, belly.z + dz) for dz in [-0.08 + i * 0.09 for i in range(10)]], 0.085, white)

    k = 0.0 if angry else (swing + 1) / 2
    for side, amount in ((1, k), (-1, 0.0 if angry else 1 - k)):
        shoulder = Vector((hx + side * 0.72, 0, belly.z + 0.48))
        elbow = mix((hx + side * 1.35, -0.1, belly.z + 0.2), (hx + side * 1.15, -0.2, belly.z + 1.05), amount)
        hand = mix((hx + side * 0.98, -0.45, belly.z - 0.12), (hx + side * 1.45, -0.3, belly.z + 1.85), amount)
        limb([shoulder, elbow, hand], 0.2, red)
        fur((hand.x, hand.y, hand.z - 0.04), 0.17, 0.17, 12, 0.09, white)
        sphere((hand.x, hand.y, hand.z + 0.14), 0.22, glove)

    def head():
        sphere((hx, 0, 2.85 + hz), 0.55, material("e8756a", 0.6) if angry else skin)
        for side in (-1, 1):
            if angry:
                sphere((hx + side * 0.2, -0.54, 2.92 + hz), 0.07, black)
            else:
                arc((hx + side * 0.2, -0.54, 2.93 + hz), 0.1, 0.09, black, 0.028)
            sphere((hx + side * 0.34, -0.45, 2.76 + hz), 0.11, material("e8736b", 0.7), (1, 0.4, 0.7))
            sphere((hx + side * 0.53, 0, 2.86 + hz), 0.13, skin)
        for _ in range(230):
            u = random.uniform(-1, 1)
            v = random.random()
            x = u * 0.56 * (1 - v * 0.55)
            z = 2.66 - v * 0.62 - (1 - u * u) * 0.1 + abs(u) ** 3 * 0.25
            y = -0.34 - math.sqrt(max(0.0, 0.3 - x * x * 0.7)) * 0.55 + v * 0.05
            sphere((hx + x, y, z + hz), random.uniform(0.08, 0.13), white)
        opening = 0.09 + 0.07 * bounce
        if angry:
            brows(hx, -0.6, 3.05 + hz, 0.2, black, 0.055)
            arc((hx, -0.93, 2.42 + hz), 0.19, 0.12, material("6b0f14", 0.5), 0.045)
        else:
            sphere((hx, -0.78, 2.52 + hz), 0.16, material("6b0f14", 0.5), (1, 0.45, opening / 0.16))
        for side in (-1, 1):
            sphere((hx + side * 0.2, -0.76, 2.66 + hz), 0.2, white, (1.25, 0.55, 0.5))
        sphere((hx, -0.82, 2.76 + hz), 0.13, material("e8736b", 0.35))

        group(hat_parts, location=(hx, 0.02, 3.22 + hz), scale=0.54)

    group(head, rotation=(0, -0.17 * swing, 0), pivot=(hx, 0, 2.35 + hz))
    if angry:
        anger_mark((1.2, -0.7, 3.55), t)


def music_note(position, code, size):
    mat = material(code, 0.2, 0.5)
    x, y, z = position
    sphere((x, y, z), size, mat, (1.3, 0.6, 1.0))
    tube([(x + size * 1.1, y, z), (x + size * 1.1, y, z + size * 3.6)], size * 0.22, mat)
    tube([(x + size * 1.1, y, z + size * 3.6), (x + size * 2.2, y, z + size * 2.9), (x + size * 2.1, y, z + size * 2.0)], size * 0.24, mat)


def reindeer(t, angry=False):
    swing, bounce = (0.0, 0.0) if angry else beat(t)
    hx = tremble(t) if angry else 0.12 * swing
    brown = material("8a5530", 0.75)
    light = material("e2b98c", 0.8)
    dark = material("2a1a12", 0.35)
    antler = material("c99a5b", 0.6)
    red = material("c1121f", 0.2, 0.3)
    for side in (-1, 1):
        lift = stomp(t) if angry and side == 1 else 0.28 * max(0.0, -side * swing)
        hoof = Vector((side * 0.45 + side * lift * 0.4, -0.08, 0.14 + lift))
        limb([(hx + side * 0.3, 0, 1.0), (side * 0.5, -0.12 - lift * 0.4, 0.62 + lift * 0.6), hoof], 0.16, brown)
        sphere(tuple(hoof), 0.2, dark, (1.05, 1.25, 0.7))
    sphere((hx, 0, 1.45), 0.72, brown, (0.95, 0.85, 1.2))
    sphere((hx, -0.43, 1.36), 0.45, light, (0.9, 0.5, 1.25))
    sphere((hx + 0.05, 0.6, 1.15), 0.2, light)
    for side in (-1, 1):
        pump = 0.5 * side * swing
        hand = Vector((hx + side * 0.62, -0.68, 1.22) if angry else (hx + side * 1.12, -0.5, 1.75 + pump))
        elbow = (hx + side * 1.2, -0.2, 1.6) if angry else (hx + side * 1.05, -0.2, 1.45 + pump * 0.3)
        limb([(hx + side * 0.52, -0.1, 1.9), elbow, hand], 0.14, brown)
        sphere(tuple(hand), 0.18, dark)

    def head():
        sphere((hx, 0, 2.75), 0.64, brown, (1.02, 0.92, 0.98))
        sphere((hx, -0.45, 2.5), 0.44, light, (1.1, 0.8, 0.75))
        sphere((hx, -0.82, 2.66), 0.17, dark, (1.25, 0.9, 0.9))
        sphere((hx - 0.06, -0.97, 2.72), 0.035, material("ffffff", 0.3, glow=1.5))
        if angry:
            arc((hx, -0.87, 2.26), 0.2, 0.13, dark, 0.045)
        else:
            sphere((hx, -0.74, 2.33), 0.14, material("5a1015", 0.5), (1.2, 0.6, 0.4 + 0.5 * bounce))
            sphere((hx, -0.82, 2.28), 0.08, material("e8736b", 0.4), (1.1, 0.8, 0.7))
        for side in (-1, 1):
            if angry:
                x = hx + side * 0.25
                tube([(x + side * 0.13, -0.66, 3.05), (x - side * 0.1, -0.66, 2.94), (x + side * 0.13, -0.66, 2.83)], 0.045, dark)
            else:
                arc((hx + side * 0.25, -0.62, 2.92), 0.12, 0.1, dark, 0.035)
            sphere((hx + side * 0.66, 0.1, 3.08), 0.24, brown, (1.1, 0.45, 0.62))
            sphere((hx + side * 0.68, 0.0, 3.08), 0.15, light, (1.1, 0.4, 0.55))
            stem = [(hx + side * 0.3, 0.05, 3.3), (hx + side * 0.48, 0.05, 3.72), (hx + side * 0.85, 0.05, 4.0), (hx + side * 0.95, 0.05, 4.34)]
            limb(stem, 0.085, antler)
            limb([stem[1], (hx + side * 0.3, 0.05, 4.14)], 0.07, antler)
            limb([stem[2], (hx + side * 1.27, 0.05, 4.02)], 0.065, antler)
            cup = hx + side * 0.69
            cylinder((cup - side * 0.04, -0.05, 2.72), (cup + side * 0.22, -0.05, 2.72), 0.29, red)
            cylinder((cup - side * 0.12, -0.05, 2.72), (cup - side * 0.03, -0.05, 2.72), 0.32, dark)
        arc((hx, -0.05, 2.75), 0.82, 0.72, red, 0.075)
        dangle = 0.16 * math.sin(math.tau * t * 2 + 1)
        bauble((hx - 1.25 + dangle, 0.0, 3.62), 0.17, "d9a441")
        tube([(hx - 1.27, 0.05, 4.02), (hx - 1.25 + dangle, 0.0, 3.85)], 0.012, material("e7c873", 0.25, 1.0))

    group(head, rotation=(0.34 * bounce - 0.08, 0.12 * swing, 0), pivot=(hx, 0, 2.2))
    if angry:
        anger_mark((1.35, -0.7, 3.35), t)
        return
    for index, (side, code) in enumerate(((-1, "d9a441"), (1, "c1121f"), (1, "1b6b3a"))):
        phase = (t + index / 3) % 1
        size = 0.13 * math.sin(math.pi * min(0.98, phase + 0.02)) ** 0.4
        music_note((side * (1.45 + 0.2 * math.sin(phase * 7)) - 0.15, -0.2, 2.0 + phase * 1.9 + index * 0.12), code, size)


def snowman(t, angry=False):
    swing, bounce = (0.0, 0.0) if angry else beat(t)
    snow = material("f4f7fc", 0.85)
    coal = material("15161b", 0.35)
    wood = material("6b4423", 0.8)
    green = material("1b6b3a", 0.7)
    jumping = not angry and t >= 0.5
    phase = (t - 0.5) * 2 if jumping else 0.0
    height = 0.8 * math.sin(math.pi * phase)
    spin = math.tau * (phase * phase * (3 - 2 * phase))
    sphere((0.1 * swing, 0, 0.82), 0.86, snow, (1.02, 0.95, 0.95))
    mx = tremble(t) if angry else 0.26 * swing
    sphere((mx, 0, 1.92), 0.62, snow)
    for z in (2.1, 1.86, 1.62):
        sphere((mx, -0.6 if z == 1.86 else -0.57, z), 0.075, coal)
    ellipse_ring((mx, 0, 2.4), 0.4, 0.38, green, 0.13)
    tube([(mx + 0.22, -0.4, 2.38), (mx + 0.42 - 0.1 * swing, -0.6, 2.02), (mx + 0.46 - 0.22 * swing, -0.62, 1.66)], 0.12, green)

    k = (swing + 1) / 2
    for side, amount in ((1, k), (-1, 1 - k)):
        shoulder = Vector((mx + side * 0.55, 0, 2.05))
        hand = mix((mx + side * 1.5, -0.2, 1.75), (mx + side * 1.3, -0.2, 2.95), amount)
        if jumping:
            hand = mix(hand, (mx + side * 0.95, -0.25, 3.35), math.sin(math.pi * phase))
        elbow = shoulder.lerp(hand, 0.55) + Vector((side * 0.1, 0, -0.14))
        if angry:
            elbow, hand = Vector((mx + side * 1.25, -0.2, 1.9)), Vector((mx + side * 0.66, -0.55, 1.55))
        limb([shoulder, elbow, hand], 0.055, wood)
        direction = (hand - elbow).normalized()
        for turn in (-0.7, 0.0, 0.7):
            finger = direction.copy()
            finger.rotate(Matrix.Rotation(turn, 3, "Y"))
            limb([hand, hand + finger * 0.24], 0.035, wood)

    def head():
        sphere((mx, 0, 2.88), 0.5, snow)
        for side in (-1, 1):
            if jumping:
                open_eye((mx + side * 0.19, -0.44, 3.02), 0.12, (side * -0.4, 0.3))
            else:
                sphere((mx + side * 0.18, -0.46, 3.0), 0.075, coal)
        cylinder((mx, -0.45, 2.86), (mx + 0.05, -1.05, 2.82), 0.11, material("ef7d1a", 0.5), 0.005)
        if angry:
            brows(mx, -0.52, 3.12, 0.18, coal, 0.045)
            for index in range(7):
                a = math.pi * (0.2 + index * 0.1)
                sphere((mx + math.cos(a) * 0.26, -0.47, 2.47 + math.sin(a) * 0.2), 0.045, coal)
        elif jumping:
            sphere((mx, -0.45, 2.62), 0.11, coal, (0.9, 0.5, 1.15))
        else:
            for index in range(7):
                a = math.pi * (1.2 + index * 0.1)
                sphere((mx + math.cos(a) * 0.3, -0.45, 2.9 + math.sin(a) * 0.3), 0.04, coal)

        group(hat_parts, location=(mx, 0.02, 3.22), scale=0.46)

    group(head, location=(0, 0, height), rotation=(0, -0.2 * swing if not jumping else 0, spin), pivot=(mx, 0, 2.88))
    if angry:
        anger_mark((mx + 1.05, -0.6, 3.45), t)


def zigzag(start, end, amplitude, mat):
    start, end = Vector(start), Vector(end)
    side = (end - start).cross(Vector((0, 1, 0))).normalized()
    tube([tuple(start.lerp(end, i / 8) + side * amplitude * (1 if i % 2 else -1)) for i in range(9)], 0.028, mat)


def across(a, b, position, half, depth, mat):
    a, b = Vector(a), Vector(b)
    center = a.lerp(b, position)
    side = (b - a).cross(Vector((0, 1, 0))).normalized() * half
    front = Vector((0, -depth, 0))
    zigzag(center - side + front, center + side + front, 0.06, mat)


def gingerbread(t, angry=False):
    swing = 0.0 if angry else math.sin(math.tau * t * 2)
    snap = math.tanh(2.6 * swing) / math.tanh(2.6)
    front = 1 if math.cos(math.tau * t) >= 0 else -1
    dough = material("b86f2c", 0.65)
    icing = material("fdf8ee", 0.35)
    red = material("c1121f", 0.2)
    green = material("1b8a46", 0.2)
    hips = tremble(t) if angry else -0.36 * snap
    for side in (-1, 1):
        hip = Vector((hips + side * 0.3, 0, 1.1))
        foot = Vector((side * 0.62, 0, 0.27 + (stomp(t) if angry and side == 1 else 0.0)))
        limb([hip, foot], 0.27, dough)
        across(hip, foot, 0.74, 0.25, 0.28, icing)
    sphere((hips, 0, 1.6), 0.66, dough, (0.95, 0.52, 1.12))
    for z, mat in ((1.9, red), (1.58, green), (1.26, red)):
        sphere((hips, -0.36, z), 0.11, mat, (1, 0.7, 1))
    for side in (-1, 1):
        depth = side * front * 0.5
        shoulder = Vector((hips * 0.7 + side * 0.45, depth * 0.3, 2.0))
        hand = Vector((snap * 1.3 + side * 0.32, depth, 1.18 + 0.12 * abs(snap)))
        middle = shoulder.lerp(hand, 0.5) + Vector((0, depth * 0.4, 0))
        if angry:
            shoulder = Vector((hips + side * 0.45, -0.1, 2.0))
            middle = Vector((hips + side * 0.82, -0.45, 1.5))
            hand = Vector((hips - side * 0.28, -0.55 - 0.1 * side, 1.62))
        limb([shoulder, middle, hand], 0.2, dough)
        across(middle, hand, 0.66, 0.18, 0.21, icing)
    for side in (-1, 1):
        cylinder((hips * 0.6, -0.42, 2.18), (hips * 0.6 + side * 0.34, -0.42, 2.18), 0.03, red, 0.17)
    sphere((hips * 0.6, -0.45, 2.18), 0.085, red)

    def head():
        hx = hips * 0.6
        sphere((hx, 0, 2.92), 0.72, dough, (1.02, 0.55, 0.96))
        for side in (-1, 1):
            open_eye((hx + side * 0.24, -0.38, 3.05), 0.15, (snap, -0.2))
            if angry:
                sphere((hx + side * 0.24, -0.44, 3.14), 0.17, dough, (1.05, 0.75, 0.55))
            sphere((hx + side * 0.46, -0.31, 2.8), 0.1, material("e8736b", 0.6), (1, 0.4, 0.8))
        if angry:
            brows(hx, -0.56, 3.22, 0.24, icing, 0.055)
            arc((hx, -0.43, 2.56), 0.24, 0.16, icing, 0.045)
            return
        sphere((hx, -0.36, 2.68), 0.17, material("5a1015", 0.5), (1.25, 0.45, 0.8))
        arc((hx, -0.4, 2.72), 0.26, 0.2, icing, 0.03, math.pi, math.tau)
        arc((hx, -0.2, 3.3), 0.42, 0.2, icing, 0.035, 0.25, math.pi - 0.25)

    group(head, rotation=(0, 0.16 * snap, 0), pivot=(hips * 0.6, 0, 2.3))
    if angry:
        anger_mark((1.1, -0.7, 3.5), t)


def tree(t, angry=False):
    random.seed(11)
    swing, bounce = (0.0, 0.0) if angry else beat(t)
    crouch = 0.14 * bounce

    def bend(z):
        return (tremble(t) if angry else 0.0) + 0.55 * swing * max(0.0, (z - 1.0) / 3.4) ** 1.3

    def radius(z):
        return (1 - (z - 0.95) / 3.55) * 1.55 + 0.08

    brown = material("5b3a21", 0.85)
    shoe = material("c1121f", 0.2)
    white = material("fbf7ef", 0.8)
    for side in (-1, 1):
        lift = stomp(t) if angry and side == 1 else 0.34 * max(0.0, -side * swing)
        foot = Vector((side * 0.52 + side * lift * 0.6, -0.15, 0.17 + lift))
        limb([(side * 0.3 - 0.12 * swing, 0, 1.2 - crouch), (side * 0.55, -0.1, 0.68 + lift * 0.5), foot], 0.14, brown)
        sphere((foot.x + side * 0.06, foot.y - 0.08, foot.z), 0.27, shoe, (1.1, 1.3, 0.66))

    needles = Needles()
    for _ in range(620):
        amount = random.random() ** 1.3
        z = 1.05 + amount * 3.1
        angle = random.uniform(0, math.tau)
        out = Vector((math.cos(angle), math.sin(angle), 0))
        reach = radius(z) * random.uniform(0.5, 1.0)
        base = Vector((bend(z), 0, z - crouch)) + out * max(reach - 0.5, 0.02)
        needles.sprig(base, out + Vector((0, 0, random.uniform(-0.25, 0.3))), 0.55, 26, 0.23, random.choice(GREENS))
    needles.sprig(Vector((bend(4.1), 0, 4.05 - crouch)), Vector((bend(4.6) - bend(4.1), 0, 1)), 0.4, 30, 0.19, GREENS[1])
    needles.build()
    for level in range(5):
        z = 1.1 + level * 0.62
        sphere((bend(z), 0.05, z - crouch), radius(z) * 0.62, material("14532d", 0.8), (1, 0.9, 0.75))
    codes = ["c1121f", "d9a441", "e9e4d8"]
    for index, (z, angle) in enumerate(((1.3, -2.4), (1.42, -0.75), (1.75, -1.75), (3.05, -2.3), (3.35, -0.9), (3.8, -1.7), (1.2, -1.2))):
        reach = radius(z) * 1.02
        bauble((bend(z) + math.cos(angle) * reach, math.sin(angle) * reach, z - crouch), 0.15, codes[index % 3])

    face_z = 2.45 - crouch
    face_x = bend(2.45)
    front = -radius(2.45) - 0.02
    for side in (-1, 1):
        open_eye((face_x + side * 0.27, front, face_z + 0.14), 0.22, (swing, 0.3 * bounce - 0.3))
    if angry:
        brows(face_x, front - 0.3, face_z + 0.42, 0.27, material("8a5530", 0.7), 0.08)
        sphere((face_x, front + 0.02, face_z - 0.33), 0.34, material("e2b98c", 0.8), (1.25, 0.4, 0.75))
        arc((face_x, front - 0.2, face_z - 0.44), 0.27, 0.19, material("4a0d11", 0.5), 0.06)
    else:
        sphere((face_x, front - 0.02, face_z - 0.28), 0.22, material("4a0d11", 0.5), (1.3, 0.5, 0.55 + 0.5 * bounce))
        sphere((face_x, front - 0.12, face_z - 0.36), 0.12, material("e8736b", 0.4), (1.3, 0.6, 0.6))

    for side in (-1, 1):
        wave = 0.6 * side * swing
        shoulder = Vector((bend(2.0) + side * 0.95, -0.3, 2.0 - crouch))
        hand = Vector((bend(2.6) + side * 1.75, -0.45, 2.45 + wave - crouch))
        elbow = shoulder.lerp(hand, 0.5) + Vector((side * 0.1, 0, -0.2))
        if angry:
            elbow, hand = Vector((side * 1.85, -0.4, 1.95)), Vector((side * 1.15, -1.0, 1.45))
        limb([shoulder, elbow, hand], 0.09, brown)
        sphere(tuple(hand), 0.2, white)
        sphere((hand.x - side * 0.02, hand.y - 0.05, hand.z + 0.17), 0.09, white)

    points = []
    for index in range(10):
        angle = math.pi / 2 + index * math.pi / 5
        reach = 0.42 if index % 2 == 0 else 0.19
        points.append((math.cos(angle) * reach, math.sin(angle) * reach))

    def star():
        verts = [(x, -0.02, y) for x, y in points] + [(0, -0.18, 0), (0, 0.14, 0)]
        faces = []
        for index in range(10):
            following = (index + 1) % 10
            faces.append((index, following, 10))
            faces.append((following, index, 11))
        mesh = bpy.data.meshes.new("star")
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(material("f5c451", 0.2, 0.9, 0.35))
        bpy.context.collection.objects.link(bpy.data.objects.new("star", mesh))

    if angry:
        anger_mark((1.4, -0.9, 3.6), t)
    hop = 0.0 if angry else 0.3 * abs(math.sin(math.tau * t * 2 - 0.9))
    group(star, location=(bend(4.6), 0, 4.55 + hop - crouch), rotation=(0, 0.3 if angry else 0.45 * math.sin(math.tau * t * 2 - 0.6), 0))


DANCERS = {"santa": santa, "reindeer": reindeer, "snowman": snowman, "gingerbread": gingerbread, "tree": tree}


TALL = {"snowman": 5.9, "tree": 5.9}


def frame(name, index, angry):
    reset(360, 424, 24)
    DANCERS[name](index / (ANGRY_FRAMES if angry else FRAMES), angry)
    lights()
    view = TALL.get(name, 5.3)
    camera(view, (0, 0, view / 2 - 0.37), tilt=0.1)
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
