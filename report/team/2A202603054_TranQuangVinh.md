# Báo cáo cá nhân · Day 23

- MSSV: 2A202603054
- Họ và tên: Trần Quang Vinh
- Tên nhóm: Nhóm 67, lớp L2a

## Phần việc và bằng chứng

Em là Thành viên 5, phụ trách phần OMS Bài 4 (Pose 17 điểm), xác nhận cờ OMS, kiểm tay mẫu ngoài cờ, tổng hợp Ô 4 và kiểm chéo phần OMS nâng cao:

- **Lập trình `todo7_bai4_pose` trong `src/kiem_cabin.py`**: kiểm tra đủ 4 quy tắc bắt buộc của Bài 4 gồm `thieu_pose` (box `person` không có skeleton hoặc không có điểm nào trong `pose_points.csv`), `pose_occ_out` (điểm vừa `occluded=1` vừa `outside=1`), `pose_thieu_scope` (dưới 6 điểm Visible khi vẫn còn mốc đầu `1–5` trong ảnh nhưng cột `scope` chưa gắn `UNCERTAIN_SCOPE`), và `pose_dao_lr` (quy ước `L` = bên trái ảnh = số lẻ nên `x(7) < x(6)` ở vai và `x(13) < x(12)` ở hông; không kiểm cổ tay `10/11` để không cờ nhầm tư thế khoanh tay). Khi chấm thử trên lô luyện `luyen/CAB-L01`, hàm bắt đúng 2/2 lỗi Pose bắt buộc (`CAB-L01-023`, `CAB-L01-025`) và 0 cờ nhầm trên ca khoanh tay hợp lệ (`CAB-L01-024`), đưa recall bắt buộc và điểm cộng của toàn cụm DMS + OMS lên 100%.
- **Kiểm chéo phần OMS nâng cao (`tuychon_oms_nang_cao`) của TV4 (Vũ Minh Châu)**: phát hiện và chỉnh sửa 2 điểm trong `src/kiem_cabin.py` gồm chuẩn hóa mức độ từ `"trung_binh"` về đúng mã `"tb"` theo quy ước report (`cao | tb | thap`), và bổ sung điều kiện `if pose` trước quy tắc `belt_khong_can_cu` để loại bỏ cờ nhầm trên ảnh `31` (`ann=206` thực tế có đủ dây an toàn nhưng bị thiếu hẳn skeleton pose `thieu_pose`).
- **Xác nhận cờ vào `ket-qua/issue_list.csv` & lưu ảnh `ket-qua/issue/`**: phối hợp cùng TV4 mở ảnh bằng `src/xem.py oms` xác nhận toàn bộ **11/11 cờ OMS mức `cao`** (`I-401..I-407`, `I-501..I-504`) cùng **4 cờ OMS+ mức `tb`/`thap`** (`I-505..I-508`, gồm cả mẫu đối chứng ghế trẻ em trống hợp lệ), đồng thời khôi phục 6 dòng Bài 3 (`I-301..I-306`) bị ghi đè lúc merge và bổ sung 4 dòng mẫu Hồ sơ (`I-101..I-104`), hoàn thiện bảng `ket-qua/issue_list.csv` với 32 cờ xác nhận.
- **Kiểm tay mẫu ngoài cờ & hoàn thiện Ô 4 (`report/team/group_report.md`)**: kiểm tay 20 mục không bị script gắn cờ (10 ảnh OMS + 5 đoạn frame DMS + 5 dòng `manifest.csv` lấy bước nhảy 60), phát hiện lỗi PII lọt ở dòng 121 (`tran.thi.binh_dms03.mp4`), tổng hợp toàn bộ số liệu khớp `ket-qua/report_CAB-B01.csv` và lập luận quyết định **Hold + Rework** cho lô `CAB-B01`.

## Điều rút ra

1. **Quy tắc hình học phải tôn trọng ngoại lệ tư thế thật trên ảnh**: Ở Bài 4 Pose trên `lo/CAB-B01`, nếu kiểm tra cứng `x(L) < x(R)` trên mọi cặp điểm đối xứng thì ảnh `24` (`ann=166`, người ngồi ghế phụ `S2` khoanh tay làm `x(11) > x(10)`) sẽ bị cờ nhầm. Khi giới hạn quy tắc `pose_dao_lr` vào hai trục gốc của thân người là vai (`6/7`) và hông (`12/13`), script bắt chính xác lỗi gán ngược trái/phải theo cơ thể ở ảnh `23` (`I-501`, `ann=160`) mà bỏ qua hoàn toàn ca khoanh tay hợp lệ ở ảnh `24`.
2. **Cờ mức thấp và giao thoa nhiều bảng luôn cần người mở ảnh kiểm chứng**: Với 5 cờ `ghe_tre_khong_tre` trên `lo/CAB-B01`, mở từng ảnh cho thấy 4 ca (`10` [`I-508`], `18`, `37`, `39`) là ghế trẻ em trống hợp lệ, nhưng ảnh `36` (`I-507`) lại là lỗi nghiêm trọng bỏ sót hoàn toàn nhãn `person` của trẻ đang ngồi trong ghế. Ngoài ra, qua ca ảnh `31` (`I-504`, `ann=206`), em rút ra rằng các quy tắc kiểm chéo hai bảng (`instances_default.json` × `pose_points.csv`) phải kiểm tra dữ liệu gốc có tồn tại (`if pose`) trước khi suy diễn, và kể cả khi script không báo cờ thì kiểm tay mẫu ngoài cờ vẫn rất cần thiết để phát hiện những ca ngoài mẫu regex như `tran.thi.binh_dms03.mp4`.
