# Review 9: Sound, khối Bell (04/12)

Phạm vi: khối "Bell" trên `/admin#sound` (upload chuông dùng chung ≤ 2 MB, ▶ nghe thử, × quay về chuông có sẵn). Ảnh trong `review-8/`: `admin-sound-desktop.png`, `admin-sound-mobile.png` (Built-in bell), `admin-sound-bell-uploaded-desktop.png`, `admin-sound-bell-uploaded-mobile.png` (vừa upload School chime).

Kiểm tự động (theo người giao): không tràn ngang, axe 0 serious/critical. Vùng bấm ▶/× 44×44 ở 390 px lấy theo số đo review 8 (code hàng chuông không đổi kích thước nút). Trạng thái "Uploading <file>…" và lỗi > 2 MB có trong code (`server/bell/web/admin.js` 585, 590) nhưng chưa chụp nên không chấm phần hiển thị.

So với review 8, cả 5 lỗi đã sửa: dòng xanh nói đúng phạm vi máy có file riêng, dòng phụ đầu trang có tên chuông, ảnh mobile Built-in đã đúng trạng thái, giới hạn "MP3, WAV or M4A · up to 2 MB" hiện sẵn dưới nút, hàng thay file dùng icon tải lên, `title` và `aria-label` của × cùng một câu, khoảng Bell → Voice ở trạng thái Built-in không còn ô trống.

## Điểm (trọng số app vận hành)

| Tiêu chí | Trọng số | Điểm | Bằng chứng |
|---|---|---|---|
| Dùng được | 25% | 9 | Đổi chuông 2 thao tác: "Use your own sound file" → chọn file, không có Save. ▶ nằm trong hàng chuông (x≈882), × (x≈930) chỉ hiện khi đã upload và có hộp xác nhận nêu tên chuông. Giới hạn loại file và 2 MB đọc được trước khi chọn. Trạng thái Built-in không có × vì không có gì để xoá, đúng. |
| Thứ bậc thị giác | 20% | 8.5 | Điểm nhìn đầu vẫn là tiêu đề Lora "Announcements read in Ly (nữ miền Bắc)". Dòng phụ trả lời câu thứ hai: "Bell: School chime · 2 of 2 breaks…". Khối Bell dùng lại mẫu hàng của Voice (icon chuông ở cột radio, pill Default/Uploaded), không thẻ, không viền thêm. Trừ: "Bell:" là nhãn kiểu trường dữ liệu trong một câu đang giọng nói chuyện. |
| Khớp nghiệp vụ | 20% | 8.5 | Dòng xanh "Players switch to School chime at their next sync, within a minute. A player that picked its own file in the app keeps that file." đúng với cơ chế đồng bộ 30 s và đúng giới hạn server không biết máy nào dùng file riêng. Hàng Bell đặt giữa Volume và Voice, đúng brief §4. Trừ: dòng xanh chỉ có sau khi upload; vào lại trang thì không còn câu nào nhắc máy có file riêng sẽ không đổi. |
| Nhất quán và chăm chút | 15% | 8.5 | Cùng thang chữ, kẻ dòng, pill "Uploaded" giống hàng "Chị Lan"; ▶ và × thẳng cột với hàng Voice ở cả desktop (882 / 930) và mobile (304 / 351). Khoảng Bell → Voice ở Built-in (~45 px) xấp xỉ Volume → Bell. Trừ: dòng phụ viết "built-in" thường còn hàng viết "Built-in bell"; dòng xanh dài 2 dòng desktop, 3 dòng mobile. |
| Truy cập | 10% | 8 | axe 0 serious/critical; ▶/× 44 px; `#bell-state` có `role="status"`; nút × có nhãn đọc được "Delete it and go back to the built-in bell". Trừ: thanh kéo Volume vẫn cao 16 px (có từ trước); hai lỗi moderate landmark từ review 8 chưa thấy xác nhận đã gỡ. |
| Thích ứng | 10% | 8 | 390 không tràn; hàng Bell và dòng xanh xuống dòng gọn, ▶/× trong tầm ngón cái. Trừ (có từ trước): tab "Re…" bị cắt ở mép phải không có dấu hiệu cuộn; 1440 nội dung dừng ở x≈952, bên phải trống ~490 px. |

**Tổng có trọng số: 8.53 / 10. Đạt** (≥ 8.0, không tiêu chí nào < 7, không có lỗi mức chặn).

Tính: 9×0.25 + 8.5×0.20 + 8.5×0.20 + 8.5×0.15 + 8×0.10 + 8×0.10 = 2.25 + 1.70 + 1.70 + 1.275 + 0.80 + 0.80 = 8.525.

Dấu hiệu "AI làm": nhãn "Bell:" ở dòng phụ (đã trừ ở Thứ bậc). Không thẻ trong thẻ, không lưới KPI, không câu mô tả dưới tiêu đề Bell.

## 5 lỗi lớn nhất (đều mức nhỏ)

1. **Nhỏ · Bằng chứng.** Chưa có ảnh "Uploading School chime…" (hàng mờ) và lỗi > 2 MB (chữ đỏ). Chụp hai trạng thái này ở 1440 và 390 để chốt; câu lỗi trong code ("…is larger than 2 MB. Trim it to a few seconds and try again.") đã đúng luật nói cái sai và cách sửa.
2. **Nhỏ · Khớp nghiệp vụ.** Cảnh báo "máy có file riêng thì giữ file riêng" chỉ hiện ngay sau upload. Khi đang dùng chuông đã upload, thêm vào nhãn phụ của hàng (vd "Players with their own file in the app keep it") để admin vào sau vẫn biết vì sao một máy kêu khác.
3. **Nhỏ · Thứ bậc / lời văn.** Đổi "Bell: School chime" thành câu nói ("School chime bell" / "Built-in bell") và viết hoa thống nhất với tên hàng "Built-in bell".
4. **Nhỏ · Chăm chút.** Rút dòng xanh còn một ý mỗi câu, vd "Players switch within a minute. A player with its own file keeps it." để desktop còn 1 dòng, mobile 2 dòng.
5. **Nhỏ · Thích ứng / Truy cập (có từ trước).** Tab "Re…" bị cắt không có dấu hiệu cuộn ở 390; thanh kéo Volume cao 16 px. Không thuộc khối Bell nhưng vẫn nằm trên trang này.
