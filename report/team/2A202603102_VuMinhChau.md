# Báo cáo cá nhân · Day 23

- MSSV: 2A202603102
- Họ và tên: Vũ Minh Châu
- Tên nhóm: Nhóm 67, lớp L2a

## Phần việc và bằng chứng

Em phụ trách phần OMS Bài 2 (`todo6_bai2_mat_na`) và phần tùy chọn OMS nâng cao (`tuychon_oms_nang_cao`) trong `src/kiem_cabin.py`:
- `todo6_bai2_mat_na`: vẽ polygon mặt nạ `seatbelt` ra mask nhị phân bằng `PIL.ImageDraw.polygon` + `numpy`, kiểm tra `thieu_mat_na` (người `belt=fastened` nhưng ghế đó chưa có mặt nạ `diagonal`, có loại trừ ca che vai và ca mặt nạ nằm trong box người), `mat_na_phu_tay` (cổ tay pose 10/11 Visible nằm trong mặt nạ dây chéo), và `mat_na_trung` (hai mặt nạ giao nhau > 30% diện tích mặt nạ nhỏ hơn).
- `tuychon_oms_nang_cao`: kiểm tra `seat_theo_hong` (đối chiếu trung điểm hông pose 12–13 với `oms/so_do_ghe.json`, bỏ qua các ca đã trùng ghế ở Bài 1), `belt_khong_can_cu` (`belt=fastened` nhưng hai vai 6–7 đều không Visible), `ghe_tre_lech` (tâm box `person` nằm trong `child_seat` nhưng khác `seat`), và `ghe_tre_khong_tre` (cờ mức thấp để mở ảnh phân biệt ghế trẻ em trống hay thiếu nhãn trẻ).

Khi kiểm thử trên lô luyện `luyen/CAB-L01`, các quy tắc OMS bắt đúng toàn bộ lỗi bắt buộc Bài 1–2 (`thieu_thuoc_tinh`, `tre_ghe_lai`, `trung_ghe`, `thieu_mat_na`, `mat_na_phu_tay`) và 3 lỗi điểm cộng (`belt_khong_can_cu`, `seat_theo_hong`, `ghe_tre_khong_tre`). Trên lô chấm `lo/CAB-B01`, em đã xuất và kiểm tra 7 ảnh OMS mức `cao` gồm ảnh `3`, `9`, `12`, `15`, `17`, `19`, `21` lưu tại `ket-qua/issue/` (`xem_oms_3.png`, `xem_oms_9.png`, `xem_oms_12.png`, `xem_oms_15.png`, `xem_oms_17.png`, `xem_oms_19.png`, `xem_oms_21.png`).

## Điều rút ra

Cùng xuất hiện hiện tượng "có `belt=fastened` nhưng không có mặt nạ `diagonal` cùng `seat`", nhưng không thể sửa tự động hàng loạt mà phải đối chiếu pose và mở ảnh kiểm tra:
- Ở ảnh `17` (`ann=117`), hai vai đều Visible nhưng thực sự thiếu mặt nạ dây chéo ở ghế `S2` nên cần vẽ bổ sung mặt nạ `diagonal`.
- Ngược lại, ở những ca bị che ngực (hai vai không Visible) thì không được vẽ đoán mặt nạ mà phải sửa thuộc tính thành `belt=unknown` (`belt_khong_can_cu`); hoặc ở ảnh `15` (`ann=107`), nguyên nhân là lệch `seat` so với `child_seat` và hông thực tế chứ không phải thiếu dây. Tương tự, các cờ `ghe_tre_khong_tre` (mức thấp) bắt buộc phải mở ảnh để phân biệt ghế trẻ em trống hợp lệ hay người gán nhãn bỏ sót `person` trẻ em.
