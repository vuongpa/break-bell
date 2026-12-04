# Review 11: Patrick Hand toàn bộ, sau khi sửa theo review 10 (04/12)

Phạm vi: 14 ảnh trong `review-10/` (chụp lại sau khi sửa): request 1440/390, admin Today/Queue/Breaks/Players/Sound 1440/390, player-app, player-settings. Font và chữ số viết tay là yêu cầu cố định của chủ sản phẩm, không chấm lại. Brief §7 đã cập nhật (Patrick Hand cho mọi chữ, chữ nhỏ nhất 14 px).

Kiểm tự động (theo người giao): không tràn ngang, axe 0 serious/critical.

Đã sửa so với review 10: sàn chữ lên 14 px (nhãn "YouTube link", "Starts at", tên người gửi "Lan", "Hà" đọc rõ); placeholder nghiêng, màu phụ ("For the dev team, ship it!", "Who's sending this?", "Reason, e.g. Tết") không còn lẫn với chữ đã nhập; danh sách Players trên Today thẳng cột với "Breaks today"; số đếm sidebar "Queue 7" 16 px màu chữ; "Choose file" cùng cỡ "Cancel"/"Save".

## Điểm (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8.5 | Gửi bài 2 thao tác (link, tên, "Send song" mực xanh full width); gỡ bài 1 chạm (× trên Today/Queue); sắp xếp ↑↓ ngay hàng; mã ghép "3FYC95" 28 px mực xanh nằm trong hàng "Meeting room speaker" kèm "Expires in 25 min". Trừ: Queue mobile, hàng nút ↑ ↓ × nằm riêng một dòng dưới mỗi bài, cách xa bài, làm danh sách dài gấp rưỡi. |
| Thứ bậc thị giác | 20% | 8 | Điểm nhìn đầu rõ ở mọi màn: "10:00" 44 px (Request), "2 players offline" hổ phách (Today), "19:28" 72 px xanh lá (player). Tiêu đề khối 20 px tách khỏi thân 16 px. Chữ phụ 14 px giờ đọc được. Trừ: lời gửi 19 px mực xanh vẫn là thứ mắt bắt đầu tiên trong hàng hàng chờ, trước tên bài 16 px; số đếm "Up next 7" (Request) và "Up next 2" (player) vẫn nhỏ xám, gần như mất. |
| Khớp nghiệp vụ | 20% | 8.5 | Thuật ngữ, nhóm theo lượt ("10:00 Monday", "15:00 Tuesday"), giọng nói chuyện ("They still ring on the saved schedule but won't get new songs…") đúng brief; tiếng Việt có dấu đủ ("Đoan (nữ miền Nam)", "Nhạc thời đi học của chị"). Trừ nhẹ: Today ghi "0 of 2 players online" trong khi liệt kê 3 máy (máy "Waiting to pair" không được đếm, không nói rõ). |
| Nhất quán và chăm chút | 15% | 7.5 | Thang chữ, khoảng cách, bo góc đều; nút quiet cùng cỡ. Trừ: "7" nét tay 14 px vẫn đọc như "ₜ" trong dòng phụ ("ₜ songs waiting", "ₜ queued", "GMT+ₜ") (giới hạn của glyph, chấp nhận theo yêu cầu, nhưng chỗ số đứng nhỏ cạnh chữ vẫn nên tránh); số đếm Request/player chưa theo cách đã sửa ở sidebar; nút "Listen" (Breaks) to hơn "Add a break" về đệm. |
| Truy cập | 10% | 8 | axe sạch; vùng bấm ↑ ↓ × ▶ 44 px; `--muted` #6f695e trên giấy ≈ 5:1; placeholder đã phân biệt bằng màu + nghiêng; sàn 14 px. Trừ: mã ghép viết tay, "9"/"5" dễ nhầm khi đọc từ xa để gõ sang máy phát. |
| Thích ứng | 10% | 8 | 390 không tràn ngang; tên bài dài xuống 2 dòng rồi cắt "Furious 7…" gọn; form Breaks thành 1 cột. Trừ (có từ trước, chưa sửa): tab "Request p…" bị cắt mép phải không có dấu hiệu cuộn; "Sun" rớt dòng riêng ở Breaks mobile. |

**Tổng có trọng số: 8.15 / 10. Đạt** (≥ 8.0, không tiêu chí nào < 7, không lỗi mức chặn).

Tính: 8.5×0.25 + 8×0.20 + 8.5×0.20 + 7.5×0.15 + 8×0.10 + 8×0.10 = 2.125 + 1.60 + 1.70 + 1.125 + 0.80 + 0.80 = 8.15.

Dấu hiệu "AI làm": không thấy.

## 5 lỗi còn lại (không chặn, nên sửa)

1. **Nhỏ · Chăm chút / Thứ bậc: số đếm "Up next" ở Request và player chưa theo sidebar.** `request.html` 40 dùng `<span class="muted">`, nhỏ và xám nên "7" thành "ₜ". Dùng cùng lớp với sidebar:
   ```html
   <h2 class="section-title">Up next <span class="count" id="queue-count"></span></h2>
   ```
   và trong `base.css`/`desktop/src/renderer/styles.css`: `.section-title .count { font-size: 16px; color: var(--ink); margin-left: var(--s2); }`.

2. **Nhỏ · Thích ứng: tab "Request page" bị cắt ở 390.** Đưa "Request page ↗" và "Sign out" ra khỏi thanh tab trên mobile (vào cuối trang hoặc menu), hoặc thêm dấu hiệu cuộn: `.sidebar nav { mask-image: linear-gradient(90deg, #000 85%, transparent); }`. Cách đầu gọn hơn: 5 tab còn lại vừa 390.

3. **Nhỏ · Dùng được: hàng ↑ ↓ × ở Queue mobile tách xa bài.** Đặt nút cạnh ảnh bìa thay vì dòng riêng, hoặc giữ dòng riêng nhưng căn trái thẳng mép chữ và bỏ khoảng trống phía trên: `.song .actions { margin-top: 0; justify-content: flex-start; gap: var(--s1); }` để mỗi bài ngắn lại ~16 px và nút gắn với bài.

4. **Nhỏ · Thích ứng: "Sun" rớt dòng ở Breaks mobile.** 7 chip không vừa 358 px. Giảm đệm chip trên mobile: `@media (max-width: 480px) { .day-chip { padding: 6px 10px; min-width: 44px; } .days { gap: 6px; } }` (giữ vùng bấm 44 px chiều cao).

5. **Nhỏ · Khớp nghiệp vụ: số máy trên Today không khớp danh sách.** "0 of 2 players online" nhưng liệt kê 3 máy. Đổi dòng phụ thành "0 of 2 online · 1 waiting to pair" để người đọc không phải tự suy.
