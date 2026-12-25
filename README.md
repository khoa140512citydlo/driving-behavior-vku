# Driving Behavior · VKU

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

Môn Phân tích dữ liệu chuỗi thời gian. Từ gia tốc kế và con quay hồi chuyển trên điện thoại, dự án nhận dạng các lần tăng tốc, phanh và vào cua. Bài toán dự báo ước lượng gia tốc trục X sau 0,5 giây, 1 giây và 2 giây.

## Chạy thử

Tải mã nguồn bằng **Code → Download ZIP** rồi giải nén, hoặc dùng Git để sao chép kho.

- **Trình bày ngoại tuyến** — Mở `TRINH_BAY_V24.html` bằng Chrome hoặc Edge để xem 7 phần tương tác và bảng so sánh mô hình.
- **Xem chi tiết từng chuyến** — Trên Windows có Python 3.9 trở lên, mở `MO_TRINH_BAY.cmd`. Trên máy khác, chạy `python website/serve24.py --open`. Dự đoán đã được tính trước.

[Hướng dẫn trình bày](HUONG_DAN_BAO_VE_V24.md) · [Cài đặt và kiểm thử](DOC_TRUOC.txt) · [Ghi chú thí nghiệm](GHI_CHU_DU_AN.md)

## Dữ liệu

| Thành phần | Nội dung | Vị trí |
| --- | --- | --- |
| Dữ liệu đã xử lý | 80 chuyến, 5 người lái, 474.500 mốc đo ở 10 Hz | [Parquet theo chuyến](results/qmv1/data/) |
| Nhãn tham chiếu | 226 sự kiện trên 12 chuyến có nhãn | [Sự kiện](results/qmv1/audit/events.csv) · [Chia tập](results/qmv1/audit/split.csv) |
| Bảng CSV | Toàn bộ 80 chuyến, kèm Parquet và mô tả cột | [Tải gói 10 Hz](https://github.com/khoa140512citydlo/driving-behavior-vku/releases/tag/v2.4.0) |
| Dữ liệu gốc | Tệp `data.zip` 5,05 GB chia thành 10 phần | [Tải về](https://github.com/khoa140512citydlo/driving-behavior-vku/releases/tag/v2.4.0) · [Hướng dẫn ghép](data/README.md) |

Kho đã chứa dữ liệu để chạy website. Dữ liệu gốc phục vụ việc xử lý lại từ đầu.

## Mã nguồn và đánh giá

| Bài toán | Phương pháp | Kết quả |
| --- | --- | --- |
| Nhận dạng | [Logistic Regression và Random Forest](src/recognition.py), [Extra Trees](src/et21.py), [XGBoost](src/xgb23.py) | [Điểm và số lần phát hiện](website/src/comparisonSnapshot.json) |
| Dự báo | [Giữ số đo cuối, AR và ARIMA](src/fc_core.py), [LSTM](src/fc_neural.py), [GRU](src/gru23.py) | [Bảng sai số](results/qmv1/forecast/summary.csv) · [GRU](results/v23/gru/summary.json) |

Mỗi lượt đánh giá tách người lái trong tập kiểm thử khỏi tập huấn luyện. Trang **So sánh mô hình** cho phép đổi mốc dự báo và tra cứu cả 12 cấu hình. Xem [quy trình đánh giá](PROTOCOL.md), [thử nghiệm bổ sung](PROTOCOL_23.md) và [notebook](notebooks/).

## Nguồn dữ liệu

Mariana Fernandes và cộng sự, [Q-Motion V1](https://data.mendeley.com/datasets/p5376m6xfc/1), Mendeley Data. Dữ liệu theo giấy phép [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Nhóm đã đồng bộ, lọc, lấy mẫu lại và chuẩn hóa nhãn. [Chi tiết và ghi công](GIAY_PHEP.txt).
