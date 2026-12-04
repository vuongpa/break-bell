# Review 14: Player app, Settings → Version

Ảnh: `review-14/settings-<trạng thái>-<cỡ>.png`. Có 6 trạng thái ở 1100×720 (ready-during-break, ready-unsaved, checking, downloading, failed, latest), nhưng 800×600 chỉ có 2 (ready-during-break, failed). Dữ liệu giả lập. axe không lỗi ở mọi trạng thái (theo người giao). Đối chiếu thêm `desktop/src/renderer/app.ts` (`describeUpdate`, `showUpdate`) và `desktop/src/main/app-updater.ts` + `main.ts` (`busy()`) để biết khi nào màn nào thật sự hiện ra.

## Lỗi của review 13 đã sửa

| # | Lỗi review 13 | Hiện tại |
|---|---|---|
| 1 | Cảnh báo sai hậu quả ("stops the music"), thiếu lối chờ | Đã sửa. "1.0.6 is ready and installs by itself after the break. Restarting now ends the break on this player." Nói cả việc tự cài lẫn hậu quả đúng. |
| 2 | Không nói việc lưu form trước khi khởi động lại | Đã sửa. Form có thay đổi (checkbox bỏ tích) thì nút thành "Save and restart" (ready-unsaved-1100). |
| 3 | Hổ phách 4.48:1 | Đã sửa. Đo pixel chữ hổ phách ra `#9a5b00` (≈5.19:1 trên `#fbfaf6`). |
| 4 | Khối Version dính chân hộp | Đã sửa. Đáy dòng trạng thái y=490 → đỉnh "Disconnect this player" y=530 (~40 px, kể cả khoảng đệm chữ), dòng đỏ của failed cách 40 px. Hai màu cảnh báo không còn chồng nhau. |
| 5 | Thiếu ảnh trạng thái, chưa axe | Sửa phần lớn. Đủ 6 trạng thái ở 1100, axe sạch. Còn thiếu 4 trạng thái ở 800 (xem lỗi 5). |

## Điểm (trọng số app vận hành)

| Tiêu chí | Điểm | Bằng chứng |
|---|---|---|
| Dùng được (25%) | 8 | Mỗi trạng thái có đúng một nút ở cùng chỗ cạnh "1.0.5": "Check for updates", "Try again", "Restart now", "Save and restart". Cài ngay 1 thao tác, nhãn nói rõ sẽ lưu. Trừ: ở failed, "Try again" không kèm cách tự xử lý (kiểm mạng), và câu lỗi kỹ thuật không giúp người cạnh máy quyết. |
| Thứ bậc thị giác (20%) | 8 | "Save" vẫn là nút nền duy nhất góc dưới phải. Dòng trạng thái đổi màu theo nghĩa (xám đang chạy, xanh lá sẵn sàng, hổ phách giữa giờ, đỏ lỗi) là điểm nhìn thứ hai. Trừ: ở failed có hai dòng đỏ (lỗi cập nhật y≈470 và "Disconnect this player" y≈527) cùng màu, cùng cỡ, mắt khó tách cái nào là sự cố, cái nào là hành động. |
| Khớp nghiệp vụ (20%) | 7 | Câu giữa giờ giải lao giờ đúng. Nhưng ready-unsaved-1100 ghi "It installs by itself when no break is on." trong khi nền ghi "Next break at 22:33 · in 3 h 0 min", tức đang không có giải lao: người đọc hỏi "vậy sao chưa cài?". Theo `main.ts`, `busy()` chỉ tính đang phát/đang giải lao/sắp giải lao, nên ngoài giờ bản mới tự cài gần như ngay, trạng thái trên ảnh hầu như không xảy ra, còn nếu xảy ra thì app tự khởi động lại khi hộp Settings đang mở với thay đổi chưa lưu (mất thay đổi, không báo). Failed hiện "net::ERR_INTERNET_DISCONNECTED", lời máy, không phải giọng nói chuyện của brief. |
| Nhất quán và chăm chút (15%) | 8 | Patrick Hand đồng bộ, nút cùng cao (~46 px ở 1100), nhãn khối cùng cỡ, kẻ `#e7e1d6` ngăn khối. Trừ: nút đổi rộng theo nhãn ("Try again" ~100 px → "Save and restart" ~146 px) nên mép trái nút nhảy giữa các trạng thái. Checking/Downloading có nút xám lặp lại chữ của dòng trạng thái ("Downloading…" + "Downloading 1.0.6… 42%"). |
| Truy cập (10%) | 9 | axe sạch mọi trạng thái. Hổ phách 5.19, xanh lá, đỏ, chữ phụ đều ≥ 4.5. Vùng bấm desktop ≥ 40 px. Nút vô hiệu có chữ xám nhạt (được miễn tương phản, nhưng dòng trạng thái đã nói đủ nên không mất thông tin). |
| Thích ứng (10%) | 8 | 800×600: hộp 520 px (x 140–660) không tràn, câu hổ phách xuống 2 dòng gọn, "Save"/"Cancel" vẫn thấy hết, nền bị che đúng cách. Trừ: chỉ có 2/6 trạng thái ở 800, chưa thấy "Save and restart" (nút rộng nhất) ở cửa sổ nhỏ. |

**Tổng có trọng số: 2.00 + 1.60 + 1.40 + 1.20 + 0.90 + 0.80 = 7.9 / 10. Chưa đạt** (cần ≥ 8.0, sát ngưỡng). Không tiêu chí nào < 7, không lỗi mức chặn trên ảnh. Tăng từ 7.6.

## Lỗi còn lại

1. **[Lớn] Trạng thái "ready ngoài giờ" nói sai và có thể làm mất thay đổi.** Câu "installs by itself when no break is on" mâu thuẫn với lúc đang không có giải lao. Thực tế bản chỉ ở trạng thái ready ngoài giờ khi sắp tới giờ giải lao (`nextBreakSoon`), nên câu đúng là "1.0.6 is ready and installs by itself after the 22:33 break." (dùng giờ thật). Đồng thời `busy()` nên tính cả "hộp Settings đang mở và có thay đổi chưa lưu", để tự cài không đóng app giữa lúc người dùng đang sửa.
2. **[Lớn] Lỗi cập nhật hiện mã kỹ thuật.** "Couldn't check for updates: net::ERR_INTERNET_DISCONNECTED" → "Couldn't check for updates. This computer is offline." Ánh xạ vài lỗi hay gặp (offline, server không trả lời) sang câu người đọc được, lỗi lạ thì chỉ "Couldn't check for updates. Try again later." và để mã thô vào log.
3. **[Nhỏ] Hai dòng đỏ chồng nghĩa ở failed.** Lỗi kiểm tra cập nhật không làm hỏng việc phát chuông (máy vẫn rung theo lịch), hợp với hổ phách "đang chạy nhưng cần chú ý" hơn là đỏ. Đổi tone `bad` của failed sang `warn`, giữ đỏ cho "Disconnect this player".
4. **[Nhỏ] Nút đổi rộng và lặp chữ khi bận.** Cho nút Version một `min-width` bằng nhãn dài nhất ("Save and restart") để mép trái không nhảy; khi Checking/Downloading thì ẩn nút (hoặc giữ nhãn "Check for updates" vô hiệu) thay vì lặp "Downloading…" với dòng dưới.
5. **[Nhỏ] Thiếu ảnh 800×600 cho ready-unsaved, checking, downloading, latest.** Đặc biệt ready-unsaved vì "Save and restart" là nút rộng nhất. Thêm cả "ready-during-break + unsaved" (nhãn "Save and restart" khi đang giải lao, kiểm câu hổ phách còn đúng).

## Không phải lỗi
- "Save and restart" là nút viền, "Save" giữ nền xanh: đúng, cài ngay là việc phụ của hộp.
- Hổ phách cho cảnh báo giữa giờ, xanh lá cho "ready": khớp màu mang nghĩa của brief.
- Không thấy thẻ trong thẻ, KPI, gradient, đoạn văn dài.
