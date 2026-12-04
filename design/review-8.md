# Review 8: Sound, khối Bell (04/12)

Phạm vi: khối "Bell" mới trên `/admin#sound` (upload chuông dùng chung ≤ 2 MB, ▶ nghe thử, × quay về chuông có sẵn). Ảnh trong `review-8/`.

Kiểm tự động (chạy lại trên server local :3319, 1440 / 834 / 390):
- Không tràn ngang: `scrollWidth == clientWidth` ở cả 3 cỡ.
- axe: 0 serious/critical. Còn 2 moderate có sẵn từ trước: `landmark-one-main` (trang không có `<main>`), `region` (10 node của view Sound nằm ngoài landmark).
- Vùng bấm 390 px: ▶ "Play School chime" 44×44, × 44×44, hàng "Replace with another sound file" 358×52. Thanh kéo Volume chỉ cao 16 px.

Lưu ý bằng chứng: `admin-sound-mobile.png` được ghi là trạng thái chuông có sẵn nhưng ảnh lại hiện "School chime · Uploaded" (giống ảnh uploaded, chỉ thiếu dòng xanh). Chưa có ảnh mobile ở trạng thái Built-in bell. Trạng thái đang tải ("Uploading …") và lỗi (> 2 MB) có trong code (`admin.js` 576–589) nhưng chưa chụp, nên không chấm.

## Điểm (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 8.5 | Đổi chuông = bấm "Use your own sound file" → chọn file, xong, không có Save. ▶ nằm ngay trong hàng chuông, × chỉ hiện khi đã upload và có hộp xác nhận. Trừ: giới hạn 2 MB không hiện trước khi chọn file, admin chỉ biết khi bị báo lỗi. |
| Thứ bậc thị giác | 20% | 7.5 | Khối Bell dùng lại đúng mẫu hàng của Voice: tiêu đề Lora "Bell", icon chuông đứng đúng cột radio, nhãn Default/Uploaded. Nhìn là biết đang dùng chuông nào. Trừ: tiêu đề trang và dòng phụ vẫn chỉ nói về giọng ("Announcements read in Ly…", "2 of 2 breaks have an announcement · same volume on every player"). Chuông giờ là một nửa trang nhưng không có trong câu kết luận. |
| Khớp nghiệp vụ | 20% | 7 | Đúng việc admin cần: một chuông chung, nghe thử, quay về mặc định. Trừ: dòng xanh "Every player switches to School chime at its next sync, within a minute." sai với máy đã tự chọn file riêng trong app, mà trang cũng không cho biết máy nào đang dùng file riêng. Brief §4 mục Sound chưa có khối Bell. |
| Nhất quán và chăm chút | 15% | 8 | Cùng thang chữ, kẻ dòng, nhãn pill "Uploaded" giống hàng "Chị Lan", ▶ và × thẳng cột với hàng voice (x≈882 / 930 desktop, 304 / 351 mobile). Trừ: "Replace with another sound file" vẫn dùng dấu +. × có `title` "Go back to the built-in bell" nhưng `aria-label` "Delete the uploaded bell". Ở trạng thái Built-in, Bell và Voice cách nhau khoảng 58 px, rộng hơn các khoảng khác vì ô trạng thái để trống vẫn chiếm chỗ. |
| Truy cập | 10% | 8 | axe 0 serious/critical. ▶/× đạt 44 px. Thông báo dùng `role="status"`. Trừ: thanh kéo cao 16 px. Hai lỗi moderate landmark vẫn còn. |
| Thích ứng | 10% | 8 | Không tràn ở 390/834/1440. Hàng Bell xuống mobile không vỡ, ▶/× trong tầm ngón cái. Trừ: tab "Req…" bị cắt ở mép phải mà không có dấu hiệu cuộn được. Ở 1440, nội dung dừng ở x≈952 nên bên phải trống khoảng 490 px. |

**Tổng có trọng số: 7.83 / 10. Chưa đạt** (cần ≥ 8.0). Không có tiêu chí nào dưới 7, không có lỗi mức chặn.

Dấu hiệu "AI làm": không thấy. Không có thẻ trong thẻ, không có lưới KPI, không có câu mô tả dưới tiêu đề Bell.

## 5 lỗi lớn nhất

1. **Lớn · Khớp nghiệp vụ.** Dòng xác nhận "Every player switches to School chime…" hứa sai: máy nào tự chọn file riêng vẫn phát file riêng. Sửa: nói đúng phạm vi (vd "Players without their own bell switch at next sync, within a minute"), và tốt hơn là đếm luôn: "2 of 3 players will switch · Player 3 uses its own file".
2. **Lớn · Thứ bậc.** Câu kết luận đầu trang chưa nói gì về chuông. Thêm tên chuông vào dòng phụ, vd "Bell: School chime · 2 of 2 breaks have an announcement · same volume on every player", để nhìn 3 giây là trả lời được cả "chuông nào, giọng nào".
3. **Lớn · Bằng chứng.** `admin-sound-mobile.png` không phải trạng thái Built-in bell như mô tả. Chụp lại sau khi reset, kèm ảnh trạng thái "Uploading…" và lỗi > 2 MB.
4. **Nhỏ · Dùng được.** Giới hạn 2 MB và loại file chỉ lộ ra khi lỗi. Đưa vào icon ? hoặc nhãn phụ ngắn cạnh "Use your own sound file" ("audio, up to 2 MB").
5. **Nhỏ · Chăm chút.** Hàng thay file dùng dấu +. Nên dùng icon thay/tải lên. Gom `title` và `aria-label` của × về một câu ("Go back to the built-in bell"). Ô trạng thái rỗng không nên chiếm chỗ, để khoảng Bell → Voice bằng Volume → Bell.
