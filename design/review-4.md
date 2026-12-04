# Review 4: Break Bell, Admin Players + Sound (reviewer độc lập, chỉ dựa trên ảnh chụp)

Nguồn: `design/review-4/*.png`, brief.md mục 4 và 6, rubric design-flow, checklist ops-ui-patterns. Breaks chỉ dùng làm ngữ cảnh. Kiểm tự động: không tràn ngang, axe serious/critical không có. Bộ chọn giờ/ngày theo locale en-US được coi là do môi trường.

## Điểm (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8 | Ghép máy: gõ tên, bấm "Add player", mã "N756WA" hiện ngay trong hàng kèm "Type this code in the player app. Expires in 29 min.", đúng 2 thao tác. Đổi giọng: 1 lần bấm vào hàng, không có nút Save chung, đúng brief. "Remove" nằm ngay trong hàng. Trừ điểm: ▶ và × là ký tự nhỏ khoảng 10px (desktop x≈887/932, mobile x≈310/353), khó bấm trúng. Ô tên giọng chỉ có placeholder, gõ "Anh Vương" vào rồi thì không còn biết ô này để làm gì. |
| Thứ bậc thị giác | 20% | 7 | Sound làm tốt: h1 "Announcements read in **Ly (nữ miền Bắc)**" có tên giọng màu mực, trả lời câu hỏi chính ngay. Hàng được chọn có radio đặc và chữ đậm. Players: mã ghép Lora khoảng 28px màu mực là điểm nhìn đầu tiên, hợp lý khi đang chờ ghép. Trừ 1 vì dấu hiệu AI: dưới mọi h1 đều có dòng phụ, và vế "every player rings the same bell and plays the same queue" là câu giải thích, không phải trạng thái. |
| Khớp nghiệp vụ | 20% | 7 | Sound khớp gần đủ brief: volume 90% lưu ngay, 7 giọng có sẵn + "Chị Lan" có nhãn "Uploaded" và ×, hàng cuối "+ Add a voice from a recording" mở form tại chỗ, có "Choose recording" và "No recording chosen". Players thiếu **lệch giờ** mà brief yêu cầu (trạng thái, lệch giờ, phiên bản; lệch > 5 s thì hổ phách). Hàng chỉ có "Online · v1.0.0", cũng không có lần heartbeat cuối. Dòng kết luận "2 of 2 online" trong khi menu ghi "Players 3" và có máy thứ ba đang chờ ghép. Câu này giấu đúng máy đang chưa chạy. |
| Nhất quán và chăm chút | 15% | 7 | Thang chữ và kẻ hairline đều giữa Players và Sound. Lệch: xoá máy là chữ "Remove" xám đậm, còn xoá giọng và ngày nghỉ là "×". Hàng đang chờ ghép cũng ghi "Remove" thay vì huỷ ghép. Placeholder bị cắt trên mobile ("New player, e.g. Floor 3 sp"). Viền focus ô tên giọng (x 229–955) rộng hơn cột danh sách (232–952). Ở admin-sound-adding-desktop, đường viền sidebar dừng ở y≈900 trong khi trang dài tới 927. ▶ dùng ký tự unicode chứ không dùng icon cùng bộ. |
| Truy cập | 10% | 6 | axe sạch. Nhưng ▶ và × trên mobile trông nhỏ hơn 44px nhiều, × sát mép phải. Viền radio chưa chọn rất nhạt trên nền giấy, nhìn bằng mắt dưới 3:1 cho thành phần UI. Ô tên giọng không có nhãn hiện ra. Chấm trạng thái chỉ khoảng 6px nhưng có chữ "Online" / "Waiting to pair" đi kèm nên đạt. |
| Thích ứng | 10% | 8 | 390px không tràn. Tab ngang 5 mục vừa khít ("Sound" sát mép phải x≈373). Form thêm giọng xếp dọc gọn trên mobile. Ở 1440px cột nội dung khoảng 720px, bỏ trống khoảng 490px bên phải. Chấp nhận được với danh sách nhưng Players trông trống. |

**Có trọng số: 2.0 + 1.4 + 1.4 + 1.05 + 0.6 + 0.8 = 7.25. KHÔNG ĐẠT** (cần ≥ 8.0 và không tiêu chí nào < 7. Truy cập đang 6).

Không có lỗi mức chặn.

## 5 vấn đề lớn nhất

1. **Lớn: Players thiếu lệch giờ và heartbeat.** Brief ghi rõ hàng máy có lệch giờ, và lệch > 5 s thì hổ phách. Sửa: dòng phụ thành "Online · 0.3 s off · v1.0.0". Lệch > 5 s thì đổi chữ và chấm sang hổ phách #a86400 ("6 s off"). Offline thì đỏ "Offline for 12 min".
2. **Lớn: Câu kết luận Players sai trạng thái.** "2 of 2 online" và menu "Players 3" mâu thuẫn, và câu này bỏ qua máy đang chờ ghép. Sửa: "2 online · 1 waiting to pair". Bỏ vế "every player rings the same bell…".
3. **Lớn (Truy cập): ▶ và × quá nhỏ, radio quá nhạt.** Sửa: mỗi nút có vùng bấm 44×44 và aria-label ("Play Bình sample", "Delete Chị Lan"). Dùng icon play/x cùng bộ, cỡ 16–20px. Viền radio chưa chọn đậm tới ≥ 3:1, ví dụ dùng #6f695e.
4. **Lớn: Form thêm giọng không có nhãn và không thành một nhóm riêng.** Sau khi gõ thì không biết ô kia là gì. Form cũng nối thẳng dưới danh sách như một hàng thường. Sửa: thêm nhãn "Voice name" 12px phía trên ô. Gom ô tên, nút chọn file, dòng gợi ý và 2 nút vào một khối lùi lề, bắt đầu bằng hàng "New voice". Bấm "Add voice" khi chưa chọn file thì hiện lỗi đỏ ngay dưới "Choose recording" (không khoá nút).
5. **Nhỏ: Chăm chút chưa đều.** Sửa: thống nhất kiểu xoá (cùng dùng "Remove" hoặc cùng dùng icon × có aria-label) giữa Players, Sound và Days off. Hàng chờ ghép đổi thành "Cancel". Rút placeholder thành "e.g. Pantry speaker" để không bị cắt trên mobile. Sidebar kéo dài hết trang (min-height 100%). Viền focus không vượt cột.

## Chỗ nhìn như AI làm

Nhìn chung các trang này kiềm chế: danh sách kẻ hairline, không có thẻ lồng thẻ, không có lưới KPI, màu đều mang nghĩa (xanh lá = online, hổ phách = chờ ghép, mực = hành động và giọng đang chọn). Các dấu hiệu còn lại:
- Dưới mọi h1 (Players, Sound, Breaks) đều có một dòng phụ. Ở Players, dòng này có câu giải thích chung chung ("every player rings the same bell and plays the same queue").
- Icon là ký tự unicode ▶ / × thay vì một bộ icon.
- Breaks dùng thẻ có viền cho khung sửa, còn Players/Sound dùng hairline. Hai cách dựng khung lẫn nhau giữa các mục admin.
