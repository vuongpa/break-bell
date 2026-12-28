import base64
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).parent
FRAMES = ROOT / "data" / "frames"
OUT = ROOT / "gifs"
SITE = ROOT.parent.parent / "server" / "bell" / "web" / "christmas"
SITE_SIZE = (260, 306)
DURATION = 70
TITLES = {
    "santa": "Ông già Noel nhảy disco",
    "reindeer": "Tuần lộc đeo tai nghe quẩy",
    "snowman": "Người tuyết bay đầu",
    "gingerbread": "Bánh gừng múa floss",
    "tree": "Cây thông lắc hông",
}


def shadowed(path):
    figure = Image.open(path).convert("RGBA")
    width, height = figure.size
    shadow = Image.new("RGBA", figure.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((width * 0.2, height * 0.905, width * 0.8, height * 0.965), fill=(40, 20, 10, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    shadow.alpha_composite(figure)
    return shadow


def save_site(name, frames, duration):
    small = [frame.resize(SITE_SIZE, Image.LANCZOS) for frame in frames]
    small[0].save(SITE / f"dance-{name}.webp", save_all=True, append_images=small[1:], duration=duration, loop=0, quality=80, method=4)


def main():
    OUT.mkdir(exist_ok=True)
    cards = []
    for name, title in TITLES.items():
        frames = [shadowed(path) for path in sorted((FRAMES / name).glob("*.png"))]
        frames[0].save(OUT / f"{name}.webp", save_all=True, append_images=frames[1:], duration=DURATION, loop=0, quality=80, method=4)
        save_site(name, frames, DURATION)
        save_site(f"{name}-angry", [shadowed(path) for path in sorted((FRAMES / f"{name}-angry").glob("*.png"))], DURATION)
        flat = [Image.alpha_composite(Image.new("RGBA", frame.size, (255, 248, 238, 255)), frame).convert("RGB") for frame in frames]
        flat[0].save(OUT / f"{name}.gif", save_all=True, append_images=flat[1:], duration=DURATION, loop=0, optimize=True)
        data = base64.b64encode((OUT / f"{name}.webp").read_bytes()).decode()
        cards.append(f'<figure><img src="data:image/webp;base64,{data}" alt="{title}" width="240"><figcaption>{title} · <a href="{name}.gif" download style="color:inherit">tải gif</a></figcaption></figure>')
        print(name, len(frames), (OUT / f"{name}.gif").stat().st_size // 1024, (OUT / f"{name}.webp").stat().st_size // 1024)
    row = "".join(cards)
    page = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Break Bell · Gif Giáng sinh</title>
<style>body{{margin:0;font:13px/18px system-ui,sans-serif}}section{{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;padding:20px}}figure{{margin:0;text-align:center}}.cream{{background:#fff8ee;color:#1f2633}}.red{{background:#a30f1c;color:#fff}}</style></head>
<body><section class="cream">{row}</section><section class="red">{row}</section></body></html>"""
    (OUT / "index.html").write_text(page)


if __name__ == "__main__":
    main()
