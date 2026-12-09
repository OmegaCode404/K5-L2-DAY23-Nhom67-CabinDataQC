# Nhờ trợ lý AI viết một quy tắc kiểm

Người thực hiện: Phạm Công Bằng, MSSV 2A202603134, Nhóm 67, lớp L2a.

## Prompt gửi AI

1. Dữ liệu vào:
Bảng `face_points.csv` gồm các cột `clip, frame, group, skeleton, point_id, x, y, occluded, outside` (30 fps; mỗi `(clip, frame)` có 50 điểm từ 0 đến 49).

2. Quy tắc:
Kiểm tra đảo trái/phải của Bài 3 theo guideline Day 21 (trái/phải tính theo ảnh): trên các điểm dùng được (`x != ""` và `outside == "0"`), trung bình `x` của `mattrai` (14-21) phải nhỏ hơn `matphai` (22-29), và trung bình `x` của `longmaytrai` (0-4) phải nhỏ hơn `longmayphai` (5-9). Nếu ngược lại thì gắn cờ `dao_trai_phai`.

3. Kết quả ra:
Gộp các frame liền nhau bằng `gop_frame()` và thêm dòng vào `report_CAB-B01.csv` với các cột `phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet` (`phan="dms"`, `muc="cao"`, `bai="Bài 3"`).

4. Ràng buộc:
Chỉ dùng thư viện chuẩn (`statistics`, `collections`) và hàm có sẵn trong bài; dưới 15 dòng; không đọc ảnh hay video.

## Chỗ đã sửa từ code AI viết

1. Bản nháp đầu của AI lấy cả điểm có `outside == "1"` để tính trung bình `x`, dễ bị lệch khi điểm nằm ngoài khung. Em sửa lại thành lọc qua `diem_dung_duoc(L, clip, frame)` để chỉ lấy điểm `outside == "0"`.
2. Em gộp các frame liên tiếp bằng `gop_frame()` để xuất đúng định dạng đoạn `start-end` theo bảng mã QC.

## Kết quả chạy thử

Em tự tạo dữ liệu tọa độ giả lập (không dùng ảnh hay video) để thử quy tắc `dao_trai_phai`:

Bộ 5 đoạn sai cố ý ra đủ 5 cờ:
1. `sai_1`: đặt `x` của `mattrai` lớn hơn `matphai`, ra 1 cờ `dao_trai_phai`.
2. `sai_2`: đặt `x` của `longmaytrai` lớn hơn `longmayphai`, ra 1 cờ `dao_trai_phai`.
3. `sai_3`: đảo cả mắt và lông mày trái sang phải, ra 1 cờ `dao_trai_phai`.
4. `sai_4`: đặt trung bình `x` của `mattrai` bằng `matphai`, ra 1 cờ `dao_trai_phai`.
5. `sai_5`: đặt trung bình `x` của `longmaytrai` bằng `longmayphai`, ra 1 cờ `dao_trai_phai`.

Bộ 5 đoạn đúng ra 0 cờ:
1. `dung_1` đến `dung_3`: `x` bên trái nhỏ hơn bên phải với các độ rộng mặt khác nhau, ra 0 cờ.
2. `dung_4`: một điểm `mattrai` bị `outside=1` có `x=999`, được bỏ qua đúng nên vẫn ra 0 cờ.
3. `dung_5`: dịch chuyển mặt sang trái/phải nhưng giữ nguyên thứ tự, ra 0 cờ.

Chạy kiểm tra lại trên lô luyện CAB-L01 bắt đúng 1/1 lỗi `dao_trai_phai` và không có cờ nhầm.
