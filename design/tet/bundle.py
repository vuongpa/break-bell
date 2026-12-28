import base64
import io
import json
import random
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
CHRISTMAS = ROOT.parent / "christmas"
sys.path.insert(0, str(CHRISTMAS))

import animate
import build as noel

noel.THUMBS = ROOT / "data" / "thumbs"
noel.FONTS = ROOT / "data" / "fonts"

NOW = "2027-02-02T09:31:00+07:00"
DANCERS = ["goat", "lion", "ongdia", "chung", "lixi"]
FONT_SETS = {
    "thuphap": ["Charm:wght@700", "Playfair+Display:wght@800", "Lora:wght@400;600;700"],
    "photet": ["Pattaya", "Nunito:wght@400;600;700"],
    "keotet": ["Lobster", "Paytone+One", "Mali:wght@400;600;700"],
}
IMAGE_WIDTHS = {
    "spring-strip": 1100,
    "lanterns": 1100,
    "dao-corner": 640,
    "mai-tree": 520,
    "dao-tree": 520,
    "fruit": 520,
    "banh": 520,
    "fortune": 520,
    "firecrackers": 200,
    "maidao": 120,
    "dao": 120,
    "lantern": 100,
}
WEB = ROOT.parent.parent / "server" / "bell" / "web"
SITE = WEB / "tet"
SITE_FONT = "thuphap"
SITE_THEME = "mai"
SITE_IMAGES = ("mai-tree", "dao-tree", "maidao", "spring-strip", "fruit", "firecrackers")


def asset(name):
    image = Image.open(ROOT / "assets" / f"{name}.png").convert("RGBA")
    left, top, right, bottom = image.getbbox()
    if name in ("spring-strip", "lanterns"):
        left, right, top = 0, image.width, 0
    if name == "dao-corner":
        left, top = 0, 0
    image = image.crop((left, top, right, bottom))
    image.thumbnail((IMAGE_WIDTHS[name], IMAGE_WIDTHS[name] * 3))
    return noel.webp(image)


def petals(name):
    random.seed(sum(map(ord, name)))
    tile = Image.new("RGBA", (720, 720), (0, 0, 0, 0))
    kinds = ["mai", "dao"] if name == "maidao" else [name]
    sources = [Image.open(ROOT / "assets" / f"petal-{kind}.png").convert("RGBA") for kind in kinds]
    sources = [source.crop(source.getbbox()) for source in sources]
    for index in range(9):
        size = random.randint(17, 27)
        piece = sources[index % len(sources)].resize((size, max(9, int(size * random.uniform(0.6, 1.1))))).rotate(random.uniform(0, 360), Image.BICUBIC, expand=True)
        x = (index % 3) * 240 + random.randint(0, 200)
        y = (index // 3) * 240 + random.randint(0, 200)
        tile.alpha_composite(piece, (min(x, 680), min(y, 680)))
    return noel.webp(tile)


def dance_bytes(name):
    frames = [animate.shadowed(path).resize(animate.SITE_SIZE, Image.LANCZOS) for path in sorted((ROOT / "data" / "frames" / name).glob("*.png"))]
    buffer = io.BytesIO()
    frames[0].save(buffer, "WEBP", save_all=True, append_images=frames[1:], duration=animate.DURATION, loop=0, quality=80, method=4)
    return buffer.getvalue()


def dance(name):
    return noel.data_url(dance_bytes(name))


def font_set(name):
    def link(_, font):
        return noel.data_url(font, "font/woff2")

    families = [noel.faces(spec, link) for spec in [*FONT_SETS[name], noel.HAND_FONT, "Bangers"]]
    return "\n".join(families + [(CHRISTMAS / "fonts" / "common.css").read_text(), (ROOT / "fonts" / f"{name}.css").read_text()])


def wander():
    source = (noel.SITE / "wander.js").read_text()
    source = re.sub(r"^import .*\n", "", source, flags=re.M)
    source = re.sub(r"const DANCERS = \[.*?\];", f"const DANCERS = {json.dumps(DANCERS)};", source)
    source = source.replace("`/christmas/dance-${name}.webp`", "window.parent.BUNDLE.dancers[name]")
    source = source.replace("`/christmas/dance-${name}-angry.webp`", "window.parent.BUNDLE.dancers[`${name}-angry`]")
    return "{" + source + "}"


def wander_css():
    bubble = noel.data_url((noel.SITE / "shout.svg").read_bytes(), "image/svg+xml")
    return (CHRISTMAS / "themes" / "wander.css").read_text().replace("/christmas/shout.svg", bubble)


def shifted(payload):
    board = payload["board"]
    start = date.fromisoformat(board["next_break"]["starts_at"][:10])
    delta = datetime.fromisoformat(NOW).date() - start

    def move(match):
        return (date.fromisoformat(match.group()) + timedelta(days=delta.days)).isoformat()

    moved = json.loads(re.sub(r"20\d\d-\d\d-\d\d", move, json.dumps(payload, ensure_ascii=False)))
    moved["board"]["now"] = NOW
    moved["board"]["on_now"] = None
    return moved


def main():
    noel.THUMBS.mkdir(parents=True, exist_ok=True)
    noel.FONTS.mkdir(parents=True, exist_ok=True)
    data = shifted({name: json.loads((ROOT / "data" / f"{name}.json").read_text()) for name in ("board", "favourites")})
    songs = data["board"]["queue"] + data["board"]["recent"] + data["favourites"]["favourites"]
    themes = {path.stem: path.read_text() for path in (ROOT / "themes").glob("*.css")}
    themes["common"] += "\n" + wander_css()
    images = {name: noel.data_url(asset(name)) for name in IMAGE_WIDTHS}
    images |= {f"petals-{name}": noel.data_url(petals(name)) for name in ("maidao", "dao", "gold")}
    bundle = {
        "data": data,
        "pages": {name: noel.page(name) for name in ("request", "favourites")},
        "fonts": {name: font_set(name) for name in FONT_SETS},
        "themes": themes,
        "images": images,
        "dancers": {key: dance(key) for name in DANCERS for key in (name, f"{name}-angry")},
        "wander": wander(),
        "thumbs": {video_id: noel.thumb(video_id) for video_id in {song["video_id"] for song in songs}},
    }
    encoded = json.dumps(bundle, ensure_ascii=False).replace("</", "<\\/")
    output = (ROOT / "src.html").read_text().replace("__BUNDLE__", encoded)
    (ROOT / "index.html").write_text(output)
    print(f"index.html {len(output.encode()) // 1024} KB")


def site_file(name, content):
    (SITE / name).write_bytes(content)
    return f"/tet/{name}"


def export_font():
    families = [noel.faces(spec, site_file) for spec in [*FONT_SETS[SITE_FONT], noel.HAND_FONT, "Bangers"]]
    return "\n".join(families + [(CHRISTMAS / "fonts" / "common.css").read_text(), (ROOT / "fonts" / f"{SITE_FONT}.css").read_text()])


def export_wander():
    source = (noel.SITE / "wander.js").read_text()
    source = re.sub(r"const DANCERS = \[.*?\];", f"const DANCERS = {json.dumps(DANCERS)};", source)
    source = source.replace("/christmas/dance-", "/tet/dance-")
    (SITE / "wander.js").write_text(source)


def export():
    SITE.mkdir(exist_ok=True)
    images = ";".join(f"--img-{name}:url({site_file(f'{name}.webp', asset(name))})" for name in SITE_IMAGES)
    images += f";--img-petals-maidao:url({site_file('petals-maidao.webp', petals('maidao'))})"
    themes = [(ROOT / "themes" / f"{name}.css").read_text() for name in ("common", SITE_THEME)]
    wander = (CHRISTMAS / "themes" / "wander.css").read_text().replace("/christmas/shout.svg", "/tet/shout.svg")
    css = "\n".join([f":root{{{images}}}", *themes, wander, export_font()])
    (SITE / "tet.css").write_text(css)
    site_file("shout.svg", (noel.SITE / "shout.svg").read_bytes())
    export_wander()
    for name in DANCERS:
        for variant in (name, f"{name}-angry"):
            site_file(f"dance-{variant}.webp", dance_bytes(variant))


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        export()
    else:
        main()
