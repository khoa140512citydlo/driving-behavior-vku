# Bài trình bày 3 phút · Driving Behavior V2.3

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

## Mở bài trên máy trình chiếu

1. Giải nén toàn bộ gói. Nhấp đúp **MO_DU_AN.cmd** rồi giữ cửa sổ lệnh mở. Với Python 3.9 trở lên, trình duyệt sẽ mở thẳng bài nói. Máy không cần Internet, GPU hay thư viện học máy.
2. Nếu không mở được máy chủ, mở **TRINH_BAY_NHANH.html** trong Chrome hoặc Edge. Bản dự phòng có 5 màn chính, không có phần khám phá 80 chuyến và thí nghiệm bổ sung. Trong thư mục mã nguồn, tệp tương ứng là `planning/v2.3/TRINH_BAY_THU.html`.
3. Bấm **F11** hoặc nút toàn màn hình. Dùng **→** để tiến, **←** để lùi. Chọn **Nội dung** để nhảy đến một màn hoặc rút còn 90 giây. Bài nói chỉ chuyển khi bạn bấm.
4. **Gợi ý nói** và **Giảng viên hỏi** hiện trên máy chiếu. Đọc trước khi diễn tập. Bấm **Esc** để đóng. Chọn **Xem bằng chứng** khi cần kiểm tra dữ liệu, rồi **Về bài trình bày** để về đúng bước. Muốn bắt đầu lại, đóng bài và chọn **Trình bày 3 phút** ở Tổng quan.

## Lời nói gợi ý

| Thời gian | Thao tác | Nói với giảng viên |
|---|---|---|
| 0–20 giây | Chỉ vạch đứt và chữ Phanh ở màn Dữ liệu | Điện thoại ghi chuyển động của xe. Em muốn biết nó nhận ra lúc người lái phanh, tăng tốc, vào cua tốt đến đâu và có thể dự báo gia tốc sau một giây chính xác đến mức nào. Em có 80 chuyến của 5 tài xế trên một xe. Chỉ 12 chuyến có nhãn sự kiện. |
| 20–65 giây | Chọn **Xem dự báo**, chỉ hình thoi cam rồi bấm **Xem số đo sau 1 giây** | Lúc 04:06,7, LSTM dùng 50 mẫu gần nhất trên sáu kênh. Một giây sau, số đo là −0,095 m/s², còn dự báo là −1,871. Điểm này sai lệch 1,776 m/s². Em cần kiểm tra nhiều điểm để đánh giá mô hình. |
| 65–105 giây | Chọn **So sánh mô hình** rồi **Thử gộp các mốc** | Trong ba mô hình trên màn hình, LSTM có RMSE thấp nhất khi mỗi người có cùng trọng số. Khi gộp 469.780 mốc, AR đứng đầu. Riêng tài xế D2 đóng góp khoảng 41,2% số mốc nên cách gộp ảnh hưởng đến kết luận. |
| 105–155 giây | Chọn **Xem nhận dạng**, chỉ hai mẫu số 226 và 416 | Có 226 sự kiện thật theo nhãn. ET-hold tìm được 119, tức 52,7%. Nhìn từ 416 lần mô hình báo, chỉ 119 lần khớp, tức 28,6%. Phần còn lại là 297 lần không ghép được với nhãn. |
| 155–180 giây | Chọn **Đến kết luận**, chỉ vào thanh màu cam | Dải dự báo một giây của LSTM chứa 89,1% số đo. Riêng tại các mốc có nhãn phanh, độ phủ chỉ còn 47,1%. Vì vậy em sẽ ưu tiên thu thêm dữ liệu phanh và kiểm tra trên người, xe mới trước khi cân nhắc cảnh báo thực tế. |

**Khi chỉ còn 90 giây**, chọn **Nội dung → 90 giây**. Nói mục tiêu trong 15 giây, so sánh trong 25 giây, nhận dạng trong 30 giây và kết luận trong 20 giây. Bản này bỏ qua ví dụ dự báo một điểm.

## Khi giảng viên hỏi thêm

**Có thử mô hình mới không?** Chọn **Nội dung → Thí nghiệm GRU và XGBoost**. Đây là thí nghiệm thăm dò vì nhóm đã xem kết quả trước đó trên cùng năm người. Các cấu hình mới được chọn trên người xác thực. Cần một tập kiểm thử độc lập để xác nhận.

| Câu hỏi | Bằng chứng và cách giải thích |
|---|---|
| Vì sao chỉ so sánh ba mô hình khi trình bày? | Ba cách đại diện cho giữ số đo cuối, tự hồi quy và mạng hồi tiếp nhiều kênh. Bảng mở rộng có sáu cấu hình dự báo. Ở 1 giây, tính đều từng người, GRU đạt 0,6122 so với LSTM sáu kênh 0,6186 m/s². Sai số giảm 1,03%, một chênh lệch nhỏ. Chọn **0,5 s → Gộp mốc** để thấy AR dẫn đầu ở điều kiện khác. |
| Vì sao chưa thay ET-hold bằng XGBoost? | XGB-hold ghép được 132 thay vì 119 sự kiện. Số lần báo không khớp cũng tăng từ 297 lên 561. Macro-F1 trung bình theo người giảm từ 0,4270 xuống 0,3322. Chỉnh riêng ngưỡng tăng tốc của ET-hold giảm 13 lần báo nhầm nhưng bỏ sót thêm 1 sự kiện. |
| Có xem được báo nhầm không? | Chọn **Phân tích lỗi của ET-hold**. Trong 158 lần báo tăng tốc không khớp, 115 lần không trùng sự kiện nào, 31 lần chỉ trùng lớp khác và 12 lần trùng tăng tốc quá ít. Chọn một đoạn rồi **Phát lại đoạn báo**. Đoạn dự đoán và tham chiếu phải cùng lớp và có thời lượng giao chia thời lượng hợp từ 30% để ghép một đối một. |
| Vì sao không chia ngẫu nhiên? | Hai cửa sổ nhận dạng liên tiếp chung 18 trên 20 mẫu. Chia theo người giảm nguy cơ chấm trên đoạn gần giống dữ liệu học. Mỗi lượt có 3 người học, 1 người xác thực và 1 người kiểm thử. Mỗi người làm kiểm thử một lần. |
| 80 chuyến có đủ không? | Đủ để minh họa và so sánh trong bộ dữ liệu này. Có 474.500 mốc sau xử lý nhưng chỉ 5 tài xế và 1 xe. Chỉ 12 chuyến lái gấp có nhãn. Chuyến thiếu nhãn không được mặc định là lái bình thường. |
| Độ phủ có phải độ chính xác khi phanh? | Độ phủ đếm số đo nằm trong dải. Với LSTM sáu kênh, seed 42, có 1.627 trên 3.454 mốc phanh nằm trong dải. Nhiều mốc có thể thuộc cùng một sự kiện. Chỉ dùng nhãn tại đích để phân tích sau dự báo. |
| Đây có phải dữ liệu trực tiếp? | Website phát lại tín hiệu đã ghi và các dự đoán tính trước. Nhận dạng dùng lịch sử 2 giây. LSTM và GRU dùng 5 giây trên 3 trục gia tốc và 3 trục vận tốc góc. Đích là gia tốc X của điện thoại sau lọc, còn chịu ảnh hưởng của hướng đặt và trọng lực. |

Dữ liệu Q-Motion V1 của Mariana Fernandes và cộng sự, DOI 10.17632/p5376m6xfc.1, CC BY-NC 4.0. Các kết quả này chỉ áp dụng cho phạm vi đã đánh giá.
