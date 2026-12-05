# Review 15: mốc "Bell only"

Ảnh: `review-15/` (breaks-bell-only, breaks-music, today, request; 1440 và 390). Dữ liệu mẫu local, mọi mốc tạm bật thứ Bảy/CN nên danh sách ghi "Every day" (không tính lỗi).

## Điểm

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8 | Đổi loại mốc 1 chạm ở ô "Kind" ngay đầu form; chọn Bell only thì ô "Length (min)" biến mất (so breaks-music: Starts at / Length / Name). Save vẫn ở góc phải dưới, Delete tách bên trái. Trừ điểm: Kind trông giống chip chọn nhiều của "Rings on" (lỗi 1). |
| Thứ bậc thị giác | 20% | 8 | Today: "Next break **15:00** today" là điểm nhìn đầu; Breaks: giờ 20px cột trái, tên + "Bell only · Every day" phụ. Mốc chỉ chuông không khác gì mốc có nhạc ở danh sách ngoài chữ phụ (lỗi 4). |
| Khớp nghiệp vụ | 20% | 8.5 | Request nhóm hàng chờ theo 15:00 today → 10:00 tomorrow → 15:00 tomorrow → 10:00 Monday, bỏ đúng 08:30/17:30; "10-min break" lấy từ mốc có nhạc. Today ghi "Start of work · rang", "End of work · bell only". Dòng giải thích "songs stay queued" đúng lời người dùng. Thiếu: dòng phụ Today "2 of 2 players online" trong khi Players có 3 (lỗi 5); mốc chỉ chuông sắp tới không có "in X h" như mốc nhạc. |
| Nhất quán và chăm chút | 15% | 7.5 | Form Bell only desktop: ô Name co còn ~120px cạnh Starts at, còn form có nhạc thì Name giãn hết hàng; mobile để trống nửa phải cạnh Starts at (lỗi 2). Today mobile: nút × rơi xuống dòng riêng dưới meta, lệch khỏi hàng (lỗi 3). Patrick Hand, màu nghĩa (xanh lá online, hổ phách "Waiting to pair"/"over, no songs played") giữ đúng. |
| Truy cập | 10% | 7.5 | axe sạch theo báo cáo. Chip "Kind" và chip ngày ở 390px cao ~34px < 44px; × ở Today mobile vùng bấm nhỏ. Chữ phụ `#6f695e` trên giấy đạt. |
| Thích ứng | 10% | 7.5 | 390px không tràn ngang. Thanh tab trên cùng mobile cắt "Request pag…" không có dấu hiệu cuộn; form Bell only mobile phí nửa hàng. 1440 không giãn trống bất thường. |

**Tổng có trọng số: 7.9 / 10, chưa đạt** (ngưỡng ≥ 8.0, không tiêu chí < 7 thì đạt). Không có lỗi chặn.

## 5 lỗi chính

1. **Lớn – "Kind" trông như chọn nhiều.** Hai pill "Break with music / Bell only" cùng kiểu với chip ngày "Mon…Sun" (chọn nhiều), người dùng không thấy đây là chọn một. Sửa: dựng thành segmented control liền khối (một viền chung, ô chọn nền mực xanh chữ trắng hoặc nền xanh nhạt + viền đậm), `role="radiogroup"`, cao ≥ 44px trên mobile.
2. **Lớn (chăm chút) – bố cục form khi ẩn Length.** Desktop: Name co hẹp; mobile: Starts at nửa hàng, Name xuống dòng. Sửa: dùng một lưới cố định, khi ẩn Length thì Name chiếm phần còn lại của hàng (desktop: `Starts at | Name 1fr`; mobile: Starts at + Name cùng hàng hoặc cả hai full width như nhau).
3. **Nhỏ – nút × ở Today mobile rơi xuống dòng riêng.** Sửa: giữ × ở cột phải ngang thumbnail như desktop (grid `64px 1fr 44px`), vùng bấm 44×44.
4. **Nhỏ – mốc chỉ chuông không nhận ra bằng mắt ở danh sách/Today.** Chỉ có chữ "Bell only". Sửa: giờ của mốc chỉ chuông dùng màu chữ phụ `#6f695e` (hoặc icon chuông nhỏ trước tên), mốc có nhạc giữ màu chính; Today mốc chỉ chuông sắp tới vẫn ghi "in 7 h 1 min · bell only" để đồng bộ với mốc nhạc.
5. **Nhỏ – số máy lệch nhau.** Today ghi "2 of 2 players online", sidebar "Players 3", danh sách 3 máy (1 "Waiting to pair"). Sửa: "2 of 3 players online · 1 waiting to pair" hoặc chỉ đếm máy đã ghép ở cả badge lẫn câu. Kèm: tab trên mobile thêm gradient mờ cạnh phải hoặc rút "Request page ↗" thành "Request ↗" để không bị cắt.

## Đạt tốt
- Request bỏ qua mốc chỉ chuông đúng, nhãn lượt "15:00 today / 10:00 tomorrow…" rõ.
- Dòng giải thích dưới Kind ngắn, đúng giọng nói chuyện.
- Không tràn ngang, axe sạch, chữ viết tay giữ nguyên.
