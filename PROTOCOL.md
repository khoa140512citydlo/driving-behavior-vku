# Giao thức đăng ký trước khi đánh giá

Ngày 15/12/2026. Tên đề tài **Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**. Dùng Q-Motion V1 của Mariana Fernandes và cộng sự, DOI [10.17632/p5376m6xfc.1](https://data.mendeley.com/datasets/p5376m6xfc/1), giấy phép [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Dữ liệu phái sinh chỉ dành cho mục đích học tập. Ghi chú thay đổi gồm đồng bộ, lọc, ẩn tọa độ và ánh xạ nhãn.

Bảng chia cố định 5 lượt. Lượt i giữ Di để kiểm thử, D(i mod 5 + 1) để xác thực, ba người còn lại để học. Không chọn lại tài xế. Đánh giá chéo trên một xe, không phải 5 thử nghiệm độc lập. Chỉ số chính là trung bình ngang trọng số giữa người, điểm gộp là bổ sung. Khi không có lớp, nêu độ phủ từng lớp. Giữ bí mật kết quả kiểm thử đến khi khóa đủ cấu hình, bộ chuẩn hóa, checkpoint và danh sách mốc. Không tinh chỉnh sau kiểm thử.

## Câu hỏi có thể bác bỏ

| Câu hỏi và dự đoán trước | Thay đổi, giữ cố định | Điều kiện bác bỏ trong mẫu này |
|---|---|---|
| Có hiện tượng phụ thuộc theo thời gian trong tín hiệu x? Kỳ vọng ACF trễ 1 dương. | Xét từng đoạn huấn luyện cùng lưới 10 Hz, so ACF mức và sai phân, kiểm tra phổ trước/sau lọc. | Trung vị ACF trễ 1 không dương. Kiểm tra riêng tác động làm mượt. |
| Nhận dạng có học được nhiều hơn tỷ lệ lớp? Rừng ngẫu nhiên (RF) dự kiến hơn lớp phổ biến. | Đổi giữa lớp phổ biến, Logistic Regression và RF. Cùng đặc trưng cửa sổ 2 giây, bước 0,2 giây hoặc cùng đoạn nếu chỉ phân loại đoạn. Cân bằng lớp trên train. | Macro-F1 sự kiện cho 3 lớp (hoặc Macro-F1 phân loại đoạn) trung bình tài xế không cao hơn mốc. Báo cả nhầm lẫn và số báo sai nếu có độ phủ. |
| Tín hiệu có thể dự báo tốt hơn giữ giá trị cuối? Kỳ vọng AR có ích. | Persistence, AR bậc 5/10/20/50, ARIMA(2,d,1) d bằng 0 hoặc 1, LSTM. Cùng lịch sử 50 mẫu, mốc và đích x sau lọc. | Trung bình RMSE của AR trên 3 chân trời và 5 người không thấp hơn Persistence. Công bố cả các chân trời kém hơn. |
| Thêm kênh có giúp LSTM? Kỳ vọng có ở mốc 1 giây. | So 1 với 6 kênh, 16 nút ẩn, 1 lớp, 3 đầu ra, Adam 0,001, batch 128, tối đa 60 epoch, patience 10. Ghép cặp seed 42–44. Số tham số khác nhau. | Trung bình chênh lệch RMSE sáu trừ một kênh ở 1 giây không âm. Ghi phân tán theo seed, không chọn seed tốt nhất. |
| Tăng lịch sử có hữu ích? Kỳ vọng 5 giây tốt hơn 2. | AR và LSTM một kênh seed 42 dùng 2/5/10 giây trên mốc validation chung đủ 10 giây. | RMSE bình quân validation 5 giây không thấp hơn 2 giây cho từng họ. Giữ 5 giây cho so sánh chính. |
| Có khó dự báo hơn khi đang phanh? Kỳ vọng sai số cao hơn nền. | So RMSE Persistence tại 1 giây theo nhãn ở đích trên cùng tài xế có đủ hai vùng. | Chênh lệch trung bình không dương. Nếu không rõ nền, bỏ so sánh, công bố theo từng lớp đủ nhãn. |

## Quy tắc trước khi chạy

- Vùng không chắc chắn bị loại khỏi tính điểm nhận dạng. Không thay nhãn tham chiếu bằng rule_event. Dùng nền chỉ ở phiên có event và xác nhận rõ trạng thái normal cho mốc không có sự kiện. Khi độ phủ không kiểm chứng được, ghi rõ đánh giá là đối chiếu với chú thích sẵn có. Ngưỡng theo validation, ghép cùng lớp trong cùng phiên một đối một bằng IoU giảm dần tối thiểu 0,3.
- LSTM học mỗi 5 bước để giảm chồng lấn giữa ví dụ huấn luyện. Đánh giá mọi mốc 0,1 giây hợp lệ trong từng chân trời 5/10/20 bước. Bậc AR, ARIMA và checkpoint theo RMSE validation trung bình đều ba chân trời, giữ nguyên trong kiểm thử. Lịch sử chỉ đến thời điểm phát dự báo. Phân tích điểm đổi PELT ngoại tuyến không được tham gia huấn luyện.
- Từng nhận xét trên là đối chiếu mô tả. Không định nghĩa ngưỡng p để tuyên bố mô hình thắng. Số cửa sổ không đại diện số quan sát độc lập. Không diễn giải thay đổi cảm biến là cảnh báo tai nạn.
