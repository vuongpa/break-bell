# Review 2: Break Bell (reviewer độc lập, chỉ dựa trên ảnh chụp)

Nguồn: `design/review-2/*.png`, brief.md, rubric design-flow. Toast bỏ qua bài và giờ dạng 12h theo locale máy chụp được coi là do môi trường, không trừ điểm. Riêng việc toast che giao diện thì vẫn tính.

## Điểm

### Trang Request (trọng số trang công khai)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 20% | 8 | Ở 390px, form 3 ô và nút "Send song" (y≈460) nằm trong màn đầu. Hàng chờ chia theo lượt. Chưa có ảnh trạng thái sau khi gửi ("Plays at 15:00 today", bài của mình được tô), nên chưa kiểm được nửa sau của luồng. |
| Thứ bậc thị giác | 25% | 8 | "15:00" chữ Lora xanh mực là điểm nhìn đầu tiên duy nhất. Nhãn lượt "15:00 TODAY" màu xanh, các lượt sau màu xám. Dòng phụ "in 18 min · 10 min · 7 songs waiting" có hai chữ "min" đứng liền nhau, đọc không rõ "10 min" là gì. |
| Khớp nghiệp vụ | 15% | 8 | Hàng chờ nhóm theo lượt (đúng yêu cầu "phát lượt nào"). Lời gửi viết bằng Patrick Hand đúng lớp cá tính. Mục "Just played" có giờ. Trang không có kẻ dòng ở đầu trang như brief §7 yêu cầu. |
| Nhất quán và chăm chút | 20% | 7 | Mép trái không thẳng hàng: tiêu đề và form ở x=464, danh sách ở x=456, đường kẻ ở x=440 (mobile: 24 so với 16). Thumbnail "Just played" 40px, còn "Up next" 64px. Thumbnail Alan Walker gần như đen hẳn. |
| Truy cập | 10% | 8 | axe sạch, ô nhập cao khoảng 44px, chữ phụ #6f695e trên nền giấy đủ tương phản. |
| Thích ứng | 10% | 7 | 390px không tràn. Ở 1440px chỉ có một cột 560px, khoảng 880px để trống. Danh sách có thể tận dụng chiều ngang. |

**Có trọng số: 1.6 + 2.0 + 1.2 + 1.4 + 0.8 + 0.7 = 7.7. KHÔNG ĐẠT** (dưới 8.0).

### Admin và player app (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 6 | Nút gỡ (×) và sắp xếp (↑ ↓) chỉ là ký tự khoảng 10px, không có nhãn. Trên mobile, cả hàng nút bị đẩy xuống một dòng riêng dưới meta (Today và Queue). Ở Breaks trên mobile, phần sửa nằm dưới Days off, nên chọn "15:00" xong không thấy gì thay đổi. Ở player, toast che phần trạng thái Server/Clock/"Sync now". |
| Thứ bậc thị giác | 20% | 7 | Today mở đầu bằng câu kết luận đỏ "2 players offline", đúng. Ở Players, nút "Remove" xám đậm nặng hơn trạng thái. Queue không có mốc chia lượt nên không thấy ngay bài nào phát lượt tới. |
| Khớp nghiệp vụ | 20% | 7 | Today có đủ 2 mốc, 3 máy, 5 bài, khớp brief. Nhưng dữ liệu mâu thuẫn: Today ghi "Morning break · over, no songs played", trong khi Queue › Played ghi "BREAK AT 14:31 · FRIDAY, DEC 4" và trang Request ghi "Just played … 14:31 today", mà 14:31 không phải mốc nào. Toast dùng thuật ngữ "(code 150)". Brief yêu cầu trục thời gian cho 2 mốc, nhưng màn chỉ có danh sách. |
| Nhất quán và chăm chút | 15% | 6 | Ba mép phải khác nhau: × ở x≈1092, "Whole queue" ở 1248, "Remove" ở 1240. Players trên mobile có dải trống khoảng 90px dưới thanh tab. Placeholder "Name, e.g. Floor 3 speake" bị cắt. Toast màu navy đậm nằm ngoài bảng màu. |
| Truy cập | 10% | 6 | axe sạch, nhưng vùng bấm ×, ↑, ↓ trên mobile chỉ khoảng 20px (yêu cầu 44px) và là nút chỉ có ký tự. |
| Thích ứng | 10% | 6 | Mobile bị: nút hàng rớt dòng, dải trống ở Players, thứ tự Breaks sai. Desktop ổn, nội dung dừng ở khoảng 1250px. |

**Có trọng số: 1.5 + 1.4 + 1.4 + 0.9 + 0.6 + 0.6 = 6.4. KHÔNG ĐẠT** (dưới 8.0, có tiêu chí dưới 7, còn một lỗi chặn).

## 5 lỗi lớn nhất

1. **Chặn: dữ liệu "đã phát" mâu thuẫn giữa các màn.** Admin Today ghi "Morning break · over, no songs played", còn Queue › Played ghi "BREAK AT 14:31" và trang Request liệt kê "Alan Walker – Faded · 14:31 today". 14:31 không thuộc mốc nào. Cách sửa: lượt phát ngoài lịch (chạy tay hoặc thử) thì gắn nhãn "Test run · 14:31" hoặc "Played manually", và không xếp vào nhóm "Break at…". Nếu lượt thử không tiêu thụ hàng chờ thì không đưa vào "Just played" của trang Request. Dòng 10:00 ở Today nên nêu lý do, ví dụ "over · no player online".
2. **Lớn: nút thao tác trên hàng (Admin Today và Queue) quá nhỏ và rớt dòng trên mobile.** ×, ↑, ↓ là ký tự trần khoảng 10px, trên mobile 390px rơi xuống một dòng riêng dưới meta. Cách sửa: dùng nút icon 44×44 có `aria-label` và tooltip ("Remove", "Move up"), đặt trong một cột cuối căn phải, thẳng mép với "Whole queue". Trên mobile, gộp ↑ ↓ × vào nút "⋯" hoặc vuốt hàng. Sau khi gỡ thì hiện flashbar "Removed · Undo".
3. **Lớn: toast của player che phần trạng thái và không tự tắt.** Trong player-playing, toast che các dòng Server/Clock/"Sync now". Toast vẫn hiện ở màn ghép máy và đè lên modal Settings. Cách sửa: gộp thành một toast "2 songs skipped · kept for the next break", tự tắt sau khoảng 6 giây, đặt ở góc dưới trái (trên phần hàng chờ). Bỏ "(code 150)". Bài bị bỏ qua thì đánh dấu ngay tại hàng bằng nhãn hổ phách "Couldn't play".
4. **Lớn: Admin Queue và hàng chờ của player không chia theo lượt.** Trang Request có nhóm "15:00 TODAY / 10:00 MONDAY", nhưng Admin Queue và "Up next" của player chỉ là danh sách phẳng, lượt nằm lẫn trong meta. Admin sắp lại bài mà không thấy ranh giới "bài nào lọt vào 15:00". Cách sửa: dùng lại tiêu đề nhóm của trang Request cho Admin Queue và player, kèm đường chia "fits in this break" sau bài thứ 2.
5. **Nhỏ: lỗi căn chỉnh và bố cục trên mobile.** (a) Players trên mobile có dải trống khoảng 90px dưới thanh tab: bỏ khoảng padding hoặc vùng flash đang trống. (b) Breaks trên mobile: đưa phần sửa lên ngay dưới danh sách mốc (hoặc mở thành trang hoặc sheet riêng), Days off để xuống cuối. (c) Request: căn header, form, đường kẻ và danh sách cùng một mép trái (x=456 trên desktop, 16 hoặc 24 trên mobile, chọn một giá trị). (d) Players: đổi "Remove" thành link nhỏ hoặc gom vào menu, để trạng thái là thứ được đọc đầu tiên.

## Chỗ trông như "AI làm"

Ít dấu hiệu. Không có lưới KPI, không lồng thẻ, không gradient. Thẻ viền duy nhất là phần sửa ở Breaks. Còn lại vài điểm:
- Dòng "Times follow Asia/Ho_Chi_Minh." và "(code 150)" đưa nguyên mã kỹ thuật lên giao diện, giống nhãn kiểu database. Nên đổi thành "Vietnam time (GMT+7)" và "YouTube won't let this video play here".
- Câu giải thích dưới nút "Test the bell" ("Plays the bell, the announcement and one minute of the queue. Songs stay in the queue.") hai lần nhắc "the queue". Rút còn "Rehearsal · songs stay queued".
- Nhãn nhóm viết hoa có giãn chữ ("15:00 TODAY", "BREAK AT 14:31 · FRIDAY, DEC 4") là kiểu mặc định thường gặp. Viết sentence case bằng Lora sẽ khớp hướng "Trang vở" hơn.
