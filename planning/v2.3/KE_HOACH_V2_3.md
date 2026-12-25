# Kế hoạch V2.3 cho buổi trình bày sáng mai

[Mở bản trình bày thử](TRINH_BAY_THU.html) · [Website V2.2 để đối chiếu](http://127.0.0.1:8772/) · [Gói V2.2 dự phòng](../../DrivingBehaviorV2_2_Offline.zip)

**Đề tài**  
Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động.

**Mục tiêu trong 3 phút.** Người nghe phân biệt được nhận dạng sự kiện hiện tại với dự báo tín hiệu tương lai, giải thích vì sao mô hình đứng đầu có thể thay đổi và nêu được một giới hạn của dữ liệu.

## Cách dùng tối nay

Mở trực tiếp `TRINH_BAY_THU.html` bằng Chrome hoặc Edge. Tệp có sẵn biểu đồ, dữ liệu, phông chữ và lời dẫn. Có thể chép riêng tệp này sang máy khác. Dùng nút xanh hoặc phím → để đi tiếp, ← để quay lại. Chọn **Nội dung** để đổi thời lượng hoặc nhảy tới một câu hỏi. Dùng nút toàn màn hình ở góc phải. Hai mục **Gợi ý nói** và **Giảng viên hỏi** mở ngay trên màn chiếu. Nhấn Esc để đóng.

Đây là bản trình bày thử độc lập, dùng kết quả đã kiểm chứng của V2.2. Website chính vẫn lưu toàn bộ chuyến đi, bộ lọc và thí nghiệm. Khi cần đào sâu, mở trước website V2.2 ở thẻ thứ hai theo [hướng dẫn chạy](../../README.md). Bản thử hoạt động độc lập với máy chủ đó.

## Kịch bản 3 phút

| Thời gian | Thao tác trên màn chiếu | Ý cần nói |
|---|---|---|
| 0–20 giây | Chỉ vào vạch đứt tại 04:06,7 trên chuyến 46680. | Điện thoại ghi gia tốc và tốc độ góc. Ở đây nhãn và mô hình RF đều ghi nhận phanh. Đề tài còn hỏi gia tốc sẽ là bao nhiêu sau một giây. |
| 20–65 giây | Chọn **Xem dự báo**. Chỉ hình thoi cam rồi chọn **Xem số đo sau 1 giây**. | LSTM dùng 50 mẫu. Tại 04:07,7 dự báo là −1,871 và số đo là −0,095 m/s². Sai số tuyệt đối là 1,776 m/s². Đây mới là một điểm. |
| 65–105 giây | Chọn **So sánh mô hình** rồi **Thử gộp các mốc**. Chỉ thanh ngắn nhất ở mỗi lượt. | LSTM sáu kênh có sai số thấp nhất khi tính đều năm người. Khi gộp mốc, AR đứng đầu. Riêng D2 chiếm 41,2% số mốc và AR dự báo tốt hơn trên người này. |
| 105–155 giây | Chọn **Xem nhận dạng**. Chỉ số 226 trên thanh thứ nhất và 416 trên thanh thứ hai. | ET-hold tìm thấy 119/226 sự kiện, nhưng trong 416 lần mô hình báo chỉ có 119 lần khớp. Có 107 sự kiện bị bỏ sót và 297 lần báo không khớp. |
| 155–180 giây | Chọn **Đến kết luận**. So sánh hai thanh với vạch 90%. | Dải dự báo một giây của LSTM sáu kênh, seed 42, chứa 89,1% số đo chung nhưng chỉ 47,1% khi đích có nhãn phanh. Chưa kiểm chứng trên xe mới. |

**Nếu chỉ có 90 giây**, chọn **Nội dung → 90 giây**. Dành 15 giây mở đầu, 25 giây đổi cách tính, 30 giây giải thích 119/226 và 119/416, 20 giây nêu giới hạn. Màn dự báo một điểm được bỏ qua. Không có đồng hồ tự chuyển.

## Thứ tự nâng cấp website chính

| Ưu tiên | Việc cần làm | Dấu hiệu đạt |
|---|---|---|
| 1 · Dễ trình bày | Tích hợp bố cục bản thử vào chế độ Trình bày. Mỗi màn có một câu hỏi, một hình và một kết luận. Để bảng chi tiết, bộ lọc, các mốc thời gian khác và các công thức trong chế độ khám phá. | Mở đúng ví dụ sau tối đa một lần bấm. Không phải rê chuột hoặc cuộn ở 1024 × 768 và 1366 × 768. Xem bằng chứng rồi trở lại đúng cảnh và trạng thái. |
| 2 · Dễ giải thích | Sửa diễn giải 50 mẫu trên [Dự báo](../../website/src/results.tsx#L201) và [Phát lại](../../website/src/replay.tsx#L267). Sửa mẫu số trong [từ điển](../v2.2/sources/terms.vi.json#L178). Đưa cảnh IoU và cách đếm báo nhầm vào phần phản biện. | Nói rõ 50 mẫu là điều kiện chọn mốc chung. Mô hình giữ nguyên dùng mẫu cuối. Chia trung bình theo số người có dữ liệu hợp lệ, ví dụ nhóm áp suất lốp có ba người. |
| 3 · Dễ kiểm chứng | Trong [Thí nghiệm](http://127.0.0.1:8772/#lab), thêm danh sách lỗi tăng tốc, chọn một lỗi để phát lại đúng đoạn. Giữ nhãn gốc và ghi rõ loại bằng chứng. | Có thể chỉ ra một trường hợp đúng và một trường hợp sai. Tách lỗi không trùng sự kiện nào, trùng lớp khác và trùng đúng lớp nhưng thiếu thời lượng giao. |
| 4 · Nếu còn thời gian sau buổi trình bày | Thử ngưỡng riêng cho từng lớp và đo tác động tới số lần báo nhầm mỗi giờ, Recall, Macro-F1 và độ trễ. Với dự báo, thử dải thích ứng theo biến động tín hiệu trong quá khứ. | Chọn cấu hình trên người xác thực, giữ nguyên đối chứng. Báo cả độ rộng và độ phủ của dải. Xem đây là thăm dò vì đã quan sát tập kiểm thử. |

**Mốc dừng đề xuất.** Trước giờ trình bày hai tiếng, giữ nguyên phiên bản đã kiểm tra. Nếu chưa tích hợp xong, dùng bản HTML độc lập và V2.2 để tra cứu. XGBoost, GRU và dữ liệu mới có thể để sau buổi trình bày. Không cần huấn luyện lại để dùng bản thử.

## Diễn tập trên máy thật

- Mở tệp khi tắt Wi-Fi. Từ cuối phòng, kiểm tra có đọc được đơn vị, hai thời điểm và nhãn hai thanh hay không.
- Thử một lượt 3 phút, một lượt 90 giây. Dừng giữa bài, đổi thời lượng, mở câu trả lời phản biện và quay về cảnh cũ.
- Nhờ một người xem lần đầu giải thích 119/226 khác 119/416 ở đâu và chọn mô hình có sai số nhỏ hơn khi gộp mốc. Ghi lại chỗ họ vướng để rút gọn câu chữ.
- Giữ bản HTML và gói V2.2 ở hai nơi có thể mở được. Máy chạy V2.2 cần Python và trình duyệt. Bản HTML chỉ cần trình duyệt.

## Kiểm tra lại bản thử

Nguồn gồm [bảng sai số](../../results/qmv1/forecast/summary.csv), [nhận dạng ET-hold](../../results/qm21/recognition/metrics.csv), [độ phủ theo nhãn](../../results/qm21/bands/by_label.csv) và [đối soát V2.2](../../results/v22/verification.json). Dữ liệu và biểu đồ đã được nhúng sẵn. Hai lệnh dưới đây dành cho người muốn xuất lại và kiểm thử từ thư mục dự án hiện tại.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 .\planning\v2.3\tao_ban_thu.py
node .\planning\v2.3\kiem_tra.cjs
```

[Mở đầu ở 1366 × 768](shots/demo/1366-mo-dau.png) · [Xem một dự báo](shots/demo/1024-2.png) · [So sánh cách tính](shots/demo/1024-4.png) · [Hai tỷ lệ nhận dạng](shots/demo/1024-5.png) · [Giới hạn khi phanh](shots/demo/1024-6.png)

### Nhật ký kiểm tra ngày 24/12/2026

- [Kiểm tra chức năng](kiem_tra.cjs) đã đạt trên Chrome khi ngắt mạng ở 1440 × 900, 1366 × 768, 1280 × 650, 1024 × 768, 820 × 1180, 768 × 1024, 390 × 844 và 320 × 700. Đã thử 56 trạng thái của bài 3 phút, bài 90 giây, đổi thời lượng giữa bài, ẩn đáp án khi quay lại, phím tắt, hộp thoại và toàn màn hình. Không có yêu cầu ra mạng hoặc lỗi trang. Chưa thử trên máy chiếu hoặc với giảng viên thật.
- Công cụ kiểm tra giao diện tổng hợp ghi `GATE: ERROR (consistency.mjs could not walk 1440, 390; check.mjs could not run (exit 2: check: fetch failed))`. Khi kiểm tra riêng, công cụ đo hiệu năng và rà câu chữ đều đạt. Bộ quy tắc dành cho trang giới thiệu sản phẩm còn báo về tên tiếng Anh trong tiêu đề, lề, căn cột và chiều cao màn mở đầu. Đã chỉnh lại lề, cột và khoảng cách trên điện thoại rồi chạy lại bộ thử tương tác. Giữ tiêu đề câu hỏi tiếng Việt để người nghe hiểu ngay mục đích. Chưa xác nhận lại toàn bộ quy tắc của công cụ tổng hợp.
- Bố cục dùng nền trắng, chữ Manrope của V2.2, đường xanh cho số đo và hình thoi cam cho dự báo. Mỗi bước do người thuyết trình điều khiển. Không có hẹn giờ, quảng cáo, hình minh họa thay dữ liệu hay kết quả mô hình mới.
