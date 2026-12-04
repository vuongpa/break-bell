import base64
import html
import sys
from datetime import datetime, timezone
from pathlib import Path

import fakeredis

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from bell.data_service import BellDataService  # noqa: E402
from bell.domain import Schedule, SongRequest  # noqa: E402
from bell.services import BoardService  # noqa: E402

DATA = ROOT / "design" / "data"
NOW = datetime(2026, 12, 4, 6, 40, tzinfo=timezone.utc)

SONGS = [
    ("jNQXAC9IVRw", "Me at the zoo", "Lan 7A", "Tặng cả lớp 7A", True),
    ("kJQP7kiw5Fk", "Luis Fonsi - Despacito ft. Daddy Yankee", "Minh 8B", "", True),
    ("JGwWNGJdvx8", "Ed Sheeran - Shape of You (Official Music Video)", "Hà 9C", "Chúc mừng sinh nhật Ngọc", False),
    ("RgKAFK5djSk", "Wiz Khalifa - See You Again ft. Charlie Puth [Official Video] Furious 7 Soundtrack", "Thầy Tuấn", "Gửi các em lớp 9 sắp thi", False),
    ("OPf0YbXqDm0", "Mark Ronson - Uptown Funk (Official Video) ft. Bruno Mars", "Quân 6A", "", False),
    ("60ItHLz5WEA", "Alan Walker - Faded", "Linh 8A", "", False),
    ("fJ9rUzIMcZQ", "Queen – Bohemian Rhapsody (Official Video Remastered)", "Cô Hạnh", "Nghe thử nhạc của thời cô đi học", False),
]
PLAYED = ("9bZkp7q19f0", "PSY - GANGNAM STYLE(강남스타일) M/V", "Bảo 7B", "")
MINE = "Lan 7A"


def board() -> dict:
    store = BellDataService(fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer()))
    store.save_schedule(Schedule.parse({"time": "14:04", "label": "Ra chơi buổi chiều", "weekdays": [1, 2, 3, 4, 5], "music_minutes": 12}, "afternoon"))
    store.save_schedule(Schedule.parse({"time": "09:30", "label": "Ra chơi buổi sáng", "weekdays": [1, 2, 3, 4, 5], "music_minutes": 12}, "morning"))
    played = SongRequest("played", PLAYED[0], PLAYED[1], "", PLAYED[2], PLAYED[3], "2026-12-04T02:10:00+00:00")
    store.enqueue(played, 0)
    store.claim_played("played", "2026-12-04:morning", "may-1", datetime(2026, 12, 4, 2, 31, tzinfo=timezone.utc))
    for index, (video, title, who, dedication, _) in enumerate(SONGS):
        store.enqueue(SongRequest(f"r{index}", video, title, "", who, dedication, f"2026-12-04T0{index}:00:00+00:00"), index + 1)
    return BoardService(store).public_board(NOW)


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def font_faces() -> str:
    rules = []
    for line in (DATA / "fonts" / "fonts.tsv").read_text().splitlines():
        family, weight, name, unicode_range = line.split("\t")
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:block;"
            f"src:url({data_uri(DATA / 'fonts' / name, 'font/woff2')}) format('woff2');unicode-range:{unicode_range}}}"
        )
    return "\n".join(rules)


def thumb(video: str) -> str:
    return data_uri(DATA / "thumbs" / f"{video}.jpg", "image/jpeg")


WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


def when(expected: dict | None) -> str:
    if not expected:
        return "Chưa xếp được giờ"
    starts = datetime.fromisoformat(expected["starts_at"])
    day = "hôm nay" if starts.date() == datetime(2026, 12, 4).date() else WEEKDAYS[starts.weekday()]
    return f"{starts:%H:%M} {day}"


def e(text: str) -> str:
    return html.escape(text)


def songs(b: dict, render) -> str:
    return "".join(render(song) for song in b["queue"])


def direction_a(b: dict) -> str:
    nb = b["next_break"]
    def row(s):
        mine = " mine" if s["requester"] == MINE else ""
        note = f'<span class="ded">“{e(s["dedication"])}”</span>' if s["dedication"] else ""
        return (f'<li class="a-song{mine}"><span class="a-pos">{s["position"]}</span><img src="{thumb(s["video_id"])}" alt="">'
                f'<div class="a-txt"><b>{e(s["title"])}</b><span>{e(s["requester"])} · {when(s["expected_break"])}</span>{note}</div></li>')
    recent = b["recent"][0]
    return f"""
<section class="phone a">
  <header class="a-board">
    <p class="a-eyebrow">Ra chơi tiếp theo</p>
    <p class="a-time">{nb['schedule']['time']}</p>
    <p class="a-sub">{e(nb['schedule']['label'])} · hôm nay · còn 24 phút</p>
  </header>
  <form class="a-form">
    <input value="https://youtu.be/jNQXAC9IVRw" aria-label="Link YouTube">
    <div class="a-row"><input value="Lan 7A" aria-label="Tên"><input placeholder="Tặng ai?" aria-label="Tặng"></div>
    <button type="button">Order bài này</button>
    <p class="a-ok">Đã nhận “Me at the zoo”. Bài của bạn đứng thứ 1, dự kiến phát 14:04 hôm nay.</p>
  </form>
  <div class="a-head"><h2>Hàng chờ</h2><span>{len(b['queue'])} bài</span></div>
  <ol class="a-list">{songs(b, row)}</ol>
  <p class="a-recent">Vừa phát lúc 09:31: <b>{e(recent['title'])}</b> · {e(recent['requester'])}</p>
</section>"""


def direction_b(b: dict) -> str:
    nb = b["next_break"]
    groups: list[tuple[str, list[dict]]] = []
    for song in b["queue"]:
        label = when(song["expected_break"])
        if not groups or groups[-1][0] != label:
            groups.append((label, []))
        groups[-1][1].append(song)
    def row(s):
        mine = " mine" if s["requester"] == MINE else ""
        return (f'<li class="b-song{mine}"><span class="b-slot">{s["position"]}</span>'
                f'<div class="b-txt"><b>{e(s["title"])}</b><span>{e(s["requester"])}{" — " + e(s["dedication"]) if s["dedication"] else ""}</span></div></li>')
    listing = "".join(f'<li class="b-group">{label}</li>' + "".join(row(s) for s in items) for label, items in groups)
    return f"""
<section class="phone b">
  <header class="b-top"><span class="b-air"><i></i>Lên sóng lúc</span><span class="b-station">Phát thanh giờ ra chơi</span></header>
  <p class="b-time">{nb['schedule']['time']}</p>
  <p class="b-sub">{e(nb['schedule']['label'])} · còn 24 phút · 12 phút nhạc</p>
  <form class="b-form">
    <label>Link YouTube<input value="https://youtu.be/jNQXAC9IVRw"></label>
    <div class="b-row"><label>Tên<input value="Lan 7A"></label><label>Tặng<input placeholder="Không bắt buộc"></label></div>
    <button type="button">Gửi lên sóng</button>
    <p class="b-ok">Đã nhận. Bạn lên sóng lúc 14:04 hôm nay, bài thứ 1.</p>
  </form>
  <h2 class="b-h">Lịch phát</h2>
  <ol class="b-list">{listing}</ol>
</section>"""


def direction_c(b: dict) -> str:
    nb = b["next_break"]
    def row(s):
        mine = " mine" if s["requester"] == MINE else ""
        note = f'<p class="c-ded">“{e(s["dedication"])}” — {e(s["requester"])}</p>' if s["dedication"] else f'<p class="c-by">{e(s["requester"])}</p>'
        return (f'<li class="c-song{mine}"><img src="{thumb(s["video_id"])}" alt=""><div><b>{e(s["title"])}</b>{note}'
                f'<span class="c-when">{when(s["expected_break"])}</span></div></li>')
    return f"""
<section class="phone c">
  <header class="c-head">
    <p class="c-date">Thứ 6, 4/12</p>
    <p class="c-line">Ra chơi lúc <span class="c-time">{nb['schedule']['time']}</span></p>
    <p class="c-sub">còn 24 phút · đang có {len(b['queue'])} bài chờ</p>
  </header>
  <form class="c-form">
    <input value="https://youtu.be/jNQXAC9IVRw" aria-label="Link YouTube">
    <input value="Lan 7A" aria-label="Tên">
    <textarea rows="2" placeholder="Viết vài chữ tặng ai đó…" aria-label="Lời tặng"></textarea>
    <button type="button">Order</button>
    <p class="c-ok">Đã nhận, phát lúc 14:04 hôm nay.</p>
  </form>
  <ol class="c-list">{songs(b, row)}</ol>
</section>"""


CSS = """
*{box-sizing:border-box}body{margin:0;background:#d9d6cf;font-family:'Be Vietnam Pro',sans-serif;color:#1d1b18}
main{display:flex;gap:48px;padding:40px;align-items:flex-start;justify-content:center}
figure{margin:0;display:grid;gap:14px}figcaption{font:600 15px 'Be Vietnam Pro';max-width:390px}figcaption span{display:block;font-weight:400;color:#57524a;margin-top:4px}
.phone{width:390px;height:844px;overflow:hidden;border-radius:28px;box-shadow:0 20px 50px rgba(0,0,0,.18)}
input,textarea,button{font:inherit;color:inherit;width:100%}
ol{list-style:none;margin:0;padding:0}h2{margin:0}
.a{background:#f6f3ee}
.a-board{background:#1f4a3d;color:#f3efe6;text-align:center;padding:28px 16px 22px}
.a-eyebrow{margin:0;font-size:12px;letter-spacing:.14em;text-transform:uppercase;opacity:.75}
.a-time{margin:2px 0 0;font:800 96px/0.95 'Barlow Condensed';letter-spacing:-.01em}
.a-sub{margin:6px 0 0;font-size:14px;opacity:.85}
.a-form{padding:16px;display:grid;gap:8px}
.a-form input{border:1px solid #ddd6ca;background:#fff;border-radius:10px;padding:11px 12px;font-size:15px}
.a-row{display:grid;grid-template-columns:1fr 1.3fr;gap:8px}
.a-form button{border:0;border-radius:10px;background:#1f4a3d;color:#fff;font-weight:700;padding:13px}
.a-ok{margin:0;font-size:13px;color:#1f4a3d}
.a-head{display:flex;justify-content:space-between;align-items:baseline;padding:4px 16px 8px}.a-head h2{font-size:17px}.a-head span{color:#6d675e;font-size:13px}
.a-list{padding:0 16px;display:grid;gap:10px}
.a-song{display:grid;grid-template-columns:18px 72px minmax(0,1fr);gap:10px;align-items:center}
.a-song img{width:72px;height:40px;border-radius:6px;object-fit:cover}
.a-pos{color:#8b8478;font:600 15px 'Barlow Condensed';text-align:center}
.a-txt{display:grid;min-width:0}.a-txt b{font-size:14px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.a-txt span{font-size:12px;color:#6d675e}.a-txt .ded{color:#1f4a3d;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.a-song.mine .a-pos{color:#fff;background:#1f4a3d;border-radius:999px}
.a-recent{font-size:12px;color:#6d675e;padding:12px 16px}
.b{background:#14110f;color:#efe7da}
.b-top{display:flex;justify-content:space-between;padding:22px 20px 0;font-size:12px;letter-spacing:.08em;text-transform:uppercase}
.b-air{display:flex;gap:8px;align-items:center;color:#ffb547;font-weight:700}.b-air i{width:9px;height:9px;border-radius:50%;background:#ff5a3c;box-shadow:0 0 0 4px rgba(255,90,60,.2)}
.b-station{color:#8d857a}
.b-time{margin:6px 20px 0;font:700 104px/1 'Chakra Petch';letter-spacing:-.02em;color:#ffb547}
.b-sub{margin:4px 20px 0;color:#a69e92;font-size:14px}
.b-form{margin:18px 20px;display:grid;gap:10px}
.b-form label{display:grid;gap:4px;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#8d857a}
.b-form input{border:0;border-bottom:1px solid #3a342e;background:transparent;padding:6px 0;font-size:16px;text-transform:none;letter-spacing:0;color:#efe7da}
.b-row{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.b-form button{border:0;border-radius:999px;background:#ffb547;color:#14110f;font-weight:800;padding:13px;margin-top:4px}
.b-ok{margin:0;font-size:13px;color:#ffb547}
.b-h{margin:0 20px 8px;font:500 12px 'Chakra Petch';text-transform:uppercase;letter-spacing:.12em;color:#8d857a}
.b-list{margin:0 20px;display:grid}
.b-song{display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;padding:9px 0;border-top:1px solid #26211d}
.b-slot{font:700 15px 'Chakra Petch';color:#6f685e;padding-top:1px}
.b-group{font:700 13px 'Chakra Petch';color:#ffb547;text-transform:uppercase;letter-spacing:.08em;padding:12px 0 2px}
.b-txt{display:grid;min-width:0}.b-txt b{font-weight:600;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.b-txt span{font-size:12px;color:#8d857a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.b-song.mine .b-slot,.b-song.mine b{color:#ffb547}
.c{background:#fbfaf6;background-image:repeating-linear-gradient(#fbfaf6 0 27px,#e7ecf3 27px 28px)}
.c-head{padding:26px 22px 8px}
.c-date{margin:0;font-size:13px;color:#7a7468}
.c-line{margin:2px 0 0;font:700 28px/1.2 'Lora';color:#1d2b4a}
.c-time{font-size:44px;color:#2347a8}
.c-sub{margin:4px 0 0;font-size:13px;color:#7a7468}
.c-form{margin:12px 22px;padding:14px;background:#fff;border:1px solid #e2ddd2;border-radius:14px;display:grid;gap:8px}
.c-form input,.c-form textarea{border:0;border-bottom:1px solid #e9e4da;padding:8px 2px;font-size:15px;resize:none;background:transparent}
.c-form textarea{font:20px/1.3 'Patrick Hand';color:#2347a8}
.c-form button{border:0;border-radius:10px;background:#2347a8;color:#fff;font-weight:700;padding:12px}
.c-ok{margin:0;font-size:13px;color:#2347a8}
.c-list{padding:4px 22px;display:grid;gap:14px}
.c-song{display:grid;grid-template-columns:64px minmax(0,1fr);gap:12px}
.c-song img{width:64px;height:64px;border-radius:10px;object-fit:cover}
.c-song div{display:grid;min-width:0;align-content:start}
.c-song b{font-size:14px;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.c-ded{margin:2px 0 0;font:19px/1.15 'Patrick Hand';color:#2347a8}.c-by{margin:2px 0 0;font-size:12px;color:#7a7468}
.c-when{font-size:12px;color:#7a7468}.c-song.mine img{outline:3px solid #2347a8;outline-offset:2px}
"""


def main() -> None:
    b = board()
    page = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>3 hướng diện mạo: trang order</title>
<style>{font_faces()}{CSS}</style></head><body><main>
<figure>{direction_a(b)}<figcaption>A · Bảng tin sân trường<span>Giờ ra chơi to như bảng đen đầu sân. Cá tính dồn vào con số giờ (chữ condensed). Phần dưới gọn, sáng, dễ đọc ngoài nắng.</span></figcaption></figure>
<figure>{direction_b(b)}<figcaption>B · Đài phát thanh<span>Nền tối, đèn "lên sóng", order là "gửi lên sóng", hàng chờ là lịch phát theo giờ. Cá tính ở lớp chủ đề radio.</span></figcaption></figure>
<figure>{direction_c(b)}<figcaption>C · Trang vở<span>Giấy kẻ dòng, lời tặng viết tay bằng mực xanh. Cá tính ở lời tặng — phần người order tự viết.</span></figcaption></figure>
</main></body></html>"""
    out = Path(__file__).with_name("index.html")
    out.write_text(page)
    print(out, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
