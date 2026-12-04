# Brief: Chuông Ra Chơi

## 1. Sản phẩm thực chất là gì
Hệ phát thanh giờ ra chơi của một trường: một lịch chuông, một hàng chờ bài hát do cả trường góp, phát đồng loạt qua 3 máy nối loa.

## 2. Người dùng và việc cần làm
- **Người order** (học sinh, giáo viên), điện thoại, vài lần một tuần, mở từ link/QR dán ở lớp.
  1. Order một bài. Mang câu hỏi "bài này được nhận chưa, đứng thứ mấy?". Trả lời: dòng xác nhận + bài của mình được tô trong hàng chờ, kèm "khoảng giờ ra chơi nào sẽ tới".
  2. Xem giờ ra chơi tới. Trả lời: một con số giờ to.
  3. Xem bài nào vừa phát.
- **Admin** (giáo vụ/Tổng phụ trách), laptop, hằng ngày tuần đầu rồi thưa dần.
  1. Kiểm tra hôm nay ổn không: các giờ chuông hôm nay, cả 3 máy sống, hàng chờ có bài lạ không. Trả lời: một trang, ba khối, chỗ nào đỏ là việc cần làm.
  2. Gỡ/sắp lại bài trong hàng chờ.
  3. Sửa giờ chuông, lời nhắn, nghe thử; đánh dấu ngày nghỉ.
- **Người trực máy**, màn hình máy phát, chỉ khi có sự cố: "máy có chạy không, tắt nhạc ở đâu".
- Phần còn lại tự động: máy phát tự rung theo lịch, server tự tạo giọng đọc trước, bài đã phát tự rời hàng chờ.

## 3. Số liệu thật
- Máy phát: 3, cố định. Giờ chuông: 2–4 mốc/ngày (sáng, chiều), lời nhắn 1–3 câu (≤ 300 ký tự thực tế, giới hạn 1000).
- Thời lượng nhạc mỗi giờ ra chơi 10–15 phút → 3–4 bài/lần, khoảng 8 bài/ngày. Trường 1.000 học sinh order nhiều hơn số phát được → hàng chờ dài (dự kiến 20–100 bài), cần hiện "dự kiến phát lúc" thay vì chỉ số thứ tự.
- Tên video YouTube tối đa 100 ký tự, thường 40–80, nhiều chữ hoa/ký hiệu ("[MV] … | Official …").
- TTS VieNeu trên X99: ~3 s cho một câu ngắn, ~8 s qua tailnet. Phải tạo trước.
- Dữ liệu thật hiện có là bản chạy thử 04/12 trên X99: 1 mốc "Ra chơi buổi chiều 14:04", 2 bài (Me at the zoo – Lan 7A; Despacito – Minh 8B).

## Chỗ app hiện tại thiếu so với `domain.md`
| Khái niệm | Hiện tại | Làm |
|---|---|---|
| Ngày nghỉ | Không có, chuông kêu cả ngày lễ | Thêm danh sách ngày nghỉ |
| Máy phát | Một mã thiết bị chung, không biết máy nào sống | Đăng ký từng máy, heartbeat, lệch giờ, phiên bản |
| Lệch giờ | Không đo | Máy so giờ với server, tự bù |
| "Đã phát" với 3 máy | Máy nào báo trước thì xoá | Server ghi một lần cho mỗi giờ ra chơi, idempotent |
| Lịch sử theo giờ ra chơi | Danh sách phẳng | Nhóm theo giờ ra chơi |
| Dự kiến giờ phát | Chỉ số thứ tự | Tính từ thời lượng ra chơi và độ dài bài |
| Duyệt trước | Không | Công tắc "duyệt trước khi vào hàng chờ", mặc định tắt (user chọn ai cũng order) |
| Thông báo khẩn tay | Không | Ngoài phạm vi đợt này |

## 4. Cấu trúc thông tin
- **Order** `/` (công khai): giờ ra chơi tới → form order → hàng chờ (bài của mình nổi lên) → vừa phát.
- **Admin** `/admin`, 4 mục:
  - **Hôm nay** (trang chủ admin): mốc chuông hôm nay theo trục thời gian, trạng thái 3 máy, 5 bài đầu hàng chờ. Trả lời "hôm nay có gì cần làm".
  - **Hàng chờ**: toàn bộ hàng chờ + lịch sử nhóm theo giờ ra chơi.
  - **Lịch chuông**: mốc chuông, lời nhắn, nghe thử, ngày nghỉ.
  - **Máy phát**: 3 máy, ghép máy mới, âm lượng chung.
- **Máy phát** (Electron), một màn: chuông tới, đang phát + Dừng, kết nối.
- Đối tượng trung tâm: **giờ ra chơi tới**. Order dẫn về nó (bài sẽ phát giờ nào), admin Hôm nay xoay quanh nó, máy phát đếm ngược tới nó.

## 5. Luồng chính
- Order: mở link → dán link → gõ tên (trình duyệt nhớ tên lần sau) → bấm Order → thấy bài mình trong hàng chờ. 2 thao tác nếu đã nhớ tên.
- Gỡ bài: Admin Hôm nay → bấm × ở bài → bài biến mất (có hoàn tác 5 s). 1 thao tác.
- Sửa lời nhắn: Lịch chuông → bấm mốc → sửa → Lưu (giọng đọc tự tạo lại, hiện "đang tạo… / sẵn sàng"). 3 thao tác.
- Ghép máy: Máy phát → "Thêm máy" → hiện mã 6 ký tự → gõ mã ở app máy phát. 2 thao tác mỗi bên.
- Dừng nhạc ở máy: bấm Dừng (1 thao tác), hoặc menu khay.

## 6. Trạng thái phải có
| Trang | Rỗng | Đang tải | Lỗi | Rất nhiều | Chữ dài | Trực tiếp | Không quyền |
|---|---|---|---|---|---|---|---|
| Order | "Chưa có bài nào, order bài đầu tiên" | Nút "Đang kiểm tra link…" | Dòng đỏ dưới form: link hỏng, trùng, order quá nhanh, video cấm nhúng | 100 bài: hiện 20 đầu + "còn 80 bài" | Tên bài cắt 2 dòng | Bài đang phát nổi trên cùng "Đang phát" | — |
| Admin Hôm nay | Không có mốc hôm nay: "Hôm nay không rung (Chủ nhật/ngày nghỉ)" | Khung xám | Máy mất kết nối: thẻ máy đỏ + "mất kết nối 12 phút" | — | — | Đang ra chơi: mốc hiện "đang phát bài 2/4" | Chưa đăng nhập → form mật khẩu |
| Hàng chờ | "Chưa ai order" | — | Bài lỗi phát: nhãn "không phát được" | Cuộn, không phân trang (≤ 200) | Cắt 1 dòng + title | Bài đang phát ghim đầu | — |
| Lịch chuông | "Chưa có giờ chuông" + nút thêm | Giọng đọc "đang tạo…" | TTS lỗi: dòng đỏ, vẫn cho lưu | — | Lời nhắn dài: textarea | — | — |
| Máy phát | "Chưa ghép máy nào" + hướng dẫn 1 dòng | — | Lệch giờ > 5 s: cảnh báo | — | Tên máy dài cắt | Heartbeat mỗi 30 s | — |
| App máy phát | Chưa cài đặt → màn ghép máy | — | Mất kết nối: dùng lịch đã lưu, nhãn vàng | — | — | Đang phát: khối xanh + Dừng | Mã sai: báo dưới ô |

## 7. Quan điểm diện mạo
Điền ở chặng 3.
