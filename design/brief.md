# Brief: Break Bell

## 1. Sản phẩm thực chất là gì
Loa giải lao chung của văn phòng: hai lần một ngày nó gọi mọi người đứng dậy, đọc một lời nhắn, rồi phát những bài đồng nghiệp gửi nhau, qua 3 máy nối loa.

## 2. Người dùng và việc cần làm
- **Nhân viên**, điện thoại hoặc laptop, vài lần/tuần, mở từ link ghim trong Slack.
  1. Gửi một bài. Câu hỏi: "nhận chưa, phát lúc nào?". Trả lời: dòng xác nhận "Plays at 15:00 today" + bài của mình được tô trong hàng chờ.
  2. Xem giờ giải lao tới: một con số giờ to.
  3. Xem bài vừa phát.
- **Admin**, laptop: kiểm tra hôm nay ổn không (2 mốc, 3 máy, hàng chờ), gỡ/sắp lại bài, sửa lời nhắn và ngày nghỉ, ghép máy.
- **Người cạnh máy**: chỉ khi có sự cố, cần nút Stop và biết máy còn kết nối.
- Tự động: máy tự rung theo lịch, server tạo giọng đọc trước, bài phát xong tự rời hàng chờ.

## 3. Số liệu thật
- Mốc giải lao: 2 (10:00, 15:00), mỗi mốc 10 phút, thứ 2 – thứ 6. Máy phát: 3.
- 10 phút trừ chuông (~10 s) và lời nhắn (~5–10 s) → khoảng 2 bài/lượt, 4 bài/ngày. Order nhiều hơn số phát được thì hàng chờ dài vài ngày → phải hiện "phát lượt nào" chứ không chỉ số thứ tự.
- Tên video YouTube ≤ 100 ký tự (thật: "Wiz Khalifa - See You Again ft. Charlie Puth [Official Video] Furious 7 Soundtrack").
- TTS VieNeu trên X99: ~3 s/câu local, ~8 s qua tailnet.
- Dữ liệu thật: lần chạy thử 04/12 (2 bài: Me at the zoo – Lan 7A; Despacito – Minh 8B). Tên bài thêm lấy thật từ YouTube oEmbed; tên người gửi và lời gửi của các bài thêm là giả lập.

## Chỗ app hiện tại thiếu so với `domain.md`
| Khái niệm | Hiện tại | Làm |
|---|---|---|
| Độ dài giải lao | "phát nhạc tối đa N phút" | Mốc có độ dài; nhạc tắt khi hết break |
| Ngày nghỉ | Có ở server | Máy phát phải bỏ qua ngày nghỉ |
| Máy phát | Có ghép, heartbeat ở server | App phải ghép bằng mã, gửi heartbeat, bù lệch giờ |
| "Đã phát" với 3 máy | Server idempotent | App gửi kèm mốc + ngày |
| Lời nhắn khẩn tay | Không | Ngoài phạm vi đợt này |

## 4. Cấu trúc thông tin
- **Request** `/`: giờ giải lao tới → form gửi bài → hàng chờ nhóm theo lượt (bài mình nổi bật) → vừa phát.
- **Admin** `/admin`, sidebar 4 mục, chọn mục không tải lại trang:
  - **Today** (mặc định): câu kết luận ("All 3 players online · next break 15:00"), 2 mốc hôm nay trên trục thời gian, 3 máy, 5 bài đầu hàng chờ.
  - **Queue**: toàn bộ hàng chờ (gỡ, lên/xuống, duyệt) + lịch sử.
  - **Breaks**: danh sách mốc bên trái, sửa bên phải (giờ, độ dài, ngày, lời nhắn + nghe thử); ngày nghỉ.
  - **Players**: chỉ máy phát: 3 máy (trạng thái, lệch giờ, phiên bản), thêm máy → mã ghép. Gỡ máy nằm ngay trong hàng.
  - **Sound** (thêm 04/12): câu hỏi "lời nhắn đang đọc bằng giọng nào, nghe thử ra sao, thêm giọng của một người". Câu trả lời chính: tên giọng đang dùng. Âm lượng chung (lưu ngay khi kéo), danh sách giọng dạng hàng chọn một (chọn là lưu, có nút ▶ nghe thử từng giọng), giọng tự thêm có nhãn và nút xoá trong hàng, hàng cuối "Add a voice from a recording" mở khung nhỏ ngay tại chỗ (tên + nút chọn file đã đổi kiểu + tải lên). Không có nút Save chung. Khối **Bell** (thêm 04/12) nằm giữa Volume và Voice: một hàng chuông đang dùng (có sẵn hoặc đã tải lên, ▶ nghe thử, × quay về chuông có sẵn) và hàng "Use your own sound file" (≤ 2 MB). Dòng phụ đầu trang ghi tên chuông. Máy phát tải chuông ở lần đồng bộ kế tiếp; máy đã chọn file riêng trong app thì giữ file riêng.
  - Bỏ duyệt bài (04/12): ai cũng gửi được, bài vào hàng chờ ngay.
- **Player app**: một màn: chuông tới, đang phát + Stop, hàng chờ, kết nối. Chưa ghép → màn ghép.
- Đối tượng trung tâm: **lượt giải lao tới**.

## 5. Luồng chính
- Gửi bài: mở link → dán link → (tên đã nhớ) → Send → thấy bài mình trong lượt dự kiến. 2 thao tác.
- Gỡ bài: Admin Today → × → biến mất. 1 thao tác.
- Sửa lời nhắn: Breaks → chọn mốc → sửa → Save (tự tạo lại giọng). 3 thao tác.
- Ghép máy: Players → Add player → mã 6 ký tự → nhập ở app máy phát. 2 thao tác mỗi bên.
- Dừng nhạc ở máy: Stop. 1 thao tác.

## 6. Trạng thái phải có
| Trang | Rỗng | Đang tải | Lỗi | Rất nhiều | Chữ dài | Trực tiếp | Không quyền |
|---|---|---|---|---|---|---|---|
| Request | "Nothing queued yet. Be the first." | Nút "Checking link…" | Dòng đỏ: link hỏng, trùng, gửi quá nhanh, video cấm nhúng | 100 bài: nhóm theo lượt, lượt xa gộp "+40 more" | Tên bài 2 dòng | Đang giải lao: "On now" + bài đang phát | — |
| Admin Today | Hôm nay nghỉ: "No breaks today (Saturday / holiday)" | Khung mờ | Máy offline: dòng đỏ "Offline for 12 min" | — | — | Đang giải lao: "On now, song 2 of 2" | Chưa đăng nhập → form mật khẩu |
| Queue | "No requests" | — | Bài lỗi: "Couldn't play" | Cuộn ≤ 200 | 1 dòng + title | Bài đang phát ghim đầu | — |
| Breaks | "No breaks yet" + Add | "Preparing voice…" | TTS lỗi: dòng đỏ, vẫn lưu được | — | Lời nhắn dài: textarea | — | — |
| Players | "No players yet" + 1 dòng hướng dẫn | — | Lệch > 5 s: hổ phách | — | Tên dài cắt | Heartbeat 30 s | — |
| Player app | Chưa ghép → màn ghép | — | Offline: nhãn hổ phách, vẫn rung theo lịch lưu | — | — | Đang phát + Stop | Mã sai: báo dưới ô |

## 7. Quan điểm diện mạo (anh Vương chọn hướng C · Trang vở, 04/12)
- **Lớp cá tính duy nhất: lời gửi viết tay.** Lời người gửi viết cho đồng nghiệp hiện bằng Patrick Hand màu mực xanh. Mọi chỗ khác nghiêm, gọn.
- **Nền:** giấy `#fbfaf6`; kẻ dòng chỉ ở đầu trang Request. Admin và player nền trơn.
- **Màu mang nghĩa:** mực xanh `#2347a8` = hành động và "bài của bạn"; xanh lá `#2e7d4f` = online/sẵn sàng; hổ phách `#a86400` = chờ duyệt, lệch giờ, offline nhưng vẫn chạy; đỏ `#b3261e` = lỗi. Chữ `#1f2633`, phụ `#6f695e`, kẻ `#e7e1d6`.
- **Font:** Lora (tiêu đề, giờ) + Be Vietnam Pro (thân, số tabular) + Patrick Hand (chỉ lời gửi). Có subset tiếng Việt cho tên người, lời gửi tiếng Việt. Tự host.
- **Thang chữ:** 12 / 14 / 16 / 20 / 28; số chính 44 (Request), 56 (Today), 72 (player).
- **Khoảng cách:** 4 / 8 / 12 / 16 / 24 / 32 / 48. **Bo góc:** 10, 14.
- **Ngôn ngữ UI:** tiếng Anh, giọng nói chuyện ("Plays at 15:00 today"), không nhãn kiểu database.
