# Báo cáo cá nhân · Day 23

- MSSV: 2A202603134
- Họ và tên: Phạm Công Bằng
- Tên nhóm: Nhóm 67, lớp L2a

## Phần việc và bằng chứng

Em phụ trách phần Bài 3 với 50 điểm mặt trong script QC, gồm hàm bắt buộc `todo5_bai3_cau_truc` và hàm tùy chọn `tuychon_bai3_vi_tri`. Khi chạy chấm thử trên lô luyện CAB-L01, code bắt đúng 3/3 lỗi bắt buộc Bài 3 là `dao_trai_phai`, `trung_point_id`, `occ_va_out` và 2/2 lỗi điểm cộng là `diem_ngoai_hop`, `nhay_diem`, không có cờ nhầm.

Em cũng hoàn thành phần nhờ AI viết quy tắc ở `prompt_ai.md` và tự chạy kiểm tra trên bộ 5 ca sai, 5 ca đúng. Trên lô chấm CAB-B01, em mở ảnh xác nhận 6 cờ Bài 3 từ `I-301` đến `I-306` và ghi vào bảng issue kèm ảnh minh họa.

Ngoài ra, em đã kiểm chéo phần OMS Bài 2 của thành viên 4 (Vũ Minh Châu). Khi chạy thử trên lô luyện CAB-L01, hai hàm `todo6_bai2_mat_na` và `tuychon_oms_nang_cao` bắt đủ 2/2 lỗi bắt buộc và 3/3 lỗi điểm cộng OMS, và em đã nhắc bạn bổ sung các dòng issue từ 7 ảnh OMS đã chụp vào `issue_list.csv`.

## Điều rút ra

Ở clip `cab_1006` đoạn frame 122-188 của lô CAB-B01, script báo cờ `thu_tu_doc`. Khi mở ảnh frame 155 lên xem, tài xế đang ngửa mặt trước camera đặt thấp ở táp-lô nên mũi nằm cao hơn mắt trên ảnh. Đây là ca hợp lệ chứ không phải lỗi gán nhãn, nên vẫn cần mở ảnh kiểm tra trước khi sửa.

Khi viết quy tắc `nhay_diem`, em gặp tình trạng tâm skeleton bị tính nhảy giả ở những frame vốn đang có lỗi `dao_trai_phai` hoặc `diem_ngoai_hop`. Sau khi bỏ qua các frame có hai lỗi đó lúc so sánh hai frame liên tiếp, số cờ nhầm giảm về 0.
