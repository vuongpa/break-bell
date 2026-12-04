# Review 5: Admin Players + Sound

Người review độc lập, chỉ dựa trên ảnh chụp trong `review-5/` (desktop 1440, mobile 390), đối chiếu brief §4, §6, §7 và rubric (trọng số app vận hành).

## Điểm

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8 | Sound: chọn giọng là bấm một hàng (radio), ▶ nghe thử ngay trong hàng, × chỉ có ở hàng "Chị Lan · Uploaded". Không có nút Save chung, đúng brief. Players: nhập tên → "Add player" → mã `N756WA` hiện ngay trong danh sách kèm "Expires in 26 min" và Cancel, đúng 2 thao tác. Trừ điểm vì "Add player" là nút viền xám giống hệt Remove/Cancel nên không có hành động chính rõ. ▶ là tam giác trơn, ảnh không cho thấy trạng thái đang tạo hay đang phát (TTS mất 3–8 s). |
| Thứ bậc thị giác | 20% | 7.5 | Sound rất tốt: h1 "Announcements read in **Ly (nữ miền Bắc)**", tên giọng tô mực xanh, nhìn 1 giây là biết câu trả lời. Players: điểm nhìn đầu là mã ghép Lora xanh, hợp lý. Nhưng sự thật quan trọng nhất của trang là *mọi máy đã ghép đều offline*, mà dòng tóm tắt "2 offline · 1 waiting to pair" lại xám, cùng cỡ phụ đề. |
| Khớp nghiệp vụ | 20% | 7 | Brief §4 yêu cầu mỗi máy có "trạng thái, **lệch giờ**, phiên bản". Hàng chỉ có "Offline · last seen 4 min ago · v1.0.0", không có lệch giờ nên trạng thái hổ phách "lệch > 5 s" (§6) không có chỗ để hiện. Sound: "Default voice" không cho biết đó là giọng gì. Dòng "same volume on every player" nằm ở phụ đề h1 chứ không cạnh thanh Volume. Lời văn tốt: "Type this code in the player app", "5–15 seconds of one person speaking clearly, no music". |
| Nhất quán và chăm chút | 15% | 7 | Thang chữ, kẻ dòng `#e7e1d6`, khoảng cách hàng 53 px đều. Cột ▶ và cột × thẳng hàng ở mọi hàng. Lỗi: chấm hổ phách của hàng "Meeting room speaker" nằm ngang dòng mã chứ không ngang tên như hai chấm đỏ. "Volume" là nhãn thân chữ còn "Voice" là h2 Lora, hai khối ngang cấp mà khác kiểu. Khung "New voice" là thẻ trắng có thanh xanh bên trái, lệch hẳn khỏi kiểu danh sách phẳng của trang (−1, dấu hiệu "AI làm"). |
| Truy cập | 10% | 8 | axe sạch. Icon có vùng bấm 44×44 và aria-label. Chữ phụ `#6f695e` trên `#fbfaf6` khoảng 5:1. Trạng thái có chấm + chữ ("Offline", "Waiting to pair"), không chỉ dựa vào màu. Nhãn "Uploaded" 12 px xám nhạt trong viền mảnh là chỗ yếu nhất. |
| Thích ứng | 10% | 7.5 | Không tràn ngang. Ở 390 px hàng Players vẫn giữ Remove/Cancel bên phải, form thêm giọng xếp dọc gọn. Tab bar mobile cắt mép phải: viên "Sound" đang chọn bị xén ở trang Sound, không có dấu hiệu cuộn ngang. "Request page" và "Sign out" biến mất trên mobile. Ở 1440 px nội dung là cột 720 px bám trái, nửa phải màn trống nhưng chấp nhận được với danh sách. |

**Điểm có trọng số:** 0.25×8 + 0.20×7.5 + 0.20×7 + 0.15×7 + 0.10×8 + 0.10×7.5 = 2.00 + 1.50 + 1.40 + 1.05 + 0.80 + 0.75 = **7.50**

**Kết quả: CHƯA ĐẠT.** Cần ≥ 8.0. Không tiêu chí nào dưới 7 và không có lỗi mức chặn, nên chỉ cần sửa vài lỗi lớn là qua.

## 5 vấn đề lớn nhất

1. **Lớn, Khớp nghiệp vụ: Players thiếu lệch giờ.** Brief ghi rõ lệch giờ là một trong ba thông tin của máy và lệch > 5 s phải hiện hổ phách.
   *Sửa:* thêm vào dòng meta: `Online · clock +0.3 s · v1.0.0`. Khi lệch > 5 s thì riêng đoạn `clock +7 s` đổi sang hổ phách. Máy offline thì hiện lệch đo được lần cuối hoặc bỏ đoạn đó.

2. **Lớn, Thứ bậc + nghiệp vụ: trang Players không nói ra hậu quả của sự cố.** "2 offline" xám trong khi 2/2 máy đã ghép đều mất kết nối. Admin phải tự suy ra chuyện gì xảy ra. Theo brief, máy offline vẫn rung theo lịch đã lưu nhưng không nhận bài mới.
   *Sửa:* đổi dòng tóm tắt thành một câu kết luận có màu, cùng kiểu với Today, ví dụ "Both players offline. They still ring on their saved schedule but won't get new songs." Mỗi hàng offline thêm một dòng việc cần làm ("Open the player app on that machine"). Cân nhắc dùng hổ phách thay vì đỏ cho "offline nhưng vẫn chạy" đúng nghĩa màu ở §7, chỉ dùng đỏ sau một ngưỡng thời gian.

3. **Lớn, Dùng được: nghe thử và chọn giọng không có phản hồi nhìn thấy được.** Không ảnh nào cho thấy hàng đang "Preparing…" hoặc đang phát (▶ thành ■). Chọn giọng cũng không có xác nhận đã lưu. TTS mất 3–8 s, nên admin sẽ bấm ▶ nhiều lần.
   *Sửa:* hàng đang tạo mẫu thì ▶ thành spinner nhỏ + chữ "Preparing…", đang phát thì thành ■ Stop. Chọn xong thì h1 đổi tên và có toast "Announcements now read in Bình". Chụp thêm hai trạng thái này cho vòng review sau.

4. **Nhỏ, Chăm chút: khung "New voice" là thẻ trắng có thanh nhấn xanh bên trái.** Đây là chỗ duy nhất trên hai trang trông như AI làm: kiểu callout có border-left đặt giữa một danh sách phẳng trên nền giấy. Nút "Add voice" màu xanh đặc cũng là nút primary đầu tiên của trang, to hơn hẳn mọi thứ phía trên.
   *Sửa:* để form phẳng ngay trong vị trí của hàng "Add a voice from a recording", bỏ nền trắng và thanh xanh, chỉ thụt lề 30 px cho thẳng với tên giọng. Giữ nút xanh nhưng cho cùng chiều cao với "Choose file".

5. **Nhỏ, Thích ứng + chăm chút: lệch nhỏ trên mobile và trong hàng.** Tab bar 390 px xén viên "Sound" ở mép phải, không có dấu hiệu cuộn ngang. Chấm trạng thái của hàng đang chờ ghép canh theo dòng mã chứ không theo tên. "Default voice" không có tên thật.
   *Sửa:* thêm vệt mờ ở mép hoặc tự cuộn tab đang chọn vào giữa. Đặt chấm trạng thái theo baseline của tên máy ở mọi hàng. Đổi "Default voice" thành tên giọng thật kèm nhãn "default".

## Chỗ trông như "AI làm"

- Khung "New voice" (thẻ trắng + border-left xanh), như mục 4.
- Ngoài chỗ đó thì không thấy: không lưới KPI, không thẻ lồng thẻ, không gradient, không emoji. Hai trang dùng danh sách phẳng có kẻ dòng, chữ Lora/Be Vietnam Pro, màu dùng đúng nghĩa. Trang Breaks (chỉ để tham chiếu) vẫn còn thẻ trắng có viền bao vùng sửa, nhưng nằm ngoài phạm vi vòng này.

## Ngoài phạm vi ảnh, chưa kiểm được

Trạng thái rỗng "No players yet", lỗi tải lên hoặc xử lý giọng, xác nhận trước khi Remove/×, và máy online với số lệch giờ thật.
