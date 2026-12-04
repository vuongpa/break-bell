# Mô hình nghiệp vụ: Break Bell (chuông giải lao công ty)

Nguồn khái niệm: hệ thống chuông và phát thanh nội bộ (bell scheduler, PA/mass notification như InformaCast), và hệ thống nhận yêu cầu bài hát (jukebox văn phòng, request line, Spotify Jam). Chưa đối chiếu app hiện có.

## Thực thể

| Thực thể | Định nghĩa |
|---|---|
| **Lịch giải lao** (break schedule) | Các mốc giải lao trong ngày làm việc. Công ty hiện có 2 mốc: 10:00 và 15:00, mỗi mốc 10 phút, thứ 2 – thứ 6. |
| **Mốc giải lao** (break) | Giờ bắt đầu, độ dài (phút), ngày trong tuần, lời nhắn, bật/tắt. Hết độ dài thì nhạc tắt, mọi người quay lại làm. |
| **Ngày nghỉ** (holiday) | Lễ, Tết, ngày công ty nghỉ: không rung. Thiếu cái này thì loa kêu trong văn phòng trống hoặc vào ngày làm bù sai giờ. |
| **Lời nhắn** (announcement) | Câu đọc bằng giọng nói sau chuông ("Giải lao 10 phút, mọi người đứng dậy vận động nhé"). Tạo sẵn trước giờ rung. |
| **Máy phát** (player) | Máy tính nối loa. 3 máy phát giống hệt nhau (một vùng phát, all-call). |
| **Yêu cầu bài hát** (request) | Một lượt order của nhân viên: link YouTube, tên, lời gửi (tuỳ chọn). |
| **Hàng chờ** (queue) | Yêu cầu đã nhận, theo thứ tự phát, chung cho cả 3 máy. |
| **Lượt giải lao** (break session) | Một lần mốc thực thi trong một ngày cụ thể: chuông → lời nhắn → nhạc tới hết độ dài. Đơn vị ghi "đã phát gì". |
| **Lịch sử phát** (play log) | Bài nào phát ở lượt giải lao nào. |

## Vòng đời yêu cầu
```
Submitted ──(auto, hoặc admin duyệt nếu bật duyệt)──> Queued ──(lượt giải lao bắt đầu bài)──> Playing ──> Played
    └─(admin từ chối)──> Rejected        └─(admin gỡ)──> Removed                └─(lỗi phát)──> Skipped
```
- Hết giờ giải lao mà chưa tới lượt: ở lại hàng chờ cho lượt sau.
- 3 máy cùng phát một bài: tính "đã phát" một lần.

## Vòng đời máy phát
Waiting to pair → Online (heartbeat đều) → Offline (quá 2 phút không heartbeat; vẫn rung theo lịch đã lưu) → Removed.

## Quy tắc
1. Rung đúng giờ kể cả khi mất mạng: máy giữ bản lịch gần nhất.
2. 3 loa lệch giờ nhau là nghe ra ngay → đo lệch giờ từng máy so với server, máy tự bù.
3. Nhạc tắt khi hết giờ giải lao (fade), không lấn giờ làm.
4. Ngày nghỉ không rung.
5. Lời nhắn tạo giọng trước, không tạo lúc rung.
6. Chặn bài trùng, giới hạn tốc độ order mỗi người, admin gỡ được; tuỳ chọn bật duyệt trước.

## Vai trò
| Vai trò | Thiết bị | Câu hỏi |
|---|---|---|
| Nhân viên (order) | Điện thoại hoặc laptop, vài lần/tuần | Bài mình được nhận chưa, phát ở lượt nào? Mấy giờ giải lao? |
| Admin (HR/office) | Laptop | Hôm nay có rung đúng không? 3 máy sống không? Hàng chờ có bài không hợp? |
| Người ngồi cạnh máy | Màn hình máy phát | Máy có chạy không, chuông tới mấy giờ, tắt nhạc ở đâu? |

## Chỉ số
- Tỉ lệ rung đúng giờ theo máy; độ lệch giờ giữa các máy (giây).
- Số bài order/tuần, thời gian chờ tới lúc phát, số bài phát mỗi lượt (≈ 2–3 với 10 phút).
- Tỉ lệ bài lỗi không phát được.

## Màn hình suy ra
| Màn | Câu hỏi |
|---|---|
| Request (công khai, mobile + desktop) | Giải lao tới lúc mấy giờ, bài mình phát lượt nào |
| Admin · Today | Hôm nay rung những mốc nào, 3 máy sống không, hàng chờ có gì cần gỡ |
| Admin · Queue | Gỡ, sắp lại, duyệt, xem đã phát |
| Admin · Breaks | Mốc giải lao, lời nhắn, nghe thử, ngày nghỉ |
| Admin · Players | Ghép máy, trạng thái, lệch giờ, âm lượng |
| Player app (Electron) | Chuông tới, đang phát, dừng, kết nối |
