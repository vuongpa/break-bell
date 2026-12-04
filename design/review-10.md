# Review 10: đổi toàn bộ chữ sang Patrick Hand (04/12)

Phạm vi: 14 ảnh trong `review-10/` (request 1440/390, admin Today/Queue/Breaks/Players/Sound 1440/390, player-app, player-settings). Lựa chọn font là yêu cầu cố định của chủ sản phẩm, không chấm lại. Chỉ chấm hệ quả của việc đổi font: thứ bậc khi mất chữ đậm, chữ nhỏ, số và giờ, placeholder, chỗ lệch.

Kiểm tự động (theo người giao): không tràn ngang, axe 0 serious/critical. Đối chiếu CSS: `server/bell/web/base.css` 24–37 (`--serif`, `--sans` trỏ về `--hand`, `font-size-adjust: 0.53 !important`, `font-synthesis-weight: none`).

## Điểm (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8.5 | Luồng không đổi: gửi bài 2 thao tác (link, tên, "Send song"), gỡ bài 1 thao tác (× trên Today), ghép máy hiện mã "3FYC95" ngay trong hàng. Nút chính vẫn nổi nhờ nền mực xanh, không cần chữ đậm. Trừ: mã ghép viết tay phải gõ lại ở máy phát, "9" và "5" nét tay dễ đọc nhầm khi đứng xa. |
| Thứ bậc thị giác | 20% | 7.5 | Điểm nhìn đầu vẫn rõ nhờ cỡ: "10:00" 56 px (Today), 44 px (Request), "19:24" 72 px (player). Tiêu đề khối 20 px ("Breaks today", "Players", "Up next") vẫn tách được khỏi thân 16 px. Trừ: mọi chữ 12 px (nhãn ô "YouTube link", "Starts at", tên người gửi "Lan", "Hà", dòng phụ "Online · seen 1 min ago · clock not checked yet · v1.0.0") nay vừa nhỏ vừa nét mảnh, mờ hẳn đi; nhãn trường (trước là 600) giờ cùng vai với chữ phụ; tên bài 14 px bị lời gửi 19 px lấn át, mắt đọc lời gửi trước tên bài ở mọi hàng hàng chờ; `.count.bad` trước dựa vào 700 để nổi, giờ chỉ còn màu. |
| Khớp nghiệp vụ | 20% | 8.5 | Nội dung, thuật ngữ, nhóm theo lượt ("10:00 Monday", "15:00 Monday"…) giữ nguyên; giọng nói chuyện hợp hơn với nét tay. Tiếng Việt có dấu hiển thị đủ ("Chúc mừng sinh nhật Ngọc!", "Đoan (nữ miền Nam)"). Brief §7 còn ghi Patrick Hand chỉ dùng cho lời gửi: cần sửa brief theo quyết định mới, không trừ điểm. |
| Nhất quán và chăm chút | 15% | 7 | Trừ: số "7" của Patrick Hand có gạch ngang, ở 12–16 px đọc thành "ₜ"/"ƭ" ("ₜ songs waiting", "Queue ₜ", "GMT+ₜ", "Furious ₜ Soundtrack", "Synced 19:1ₜ"); `tabular-nums` không có tác dụng vì font không có bảng số đều. Danh sách máy trên Today thụt vào ~40 px và cách tiêu đề ~50 px so với cột "Breaks today" (ol `.players.compact` không có reset, chỉ `.rows` có). Nút "Listen" (Breaks) và "Choose file" (player settings) chữ to hơn "Add a break"/"Add". Placeholder ô ngày "mm/dd/yyyy" màu mực đậm, trông như đã nhập. |
| Truy cập | 10% | 7.5 | axe sạch, vùng bấm mobile ▶/×/↑↓ 44 px, tương phản `--muted` #6f695e trên giấy ≈ 5:1. Trừ: chữ 12 px nét tay mảnh dưới mức đọc thoải mái dù đạt tỷ lệ tương phản; placeholder ô ghi chú dùng `.hand` 20 px màu mực, giống hệt lời gửi đã nhập. |
| Thích ứng | 10% | 8 | 390 không tràn; tên bài dài xuống 2 dòng gọn ("Wiz Khalifa – See You Again ft. Charlie Puth [Official Video] Furious 7 Soundtrack"). Trừ (có từ trước): tab "Request pag…" bị cắt mép phải không có dấu hiệu cuộn; hàng ngày "Sun" rớt xuống dòng riêng ở Breaks mobile. |

**Tổng có trọng số: 7.93 / 10. Chưa đạt** (< 8.0; không tiêu chí nào < 7, không có lỗi mức chặn).

Tính: 8.5×0.25 + 7.5×0.20 + 8.5×0.20 + 7×0.15 + 7.5×0.10 + 8×0.10 = 2.125 + 1.50 + 1.70 + 1.05 + 0.75 + 0.80 = 7.925.

Dấu hiệu "AI làm": không thấy mới. Sửa lỗi 1 và 2 dưới đây là đủ kéo Thứ bậc và Chăm chút lên 8+, tổng qua 8.0.

## 5 lỗi lớn nhất

1. **Lớn · Thứ bậc / Truy cập: sàn chữ 12 px quá nhỏ với nét tay.** Patrick Hand hẹp và mảnh, mất 600/700 thì 12 px chỉ còn là vệt xám. Nâng sàn lên 14 px, giữ khác biệt bằng màu:
   ```css
   .field > span, .small, .song-by { font-size: 14px; }
   .field > span { color: var(--ink); }
   ```
   Áp cùng cho các dòng 12 px trong `admin.css` 278, 350, 410, 475 và dòng giải thích trong player settings (`desktop/src/renderer/styles.css`).

2. **Lớn · Chăm chút: số "7" đọc thành "ₜ".** Lỗi nằm trong glyph, CSS không đổi được nét. Cách sửa trong ràng buộc "toàn bộ là Patrick Hand": để số đếm đứng một mình to và tách khỏi chữ, không đặt "7" 12–14 px sát chữ:
   ```css
   .count { font-size: 16px; color: var(--ink); min-width: 1.5em; text-align: center; }
   .count.bad { color: var(--bad); text-decoration: underline; text-underline-offset: 3px; }
   ```
   Nếu chủ sản phẩm chấp nhận ngoại lệ cho riêng chữ số, thêm `@font-face { font-family: 'Hand Digits'; src: …BeVietnamPro-400-latin.woff2; unicode-range: U+0030-0039; }` và `--hand: 'Hand Digits', 'Patrick Hand', …`: giờ, số đếm, mã ghép, % sẽ đọc chắc và có số đều thật.

3. **Lớn · Truy cập: placeholder lẫn với chữ đã nhập.** Ô ghi chú (`textarea.hand`) hiện placeholder "For the dev team, ship it!" 20 px màu mực, y như lời gửi thật; ô ngày "mm/dd/yyyy" màu ink. Font không có italic, nên dùng chính độ nghiêng giả làm tín hiệu "chưa nhập":
   ```css
   .input::placeholder, .textarea::placeholder { color: var(--muted); opacity: 1; font-style: italic; }
   .textarea.hand::placeholder { color: var(--muted); }
   input[type="date"]:invalid::-webkit-datetime-edit { color: var(--muted); font-style: italic; }
   ```
   (Ô ngày đã có `required` nên `:invalid` bắt đúng trạng thái trống.)

4. **Nhỏ · Thứ bậc: tên bài bị lời gửi lấn.** Tên bài 14 px ink, lời gửi 19 px mực xanh: lời gửi thành điểm nhìn của mỗi hàng, tên bài chìm. Thu hẹp chênh lệch để tên bài vẫn là dòng đầu:
   ```css
   .song-title { font-size: 16px; }
   .song .hand { font-size: 18px; }
   ```

5. **Nhỏ · Chăm chút: lệch hàng và cỡ nút không đều.** Máy phát trên Today thụt 40 px so với cột "Breaks today"; "Listen", "Choose file" to hơn các nút quiet khác.
   ```css
   .players.compact { list-style: none; margin: 0; padding: 0; }
   .button, .button.quiet { font-size: 16px; line-height: 1.25; }
   ```

Ghi chú ngoài phạm vi font (có từ trước): tab "Request page" bị cắt ở 390 không có dấu hiệu cuộn; Sat/Sun rớt dòng ở Breaks mobile.
