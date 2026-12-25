# Luyện bảo vệ Driving Behavior V2.2

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

Mở [Tổng quan](http://127.0.0.1:8772/) rồi chọn **Bắt đầu trình bày** để trở về mở bài. Nếu đang luyện dở ở cùng thẻ, [Trình bày](http://127.0.0.1:8772/#present) có thể giữ cảnh cũ. Chọn **Lộ trình** ở đầu trang. Không có đồng hồ tự chuyển cảnh. Phím ← và → đổi cảnh, Tab và Enter chọn nút, Esc đóng hộp thoại. **Gợi ý nói** hiện trên chính màn chiếu. Nếu cần kiểm tra số, dùng **Xem bằng chứng** rồi **Về bài trình bày**.

## Lần đầu luyện trong 3 phút

Đọc theo thứ tự đại lượng, vị trí cần chỉ, cách tính và giới hạn. Chỉ nói câu in trong bảng sau khi đã thực hiện thao tác ở cột giữa.

| Thời gian | Chỉ vào đâu và bấm gì | Lời nói gợi ý |
|---|---|---|
| 0–20 giây | Mở bài, chỉ 80 chuyến và 12 chuyến có nhãn | Em dùng cảm biến điện thoại để nhận dạng sự kiện hiện tại và dự báo gia tốc X tương lai. Dự báo so được với số đo sau đó. Muốn chấm nhận dạng còn cần nhãn tham chiếu. |
| 20–50 giây | Cảnh 1, chỉ vạch phát 04:06,7, hình thoi tại 04:07,7 rồi **Xem thực tế** | LSTM dùng 50 mẫu quá khứ và hiện tại trên sáu kênh. Điện thoại đo được −0,0951 thay vì giá trị dự báo −1,8710 m/s². Sai số tuyệt đối của riêng điểm này là 1,7758 m/s². Lúc phát đang phanh, lúc đến đích là nền. |
| 50–85 giây | Cảnh 2, chỉ thanh ngắn nhất, đổi **Mỗi tài xế** sang **Gộp mốc** | Ở 1 giây, tính đều năm người thì LSTM sáu kênh có RMSE thấp nhất trong ba mô hình. Gộp 469.780 mốc thì AR đứng đầu. Người ghi nhiều dữ liệu đóng góp nhiều hơn khi gộp. |
| 85–120 giây | Cảnh 3, sự kiện khác trên cùng chuyến. Bấm **Phần giao** rồi **Phần hợp** | RF báo đúng lớp phanh nhưng chỉ trùng 0,4 trong 2,8 giây. IoU 14,3% thấp hơn ngưỡng 30%. ET-hold đạt 54,3% nên ghép được, dù bắt đầu trễ 0,9 giây. |
| 120–155 giây | Cảnh 4, lần lượt chỉ 226 và 416 | Trong 226 sự kiện có nhãn, ET-hold tìm được 119, tức Recall 52,7%. Trong 416 lần báo, chỉ 119 lần ghép được, tức Precision 28,6%. Còn 297 lần không ghép được. |
| 155–180 giây | **Đến kết luận** | Kết quả phụ thuộc cách tính và bối cảnh. Năm người đều lái cùng một xe. Em sẽ khóa cấu hình và đánh giá độc lập trên người và xe mới trước khi suy rộng. |

**Nếu còn 90 giây**, chọn **Lộ trình → 90 giây**. Dành 20 giây nói hai câu hỏi, 25 giây đổi cách gộp ở cảnh 2, 30 giây chỉ hai mẫu số ở cảnh 4 và 15 giây nêu giới hạn. Nếu đã qua một cảnh, có thể chuyển thẳng đến cảnh cần nói hoặc **Đến kết luận**.

**Nếu có 5 phút**, mở thêm cảnh 5. Vạch đứt là mục tiêu hiệu chỉnh 90%. LSTM sáu kênh seed 42 ở 1 giây có 418.594/469.780 mốc nằm trong dải, đạt 89,10%. Trong 3.454 mốc có nhãn phanh tại đích, chỉ 1.627 nằm trong dải, đạt 47,10%. Mỗi lần phanh có thể gồm nhiều mốc. Trong 469.780 mốc có 390.016 mốc thiếu nhãn, nên chưa suy được tần suất phanh thực tế. **Nếu có 8 phút**, mở thêm phần phản biện trong Gợi ý nói ở cảnh 2, 3 và 5.

## Khi hội đồng hỏi sâu

**Vì sao 10 Hz? Bộ lọc làm gì với đỉnh tín hiệu?** Mỗi 0,1 giây có một mốc chung để căn các kênh. Ở 10 Hz giới hạn Nyquist là 5 Hz. Lọc thông thấp 3 Hz trước khi lấy mẫu lại làm giảm thành phần tần số cao. Do lọc chỉ dùng hiện tại và quá khứ, đỉnh có thể thấp hơn hoặc trễ đi. Trong [Khám phá](http://127.0.0.1:8772/#explore), so mẫu gốc gần nhất với tín hiệu sau lọc. Tương quan ở độ trễ ngắn có thể tăng do làm mượt. Hướng đặt điện thoại và trọng lực cũng ảnh hưởng trục X.

**Vì sao 2 giây và 5 giây?** Nhận dạng mô tả 20 mẫu gần nhất và cập nhật mỗi 2 mẫu. LSTM trong so sánh chính dùng 50 mẫu để có thêm bối cảnh. Khoảng nhìn lại khác khoảng dự báo 5, 10 hoặc 20 bước. [Giao thức](PROTOCOL.md) quy định kiểm tra độ nhạy lịch sử 2/5/10 giây trên mốc xác thực chung. Không khẳng định 5 giây tối ưu với mọi mô hình.

**Vì sao giữ riêng người lái?** Hai cửa sổ nhận dạng liền kề dùng chung 18/20 mẫu. Chia ngẫu nhiên có thể đưa dữ liệu gần như trùng nhau vào cả học và kiểm thử. Mỗi [lượt](results/qmv1/audit/split.csv) gồm ba người học, một người xác thực và một người kiểm thử. Mỗi người được kiểm thử đúng một lần. Có 474.500 mốc sạch nhưng chỉ năm người.

**Accuracy cao đã đủ chưa?** Luôn đoán nền cũng đúng 35.142/40.130 cửa sổ, khoảng 87,6%, dù bỏ sót mọi sự kiện. Accuracy đếm tỷ lệ cửa sổ đúng. F1 kết hợp Precision và Recall bằng trung bình điều hòa. Với Macro-F1 sự kiện, tính F1 từng lớp có mẫu tham chiếu, lấy trung bình theo lớp trong mỗi người, rồi bình quân năm người. ET-hold đạt 0,4270. Gộp sự kiện trước khi tính theo lớp được 0,3847. Không đọc F1 là tỷ lệ dự đoán đúng.

**Vì sao đổi thứ hạng?** Với từng seed, RMSE là căn của trung bình bình phương sai số, cùng đơn vị m/s² nên lỗi lớn ảnh hưởng mạnh. Cách thứ nhất lấy trung bình năm RMSE cá nhân. Cách thứ hai lấy căn một lần sau khi gộp toàn bộ bình phương sai số. D2 góp 193.519/469.780 mốc. Với LSTM, tính điểm riêng rồi bình quân seed 42–44. [Điểm nguồn](results/qmv1/forecast/summary.csv) và [đối soát độc lập](results/v22/verification.json) lưu giá trị trước khi làm tròn.

**Vì sao trừ hai số trên màn hình ra 1,7759?** Cả hai giá trị đã được rút gọn. Dùng độ lớn của (−1,8709607553) − (−0,0951399305) được 1,7758208248, làm tròn còn 1,7758. MAE là trung bình độ lớn sai số nhiều điểm. Một điểm chưa đại diện cho mô hình.

**Có thể cho xem cả dự báo sát và dự báo lệch không?** Trong [Phát lại](http://127.0.0.1:8772/#replay), chọn D1 chuyến 46680, LSTM sáu kênh seed 42, khoảng 2 giây. Tua đến 00:06,9 và dùng phím mũi tên trên thanh tua để chỉnh từng 0,1 giây. Bấm **Xem thực tế**. Tại 00:08,9 sai số chỉ 0,0022 m/s². Ngược lại, ở [Dự báo](http://127.0.0.1:8772/#forecast), ví dụ D2 chuyến 46767 từ 14:37,2 đến 14:37,7 lệch 14,4971 m/s². Đích thiếu nhãn nên không gán nguyên nhân cho hành vi nào.

**Vì sao vừa bỏ sót vừa báo nhầm?** Ghép một đối một, cùng lớp và IoU từ 30%. Trong cảnh 3, cả đoạn tham chiếu lẫn đoạn RF đều không có đối tác đủ điều kiện. Đoạn thật bị tính bỏ sót, dự đoán được tính báo nhầm. [Độ nhạy](results/qm21/sensitivity.csv) so sánh các ngưỡng 10%, 30%, 50%. Một báo nhầm theo cách chấm chỉ có nghĩa là không ghép được với nhãn.

**Giữ trạng thái có luôn giúp không?** ET-hold cho phép tín hiệu suy yếu ngắn mà vẫn duy trì quyết định. Khi giữ cùng ngưỡng trong từng lượt [xác thực](results/qm21/shared_validation.csv), Macro-F1 trung bình tăng từ 0,3828 lên 0,4300, riêng lượt 3 giảm từ 0,3772 xuống 0,3421. Đánh giá V2.1 dùng lại những người đã xem ở V2 nên mang tính thăm dò.

**Báo nhầm mỗi giờ dùng thời lượng nào?** 134,12 phút có nhãn, trong đó 133,665 phút đủ điều kiện chấm. Lấy 297 chia cho (133,665/60) được 133,32 lần/giờ. Phần chưa biết nhãn không được tính làm nền. Cả 12 chuyến có nhãn đều thuộc kịch bản lái gấp.

**Dải 90% có bảo đảm trên người mới không?** Dải dùng phân vị sai số tuyệt đối của người xác thực. Ở 1 giây, [riêng D3](results/qm21/bands/coverage.csv) chỉ đạt 82,76%, thấp hơn mốc mô tả 85% đã đặt trong [giao thức bổ sung](PROTOCOL_21.md). Các mốc chồng lấn và mẫu chỉ gồm một xe. Cần thêm người, xe và nhãn độc lập để đánh giá khả năng suy rộng.

Khi tự luyện, hãy thử trả lời trước khi mở **Gợi ý nói**. Khi có người xem mới, dùng riêng [phiếu đọc biểu đồ](planning/v2.2/THU_DOC_BIEU_DO.md). Không đưa đáp án cho người tham gia trước khi thử.
