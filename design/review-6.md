# Review 6: Admin Players + Sound + Breaks

Người review độc lập, chỉ dựa trên ảnh trong `review-6/` (desktop 1440, mobile 390), đối chiếu brief §4, §6, §7, rubric `design-flow/standards/rubric.md` (trọng số app vận hành) và checklist `ops-ui-patterns`.
Kiểm tra tự động: không tràn ngang, axe sạch. Máy phát offline trên local nên không có số lệch giờ (không trừ điểm cho việc thiếu số, chỉ ghi nhận chưa thấy cách hiển thị).

## Điểm

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8 | Players: nhập tên → "Add player" → mã `N756WA` hiện ngay trong hàng, kèm "Expires in 24 min" và Cancel, đúng 2 thao tác. Sound: chọn giọng là bấm cả hàng (radio), ▶ nghe thử trong hàng, × chỉ có ở "Chị Lan · Uploaded", không có Save chung. Form thêm giọng mở ngay tại chỗ, tên + "Choose file" + "Add voice". Breaks: chọn mốc bên trái → sửa → Save, 3 thao tác đúng brief; Save là primary duy nhất. Trừ điểm: "Add player" vẫn là nút viền xám, trang Players không có hành động chính nổi bật. Ảnh không cho thấy trạng thái đang tạo/đang phát của ▶ và Listen, cũng không có xác nhận sau khi chọn giọng hay lưu. |
| Thứ bậc thị giác | 20% | 8 | Players: câu hổ phách "2 offline. They still ring on the saved schedule but won't get new songs until the app is back online." đứng ngay dưới h1, đọc là hiểu hậu quả (đã sửa so với vòng 5). Sound: h1 "Announcements read in **Ly (nữ miền Bắc)**" mực xanh, trả lời câu hỏi trong 1 giây. Breaks: giờ "10:00 / 15:00" Lora dẫn danh sách. Trừ: ở Breaks, tiêu đề thẻ "Morning break at 10:00" và thẻ trắng có viền cạnh tranh với h1 "Breaks"; mốc đang chọn chỉ khác các mốc khác bằng nền trắng + viền mảnh, không có màu chọn. |
| Khớp nghiệp vụ | 20% | 7.5 | Lời văn tốt: "Type this code in the player app", "5–15 seconds of one person speaking clearly, no music", "Vietnam time (GMT+7)". Thiếu/lệch: (1) màu offline mâu thuẫn — câu tóm tắt hổ phách (đúng nghĩa §7 "offline nhưng vẫn chạy") nhưng chấm và dòng "Offline · last seen 6 min ago" lại đỏ, badge sidebar "• 2" cũng đỏ. (2) "Server default voice" vẫn không nói là giọng gì. (3) Breaks ghi "Announcement read after the bell (Vietnamese voice)" mà không nêu giọng đang dùng (Ly), dù Sound đã có câu trả lời đó. (4) Hàng máy chưa có chỗ cho lệch giờ, không biết khi online sẽ hiện ra sao. |
| Nhất quán và chăm chút | 15% | 7 | Players và Sound phẳng, kẻ dòng đều, cột ▶ và × thẳng hàng, chấm trạng thái hàng "Meeting room speaker" đã ngang tên. Form "New voice" đã bỏ thẻ trắng + thanh xanh, thụt lề thẳng với tên giọng. Lỗi: (1) Breaks còn thẻ trắng có viền bao cả vùng sửa và mốc đang chọn, lệch khỏi kiểu phẳng của hai trang kia (dấu hiệu "AI làm", −1). (2) Ô giờ hiện "10:00 AM" (12 giờ, chữ serif đậm) trong khi danh sách ghi "10:00" (24 giờ); ô ngày "mm/dd/yyyy" trong khi danh sách ghi "Fri, Dec 25, 2026". (3) Bề rộng nội dung không đều: Players/Sound dừng ở ~952 px, Breaks kéo tới ~1247 px. (4) "Volume" là nhãn thân chữ đậm còn "Voice" là h2 Lora, hai khối ngang cấp mà khác kiểu. (5) Nút "Add a break", "Add", "Listen" cùng kiểu viền với nhau nhưng "Add a break" full-width ở desktop, co lại ở mobile. |
| Truy cập | 10% | 8 | axe sạch. Trạng thái có chấm + chữ ("Offline", "Waiting to pair"). Chữ phụ `#6f695e` trên nền giấy đủ tương phản. Yếu: tab bar mobile cao khoảng 40 px (viên "Players"/"Sound"), dưới 44 px; dấu × xoá ngày nghỉ ở Breaks là glyph rất nhỏ, khó nhận ra là nút; nhãn "Uploaded" 12 px xám nhạt trong viền mảnh. |
| Thích ứng | 10% | 8 | Không tràn ngang. Tab bar 390 px đã vừa đủ 5 mục, "Sound" không còn bị xén. Players mobile giữ Remove/Cancel bên phải, form thêm giọng xếp dọc gọn, Breaks xếp danh sách → sửa → ngày nghỉ hợp lý. Trừ: "Request page" và "Sign out" vẫn không có trên mobile; ở 1440 px Players/Sound là cột 720 px bám trái, nửa phải trống. |

**Điểm có trọng số:** 0.25×8 + 0.20×8 + 0.20×7.5 + 0.15×7 + 0.10×8 + 0.10×8 = 2.00 + 1.60 + 1.50 + 1.05 + 0.80 + 0.80 = **7.75**

**Kết quả: CHƯA ĐẠT** (cần ≥ 8.0). Không tiêu chí nào dưới 7, không có lỗi mức chặn. Tiêu chí thấp nhất: **Nhất quán và chăm chút (7)**, kéo xuống chủ yếu bởi trang Breaks.

So với vòng 5 (7.50): đã sửa câu kết luận Players, chấm trạng thái lệch hàng, khung "New voice" kiểu callout, tab bar mobile bị xén.

## 5 lỗi lớn nhất

1. **Lớn, Chăm chút + nghiệp vụ: định dạng giờ và ngày ở Breaks không khớp phần còn lại.** Ô "Starts at" hiện "10:00 AM" (12 giờ, serif đậm) cạnh danh sách "10:00"; ô ngày nghỉ "mm/dd/yyyy" cạnh "Fri, Dec 25, 2026". Văn phòng Việt Nam dùng 24 giờ, admin dễ nhập nhầm ngày/tháng.
   *Sửa:* ô giờ 24 giờ (`HH:MM`, đặt `lang` phù hợp hoặc ô text có mặt nạ), chữ Be Vietnam như các ô khác; ô ngày hiển thị cùng kiểu "Fri, Dec 25" hoặc `dd/mm/yyyy`.

2. **Lớn, Chăm chút (dấu hiệu "AI làm"): Breaks còn thẻ trắng có viền.** Vùng sửa là thẻ trắng bo góc có viền, mốc đang chọn cũng là thẻ trắng; Players và Sound đã phẳng. Bề rộng trang cũng nhảy từ ~952 px lên ~1247 px khi chuyển mục.
   *Sửa:* bỏ nền/viền thẻ, tách vùng sửa bằng một đường kẻ dọc `#e7e1d6`; mốc đang chọn dùng nền `#e8ecf8` + chữ mực xanh như mục sidebar đang chọn; giới hạn tổng bề rộng về cùng max-width với các trang khác.

3. **Lớn, Khớp nghiệp vụ: màu "offline" nói hai điều khác nhau.** Câu tóm tắt hổ phách bảo máy vẫn rung theo lịch, nhưng chấm, chữ "Offline · last seen 6 min ago" và badge sidebar đều đỏ (đỏ theo §7 là lỗi).
   *Sửa:* offline dưới một ngưỡng (vd 30 phút) thì hổ phách ở mọi chỗ (chấm, dòng, badge); quá ngưỡng hoặc chưa từng tải lịch mới chuyển đỏ và câu tóm tắt đổi theo.

4. **Lớn, Dùng được (checklist ops #5): không thấy phản hồi sau thao tác.** Không ảnh nào cho thấy ▶/Listen đang tạo giọng (TTS 3–8 s) hay đang phát, không có xác nhận sau khi chọn giọng, Save, Add player, Remove hay tải giọng lên. Brief §6 yêu cầu "Preparing voice…" và dòng đỏ khi TTS lỗi.
   *Sửa:* ▶ → spinner + "Preparing…" → ■ khi phát; toast/flashbar ngắn "Announcements now read in Bình", "Saved. Voice ready."; chụp các trạng thái này ở vòng sau. Kèm theo: cho "Add player" thành nút chính (mực xanh) vì đó là hành động duy nhất của trang Players.

5. **Nhỏ, Nghiệp vụ + chăm chút: các mảnh giọng đọc chưa nối với nhau.** "Server default voice" không có tên thật; nhãn ở Breaks "(Vietnamese voice)" không nêu giọng Ly đang dùng; "Volume" và "Voice" khác kiểu tiêu đề; trên mobile tab cao ~40 px và thiếu "Request page"/"Sign out".
   *Sửa:* đổi thành tên giọng thật + nhãn "default"; nhãn Breaks "Read by Ly (nữ miền Bắc) after the bell" kèm link sang Sound; "Volume" cùng kiểu h2 với "Voice" hoặc cả hai cùng nhãn; tab mobile cao ≥ 44 px, thêm hai link còn thiếu vào cuối tab bar hoặc menu.

## Chỗ trông như "AI làm"

- Thẻ trắng có viền ở Breaks (vùng sửa + mốc đang chọn), như lỗi 2.
- Players và Sound không còn dấu hiệu: không lưới KPI, không thẻ lồng thẻ, không gradient, không emoji, câu mô tả chỉ có ở chỗ cần (hướng dẫn mã ghép, yêu cầu file ghi âm).

## Ngoài phạm vi ảnh, chưa kiểm được

Trạng thái rỗng ("No players yet", "No breaks yet"), máy online có lệch giờ (và hổ phách khi > 5 s), lỗi tải giọng lên, "Preparing voice…" / lỗi TTS ở Breaks, xác nhận trước Remove/×, trang Today và Queue.
