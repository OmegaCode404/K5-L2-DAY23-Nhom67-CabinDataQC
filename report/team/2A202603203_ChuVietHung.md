# Báo cáo cá nhân · Day 23

- MSSV: 2A202603203
- Họ và tên: Chu Việt Hùng
- Tên nhóm: Nhóm 67, lớp L2a

## Phần việc và bằng chứng

Em phụ trách kiểm tra chất lượng dữ liệu mảng **Hồ sơ (Phiếu đồng ý, Chia tập &amp; Ma trận kịch bản)** trong `src/kiem_cabin.py`:

* **Kiểm tra phiếu đồng ý người tham gia**: Bỏ qua hoàn toàn dữ liệu mô phỏng (`synthetic` / `syn_...`). Tự động quét và phát hiện các clip thật (`source == 'real'`) bị trống phiếu đồng ý (`thieu_phieu`), phiếu chưa số hóa (`phieu_khong_ton_tai`), trường hợp người tham gia đã rút đồng ý nhưng clip vẫn còn trong manifest (`phieu_da_rut` – ví dụ `P012`), và phiếu thiếu tick các mục bắt buộc (`phieu_thieu_muc` – ví dụ `C015` thiếu tick `lien_he`). Danh sách các clip bị ảnh hưởng được gom nhóm và nối bằng dấu `;`.
* **Kiểm tra chia tập dữ liệu &amp; Ma trận phủ kịch bản**: Rà soát việc phân chia tập dữ liệu trong `chia_tap.csv` và độ phủ kịch bản. Gắn cờ `synth_trong_test` khi file/ảnh synthetic bị đưa sai vào tập `test`, cờ `ro_ri_nguoi` khi một `person_id` xuất hiện ở cả tập `train` và `test`/`val` (tránh Data Leakage), và cờ `o_thieu` khi số clip thật theo cặp phụ kiện và ánh sáng (`phu_kien|light`) nhỏ hơn chỉ tiêu trong `muc_tieu.json` (ví dụ ô `khau_trang|ham`).

Khi chấm trên lô luyện `luyen/CAB-L01`, script đạt **Precision 87.5%**, **Recall 80.8%** (bắt đúng toàn bộ các cờ hồ sơ bắt buộc `o_thieu`, `ro_ri_nguoi`, `synth_trong_test`, `thieu_phieu` và đạt điểm cộng 5/5). Trên lô chấm `lo/CAB-B01`, em đã kiểm tra và ghi nhận các cờ Hồ sơ tiêu biểu từ **I-008 đến I-012** trong `ket-qua/issue_list.csv` (gồm 3 cờ `synth_trong_test` cho `syn_0001.png`, `syn_0002.png`, `syn_0003.png`, 1 cờ `ro_ri_nguoi` cho `P002`, và 1 cờ `o_thieu` cho ô `khau_trang|ham`).

#### **Điều rút ra**

Cùng là cờ cảnh báo bất thường liên quan đến tệp `chia_tap.csv` và hồ sơ người tham gia, nhưng khi mở tệp kiểm tra thực tế thì bản chất lỗi và cách xử lý lại hoàn toàn khác nhau, không thể áp dụng quy tắc sửa hay xóa hàng loạt:

* Ở cờ **synth\_trong\_test** (như các file `syn_0001.png`, `syn_0002.png`, `syn_0003.png` bị đẩy vào tập test trong `chia_tap.csv`), dữ liệu gốc thuộc loại `synthetic` được tạo tự động nên không có đặc trưng sinh học của người thật. Việc xuất hiện ở tập test sẽ làm sai lệch độ chính xác khi đánh giá mô hình. Hướng xử lý bắt buộc là chuyển các file synthetic này về tập `train` hoặc loại bỏ khỏi tập `test`.
* Ngược lại, ở cờ **ro\_ri\_nguoi** (như `person_id P002` xuất hiện ở cả `train` và `test`), qua đối chiếu `manifest.csv` xác nhận đây là dữ liệu video của cùng một người thật bị phân tách sai tập. Hướng xử lý không phải là xóa bỏ dữ liệu mà là gom toàn bộ các clip của `P002` về duy nhất một tập (hoặc `train`, hoặc `test`) để đảm bảo không bị rò rỉ dữ liệu (Data Leakage) giữa hai tập.