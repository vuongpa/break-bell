# Review 12: Player app, Settings → App version

Ảnh: `review-10/player-settings.png` (trạng thái đã tải xong 1.0.6, dữ liệu giả lập), ngữ cảnh `review-10/player-app.png`. Cửa sổ 1100×720, không có axe, chỉ một kích thước.

## Điểm (trọng số app vận hành)

| Tiêu chí | Điểm | Bằng chứng |
|---|---|---|
| Dùng được (25%) | 7 | Cài ngay chỉ 1 thao tác, nút "Restart and update" nằm thẳng hàng với "Choose file" ở cột phải. Nhưng hộp có hai nút nền xanh ("Restart and update", "Save") với hai cơ chế khác nhau: một nút chạy ngay, một nút chờ lưu form. Bấm cài thì thay đổi chưa lưu (ví dụ file chuông vừa chọn) đi đâu, "Cancel" có huỷ được không, không ai biết. |
| Thứ bậc thị giác (20%) | 6 | Hai khối xanh đậm cùng cỡ: "Restart and update" (giữa hộp) và "Save" (góc dưới). Mắt bị kéo vào nút cập nhật trước, trong khi việc chính của hộp Settings là sửa chuông rồi Save. Dòng trạng thái xanh lá "1.0.6 is ready…" đọc tốt, đúng màu "sẵn sàng". |
| Khớp nghiệp vụ (20%) | 7 | Dòng trạng thái nói đúng luật "installs by itself when no break is on". Nhưng nền phía sau đang là "Break until 19:34", tức đang giải lao, mà nút vẫn mời "Restart and update" không một lời cảnh báo; bấm là ngắt giờ giải lao (chuông, lời nhắn, bài đang chờ). "Break Bell 1.0.5" lặp tên app, nhãn "App version" đã đủ. |
| Nhất quán và chăm chút (15%) | 7 | Font, cỡ chữ nhãn (14) và nút đồng bộ với khối Bell sound. Lỗi: đoạn ghi chú xám "The admin page sets the bell…" thuộc về Bell sound nhưng giờ bị đẩy xuống dưới App version, cách hai khối, đọc như ghi chú của phần cập nhật. Đoạn 3 dòng là dấu hiệu "đoạn văn dài". Nút viền cao ~46 px, nút nền ~44 px, lệch nhẹ. |
| Truy cập (10%) | 8 | Tính tay: chữ xanh lá `#2e7d4f` trên nền giấy ≈ 4.8:1, chữ phụ `#6f695e` ≈ 5.2:1, đạt 4.5:1. Nút cao ≥ 44 px. Chưa chạy axe nên không cho cao hơn. |
| Thích ứng (10%) | 7 | Ở 1100×720 hộp không tràn, còn thừa chỗ dưới. Chỉ có một kích thước để kiểm; cửa sổ Electron nhỏ hơn chưa có ảnh. |

**Tổng có trọng số: 1.75 + 1.20 + 1.40 + 1.05 + 0.80 + 0.70 = 6.9 / 10. Chưa đạt** (cần ≥ 8.0, Thứ bậc 6 < 7).

## 5 lỗi lớn nhất

1. **[Lớn] Bấm cài được giữa giờ giải lao mà không cảnh báo.** Ảnh nền đang "Break until 19:34". Sửa: khi đang giải lao, dòng trạng thái đổi sang hổ phách "A break is on. Restarting now stops it." và nhãn nút thành "Restart now"; ngoài giờ giải lao giữ nguyên chữ hiện tại. Không cần hộp xác nhận thứ hai.
2. **[Lớn] Hai nút chính nền xanh trong một hộp.** Sửa: "Restart and update" dùng kiểu nút viền giống "Choose file" (chữ mực xanh), để dòng trạng thái xanh lá mang ý "đã sẵn sàng". "Save" là nút nền duy nhất. Nếu muốn giữ nền xanh cho cập nhật thì phải tách hẳn nó khỏi form (xem lỗi 3), nhưng vẫn khuyên kiểu viền.
3. **[Lớn] Trộn hành động tức thì với form có Save/Cancel.** Sửa: đặt "App version" làm khối cuối, ngay trên hàng nút, có một đường kẻ `#e7e1d6` ngăn với phần cài đặt phía trên, để đọc ra là việc riêng. Khi bấm cài mà form có thay đổi chưa lưu thì lưu trước rồi mới khởi động lại (hoặc dòng trạng thái ghi "Unsaved changes will be saved first").
4. **[Nhỏ] Ghi chú về chuông bị tách khỏi Bell sound.** Sửa: chuyển đoạn ghi chú lên ngay dưới hàng "School chime (from admin)" và rút còn một dòng, ví dụ "Choose a file only to override the admin's bell on this computer." Thứ tự hộp: Bell sound + ghi chú → tự mở khi khởi động → App version → nút.
5. **[Nhỏ] Lời văn phiên bản thừa và rời.** "Break Bell 1.0.5" lặp tên app. Sửa: hàng chính "1.0.5", dòng trạng thái "1.0.6 is ready · installs by itself when no break is on." Đồng bộ chiều cao nút viền và nút nền (cùng 44 px).

## Không phải lỗi
- Màu xanh lá cho "ready" đúng quy ước brief; đỏ cho "Disconnect this player" đúng nghĩa.
- Không thấy dấu hiệu thẻ trong thẻ, KPI, gradient.
