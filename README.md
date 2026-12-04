# Break Bell

Chuông giải lao của công ty: 10:00 và 15:00, mỗi lượt 10 phút, từ thứ Hai tới thứ Sáu. Đến giờ, máy phát rung chuông, đọc lời nhắn bằng giọng TTS, rồi phát các bài YouTube mọi người đã order. Hết 10 phút thì nhạc nhỏ dần rồi tắt.

```
 điện thoại / laptop ──► https://<app>.vercel.app/        trang order (công khai)
 admin               ──► https://<app>.vercel.app/admin   giờ chuông, lời nhắn, hàng chờ, máy phát
                                   │
                         FastAPI (server/) + Upstash Redis
                                   │  ghép mã, heartbeat 30 s, lịch + hàng chờ
             ┌─────────────────────┼─────────────────────┐
        Floor 3 speaker      Pantry speaker      Meeting room speaker   (app desktop/, Electron)
```

- Cả 3 máy phát dùng chung một lịch và một hàng chờ, phát giống hệt nhau. Bài nào máy đầu tiên báo đã phát thì bị gỡ khỏi hàng chờ một lần duy nhất.
- Máy phát tự bù lệch giờ theo server, cache lời nhắn sẵn, và vẫn rung đúng giờ khi mất mạng (dùng bản lịch đã lưu gần nhất).
- Ngày nghỉ (Days off) thì không rung.

| Thư mục | Nội dung |
|---|---|
| `server/` | FastAPI + trang web tĩnh (`bell/web`). Deploy lên Vercel. |
| `desktop/` | App máy phát Electron + TypeScript cho macOS / Windows / Ubuntu. |
| `design/` | domain, brief, ảnh chụp, 3 bản review giao diện. |

---

## Việc cho Claude trên Mac

Repo: `git@github.com:vuongpa/break-bell.git`. Làm lần lượt từ bước 1 tới bước 5. Bước nào lỗi thì đọc mục "Gỡ lỗi" ở cuối.

### 0. Cần có

- Node 20 trở lên, `uv` (`brew install uv`), Vercel CLI (`npm i -g vercel`). Đăng nhập Vercel bằng `vercel login`.
- Repo này. Nếu chưa có remote thì chép cả thư mục `school-bell` từ X99 sang (bỏ `node_modules`, `.venv`, `release`, `dist`).

### 1. Chạy test

```bash
cd server && uv sync && uv run pytest -q          # 15 passed
cd ../desktop && npm ci && npm run build && npm test   # 12 pass
```

### 2. Deploy server lên Vercel

```bash
cd server
vercel link            # tạo project mới, ví dụ "break-bell". Root directory = server
```

Trong Vercel dashboard của project:

1. **Storage → Marketplace → Upstash for Redis → Create**, rồi connect vào project. Upstash sẽ tự thêm `REDIS_URL` hoặc `KV_URL`. Server nhận cả hai.
2. **Settings → Environment Variables** (Production):

| Biến | Giá trị |
|---|---|
| `ADMIN_PASSWORD` | mật khẩu admin, tự đặt |
| `TTS_BASE_URL` | `https://x99.tailc66c29.ts.net/tts-api` |
| `TTS_API_KEY` | key của API TTS (lấy từ người dùng, không ghi vào repo) |
| `TTS_VOICE` | để trống để dùng giọng mặc định |

```bash
vercel deploy --prod
```

Kiểm tra:

```bash
curl -s https://<app>.vercel.app/api/board | head -c 300   # có "next_break"
```

Mở `https://<app>.vercel.app/admin`, đăng nhập. Lần đầu sẽ có sẵn 2 mốc "Morning break" 10:00 và "Afternoon break" 15:00.

### 3. Build app máy phát

```bash
cd desktop
npm run dist:mac      # release/Break Bell-1.0.0.dmg
npm run dist:win      # release/Break Bell Setup 1.0.0.exe  (chạy trên Windows, hoặc Mac có wine)
npm run dist:linux    # release/Break Bell-1.0.0.AppImage và break-bell_1.0.0_amd64.deb
```

**Bản Windows** do GitHub Actions build mỗi lần push `desktop/**` lên main (workflow "Windows app"), đánh số `1.0.<số lượt chạy>` và đăng lên GitHub Releases. Máy đã cài tự kiểm bản mới mỗi giờ, tải ngầm, rồi tự cài và mở lại khi không có giờ giải lao nào đang chạy hoặc sắp tới trong 10 phút. Bản macOS chưa ký số nên không tự cập nhật được.

App chưa ký số:

- macOS: lần đầu chuột phải vào app, chọn **Open**. Nếu vẫn bị chặn thì chạy `xattr -dr com.apple.quarantine "/Applications/Break Bell.app"`.
- Windows: SmartScreen → **More info → Run anyway**.

Chạy thử không cần đóng gói: `npm start`. Trên Ubuntu thì dùng `npx electron . --no-sandbox`.

### 4. Ghép 3 máy phát

Làm lần lượt cho từng máy:

1. Admin → **Players** → gõ tên (ví dụ "Floor 3 speaker") → **Add player**. Màn hình hiện mã 6 ký tự, sống 30 phút.
2. Trên máy phát, mở Break Bell → **Server address** = `https://<app>.vercel.app`, **Pairing code** = mã vừa có → **Connect**.
3. Admin → Players phải thấy máy đó chấm xanh "Online" sau tối đa 30 giây.

Tiếng chuông chung cho cả 3 máy đổi ở admin → **Sound → Bell** (file âm thanh ≤ 2 MB). Máy phát tự tải chuông mới ở lần đồng bộ kế tiếp (tối đa 30 giây), chưa tải xong thì dùng chuông có sẵn.

Trong app, **Settings** có: chọn file chuông riêng cho riêng máy đó (đè lên chuông của admin), bật mở cùng máy tính, ngắt kết nối. Âm lượng, giờ, lời nhắn, giọng đọc và tiếng chuông chung chỉnh trong admin.

### 5. Kịch bản chạy thử

1. Trên điện thoại, mở trang order, dán 2–3 link YouTube (bài ngắn càng tốt), ghi tên và lời tặng. Dòng xác nhận phải báo bài phát ở lượt nào.
2. Admin → **Breaks** → **Add a break**: giờ = 2 phút sau, độ dài 3 phút, tick mọi ngày, lời nhắn tiếng Việt. Bấm **Listen** để nghe thử giọng. Lưu.
3. Trên máy phát, bấm **Sync now**. Dòng "Announcement" phải chuyển sang **Ready**.
4. Tới giờ, cả 3 máy cùng: rung chuông khoảng 10 giây → đọc lời nhắn → phát bài đầu hàng chờ. Tiêu đề đổi thành "Break until HH:MM".
5. Admin → **Today** thấy máy đang phát bài gì. Admin → **Queue → Played** thấy các bài đã phát, mỗi bài chỉ ghi một lần dù có 3 máy.
6. Hết 3 phút: nhạc nhỏ dần rồi tắt, các máy quay về "Next break at …".
7. Thêm ngày hôm nay vào **Days off**, đặt lại một mốc 2 phút sau: máy **không** được rung.
8. Rút mạng một máy, chờ qua giờ mốc: máy vẫn rung theo lịch đã lưu. Admin thấy máy đó "Offline" sau khoảng 2 phút.
9. Xoá mốc thử và ngày nghỉ thử.

Nút **Test the bell** trên máy phát phát thử chuông, lời nhắn và 1 phút nhạc. Bài vẫn giữ trong hàng chờ.

---

## Lời nhắn TTS

API TTS (VieNeu) chạy trên X99 và đã public qua Tailscale Funnel:

- `TTS_BASE_URL=https://x99.tailc66c29.ts.net/tts-api`
- endpoint `POST /v1/audio/speech` kiểu OpenAI, header `Authorization: Bearer <key>`. Hỏi người dùng lấy key, không ghi vào repo.
- Basic auth của Caddy chỉ áp cho trang web `/tts`, không áp cho `/tts-api`. API tự bắt key, gọi thiếu key thì trả 401.

Kiểm tra trước khi deploy: `curl https://x99.tailc66c29.ts.net/tts-api/health` phải trả 200.

Lời nhắn được tạo một lần và cache trên từng máy phát (theo nội dung), nên API TTS chỉ bị gọi khi admin đổi lời nhắn. Nếu X99 tắt hoặc Funnel tắt, chuông và nhạc vẫn chạy, chỉ thiếu lời nhắn (app hiện "Skipped the announcement").

## Chạy server ở local

```bash
cd server
ADMIN_PASSWORD=admin-local uv run uvicorn app:app --port 3319
uv run --with httpx python ../design/data/seed.py http://127.0.0.1:3319   # dữ liệu mẫu
```

Không có `REDIS_URL` thì server dùng Redis giả trong bộ nhớ, tắt server là mất dữ liệu.

## Gỡ lỗi

| Hiện tượng | Nguyên nhân / cách xử lý |
|---|---|
| App báo "the owner doesn't allow it outside YouTube" với mọi bài nhạc hãng | Server đang chạy ở `127.0.0.1`. YouTube chặn nhúng nhạc hãng khi trang nhúng là IP hoặc localhost. Trên tên miền Vercel thì phát được (đã kiểm: Despacito lỗi 150 trên 127.0.0.1 nhưng phát được dưới tên miền thật). |
| Một bài cụ thể vẫn bị bỏ qua trên Vercel | Chủ video tắt nhúng. Bài vẫn nằm trong hàng chờ, admin xoá ở Queue. |
| `REDIS_URL is missing` trên Vercel | Chưa connect Upstash vào project, hoặc chưa redeploy sau khi connect. |
| App về lại màn "Connect this player" | Admin đã Remove máy, hoặc Redis bị xoá. Tạo mã mới và ghép lại. |
| Ubuntu: lỗi `chrome-sandbox` khi `npm start` | Chạy `npx electron . --no-sandbox`. Bản `.deb` đã đóng gói thì không bị. |
| Chuông không kêu khi máy ngủ | App ngăn hệ điều hành tạm dừng app, nhưng không ngăn được máy ngủ. Tắt chế độ ngủ trên máy phát. |
| Ba máy lệch nhau vài giây | Thời gian tải YouTube mỗi máy khác nhau. Chuông và lời nhắn vẫn khớp vì đã bù lệch giờ. |
