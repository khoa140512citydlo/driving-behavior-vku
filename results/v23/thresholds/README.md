# Tăng ngưỡng báo tăng tốc có giúp ET-hold không?

**Giảm 13 lần báo không khớp, bỏ sót thêm một sự kiện.** Đây là phân tích thăm dò trên người kiểm thử đã được xem ở V2.1. Kết quả chỉ mô tả 12 chuyến lái gấp có nhãn của năm người cùng một xe. ET-hold gốc vẫn là điểm đối chiếu.

| Chỉ số sự kiện | ET-hold | Điều chỉnh |
|---|---:|---:|
| Tìm thấy trên 226 sự kiện | 119 | 118 |
| Bỏ sót | 107 | 108 |
| Báo không khớp | 297 | 284 |
| Báo không khớp mỗi giờ chấm | 133,32 | 127,48 |
| Precision gộp | 28,61% | 29,35% |
| Recall gộp | 52,65% | 52,21% |
| Macro-F1 trung bình đều người | 0,4270 | 0,4289 |
| Độ trễ trung vị của các lần ghép được | 0,80 giây | 0,85 giây |

Trong 63 lần tăng tốc có nhãn, số tìm thấy giảm từ 24 còn 23. Số lần báo tăng tốc không khớp giảm từ 158 còn 145. Chênh lệch Macro-F1 rất nhỏ và thay đổi theo người. Cần đánh giá độc lập trước khi đổi quy tắc.

## Cách chọn trước khi tính lại điểm

1. Dùng đúng năm bộ cây, 117 đặc trưng, bảng chia người và ngưỡng ET-hold đã khóa của qm21. Kiểm tra mã băm và đối chiếu lại kết quả gốc trên người xác thực trong từng lượt.
2. Mỗi lượt thử tăng riêng ngưỡng lớp tăng tốc thêm 0,00 / 0,05 / 0,10 / 0,15 / 0,20. Ngưỡng duy trì bằng một nửa ngưỡng khởi phát của chính lớp đó. Giữ tối đa hai bước yếu như ET-hold. Xóa trạng thái khi đổi phiên, đoạn hoặc đứt mốc. Chỉ áp mặt nạ nhãn khi chấm.
3. Trên người xác thực, chỉ giữ phương án có Macro-F1 sự kiện không giảm và Recall gộp ba lớp giảm tối đa 2 điểm phần trăm. Chọn ít báo không khớp nhất. Khi hòa, ưu tiên Macro-F1 cao hơn rồi mức tăng nhỏ hơn.
4. Khóa toàn bộ năm ngưỡng rồi mới mở lại bảng dự đoán kiểm thử. Đối chiếu từng quyết định đối chứng và kết quả từng người với V2.1. Chấm cả hai phương án trên cùng 133,665 phút có thể đánh giá với IoU từ 30%, ghép một đối một cùng lớp.

| Lượt | Chọn trên | Kiểm thử | Ngưỡng gốc → mới | Tìm thấy | Báo không khớp |
|---|---|---|---|---|---|
| 1 | D2 | D1 | 0,55 → 0,65 | 31 → 30 | 38 → 31 |
| 2 | D3 | D2 | 0,55 | 52 | 194 |
| 3 | D4 | D3 | 0,55 → 0,60 | 18 → 18 | 38 → 32 |
| 4 | D5 | D4 | 0,60 | 3 | 3 |
| 5 | D1 | D5 | 0,50 | 15 | 24 |

[Giao thức](protocol.json) · [25 ứng viên](validation.json) · [Khóa trước khi chấm](lock.json) · [Kết quả theo người](summary.json)

## Kiểm tra lại trong thư mục gốc dự án V2

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m src.threshold23 --phase validate
.\.venv\Scripts\python.exe -B -X utf8 -m src.threshold23 --phase test
.\.venv\Scripts\python.exe -B -X utf8 -m pytest -q -p no:cacheprovider tests/test_threshold23.py
```

Các lệnh dùng môi trường huấn luyện sẵn có, kết quả qmv1 và qm21. Lần chạy sau tính lại và so sánh với tệp đã lưu, dừng khi khác biệt. Không thay đổi mô hình hay dữ liệu nguồn. Trường `changed_decisions` tính trên cả 236.530 mốc, gồm mốc chưa có nhãn. Các chỉ số sự kiện chỉ tính trên phần đủ điều kiện chấm.
