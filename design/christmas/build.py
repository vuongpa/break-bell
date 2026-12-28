import base64
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
WEB = ROOT.parent.parent / "server" / "bell" / "web"
THUMBS = ROOT / "data" / "thumbs"
FONTS = ROOT / "data" / "fonts"
FONT_SETS = {
    "noel": ["Mountains+of+Christmas:wght@700", "Berkshire+Swash", "Mali:wght@400;600;700"],
    "script": ["Great+Vibes", "Lora:wght@400;600;700"],
    "round": ["Lobster", "Nunito:wght@400;600;700"],
}
HAND_FONT = "Dancing+Script:wght@700"
BROWSER = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"}
SITE = WEB / "christmas"
SITE_IMAGES = ["garland", "tree", "gifts", "hat", "cane"]
SITE_THEME = ["common", "gift", "wander"]
SITE_FONT = "noel"
IMAGE_WIDTHS = {"garland": 1100, "tree": 520, "gifts": 520, "hat": 160, "red": 96, "green": 96, "cane": 160}


def webp(image, quality=82):
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=quality)
    return buffer.getvalue()


def data_url(content, kind="image/webp"):
    return f"data:{kind};base64," + base64.b64encode(content).decode()


def asset(name):
    image = Image.open(ROOT / "assets" / f"{name}.png").convert("RGBA")
    left, top, right, bottom = image.getbbox()
    if name == "garland":
        left, right = 0, image.width
    image = image.crop((left, top, right, bottom))
    width = IMAGE_WIDTHS[name]
    image.thumbnail((width, width * 3))
    return webp(image)


def download(url, name):
    path = FONTS / name
    if not path.exists():
        request = urllib.request.Request(url, headers=BROWSER)
        path.write_bytes(urllib.request.urlopen(request, timeout=30).read())
    return path.read_bytes()


def faces(spec, link):
    sheet = download(f"https://fonts.googleapis.com/css2?family={spec}&display=swap", f"{spec}.css").decode()
    output = []
    for subset, face in re.findall(r"/\* ([\w-]+) \*/\s*(@font-face \{.*?\})", sheet, re.S):
        if subset not in ("latin", "latin-ext", "vietnamese"):
            continue
        url = re.search(r"url\((.*?)\)", face).group(1)
        family = re.search(r"font-family: '(.*?)'", face).group(1).lower().replace(" ", "-")
        weight = re.search(r"font-weight: (\d+)", face).group(1)
        font = download(url, url.rsplit("/", 1)[1])
        output.append(face.replace(url, link(f"{family}-{weight}-{subset}.woff2", font)))
    return "\n".join(output)


def font_set(name, link):
    families = [faces(spec, link) for spec in [*FONT_SETS[name], HAND_FONT]]
    return "\n".join(families + [(ROOT / "fonts" / "common.css").read_text(), (ROOT / "fonts" / f"{name}.css").read_text()])


def thumb(video_id):
    path = THUMBS / f"{video_id}.jpg"
    if not path.exists():
        urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg", path)
    image = Image.open(path).convert("RGB")
    side = image.height
    offset = (image.width - side) // 2
    image = image.crop((offset, 0, offset + side, side)).resize((128, 128))
    return data_url(webp(image, 72))


def script(page):
    common = (WEB / "common.js").read_text()
    common = re.sub(r"^export ", "", common, flags=re.M)
    common = common.replace("return `https://i.ytimg.com/vi/${videoId}/mqdefault.jpg`;", "return window.THUMBS[videoId] ?? '';")
    body = (WEB / f"{page}.js").read_text()
    body = re.sub(r"^import .*\n", "", body, flags=re.M)
    return common + body


def page(name):
    html = (WEB / f"{name}.html").read_text()
    return {
        "body": re.search(r"<body>(.*)</body>", html, re.S).group(1),
        "css": (WEB / "base.css").read_text() + (WEB / f"{name}.css").read_text(),
        "script": script(name),
    }


def site_file(name, content):
    (SITE / name).write_bytes(content)
    return f"/christmas/{name}"


def export():
    SITE.mkdir(exist_ok=True)
    images = ";".join(f"--img-{name}:url({site_file(f'{name}.webp', asset(name))})" for name in SITE_IMAGES)
    themes = [(ROOT / "themes" / f"{name}.css").read_text() for name in SITE_THEME]
    font = font_set(SITE_FONT, site_file) + "\n" + faces("Bangers", site_file)
    css = "\n".join([f":root{{{images}}}", *themes, font])
    (SITE / "christmas.css").write_text(css)


def main():
    THUMBS.mkdir(parents=True, exist_ok=True)
    FONTS.mkdir(parents=True, exist_ok=True)
    board = json.loads((ROOT / "data" / "board.json").read_text())
    favourites = json.loads((ROOT / "data" / "favourites.json").read_text())
    songs = board["queue"] + board["recent"] + favourites["favourites"]
    bundle = {
        "data": {"board": board, "favourites": favourites},
        "pages": {name: page(name) for name in ("request", "favourites")},
        "fonts": {name: font_set(name, lambda _, font: data_url(font, "font/woff2")) for name in FONT_SETS},
        "themes": {path.stem: path.read_text() for path in (ROOT / "themes").glob("*.css")},
        "images": {name: data_url(asset(name)) for name in IMAGE_WIDTHS},
        "thumbs": {video_id: thumb(video_id) for video_id in {song["video_id"] for song in songs}},
    }
    encoded = json.dumps(bundle, ensure_ascii=False).replace("</", "<\\/")
    output = (ROOT / "src.html").read_text().replace("__BUNDLE__", encoded)
    (ROOT / "index.html").write_text(output)
    print(f"index.html {len(output.encode()) // 1024} KB")


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        export()
    else:
        main()
