# Phiếu thử khả năng đọc biểu đồ

**Trạng thái** Chưa thử với người nghe thực tế. Các ngưỡng dưới đây là mục tiêu nội bộ đề xuất. Đây là bài thử khả năng sử dụng, không phải thang điểm môn học.

## Cách tiến hành

Mời 5 người chưa làm dự án, ít nhất 2 người chưa học sâu về chuỗi thời gian. Dùng máy chiếu nếu có và ghi kích thước, mức phóng, khoảng cách ngồi. Chỉ ghi mã người thử. Không đưa đáp án trước.

1. Mở [sổ tay](LUYEN_TRINH_BAY.html) ở lộ trình 5 phút. Với website tích hợp, bắt đầu từ trang đầu. Đề nghị người xem vừa thao tác vừa nói điều họ hiểu.
2. Đọc từng câu hỏi, dành tối đa 60 giây mỗi câu. Cho phép dùng mục thuật ngữ và hướng dẫn trên hình. Không mở lời thoại mẫu, không gợi ý bằng miệng. Nếu cần trợ giúp, ghi thao tác gây vướng trước khi hướng dẫn.
3. Mỗi câu được 1 điểm nếu trả lời đúng ý chính và tự chỉ ra bằng chứng trong thời gian quy định. Ghi thêm thời gian, số lần nhờ trợ giúp và cách hiểu sai cụ thể. Phân biệt đọc sai hình với chưa hiểu thuật ngữ.
4. Muốn so V2.1 với V2.2 thì ghi rõ ai xem bản nào trước. Đảo thứ tự hai bản giữa người tham gia và dùng ví dụ tương đương khi có thể. Không dùng lần trả lời đã được hướng dẫn như lần đo độc lập. Với 5 người, chỉ báo cáo từng trường hợp để cải tiến thiết kế.

## Câu hỏi cho người xem

| Cảnh | Câu hỏi | Dấu hiệu đang gặp khó |
|---|---|---|
| 1 | Hình thoi là gì? Khi nào biết mô hình lệch bao nhiêu? Hãy chỉ số đo tại đích. | Đọc chấm tròn ở vạch phát làm đáp án, nhầm gia tốc với vận tốc |
| 2 | Nếu mỗi tài xế có trọng số bằng nhau thì ai đứng đầu? Nếu mỗi mốc có trọng số bằng nhau thì sao? | Chọn thanh dài, đọc RMSE thành phần trăm, không đổi được cách tính |
| 3 | RF có báo phanh không? Vì sao kết quả lại là bỏ sót? | Cho rằng báo đúng loại là đủ, nhầm ngưỡng ghép với xác suất phanh |
| 4 | ET-hold tìm được bao nhiêu trong số sự kiện thật? Có bao nhiêu lần báo không ghép được? | Đọc 0,4270 là tỷ lệ phát hiện, nhầm số gộp với số lần mỗi giờ |
| 5 | Khi đích đang phanh, dải bao được bao nhiêu? Mẫu số đếm gì? | Trả lời 90% hoặc gọi các mốc là những lần phanh độc lập |

## Đáp án dành cho người quan sát

1. Dự báo phát lúc 04:06,7 cho 04:07,7. Khi đến đích, đo được khoảng −0,0951 m/s², lệch khoảng 1,7758 m/s².
2. LSTM sáu kênh khi tính đều từng người, AR khi gộp mốc. Thanh ngắn thể hiện RMSE nhỏ hơn.
3. Có báo. Đoạn quá ngắn, IoU khoảng 14,3%, dưới ngưỡng ghép 30%.
4. Tìm được 119/226, báo nhầm 297 lần. Không bắt buộc nhớ số trên mỗi giờ.
5. 47,10%, có 1.627/3.454 mốc nằm trong dải. Một lần phanh có thể gồm nhiều mốc.

## Ghi kết quả

Điền từng ô C1–C5 theo dạng “điểm / số giây / số lần hỗ trợ”. Để trống nếu chưa thử.

| Mã | Thiết bị và phiên bản | C1 | C2 | C3 | C4 | C5 | Chỗ vướng đầu tiên |
|---|---|---|---|---|---|---|---|
| P01 | | | | | | | |
| P02 | | | | | | | |
| P03 | | | | | | | |
| P04 | | | | | | | |
| P05 | | | | | | | |

**Mức đề xuất để chấp nhận.** Ít nhất 4/5 người tự trả lời đúng ít nhất 4/5 câu. Riêng mỗi câu 1, 2 và 4 cũng phải có ít nhất 4 câu trả lời đúng trong 5 người thử. Nếu nhiều người vướng cùng điểm, ưu tiên sửa trực tiếp tiêu đề, trục hoặc đơn vị trước khi viết thêm giải thích. Ghi lại phiên bản đã sửa và thử lại với người mới.

**Bài tập riêng của người bảo vệ.** Bắt đầu bản 3 phút, rút xuống còn 90 giây khi được báo giữa chừng, vẫn nói được cả hai bài toán và một giới hạn. Sau đó chọn lộ trình 8 phút, tự giải thích lần lượt một sai số, một tỷ số giao trên hợp và hai cách tính RMSE. Không cần nhớ hết chữ số thập phân. Cần chỉ được nguồn và giải thích đúng đơn vị.
