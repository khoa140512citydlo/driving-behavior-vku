# Bảo vệ đề tài trong 5 phút

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

## Trước khi chiếu

Giải nén toàn bộ ZIP. Cả hai cách mở đều dùng được khi mất mạng.

- **Muốn xem thêm nghiên cứu hoặc rút ngắn bài nói?** Trên Windows có Python 3.9 trở lên, nhấp đúp `MO_TRINH_BAY.cmd`. Giữ cửa sổ máy chủ mở. Nếu trình duyệt chưa hiện, mở địa chỉ có đuôi `#story` trong cửa sổ đó. Nhấn Ctrl+C khi kết thúc.
- **Máy thiếu Python hoặc gặp trục trặc?** Mở trực tiếp `TRINH_BAY_V24.html` bằng Chrome hoặc Edge. Tệp này có đủ 7 màn và các ví dụ tương tác. Hãy chép riêng một bản vào USB.

Chọn **Mục lục → Mục tiêu** để bắt đầu. Nhấn **Toàn màn hình** hoặc F11. Dùng nút dưới cùng bên phải để tiến, hoặc phím ← và → để lùi và tiến. Lời dẫn và câu hỏi ôn tập nằm trong tài liệu này.

## Tập theo 7 màn, 10 bước

### 1. Mục tiêu · 0:00–0:25

**Bước 1.** “Khi xe phanh, mình cảm thấy người chúi về trước. Điện thoại có nhận ra lần phanh đó không? Một giây sau, máy sẽ đo được gia tốc bao nhiêu?” Bấm **Khám phá cảm biến**.

### 2. Cảm biến · 0:25–1:10

**Bước 2.** Chỉ ba trục X, Y, Z trên điện thoại. Gia tốc kế đo sự thay đổi vận tốc và còn chịu ảnh hưởng của trọng lực. Một số âm trên trục X chưa đủ để kết luận xe phanh.

**Bước 3.** Bấm **Xem chuyển động xoay**. Con quay hồi chuyển đo tốc độ xoay quanh ba trục. Hai cảm biến cho sáu dãy số theo thời gian, gọi là sáu kênh.

### 3. Dữ liệu · 1:10–1:45

**Bước 4.** Bấm **Xem dữ liệu**. Chọn **Phanh** rồi **Vào cua** trên chuyến 46680. Vùng tô là khoảng thời gian đã được gắn nhãn. Sau xử lý, mỗi giây có 10 mốc (10 Hz). Trong 80 chuyến, chỉ 12 chuyến có nhãn để chấm nhận dạng. Cả 80 đều có số đo về sau để chấm dự báo.

### 4. Nhận dạng · 1:45–2:40

**Bước 5.** Bấm **Thử nhận dạng**, chọn **Phanh** và nhấn ▶. Random Forest đọc 2 giây gần nhất, cập nhật mỗi 0,2 giây. Kéo thanh tua để đối chiếu từng mốc. Chọn **Ví dụ sai**. Tại mốc hiện ra, máy báo **Nền** (lái bình thường), trong khi nhãn là **Tăng tốc**.

### 5. Dự báo · 2:40–3:25

**Bước 6.** Bấm **Thử dự báo**. Lúc 04:06,7, LSTM đọc 5 giây vừa qua, tức 50 mẫu mỗi kênh. Chỉ hình thoi cam và đọc dự báo gia tốc X của điện thoại sau một giây, −1,871 m/s².

**Bước 7.** Bấm **Xem số đo thực tế**. Lúc 04:07,7, số đo là −0,095 m/s². Sai lệch 1,776 m/s² chỉ thuộc lần dự báo này.

### 6. Kết quả · 3:25–4:30

**Bước 8.** Bấm **Xem kết quả dự báo**. LSTM và GRU là hai loại mạng học từ chuỗi số theo thời gian. RMSE là thước đo sai số chịu ảnh hưởng nhiều hơn bởi các lần lệch lớn. Thanh càng ngắn càng tốt. Trên 469.780 mốc dự báo trước một giây, mỗi tài xế có trọng số bằng nhau. GRU sáu kênh đạt 0,6122 m/s², thấp hơn LSTM sáu kênh 1,03%. Đây là kết quả thăm dò trên cùng năm người.

**Bước 9.** Bấm **Xem kết quả nhận dạng**. ET-hold ghép các quyết định thành đoạn để chấm cả sự kiện. Máy tìm được 119 trong 226 sự kiện có nhãn (Recall 52,7%). Trong 416 lần báo, 119 lần khớp (Precision 28,6%).

### 7. Kết luận · 4:30–5:00

**Bước 10.** Bấm **Đến kết luận**. “Em có thể dùng kết quả để xem lại hành trình. Còn 297 lần báo chưa khớp và cả năm người đều lái cùng một xe. Trước khi dùng cho cảnh báo, em cần thu thêm các lần phanh và kiểm tra trên người lái, xe và vị trí đặt máy mới.” Bấm **Về đầu bài** để tập lại.

## Khi cần so sánh các mô hình trong 30 giây

Bấm **So sánh mô hình** ở đầu màn hình. Cả bản web và tệp HTML đều mở được hai bảng xếp hạng. Chỉ so sánh các thanh trong cùng một biểu đồ vì hai bên dùng hai thước đo khác nhau.

1. **Biểu đồ.** “Bên trái, điểm Macro-F1 càng cao càng tốt. ET-hold sau khi chỉnh ngưỡng có điểm cao nhất, nhưng chỉ nhỉnh hơn bản gốc 0,0019. Bên phải, RMSE càng thấp càng tốt. Ở mốc một giây, GRU sáu kênh giảm sai số khoảng 1% so với LSTM sáu kênh.”
2. **Bảng số liệu.** “XGB-hold tìm đúng nhiều sự kiện nhất nhưng báo nhầm 561 lần. Còn ở bài toán dự báo, khi nhìn xa hơn từ nửa giây đến hai giây, sai số tăng ở cả sáu phương pháp.”
3. **Cách đọc.** Nếu cần, giải thích hai tỷ lệ của ET-hold, cách ghép sự kiện và ý nghĩa của RMSE. Nhắc rõ kết quả chỉ dựa trên năm người lái cùng một xe.

Chọn **0,5 s**, **1 s**, **2 s** hoặc dùng ← và → để đổi khoảng dự báo. Trong bảng, cột tô đậm quyết định thứ tự xếp hạng dự báo. Bấm **← ở góc trên trái** để trở về đúng bước. Ngoài chế độ toàn màn hình, có thể nhấn Esc. Trong bản đầy đủ, mục **Nghiên cứu → So sánh mô hình** cũng mở được trang này.

## Đối chiếu kết quả

- Website phát lại tín hiệu đã xử lý và dự đoán tính trước. Mỗi lượt có ba người để học, một người chọn cấu hình, một người kiểm thử. Đổi người kiểm thử qua năm lượt.
- Trên bản Python, từ màn 2 chọn **Xem chi tiết** để mở chi tiết, rồi **Về bài trình bày**. Mở **Nghiên cứu** để tự tra cứu.
- Nếu thời gian bị rút ngắn, chọn **Mục lục → Bản 3 phút / 90 giây**, rồi **Nội dung** để đổi thời lượng.

## Câu hỏi ôn tập

**Vì sao dùng điện thoại?** Google Pixel 6 có sẵn gia tốc kế và con quay hồi chuyển. Đề tài chỉ dùng sáu kênh của hai cảm biến này để phân tích chuyển động.

**Vì sao máy đứng yên vẫn có số đo?** Gia tốc kế chịu ảnh hưởng của trọng lực. Hướng các trục phụ thuộc vào cách đặt máy. Một giá trị X âm chưa đủ để kết luận xe phanh.

**Vì sao dùng 80 chuyến nhưng chỉ chấm nhận dạng trên 12 chuyến?** Trong 81 phiên có một phiên thiếu tệp cảm biến cần thiết. Cả 80 chuyến còn lại đều có số đo để chấm dự báo. Chỉ 12 chuyến có nhãn tham chiếu để đối chiếu hành động.

**Mô hình học từ đâu?** Random Forest học từ đoạn đã gắn nhãn. Khi dự đoán, mô hình chỉ dùng các đặc trưng tính từ tín hiệu đã ghi đến thời điểm đó. Ở ví dụ sai, mô hình nhận dạng là Nền dù nhãn thực tế là Tăng tốc.

**Mô hình có thấy trước tương lai không?** LSTM đọc 50 mốc trên sáu kênh đến 04:06,7. Số đo tại 04:07,7 chỉ dùng để đối chiếu. Trong ví dụ này, nhãn đổi từ Phanh sang Nền và gia tốc X thay đổi nhanh.

**Vì sao hai tỷ lệ nhận dạng khác nhau?** ET-hold ghép từng đoạn dự đoán với tối đa một sự kiện cùng loại. Tỷ lệ thời gian giao trên thời gian hợp phải đạt ít nhất 30%. Có 119 cặp khớp. Recall chia cho 226 sự kiện có nhãn, Precision chia cho 416 lần báo.

**Có thể dùng để cảnh báo chưa?** Còn nhiều báo nhầm. Với LSTM sáu kênh, seed 42, dự báo trước một giây, dải dự báo chứa 89,10% số đo trên toàn bộ các mốc và 47,10% khi chỉ xét mốc phanh. Cần kiểm tra thêm trên xe và tài xế mới.

Nguồn dữ liệu Q-Motion V1 của Mariana Fernandes và cộng sự, DOI 10.17632/p5376m6xfc.1, CC BY-NC 4.0. Xem `GIAY_PHEP.txt`.
