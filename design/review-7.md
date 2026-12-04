# Review 7: Admin Players + Sound + Breaks

Reviewer độc lập, chỉ dựa trên 8 ảnh trong `review-7/` (desktop 1440, mobile 390; Sound có thêm trạng thái đang mở form thêm giọng). Đối chiếu brief §4, §6, §7, rubric `design-flow/standards/rubric.md` (trọng số app vận hành) và checklist `ops-ui-patterns`.
Kiểm tra tự động: không tràn ngang ở mọi màn, axe sạch. Theo ghi chú dữ liệu: máy phát offline trên local nên không có số lệch giờ; spinner/■ của nút nghe thử và toast có trong code nhưng không chụp được, nên không trừ điểm, chỉ ghi là chưa thấy trên ảnh.

## Điểm

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8.5 | Players: "Add player" đã thành nút chính mực xanh duy nhất của trang, nằm cạnh ô "New player name". Mã ghép `N756WA` hiện ngay trong hàng "Meeting room speaker", kèm "Type this code in the player app. Expires in 19 min." và Cancel, đúng 2 thao tác. Sound: cả hàng là radio, chọn là lưu, ▶ trong từng hàng, × chỉ ở "Chị Lan · Uploaded", không có Save chung. Form "New voice" mở ngay tại chỗ, nút "Add voice" không bị khoá khi chưa chọn file (đúng luật để validation báo lỗi). Breaks: chọn mốc trái → sửa phải → Save, Save là primary duy nhất, "Delete break" đỏ ở phía đối diện. Trừ: phản hồi sau thao tác chưa thấy trên ảnh nào. |
| Thứ bậc thị giác | 20% | 8 | Sound: h1 "Announcements read in **Ly (nữ miền Bắc)**" mực xanh, trả lời câu hỏi chính trong 1 giây. Players: câu hổ phách ngay dưới h1 nói rõ hậu quả. Breaks: mốc đang chọn giờ đã có nền xanh nhạt + giờ "10:00" mực xanh, cùng kiểu mục sidebar đang chọn. Trừ: ở Breaks, 5 viên "Mon–Fri" tô đặc mực xanh là khối đậm nhất trang, kéo mắt trước cả Save và trùng màu với nút hành động. |
| Khớp nghiệp vụ | 20% | 8 | Màu offline đã thống nhất hổ phách ở chấm, dòng "Offline · last seen 11 min ago", badge sidebar "• 2" và câu tóm tắt, khớp §7 "offline nhưng vẫn chạy". Nhãn Breaks đã nêu giọng: "Announcement read after the bell, in Ly". Sound có "2 of 2 breaks have an announcement · same volume on every player". Còn thiếu: "Server default voice" vẫn không nói là giọng gì; nhãn Breaks chỉ ghi "Ly" (tên ở Sound là "Ly (nữ miền Bắc)") và không dẫn sang Sound; hàng máy chưa có chỗ dành sẵn cho lệch giờ nên chưa biết khi online sẽ trông ra sao. |
| Nhất quán và chăm chút | 15% | 7.5 | Đã sửa: Breaks bỏ thẻ trắng, tách vùng sửa bằng đường kẻ dọc; "Volume" và "Voice" cùng kiểu tiêu đề Lora; danh sách ngày nghỉ "Fri, 12/25/2026" cùng kiểu với ô "mm/dd/yyyy". Còn: (1) ô "Starts at" hiện "10:00" bằng Lora đậm, ô "Length (min)" và "Name" cạnh đó dùng Be Vietnam thường. (2) Bề rộng nội dung nhảy: Players/Sound dừng ở ~952 px, Breaks kéo tới ~1248 px. (3) Nút viền không cùng quy tắc: "Add a break" full-width ở desktop nhưng co lại ở mobile, "Add" ngày nghỉ full-width ở cả hai, "Listen" co. (4) Mobile: "Sun" rớt xuống dòng riêng dưới hàng ngày. |
| Truy cập | 10% | 8 | axe sạch. Trạng thái luôn có chấm + chữ ("Offline", "Waiting to pair"), không chỉ dựa vào màu. Chữ phụ đủ tương phản trên nền giấy. Yếu: dấu × xoá ngày nghỉ là glyph khoảng 10 px, × của "Chị Lan" cũng nhỏ, vùng bấm khó đạt 44 px; viên tab mobile cao khoảng 43 px. |
| Thích ứng | 10% | 8 | Không tràn ngang. Mobile: Players giữ Remove/Cancel bên phải, form thêm giọng xếp dọc gọn, Breaks xếp danh sách → sửa → ngày nghỉ, Save nằm bên phải trong tầm ngón cái. Trừ: tab bar mobile cắt chữ "Re" ở mép phải (link "Request page") mà không có dấu hiệu cuộn được; ở 1440 px Players/Sound là cột ~720 px bám trái, nửa phải trống. |

**Điểm có trọng số:** 0.25×8.5 + 0.20×8 + 0.20×8 + 0.15×7.5 + 0.10×8 + 0.10×8 = 2.125 + 1.60 + 1.60 + 1.125 + 0.80 + 0.80 = **8.05**

**Kết quả: ĐẠT (sát ngưỡng).** ≥ 8.0, không tiêu chí nào dưới 7, không lỗi mức chặn. Tiêu chí thấp nhất: **Nhất quán và chăm chút (7.5)**, vẫn chủ yếu do trang Breaks.

So với vòng 6 (7.75): đã sửa màu offline, "Add player" thành primary, thẻ trắng ở Breaks, mốc đang chọn có màu chọn, tiêu đề Volume/Voice, nhãn giọng ở Breaks, định dạng ngày nghỉ khớp với ô nhập.

## 5 lỗi lớn nhất

1. **Lớn, Thứ bậc: hàng ngày "Rings on" tô đặc mực xanh.** Năm viên Mon–Fri đặc màu là khối đậm nhất của Breaks, trùng màu với nút Save, mắt rơi vào đây trước khi tới giờ hay lời nhắn.
   *Sửa:* trạng thái bật dùng nền `#e8ecf8` + chữ mực xanh đậm (như mục sidebar và mốc đang chọn), tắt là viền mảnh chữ phụ; để màu đặc chỉ cho Save.

2. **Lớn, Chăm chút: ô "Starts at" khác font các ô còn lại.** "10:00" dùng Lora đậm, ngay cạnh "10" và "Morning break" Be Vietnam thường. Lora theo brief chỉ dành cho tiêu đề và giờ hiển thị, không cho ô nhập.
   *Sửa:* ô giờ dùng cùng font/cỡ/độ đậm với mọi input, số tabular.

3. **Lớn, Chăm chút + Thích ứng: bề rộng trang không đều giữa các mục.** Players/Sound giới hạn ~720 px nội dung (dừng ở ~952 px), Breaks kéo tới ~1248 px; chuyển mục thì mép phải nhảy, và ở 1440 px hai trang kia trống nửa phải.
   *Sửa:* một max-width chung cho vùng nội dung admin (vd 960–1040 px); Breaks thu cột sửa vào cùng khung đó.

4. **Nhỏ, Thích ứng + Truy cập: tab bar mobile cắt "Re" và nút xoá quá nhỏ.** Mép phải tab bar hiện "Re" bị xén, không có fade hay mũi tên báo cuộn; "Request page"/"Sign out" khó tìm trên mobile. × xoá ngày nghỉ và × xoá giọng là glyph nhỏ, vùng bấm có thể < 44 px; tab cao ~43 px.
   *Sửa:* đưa "Request page" và "Sign out" vào một mục "More" hoặc cuối trang thay vì nhét vào tab bar; nếu giữ cuộn ngang thì thêm fade mép phải. Nút × có vùng bấm tối thiểu 44×44 px (padding trong suốt), tab cao ≥ 44 px.

5. **Nhỏ, Nghiệp vụ + Chăm chút: chi tiết giọng đọc và nút phụ chưa liền mạch.** "Server default voice" không nói là giọng gì; nhãn Breaks ghi "in Ly" thay vì tên đầy đủ "Ly (nữ miền Bắc)" và không dẫn sang Sound. Nút viền không cùng quy tắc bề rộng ("Add a break" full-width desktop / co ở mobile; "Add" ngày nghỉ luôn full-width); trên desktop form ngày nghỉ là 3 khối xếp chồng cao hơn cả danh sách.
   *Sửa:* hiện tên thật của giọng mặc định kèm nhãn "Default"; nhãn Breaks "Read by Ly (nữ miền Bắc) after the bell" với tên giọng là link sang Sound. Thống nhất nút phụ co theo chữ; form ngày nghỉ trên desktop gộp một hàng (ngày · lý do · Add).

## Chỗ trông như "AI làm"

- Không còn dấu hiệu rõ: không thẻ trong thẻ, không lưới KPI, không gradient/emoji, câu mô tả chỉ ở chỗ cần (mã ghép, yêu cầu file ghi âm, múi giờ).
- Hàng ngày tô đặc (lỗi 1) là chỗ gần nhất với kiểu "mọi thứ đều nhấn".

## Ngoài phạm vi ảnh, chưa kiểm được

Trạng thái rỗng ("No players yet", "No breaks yet"), máy online có lệch giờ (> 5 s hổ phách), spinner "Preparing…" và nút ■ của ▶/Listen, toast xác nhận sau chọn giọng/Save/Add player/Remove/tải giọng, lỗi TTS và lỗi tải file. Nên chụp các trạng thái này (có thể mock response TTS) ở vòng sau để chốt tiêu chí Dùng được.
