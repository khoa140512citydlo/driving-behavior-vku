# Kịch bản bảo vệ · Đọc chuỗi thời gian lái xe

## Mở bài trong 20 giây

> Em dùng 80 chuyến của 5 tài xế trên cùng một xe. Chỉ 12 chuyến lái gấp có nhãn dùng được. Em đặt hai câu hỏi. Sau một giây, mô hình dự báo gia tốc tốt hơn giữ nguyên giá trị cuối không? Khi nhận dạng sự kiện, phát hiện thêm được bao nhiêu lần và báo nhầm bao nhiêu lần?

Mở [sổ tay tương tác](LUYEN_TRINH_BAY.html). Nhảy thẳng đến cảnh cần nói. Bảng tính bằng **giây**. Khi nói ngắn, chỉ đọc câu trong ngoặc kép và thao tác trên hình.

| Thời lượng | Mở | 1 · Dự báo | 2 · RMSE | 3 · Ghép đoạn | 4 · Kết quả | 5 · Độ phủ | Chốt |
|---|---|---|---|---|---|---|---|
| 90 giây | 20 | — | 25 | — | 30 | — | 15 |
| 3 phút | 20 | 30 | 35 | 35 | 35 | — | 25 |
| 5 phút | 25 | 45 | 50 | 60 | 55 | 40 | 25 |
| 8 phút | 25 | 45 | 110 | 120 | 55 | 100 | 25 |

Bản 8 phút dành thêm một phút ở mỗi cảnh 2, 3 và 5 cho ba câu phản biện cuối bài.

**Nếu bị rút giờ, chốt ngay**  
> Sau một giây, cả AR và LSTM đều tốt hơn giữ nguyên. ET-hold tìm được 119 trong 226 sự kiện nhưng báo nhầm 297 lần. Em cần kiểm chứng thêm trên xe và tài xế mới trước khi đề xuất dùng để cảnh báo.

## 1 · Tách lúc dự báo và lúc biết đáp án

**Chỉ** vào 04:06,7 của D1, chuyến 46680. Đọc dự báo trước khi bấm **Xem thực tế**, rồi chỉ sang 04:07,7.

**Nói** “LSTM sáu kênh dùng 50 mẫu gần nhất, tương ứng 5 giây. Mô hình dự báo −1,87 m/s². Một giây sau, máy đo được khoảng −0,10 m/s². Sai số tuyệt đối xấp xỉ 1,78 m/s².”

**Lưu ý** Đây là gia tốc X điện thoại sau lọc. Lúc phát dự báo đang phanh, đến đích nhãn đã về nền. [Tính trước khi làm tròn, seed 42](../../results/qmv1/lessons/braking_forecasts.csv), ta có |−1,870961 − (−0,095140)| ≈ 1,775821 m/s².

## 2 · Vì sao đổi cách tính thì đổi thứ hạng?

**Chỉ** vào **Mỗi tài xế**, tìm RMSE nhỏ nhất, rồi bấm **Gộp mốc**. RMSE đo sai số bằng m/s² và phạt nặng các sai lệch lớn.

| [Dự báo sau 1 giây](../../results/qmv1/forecast/summary.csv) | LSTM-6 | AR tự hồi quy | Giữ nguyên |
|---|---|---|---|
| Mỗi tài xế có trọng số bằng nhau | **0,6186** | 0,6433 | 0,7020 |
| Gộp 469.780 mốc | 0,6922 | **0,6841** | 0,7476 |

**Nói** “Khi mỗi tài xế có trọng số bằng nhau, LSTM có sai số thấp nhất. Khi gộp các mốc, AR đứng đầu. Cả hai đều giảm sai số so với giữ nguyên giá trị cuối.”

**Lưu ý** Lấy trung bình điểm LSTM của ba seed 42, 43 và 44. Riêng D2 chiếm 193.519 mốc, khoảng 41% tổng số. Ở D2, AR đạt 0,8074 và LSTM-6 đạt 0,8640 m/s² nên cách gộp ảnh hưởng mạnh đến thứ hạng.

## 3 · Đoán đúng phanh mà vẫn bị tính bỏ sót

**Chỉ** vào đoạn phanh D1 từ 150,4 đến 153,2 giây, dài 2,8 giây. So phần chồng lên nhau với toàn bộ khoảng thời gian mà ít nhất một trong hai đoạn chiếm. Tỷ số đó là IoU.

**Nói** “RF báo từ 151,3 đến 151,7 giây. Phần giao chỉ dài 0,4 giây nên IoU bằng 14,3%, dưới ngưỡng 30%. ET-hold báo từ 151,3 đến 153,9 giây. Lần này giao 1,9 giây, hợp 3,5 giây, đạt 54,3%.”

**Lưu ý** [RF](../../results/qmv1/recognition/events.csv) có hai quyết định đúng liên tiếp nhưng đoạn quá ngắn, dẫn đến một bỏ sót và một báo nhầm. [ET-hold](../../results/qm21/recognition/events.csv) ghép được sự kiện, trễ 0,9 giây.

## 4 · Đọc số phát hiện cùng số báo nhầm

**Chỉ** vào Macro-F1 sự kiện trung bình đều theo người. Đọc ngang sang số lần ghép đúng và báo nhầm gộp trên [133,665 phút đủ điều kiện chấm](../../results/qmv1/audit/coverage_by_driver.csv).

| [IoU từ 30%](../../results/qm21/sensitivity.csv) | Macro-F1 trung bình người | Ghép đúng / 226 | Báo nhầm | Báo nhầm mỗi giờ chấm |
|---|---|---|---|---|
| RF | 0,1762 | 45 | 169 | 75,86 |
| ET | 0,3270 | 103 | 456 | 204,69 |
| ET-hold | 0,4270 | 119 | 297 | 133,32 |

**Nói** “So với ET, ET-hold nhận thêm 16 sự kiện và giảm 159 báo nhầm. So với RF, ET-hold vẫn báo nhầm nhiều hơn 128 lần.”

**Lưu ý** F1 kết hợp độ chính xác của các lần báo và tỷ lệ tìm thấy sự kiện. Điểm 0,4270 là trung bình theo người. Tính trên toàn bộ sự kiện gộp được 0,3847. Các số báo nhầm được tính theo nhãn tham chiếu có sẵn.

## 5 · Dải dự báo có bao phủ được lúc phanh?

**Chỉ** vào mức mục tiêu 90%, rồi so độ phủ sau 1 giây của LSTM-6, seed 42, ở hai nhóm.

**Nói** “Trên [tất cả các mốc](../../results/qm21/bands/coverage.csv), 418.594 trên 469.780 giá trị nằm trong dải, đạt 89,10%. Riêng [các mốc phanh](../../results/qm21/bands/by_label.csv), chỉ 1.627 trên 3.454 giá trị nằm trong dải, đạt 47,10%. Khi phanh, hơn một nửa số đo rơi ngoài dải.”

**Lưu ý** Đếm theo nhãn tại đích. Nhiều mốc có thể thuộc cùng một lần phanh. Mức 90% dùng để hiệu chỉnh dải trên tài xế xác thực, chưa bảo đảm cho chuyến mới.

## Ba câu phản biện để tập trước

**Sau cảnh 2 · Làm sao tránh học thuộc chuyến đi hoặc nhìn trước?**  
Em [chia theo người](../../PROTOCOL.md). Lượt 1 dùng D3–D5 để học, D2 để xác thực, D1 để kiểm thử. Trên chuyến 46680, [thay mẫu thô sau năm mốc](../../results/qmv1/forecast/qa/perturbation.json) không làm thay đổi dự báo tại từng mốc. Phép thử này chỉ kiểm tra một chuyến.

**Sau cảnh 3 · Có thể kết luận giữ trạng thái là nguyên nhân cải thiện không?**  
ET và ET-hold còn khác ngưỡng phát ở [4 trong 5 lượt](../../results/qm21/recognition/validation.csv). Khi [giữ cùng ngưỡng trên tập xác thực](../../results/qm21/shared_validation.csv), Macro-F1 trung bình tăng từ 0,3828 lên 0,4300 nhưng lượt 3 giảm. [V2.1 là thí nghiệm thăm dò](../../PROTOCOL_21.md) sau khi đã xem kết quả V2.

**Sau cảnh 5 · Vì sao độ phủ chung gần 90% mà lúc phanh lại thấp?**  
Các mốc có nhãn phanh chỉ chiếm 0,74% số mốc. [390.016 mốc chưa có nhãn hành vi](../../results/qm21/bands/by_label.csv) vẫn có số đo gia tốc để chấm dự báo. Vì vậy, độ phủ gộp ít phản ánh mức độ khó ở nhóm phanh.

## Đối chiếu nhanh trên tám trang V2.1

Mở website cục bộ theo [hướng dẫn](../../website/README.md). Các liên kết dưới dùng cổng mặc định 8765.

| Trang | Chỗ cần mở |
|---|---|
| [Tổng quan](http://127.0.0.1:8765/#overview) | Xem 80 phiên có tín hiệu, 12 phiên có nhãn và 226 sự kiện. |
| [Khám phá dữ liệu](http://127.0.0.1:8765/#explore) | Chọn 46680, gia tốc X, khoảng 244–249 giây. So mẫu gốc và sau lọc. |
| [Phân tích chuỗi](http://127.0.0.1:8765/#analysis) | Xem ACF ở trễ 1, tương ứng 0,1 giây trên đoạn huấn luyện. |
| [Nhận dạng](http://127.0.0.1:8765/#recognition) | Chọn RF và D1. Mở ví dụ bỏ sót để xem một cửa sổ trong sự kiện ở cảnh 3. |
| [Dự báo](http://127.0.0.1:8765/#forecast) | Chọn LSTM 6 kênh, seed 42, 1 giây. Bật **Dải 90%**. |
| [So sánh](http://127.0.0.1:8765/#compare) | Chọn **Mô hình**, 1 giây, seed **Trung bình**. Đối chiếu hai cột RMSE. |
| [Phát lại](http://127.0.0.1:8765/#replay) | Chọn 46680, **Xem ví dụ phanh**. Bấm **Xem sau 2 giây**, đọc hàng 1 giây. |
| [Thí nghiệm](http://127.0.0.1:8765/#lab) | Trong **Nhận dạng**, so ET-hold với RF rồi ET. Sang **Dải dự báo**, đọc cột **Gộp mốc** ở hàng phanh. |
