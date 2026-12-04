# Review 1: Break Bell

Người chấm độc lập, chỉ dựa trên ảnh chụp trong `review-1/`. Rubric: `~/.claude/skills/design-flow/standards/rubric.md`.

Có hai loại màn nên chấm theo hai bộ trọng số: trang Request là trang công khai, còn Admin và Player app là app vận hành. Muốn đạt thì cả hai phải đạt.

## 1. Trang Request (trọng số trang công khai)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 20% | 7 | Form 3 ô với nút "Send song" xanh mực nằm ngay dưới giờ, gửi bài mất 2 thao tác. Nhưng ảnh không có trạng thái sau khi gửi ("Plays at 15:00 today" và bài của mình được tô), mà đây chính là câu hỏi số 1 trong brief, nên chưa kiểm được. |
| Thứ bậc thị giác | 25% | 8 | "15:00" (Lora, xanh mực, cỡ 44) là chỗ mắt nhìn đầu tiên. Dòng "in 21 min · 10 min · 7 songs waiting" đứng thứ hai, rồi tới form. |
| Khớp nghiệp vụ | 15% | 8 | Hàng chờ nhóm theo lượt ("15:00 TODAY", "10:00 MONDAY", "15:00 MONDAY", "10:00 TUESDAY"), mỗi lượt 2 bài, khớp số liệu 2 bài/lượt. Lời gửi viết tay Patrick Hand đúng một lớp cá tính. Thiếu: ảnh không có trạng thái "On now", trạng thái bài của mình hay các lỗi. |
| Nhất quán và chăm chút | 20% | 7 | Dòng kẻ vở đầu trang cắt ngang chữ "Next break at", còn "Friday, Dec 4" lơ lửng giữa hai dòng kẻ, chữ không đặt lên dòng nào. Lề trái của header (x≈464) lệch với form và danh sách (x≈456). Ảnh bìa "Just played" 40px, còn "Up next" 64px. |
| Truy cập | 10% | 8 | axe sạch. Ô nhập và nút cao khoảng 44px trên 390. Chữ phụ màu #6f695e trên nền giấy vẫn đọc được. |
| Thích ứng | 10% | 8 | Ở 390 không tràn, tên bài dài xuống 2 dòng rồi cắt "Furious 7…". Ở 1440 là một cột hẹp ở giữa, hợp với trang form. |

**Điểm có trọng số: 7.6.** Chưa đạt ngưỡng 8.0, không tiêu chí nào dưới 7.

## 2. Admin và Player app (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 6 | Gỡ bài ở Today đúng 1 thao tác (×). Nhưng các nút ×, ↑, ↓ chỉ là glyph khoảng 8–10px màu xám nhạt, và trên desktop nằm ở x≈1232, cách tên bài gần 900px. Trên mobile vùng bấm rõ ràng nhỏ hơn 44px. Mũi tên bị vô hiệu (↑ của bài đầu, ↓ của bài cuối) gần như không phân biệt được với mũi tên bấm được. |
| Thứ bậc thị giác | 20% | 7 | Câu kết luận "2 players offline" màu đỏ ở Today làm tốt. Ở Players, ba chữ "Remove" đỏ đậm lại là thứ nổi nhất màn, nổi hơn cả trạng thái offline (chỉ có chấm 6px). Player board có "14:39" xanh lá cỡ 72 nhưng nghĩa của nó sai (xem lỗi 1). |
| Khớp nghiệp vụ | 20% | 6 | Player board ghi "Break until 14:39" nhưng cột phải lại ghi "Waiting for the next break". Today ghi "10:00 · over, no songs played", còn Queue › Played có 2 bài phát lúc 14:31 dưới nhãn "BREAK · FRIDAY, DEC 4". Players ghi "clock -0.0 s". Màn ghép ghi "6-letter code" nhưng ví dụ là "ABC123". Today chưa có trục thời gian như brief, mới là danh sách 2 dòng. Chưa thấy chỗ hiện trạng thái hổ phách (lệch giờ > 5 s, chờ duyệt). |
| Nhất quán và chăm chút | 15% | 6 | Tab bar mobile dính chữ: "Queue7", "Players2 offline". Ở admin-players-mobile, pill "Players" đang chọn cao khoảng 90px, vỡ hàng tab. Giờ lúc ghi 24h ("10:00", "15:00"), lúc ghi "10:00 AM" (ô Starts at). Ô ngày nghỉ hiện "mm/dd/yyyy" kiểu Mỹ trong khi hiển thị là "Fri, Dec 25, 2026". |
| Truy cập | 10% | 6 | axe sạch, nhưng vùng bấm ×, ↑, ↓ trên mobile nhỏ hơn 44px. Mũi tên vô hiệu có tương phản rất thấp. Trạng thái offline chỉ báo bằng chấm đỏ cộng chữ xám, không có chữ đỏ như brief ("Offline for 12 min"). |
| Thích ứng | 10% | 6 | Tab bar mobile vỡ như trên. Ở Queue mobile, cột 3 nút chiếm chỗ nên tên bài bị cắt 2 dòng ("Ed Sheeran - Shape of You (Official Music…"). Desktop 1440 ổn, nội dung không giãn quá 1248. |

**Điểm có trọng số: 6.2.** Không đạt. Có 4 tiêu chí dưới 7 và còn lỗi mức chặn.

## 3. Kết luận

**Không đạt.** Trang Request được 7.6, Admin và Player được 6.2. Ngưỡng là ≥ 8.0, không tiêu chí nào < 7 và không còn lỗi chặn.

## 4. Năm lỗi lớn nhất

1. **Chặn: Player board nói hai điều ngược nhau** (`player-board.png`, `player-playing.png`).
   - Lỗi: tiêu đề ghi "Break until 14:39" bằng số xanh lá cỡ 72, trong khi cột phải ghi "Waiting for the next break". Người đứng cạnh máy không biết là đang giải lao hay chưa. Khi đang phát, "Up next 7" vẫn còn nguyên cả Queen và PSY, dù toast vừa báo hai bài này bị bỏ qua.
   - Sửa: lấy tiêu đề và cột phải từ cùng một trạng thái.
     - Ngoài giờ giải lao: "Next bell **15:00**" màu mực.
     - Trong giờ giải lao: "On now · until **15:10**" xanh lá.
     - Bài đã bỏ qua hoặc đang phát thì đưa ra khỏi "Up next", và số đếm cập nhật theo.

2. **Chặn (layout vỡ): tab bar admin trên mobile** (`admin-*-mobile.png`).
   - Lỗi: nhãn và số dính nhau thành "Queue7", "Players2 offline". Ở tab Players, pill đang chọn cao khoảng 90px.
   - Sửa:
     - Badge là phần tử riêng, cách nhãn 4–6px, đặt `white-space: nowrap`.
     - Trên 390 rút "2 offline" thành chấm đỏ kèm số "2".
     - Cố định chiều cao pill 36–40px. Nếu thiếu chỗ thì cho hàng tab cuộn ngang.

3. **Lớn: thao tác trên hàng chờ quá nhỏ và quá xa** (Today, Queue, desktop và mobile).
   - Lỗi: ×, ↑, ↓ chỉ là glyph khoảng 8–10px màu xám, nằm sát mép phải ở x≈1232.
   - Sửa:
     - Mỗi nút có vùng bấm 44×44, icon 16–20px màu chữ chính.
     - Giới hạn chiều rộng hàng khoảng 880px để nút nằm gần tên bài.
     - Nút vô hiệu thì ẩn hẳn, đừng làm mờ.
     - Trên mobile gộp ↑ và ↓ vào một menu "…" để trả chỗ cho tên bài.

4. **Lớn: màu đỏ dồn sai chỗ ở Players** (`admin-players-*`).
   - Lỗi: ba chữ "Remove" đỏ đậm là thứ nổi nhất màn, trong khi máy offline chỉ có chấm đỏ 6px và chữ xám "Offline, last seen 17 min ago". Brief dành màu đỏ cho lỗi.
   - Sửa:
     - Đưa "Remove" thành chữ phụ hoặc menu "…", và hỏi xác nhận trước khi gỡ.
     - Dòng trạng thái offline dùng chữ đỏ "Offline for 17 min".
     - Đổi "clock -0.0 s" thành "Clock in sync". Lệch > 5 s thì hiện số màu hổ phách.

5. **Lớn: dữ liệu và định dạng tự mâu thuẫn** (Today, Queue, Breaks, màn ghép).
   - Lỗi:
     - Today ghi "10:00 · over, no songs played", nhưng Queue › Played có 2 bài phát lúc 14:31 dưới nhãn "BREAK · FRIDAY, DEC 4", nhãn này không nói là lượt nào.
     - Ô "Starts at" hiện "10:00 AM", ô ngày nghỉ hiện "mm/dd/yyyy".
     - Màn ghép ghi "6-letter code" nhưng ví dụ là "ABC123".
   - Sửa:
     - Nhóm Played theo lượt thật ("10:00 · Fri, Dec 4"). Bài phát khi bấm "Test the bell" thì gắn nhãn "Test · 14:31".
     - Ô giờ dùng 24h, ô ngày dùng dd/mm/yyyy, cùng định dạng với phần hiển thị.
     - Sửa chữ thành "6-character code".

## 5. Chỗ nhìn ra là "AI làm"

Nhìn chung phần lớn giao diện không giống AI làm: không có lưới ô KPI, không gradient, không emoji, và lớp chữ viết tay được giữ đúng một chỗ. Có vài dấu hiệu sau:

- **Dòng kẻ vở ở đầu trang Request** nằm độc lập với chữ: kẻ cắt ngang "Next break at", còn "Friday, Dec 4" nằm lơ giữa hai dòng. Nhìn như một lớp hoạ tiết dán lên chứ không phải trang vở. Sửa bằng cách cho line-height của header bằng bước kẻ, để baseline chữ nằm trên dòng kẻ.
- **Câu mô tả dưới tiêu đề**: "Every player rings the same bell and plays the same queue." (Players), "No bell on these dates." (Days off), câu hướng dẫn ở Test the bell. Bỏ hai câu đầu, vì tiêu đề đã đủ nghĩa.
- **Khung thẻ có viền bọc form** ở Request và ở khung sửa mốc trong Breaks, trong khi các phần khác đều phẳng. Có thể bỏ viền form ở Request vì dòng kẻ đã tạo nhịp.

Ngoài ra, "Times follow Asia/Ho_Chi_Minh." lộ tên múi giờ kiểu kỹ thuật. Nên ghi "Vietnam time" hoặc bỏ hẳn.
