# Mô hình nghiệp vụ: Chuông Ra Chơi

Nguồn khái niệm: hệ thống chuông và phát thanh trường học (bell scheduler, PA/mass notification như InformaCast, Bogen), và hệ thống nhận yêu cầu bài hát (jukebox, request line của đài phát thanh, Spotify Jam). Chưa đối chiếu app hiện có.

## Thực thể

| Thực thể | Định nghĩa |
|---|---|
| **Lịch chuông** (bell schedule) | Bộ giờ chuông áp cho một loại ngày. Trường thường có nhiều bộ: ngày thường, ngày thi, ngày rút gọn. |
| **Mốc chuông** (bell event) | Một giờ trong lịch: giờ, tên (Ra chơi sáng), ngày trong tuần, lời nhắn, thời lượng nhạc. |
| **Ngày ngoại lệ** (calendar exception) | Ngày nghỉ lễ, nghỉ hè, ngày thi: tắt chuông hoặc dùng lịch khác. Thiếu cái này thì chuông kêu vào ngày nghỉ, lỗi phổ biến nhất của bell system. |
| **Thông báo** (announcement) | Lời nhắn đọc bằng giọng nói sau chuông. Có thể gắn với mốc hoặc phát tay ngay (thông báo khẩn, gọi học sinh). |
| **Máy phát** (endpoint) | Máy tính nối loa. Ở đây 3 máy phát giống hệt (một vùng phát duy nhất, "all-call"). |
| **Yêu cầu bài hát** (song request) | Một lượt order: link bài, tên người order, lời gửi tặng, thời điểm. |
| **Hàng chờ** (queue) | Danh sách yêu cầu đã được nhận, theo thứ tự phát. Một hàng chờ chung cho mọi máy phát. |
| **Giờ ra chơi** (break session) | Một lần chuông thực thi: chuông → thông báo → nhạc trong thời lượng cho phép. Là đơn vị ghi nhận "đã phát gì". |
| **Lịch sử phát** (play log) | Bài nào đã phát ở giờ ra chơi nào, trên máy nào. |

## Vòng đời yêu cầu bài hát

```
Đã gửi ──(tự duyệt hoặc admin duyệt)──> Trong hàng chờ ──(giờ ra chơi bắt đầu phát)──> Đang phát ──> Đã phát
   │                                         │                                            │
   └─(admin từ chối/link hỏng)──> Bị từ chối  └─(admin gỡ)──> Bị gỡ                        └─(lỗi phát)──> Lỗi, quay lại hàng chờ hoặc bỏ
```
- Chưa phát kịp khi hết giờ ra chơi → giữ nguyên trong hàng chờ cho giờ sau.
- 3 máy phát cùng một giờ ra chơi: một yêu cầu tính là "đã phát" một lần, không phải ba.

## Vòng đời máy phát

Chưa ghép → Trực tuyến (heartbeat đều) → Mất kết nối (quá N phút không heartbeat, vẫn rung theo lịch đã lưu) → Gỡ.

## Quy tắc nghiệp vụ

1. Chuông phải kêu đúng giờ kể cả khi mất mạng: máy phát giữ bản lịch gần nhất.
2. Đồng hồ các máy phát lệch nhau thì 3 loa kêu lệch nhau, nghe rất rõ. Cần biết độ lệch giờ của từng máy.
3. Nhạc chỉ chiếm phần thời lượng ra chơi, phải tắt trước chuông vào lớp.
4. Nội dung trong trường học phải phù hợp: chặn bài trùng, giới hạn số lượt order mỗi người, có quyền gỡ; tuỳ trường bật chế độ duyệt trước.
5. Ngày nghỉ không rung.
6. Thông báo đọc bằng giọng nói tạo trước, không tạo lúc chuông kêu (TTS chậm, mạng chập chờn).

## Vai trò và câu hỏi họ mang theo

| Vai trò | Thiết bị | Câu hỏi |
|---|---|---|
| Học sinh, giáo viên (người order) | Điện thoại, vài lần một tuần | Bài mình order chưa? Bao giờ tới lượt? Giờ ra chơi tới là mấy giờ? |
| Admin (giáo vụ, tổng phụ trách đội) | Laptop, hằng ngày lúc đầu, sau đó ít | Mai có rung đúng không? Hàng chờ có bài nào không ổn? Cả 3 máy có đang sống không? |
| Người trực máy (bảo vệ, giáo viên cạnh máy) | Màn hình máy phát, chỉ khi có sự cố | Máy có đang chạy không, chuông tới là mấy giờ? Tắt nhạc ngay thế nào? |

## Quy trình đầu cuối

1. Admin dựng lịch chuông, lời nhắn, ngày nghỉ; ghép 3 máy phát bằng mã.
2. Người order dán link, thấy vị trí trong hàng chờ.
3. Tới giờ: cả 3 máy rung, đọc thông báo, phát nhạc từ đầu hàng chờ tới hết thời lượng.
4. Bài đã phát rời hàng chờ, vào lịch sử. Bài chưa kịp giữ lại.
5. Admin xem lịch sử, máy nào lỗi.

## Chỉ số

- Tỉ lệ chuông kêu đúng giờ (số lần rung đúng/ số mốc cần rung), theo từng máy.
- Độ lệch giờ giữa các máy (giây).
- Số bài order/ tuần, thời gian chờ trung bình tới lúc phát, số bài phát mỗi giờ ra chơi.
- Tỉ lệ bài lỗi không phát được.

## Màn hình suy ra

| Màn | Trả lời câu hỏi |
|---|---|
| Order (mobile, công khai) | Giờ ra chơi tới là mấy giờ, bài mình đứng thứ mấy |
| Admin · Hôm nay | Hôm nay/mai rung những giờ nào, cả 3 máy sống không, hàng chờ có gì cần gỡ |
| Admin · Lịch chuông | Sửa mốc chuông, lời nhắn, nghe thử; ngày nghỉ |
| Admin · Hàng chờ & lịch sử | Gỡ, sắp lại, xem đã phát gì |
| Admin · Máy phát | Ghép máy, trạng thái, lệch giờ, đổi âm lượng |
| Máy phát (Electron) | Chuông tới, đang phát gì, dừng ngay, máy có kết nối không |
