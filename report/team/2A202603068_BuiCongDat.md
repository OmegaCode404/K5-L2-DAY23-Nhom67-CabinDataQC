# Báo cáo cá nhân · Day 23

- MSSV: 2A202603068
- Họ và tên: Bùi Công Đạt
- Tên nhóm: Nhóm 67, lớp L2a

## Phần việc và bằng chứng

Em phụ trách phần DMS (TODO-3, TODO-4 và phần tùy chọn MAR/kịch bản) trong `src/kiem_cabin.py`:
- `todo3_dms_su_kien_vs_frame`: kiểm tra giá trị ngoài `GIA_TRI` (`gia_tri_khong_hop_le`), đối chiếu hai chiều giữa `events.csv` và nhãn từng frame (`su_kien_vs_frame`, `frame_thieu_su_kien`), và phát hiện hai sự kiện cùng loại chồng nhau (`chong_lan`).
- `todo4_dms_ear`: tính ngưỡng EAR theo trung vị các frame `eye=open` của từng clip, gắn cờ `ear_vs_nhan` khi `eye=open` mà EAR một trong hai mắt dưới 45% mức mở trong ít nhất 5 frame liên tiếp.
- `tuychon_dms_mar_kich_ban`: gắn cờ `mar_vs_nhan` khi MAR > 0.5 từ 10 frame trở lên mà `mouth != yawn`, và cờ `lech_kich_ban` khi số sự kiện thực tế khác `su_kien_ky_vong` trong `kich_ban.csv`.

Khi chấm trên lô luyện `luyen/CAB-L01`, các quy tắc bắt đúng toàn bộ lỗi DMS bắt buộc (`end_nho_hon_start`, `ngap_lech`, `nham_khong_su_kien`, `nhan_mat_sai`, `su_kien_qua_ngan`) và lỗi điểm cộng `mar_vs_nhan`. Trên lô chấm `lo/CAB-B01`, em đã mở video/ảnh và biểu đồ EAR xác nhận 7 cờ DMS từ `I-001` đến `I-007` trong `ket-qua/issue_list.csv` kèm 8 ảnh minh họa tại `ket-qua/issue/`.

## Điều rút ra

Cùng là cờ `ear_vs_nhan`, nhưng khi mở ảnh kiểm tra thì cách xử lý khác nhau, không thể sửa nhãn `eye` hàng loạt:
- Ở `I-003` (`cab_1004`, frame 92-109, ảnh `xem_cab_1004_f100.png`), mắt thực tế đang nhắm và cả hai mắt đều tụt EAR xuống ~0.05 trong vùng sự kiện `eyes_closed`, nên đây là lỗi gán nhãn `eye=open` cần sửa thành `eye=closed`.
- Ngược lại, ở `I-007` (`cab_1003`, frame 154-171, ảnh `xem_cab_1003_f162.png`), ảnh cho thấy mắt đang mở đúng với nhãn `eye=open`, chỉ riêng EAR `mattrai` tụt ~0.04 do sai điểm landmark Bài 3. Vì vậy phải giữ nguyên `eye=open` và chuyển sửa điểm landmark `mattrai`.
