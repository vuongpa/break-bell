# Review 13: Player app, Settings → Version

Ảnh: `review-10/player-settings.png` (đang giải lao "Break until 19:38", 1.0.6 đã tải xong, dữ liệu giả lập). Cửa sổ 1100×720. Chưa chạy axe, chỉ có một kích thước và một trạng thái (không có ảnh Checking…/Downloading…/Try again/ngoài giờ giải lao).

## Lỗi của review 12 đã sửa

| # | Lỗi review 12 | Hiện tại |
|---|---|---|
| 1 | Cài được giữa giờ giải lao không cảnh báo | Đã sửa. Nút đổi thành "Restart now", dòng trạng thái hổ phách "1.0.6 is ready. A break is on, so restarting now stops the music." (lời văn còn sai, xem lỗi 1 bên dưới) |
| 2 | Hai nút nền xanh | Đã sửa. "Restart now" là nút viền giống "Choose file", "Save" là nút nền duy nhất |
| 3 | Trộn hành động tức thì với form | Đã sửa phần bố cục: "Version" là khối cuối, có đường kẻ `#e7e1d6` ngăn với phần trên. Việc lưu form trước khi khởi động lại không được nói trên màn (xem lỗi 2) |
| 4 | Ghi chú chuông bị tách khỏi Bell sound | Đã sửa. Một dòng ngay dưới "School chime (from admin)": "A file chosen here overrides the admin's bell on this computer only." |
| 5 | "Break Bell 1.0.5" thừa, nút lệch cao | Đã sửa. Nhãn "Version", giá trị "1.0.5"; "Choose file", "Restart now", "Cancel", "Save" cùng cao (~41–42 px đo pixel) |

## Điểm (trọng số app vận hành)

| Tiêu chí | Điểm | Bằng chứng |
|---|---|---|
| Dùng được (25%) | 8 | Cài ngay 1 thao tác, "Restart now" thẳng cột với "Choose file". Hết xung đột hai nút nền. Còn trừ: bấm "Restart now" sẽ lưu form, nhưng màn không nói, người vừa chọn file chuông không biết nó được lưu hay mất. |
| Thứ bậc thị giác (20%) | 8 | "Save" là khối màu đậm duy nhất ở góc dưới phải, đúng việc chính của hộp. Dòng hổ phách là điểm nhìn thứ hai, đúng mức. Trừ: dòng hổ phách (y≈474) cách hàng "Disconnect this player" đỏ chỉ ~17 px, hai màu cảnh báo chồng sát nhau, không có khoảng hay kẻ ngăn khối Version với chân hộp. |
| Khớp nghiệp vụ (20%) | 7 | Cảnh báo giữa giờ giải lao đúng luật. Nhưng "stops the music" sai với dữ liệu trên chính ảnh: cột phải sau hộp ghi "…s on · nothing playing". Giờ giải lao còn chuông và lời nhắn, không chỉ nhạc. Bản ngoài giờ có "installs by itself when no break is on", bản trong giờ bỏ mất, nên người dùng không biết chờ hết giải lao là tự cài, không cần bấm. |
| Nhất quán và chăm chút (15%) | 8 | Font Patrick Hand đồng bộ, nhãn khối "Bell sound"/"Version" cùng cỡ, nút cùng chiều cao, ghi chú một dòng. Trừ: khoảng dưới dòng trạng thái (~17 px) hẹp hơn hẳn khoảng trên đường kẻ (~25 px), chân hộp dính vào khối Version. |
| Truy cập (10%) | 7 | Đo pixel: chữ hổ phách `#a86400` trên nền `#fbfaf6` = **4.48:1**, hụt 4.5:1 cho chữ 14 px. Xanh lá 4.83, chữ phụ 5.21, đỏ 6.26 đạt. Nút ≥ 40 px (desktop, đủ). Chưa có axe. |
| Thích ứng (10%) | 7 | 1100×720 không tràn, hộp còn dư chỗ. Chỉ một kích thước, chưa có ảnh cửa sổ nhỏ hơn. |

**Tổng có trọng số: 2.00 + 1.60 + 1.40 + 1.20 + 0.70 + 0.70 = 7.6 / 10. Chưa đạt** (cần ≥ 8.0). Không tiêu chí nào < 7, không có lỗi mức chặn. Tăng từ 6.9.

## Lỗi còn lại

1. **[Lớn] Lời cảnh báo sai hậu quả và thiếu lối chờ.** "stops the music" trong khi ảnh ghi "nothing playing". Sửa: "1.0.6 is ready · installs by itself after the break. Restarting now ends the break here." Câu đầu giữ thông tin tự cài, câu sau nói đúng hậu quả bất kể có nhạc hay không.
2. **[Lớn] Không nói việc lưu form trước khi khởi động lại.** Khi form có thay đổi chưa lưu, đổi nhãn nút thành "Save and restart" (ngoài giờ: "Save, restart and update" quá dài, dùng "Save and update"). Không có thay đổi thì giữ nhãn hiện tại. Như vậy "Cancel" không còn mơ hồ.
3. **[Nhỏ] Hổ phách hụt tương phản 4.48:1.** Sửa token hổ phách cho chữ thành `#9a5b00` (5.19:1) hoặc `#a06000` (4.82:1), giữ cùng sắc; áp cho mọi chữ hổ phách trong app (Players lệch giờ, Offline), không chỉ ở đây.
4. **[Nhỏ] Khối Version dính vào chân hộp.** Tăng khoảng dưới dòng trạng thái bằng khoảng trên đường kẻ (~24 px) để dòng hổ phách và "Disconnect this player" đỏ không chồng nhau.
5. **[Nhỏ] Thiếu ảnh các trạng thái khác.** Cần chụp: ngoài giờ giải lao ("Restart and update" + chữ xanh lá), "Checking…", "Downloading…" (có % hay không), "Try again" + chữ đỏ, và một cửa sổ nhỏ hơn; chạy axe. Chưa có thì Thích ứng và Truy cập không lên quá 7.

## Không phải lỗi
- Hổ phách cho cảnh báo giữa giờ giải lao hợp quy ước "đang chạy nhưng cần chú ý" của brief.
- "Disconnect this player" đỏ dạng chữ ở chân hộp, đúng nghĩa và không tranh với "Save".
- Không thấy thẻ trong thẻ, KPI, gradient, đoạn văn dài.
