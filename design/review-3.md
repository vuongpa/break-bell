# Review 3: Break Bell (reviewer độc lập, chỉ dựa trên ảnh chụp)

Nguồn: `design/review-3/*.png`, brief.md, domain.md, rubric design-flow, checklist ops-ui-patterns. Bài bị bỏ qua vì YouTube chặn nhúng từ 127.0.0.1 và bộ chọn ngày giờ theo locale en-US (`10:00 AM`, `mm/dd/yyyy`) được coi là do môi trường, không trừ điểm.

## Điểm

### Trang Request (trọng số trang công khai)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 20% | 8 | Ở 390px, 3 ô và nút "Send song" (y≈460) nằm trong màn đầu. Tên "Vy" được nhớ sau khi gửi. Có dòng xác nhận "Got it. … plays at 10:00 Tuesday." Nhưng bài của mình nằm cuối danh sách (y≈1420 trên ảnh mobile-sent, khoảng 1,7 màn hình bên dưới) và không có gì dẫn người dùng tới đó. |
| Thứ bậc thị giác | 25% | 8 | "15:00" Lora 44px màu mực là điểm nhìn đầu tiên duy nhất, tiếp theo là nút Send song màu xanh đặc. Nhãn lượt "15:00 today" màu xanh, các lượt sau màu xám. Dòng xác nhận lại là đoạn chữ xanh 14px cỡ bằng lời gửi, không nổi lên. |
| Khớp nghiệp vụ | 15% | 8 | Hàng chờ nhóm theo lượt (10:00 Monday, 15:00 Monday, 10:00 Tuesday), đúng yêu cầu "phát lượt nào". Bài của mình có viền mực và nhãn "Vy · you". Lời gửi tiếng Việt viết bằng Patrick Hand đầy đủ dấu. Dòng phụ "in 12 min · 10 min · 7 songs waiting" vẫn để "10 min" không có danh từ. Không thấy mục "vừa phát" (chưa có bài nào phát, nhưng cũng không có dòng rỗng). |
| Nhất quán và chăm chút | 20% | 7 | Trong ô lời nhắn có một đường kẻ ngang (desktop y≈403, mobile y≈387), trông như lỗi render. Placeholder "For the dev team, ship it!" viết tay giống hệt lời đã nhập. Đường kẻ dưới phần đầu trang (x 440–1000) rộng hơn cột form (464–976). |
| Truy cập | 10% | 8 | axe sạch. Ô nhập và nút cao khoảng 44px. Chữ phụ #6f695e trên nền giấy đọc rõ. |
| Thích ứng | 10% | 8 | Không tràn ngang ở cả 3 cỡ. Ở 1440px chỉ có một cột khoảng 512px, chấp nhận được với một form. Tên bài dài xuống 2 dòng, đến dòng thứ 3 thì có dấu "…" (Wiz Khalifa trên mobile). |

**Có trọng số: 1.6 + 2.0 + 1.2 + 1.4 + 0.8 + 0.8 = 7.8. KHÔNG ĐẠT** (cần ≥ 8.0).

### Admin (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 7 | Gỡ bài chỉ cần 1 lần bấm × ở Today. Breaks: chọn mốc thì form sửa hiện ngay bên phải, có Listen và Save. Nhưng × ở desktop cách tên bài khoảng 200px (x≈1092). Trên mobile, cả hàng ↑ ↓ × rớt xuống một dòng riêng dưới mỗi bài. |
| Thứ bậc thị giác | 20% | 8 | Today: "Next break 15:00 today" cỡ 56px là điểm nhìn chính, câu kết luận "3 of 3 players online · 8 songs queued" ngay dưới. Breaks: tiêu đề "Morning break at 10:00" và nút Save màu xanh rõ. |
| Khớp nghiệp vụ | 20% | 7 | Today có đủ 2 mốc, 3 máy, 5 bài; Queue chia theo lượt, có "about 2 songs fit in a break". Nhưng "10:00 Morning break · over, no songs played" hiện màu xám trung tính, trong khi hàng chờ có 8 bài. Với admin đây là sự cố, phải có màu hổ phách. Players: chỉ "Meeting room speaker" có "clock in sync", hai máy kia không có thông tin lệch giờ, và không máy nào có "last seen". Brief yêu cầu trục thời gian cho 2 mốc, nhưng màn chỉ có danh sách. |
| Nhất quán và chăm chút | 15% | 6 | Mép phải các cột thao tác vẫn lệch nhau giữa các tab: × ở x≈1092 (Today, Queue), "Whole queue" ở 1248, "Remove" ở 1240. Save ở Breaks là nút đặc xanh, còn Save ở Players là nút viền. Placeholder "Name, e.g. Floor 3 speake" bị cắt trên mobile. Ba lỗi này đã có từ review 2. |
| Truy cập | 10% | 7 | axe sạch. Ký tự ×, ↑, ↓ chỉ khoảng 10px, không có nhãn chữ. Trên ảnh không xác nhận được vùng bấm đạt 44px. |
| Thích ứng | 10% | 6 | Today và Queue trên mobile: hàng nút mồ côi, mỗi bài dài thêm khoảng 40px. Tiêu đề Today trên mobile rớt chữ "today" xuống dòng riêng. Desktop: nội dung dừng ở khoảng 1250px. |

**Có trọng số: 1.75 + 1.6 + 1.4 + 0.9 + 0.7 + 0.6 = 6.95. KHÔNG ĐẠT** (dưới 8.0, có 2 tiêu chí dưới 7).

### Player app (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8 | Stop là nút đỏ to ngay dưới video. "Test the bell" có câu giải thích "Nothing leaves the queue." Màn ghép máy chỉ có 2 ô và 1 nút. |
| Thứ bậc thị giác | 20% | 8 | "15:00" 72px là điểm nhìn chính. Cột phải theo thứ tự trạng thái → hành động → kết nối. |
| Khớp nghiệp vụ | 20% | 7 | Khi đang phát "Me at the zoo", bài này vẫn nằm đầu "Up next 7", không có dấu đang phát, nên bài hiện ở hai chỗ. Hàng chờ trong player không chia theo lượt như trang Request và admin. "Synced 14:47", "Announcement Ready", "Clock In sync" khớp brief. |
| Nhất quán và chăm chút | 15% | 7 | Thanh cuộn xám mặc định của hệ điều hành hiện giữa hai cột. Placeholder mã ghép "ABC123" dùng Lora giãn chữ, xám nhạt, trông giống mã thật. |
| Truy cập | 10% | 8 | Nút Stop, Test the bell, Connect đều lớn. Chữ xanh lá "In sync" trên nền giấy đủ tương phản. |
| Thích ứng | 10% | 7 | Cửa sổ cố định 1100×720 hiển thị vừa. Video chỉ khoảng 310×175. |

**Có trọng số: 2.0 + 1.6 + 1.4 + 1.05 + 0.8 + 0.7 = 7.55. KHÔNG ĐẠT.**

## Kết luận

**Không đạt ngưỡng.** Request 7.8, Admin 6.95, Player 7.55. Admin có 2 tiêu chí dưới 7 (Nhất quán 6, Thích ứng 6). Không có lỗi mức chặn: không tràn, axe sạch, không mất hành động chính. Hai lỗi lớn nhất của admin (hàng nút rớt dòng trên mobile, mép phải lệch) đã được nêu ở review 2 mà vẫn chưa sửa.

## 5 lỗi lớn nhất

1. **Lớn: hàng nút ở admin rớt dòng trên mobile** (admin-today-mobile, admin-queue-mobile). ↑ ↓ × nằm trên một dòng riêng, thụt vào x≈100, dưới meta của từng bài. Hàng trông như vỡ và mỗi bài dài thêm khoảng 40px.
   Sửa: mỗi hàng là lưới `64px 1fr auto`, cột thao tác căn phải và căn trên trong cùng hàng. Ở Today mobile chỉ giữ ×. Ở Queue mobile, gộp ↑ ↓ × vào một nút "⋯" (Move up / Move down / Remove). Mỗi nút có hộp bấm 44×44 và `aria-label`.

2. **Lớn: cột thao tác ở admin desktop tách xa và lệch mép** (admin-today-desktop, admin-queue-desktop, admin-players-desktop). × ở x≈1092, cách tên bài khoảng 200px. "Whole queue" ở 1248, "Remove" ở 1240.
   Sửa: đặt max-width chung cho phần nội dung (khoảng 880px). Mọi thao tác hàng và link đầu mục căn cùng một mép phải. "Remove" dùng chữ màu phụ, chỉ đỏ khi hover.

3. **Lớn: sau khi gửi, người dùng không thấy bài của mình** (index-mobile-sent). Dòng "Got it…" là đoạn chữ xanh 14px. Bài được tô nằm cuối trang, cách khoảng 1,7 màn hình.
   Sửa: dòng xác nhận tách 2 tầng, "Plays at 10:00 Tuesday" đậm cỡ 20 và tên bài nhỏ ở dưới, kèm link "See it in the queue". Gửi xong thì tự cuộn tới bài của mình và nhấp nháy viền mực khoảng 1 giây.

4. **Lớn: thiếu trạng thái nghiệp vụ** ở admin và player.
   (a) Today: "10:00 · over, no songs played" trong khi hàng chờ có 8 bài. Hiện dòng này màu hổ phách, ghi rõ hậu quả, ví dụ "played nothing, 8 songs were waiting".
   (b) Players: mỗi máy cùng một mẫu "Online · last seen 20 s ago · clock +0.3 s · v1.0.0". Lệch quá 5 s thì màu hổ phách.
   (c) Player: bài đang phát rời khỏi "Up next" hoặc được ghim đầu với nhãn "Playing". Hàng chờ trong player chia theo lượt như trang Request.

5. **Nhỏ: các lỗi chăm chút còn lại.**
   - Đường kẻ ngang bên trong textarea lời nhắn ở trang Request: bỏ đi.
   - Placeholder viết tay "For the dev team, ship it!" trông như đã nhập sẵn: đổi sang font thân, màu phụ, chỉ áp Patrick Hand cho chữ người dùng gõ.
   - "10 min" trong dòng phụ: đổi thành "10-min break".
   - Save ở Players: dùng nút primary giống Breaks.
   - Placeholder "Name, e.g. Floor 3 speake" bị cắt: rút thành "e.g. Pantry".
   - Thanh cuộn hệ điều hành trong player: thay bằng thanh mảnh theo màu kẻ #e7e1d6.

## Chỗ trông như "AI làm"

Ít, và bản này ít hơn review 2. Không có lưới ô KPI, gradient hay emoji. Lớp chữ viết tay đúng là cá tính riêng. Chỗ còn dáng mẫu:
- Cột phải của player là danh sách nhãn và giá trị "Server / Announcement / Clock" chữ xanh lá, đúng kiểu bảng trạng thái mặc định. Nên gộp thành một câu "Connected · synced 14:47 · voice ready".
- Ba nút ↑ ↓ × giống hệt nhau lặp ở mọi hàng, không có nhãn.
- Hàng chip thứ Mon–Fri tô đặc xanh là component chip mặc định, nặng hơn cả nút Save.
