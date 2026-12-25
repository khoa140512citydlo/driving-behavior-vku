# Nhật ký học và kiểm chứng

## V2.2 · Từ hình vẽ đến câu trả lời có thể bảo vệ

### Mốc 0 · Nếu phần mềm hiển thị hai con số sát nhau, có thể trừ ngay không?

Ở D1 chuyến 46680, lúc 04:06,7 có cả một dự báo vừa đến hạn và một dự báo vừa phát. Từ [giao diện cũ](website/evidence/v22/before/replay.png) dễ ghép −1,8710 với 2,7889. Chỉ có thể so số đo ở **đúng đích** của cùng mô hình, seed, người, chuyến, đoạn và lần phát. Tương tự, mọi trang nhận dạng phải cho biết rõ đang dùng mô hình nào. Chuyển ngầm về RF làm mất căn cứ của một so sánh ET-hold.

### Mốc 1 · Tại sao phép tính tay đôi khi lệch 0,0001?

Với [bản ghi đã đối chiếu độc lập](results/v22/verification.json), lấy độ lớn của (−1,8709607553) − (−0,0951399305) được 1,7758208248 m/s². Hiển thị 1,7758. Trừ hai số đã rút gọn ở màn hình sẽ được 1,7759. Làm tròn sau cùng mới tái hiện đúng kết quả. Đây là sai số tuyệt đối của một dự báo. RMSE yêu cầu bình phương sai số từng điểm, lấy trung bình rồi lấy căn.

**Tự kiểm tra.** Nếu tua về trước 04:07,7 thì phải ẩn gì? Ẩn số đo, nhãn, sai số, chú giải và mọi phần hình tiết lộ đáp án sau đồng hồ. Được giữ hình thoi vì giá trị dự báo đó đã được phát. Kiểm tra bằng cách thay mẫu tương lai trong bộ nhớ rồi so ảnh và bảng ở hiện tại.

### Mốc 2 · Có nên kết luận LSTM luôn tốt hơn AR?

Không. Ở 1 giây, tính đều năm người thì RMSE của LSTM sáu kênh thấp hơn AR (0,6186 so với 0,6433 m/s²). Gộp mọi mốc lại cho AR thấp hơn (0,6841 so với 0,6922). D2 góp 193.519 trong 469.780 mốc. Khi gộp, cả trọng số theo độ dài chuỗi và thứ tự lấy căn đều tác động. Ba seed LSTM là ba lần học trên cùng tập mốc, không tạo ba tập quan sát độc lập.

**Tự kiểm tra.** Tại sao không lấy tỷ lệ từ hai điểm trung bình để tái tạo 12,28%? Dự án tính mức giảm theo từng người và seed, sau đó mới lấy trung bình các tỷ lệ. Xem [bảng nguồn](results/qmv1/forecast/summary.csv).

### Mốc 3 · Phát hiện đúng lớp có đủ không?

Trên đoạn phanh 150,4–153,2 giây, RF chỉ phát 0,4 giây. Phần giao chia phần hợp bằng 0,4 / 2,8, thấp hơn 30%. Cùng một tình huống có thể phát sinh một lần bỏ sót và một báo nhầm. ET-hold kéo dài đến 153,9 giây, giao 1,9 / hợp 3,5 nên ghép được. Tuy vậy, nó bắt đầu trễ 0,9 giây. [So sánh các đoạn](results/qm21/pairs.csv) và [đối chứng cùng ngưỡng trên xác thực](results/qm21/shared_validation.csv) giúp tách hiệu quả của giữ trạng thái khỏi thay ngưỡng.

**Tự kiểm tra.** Tại sao 119/226 và 119/416 đều đúng? Một tỷ lệ hỏi trong số lần thật có bao nhiêu lần được tìm ra, tỷ lệ kia hỏi trong số lần báo có bao nhiêu lần đúng. Macro-F1 còn xét theo lớp và theo người nên không thể khôi phục nó chỉ từ hai tỷ lệ gộp.

### Mốc 4 · Mục tiêu độ phủ 90% có áp dụng cho mọi sự kiện không?

Trên bài dự báo 1 giây của LSTM sáu kênh seed 42, 418.594/469.780 mốc nằm trong dải. Tuy vậy chỉ có 1.627/3.454 mốc phanh tại đích nằm trong dải. [Bảng theo nhãn đích](results/qm21/bands/by_label.csv) cho thấy có 390.016 mốc chưa biết nhãn. Đánh giá riêng từng điều kiện là cần thiết. Năm người trên một xe và 12 chuyến có nhãn thuộc kịch bản lái gấp chưa đại diện cho đội xe mới. Đợt sau nên khóa quy trình trước rồi kiểm tra trên tài xế và xe độc lập, xác minh trục và cách chú thích trước khi so sánh.

**Tự kiểm tra sau đóng gói.** Tôi mở hai trường hợp từ [kịch bản luyện](HUONG_DAN_BAO_VE_V22.md) bằng Chrome trên chính gói ngoại tuyến. Khi dịch từng 0,1 giây bằng bàn phím, [D1 từ 00:06,9 đến 00:08,9](website/evidence/v22/20261215_182232_0083217/small-error.png) lệch 0,0022 m/s². [D2 từ 14:37,2 đến 14:37,7](website/evidence/v22/20261215_182232_0083217/large-error.png) lệch 14,4971 m/s² và không có nhãn. Có thể kết luận điều gì? Hai ví dụ xác nhận cách tính và minh họa mức sai số rất khác nhau. Không thể xếp hạng mô hình bằng hai mốc khác người, khác khoảng dự báo, hay quy lỗi ở D2 cho hành vi chưa có nhãn. [Biên bản kiểm thử toàn bộ](results/v22/runs/20261215_182232_0083217/run.json) lưu từng lệnh và mã thoát. Khả năng hiểu của người xem vẫn cần [thử riêng](planning/v2.2/THU_DOC_BIEU_DO.md).

**Tự kiểm tra.** Chạy đủ kiểm thử giao diện có chứng minh bài nói dễ hiểu? Chưa. Kiểm thử tự động kiểm tra hành vi và số liệu. Cần dùng [phiếu thử](planning/v2.2/THU_DOC_BIEU_DO.md) để đo khả năng đọc hiểu ở người nghe mới.

## V2.1 · Dự đoán đúng điểm và nhận đúng sự kiện

**Bắt đầu ở đâu?** Mở [màn hình Thí nghiệm](http://127.0.0.1:8765/#lab). Chọn ET-hold và đặt Đối chứng là ET. Cả hai cùng dùng Extra Trees với 240 cây, seed 42 và cùng một bộ điểm lớp. Ở mỗi lượt, tổng trọng số của từng lớp được cân bằng trên ba người học. Cửa sổ 2 giây có 117 đặc trưng, trong đó 54 cột mới mô tả mẫu hiện tại và hai đoạn gần nhất dài 0,4 và 1 giây. Một cú phanh mới bắt đầu có thể chưa làm trung bình cả cửa sổ thay đổi rõ. Tín hiệu trong đoạn ngắn giúp mô tả phần mới xảy ra.

**Giữ trạng thái hoạt động thế nào?** Với D1, ngưỡng mở của ET-hold là 0,55. Giả sử lớp phanh đã vượt ngưỡng. Ở các bước sau, chỉ cần điểm phanh còn từ 0,275 để tiếp tục. Nếu thấp hơn, mô hình chờ tối đa hai quyết định, tức 0,4 giây trước khi kết thúc khi thấy bước yếu thứ ba. Một lớp khác đứng đầu và vượt ngưỡng mở có thể thay ngay trạng thái hiện tại. Điểm của cây là tín hiệu ra quyết định, chưa được hiệu chuẩn thành xác suất đúng. Khi thay phiên, thay đoạn hoặc thiếu bước, xóa bộ nhớ. Không kéo lùi thời điểm phát hiện về trước.

**Có thật sự ít cắt vụn hơn không?** [Đếm đoạn chồng lên từng sự kiện](results/qm21/overlap.csv) trước ghép IoU cho thấy ET tạo từ hai đoạn cùng lớp trở lên ở 25/226 trường hợp. Với ET-hold còn 3/226. Macro-F1 sự kiện trung bình người tăng từ 0,3270 lên 0,4270, báo sai giảm từ 456 còn 297. Trong 226 sự kiện, 89 lần cả hai cùng đúng, 30 lần chỉ ET-hold đúng, 14 lần chỉ ET đúng và 93 lần cùng trượt. Kết quả thỏa điều kiện đã ghi trong [giao thức](PROTOCOL_21.md). Các trường hợp không có bất kỳ đoạn cùng lớp chồng lên vẫn ở mức 43 và 44. Vấn đề còn lại gồm cả những thao tác cả hai mô hình không nhận ra.

**Nếu ngưỡng hai mô hình khác nhau, có thể quy hết cho giữ trạng thái không?** Không. Mỗi lượt chọn riêng ngưỡng từ người xác thực. [Khi so trên xác thực ở cùng ngưỡng đã chọn của ET](results/qm21/shared_validation.csv), Macro-F1 trung bình tăng từ 0,3828 lên 0,4300. Một lượt có chiều ngược lại. Đây là bằng chứng mô tả bổ sung. Kết quả kiểm thử so sánh hai quy trình hoàn chỉnh.

**Vì sao không thay RF ở mọi màn hình?** ET-hold phát hiện 24/63 tăng tốc, 77/136 phanh, 18/27 cua nhưng cũng báo sai tương ứng 158, 109 và 30 lần. So với RF, ET-hold nhận thêm 78 và đánh mất 4 sự kiện đã nhận được, đồng thời tăng từ 169 lên 297 báo nhầm. Không đủ căn cứ triển khai làm cảnh báo. Tỷ lệ báo sai dùng đúng 2,22775 giờ có nhãn tham chiếu. Không được chia cho toàn bộ 13,18 giờ.

**Nếu quy tắc ghép nghiêm hơn thì sao?** Với IoU từ 0,1 lên 0,3 và 0,5, Macro-F1 trung bình của ET-hold lần lượt là 0,5113, 0,4270 và 0,2614. Điểm giảm khi đòi hỏi ranh giới chính xác hơn. [Kiểm tra độ nhạy](results/qm21/sensitivity.csv) không thay đổi dự đoán đã khóa. Cửa sổ và sự kiện là hai đơn vị khác nhau. ET-hold có Accuracy cửa sổ trung bình 80,14%, thấp hơn RF 88,41% dù ghép được nhiều sự kiện hơn.

### Ba ví dụ ở D1, chuyến 46680

1. **02:30,4**. Lần phanh dài 2,8 giây từng bị RF bỏ sót vì IoU chỉ 0,143. ET báo từ 151,3 đến 153,3 giây đạt IoU 0,655. ET-hold giữ đến 153,9 giây đạt 0,543. Cả hai đều ghép đúng.
2. **08:22,3**. Tăng tốc từ 502,3 đến 513,2 giây. ET có ba khoảng ngắn, IoU tốt nhất 0,2936, vừa dưới mức 0,3. ET-hold báo từ 507,5 đến 512,5, đạt 5,0 / 10,9 = 0,4587. Nhận đúng nhưng trễ 5,2 giây.
3. **04:02,0**. Phanh từ 242,0 đến 243,2 giây. ET ghép đúng với IoU 0,474. ET-hold báo từ 242,5 đến 245,1 giây, IoU 0,7 / 3,1 = 0,226 nên bỏ sót và báo nhầm. Giữ quá lâu có thể gây hại.

[Hình so sánh](results/qm21/doi_chieu_su_kien.png) · [Bảng sự kiện gốc V2.1](results/qm21/recognition/events.csv) · [Thực hành trên notebook](notebooks/02_Su_kien_va_do_phu.ipynb).

**Tự kiểm tra.** So với RF, ET-hold phát hiện thêm 74 sự kiện. Có phải từng sự kiện RF đã nhận đều được giữ lại? Không. Đối chiếu từng sự kiện cho thấy 78 lần được thêm và 4 lần mất đi.

## V2.1 · Độ phủ của dải sai số

**Câu hỏi.** Nếu dùng sai số của tài xế khác để vẽ dải quanh dự báo, giá trị thực rơi vào dải bao nhiêu lần? Giữ LSTM sáu kênh seed 42. Mỗi lượt và khoảng dự báo dùng phân vị thực nghiệm 90% của |giá trị thật − dự báo| trên người xác thực, làm tròn lên chỉ số quan sát. Khóa đủ 15 bán kính q rồi mới tính tỷ lệ thỏa |sai số| ≤ q ở người kiểm thử. Không dùng nhãn sự kiện ở đích khi xác định q.

**Tính tay.** Tại 246,7 giây ở D1, dự báo 1 giây là −1,870961 m/s². Bán kính lấy từ D2 là 0,999261. Dải xấp xỉ [−2,870222 đến −0,871700] m/s². Quan sát −0,095140 tại 247,7 giây nằm ngoài dải. Nhãn ở đích đã trở lại nền. Ví dụ cho thấy phải thống nhất nhãn ở mốc phát hay mốc đích.

| Chân trời | Tỷ lệ gộp theo mốc | Nền ở đích | Phanh ở đích | Số mốc phanh trong dải |
|---|---:|---:|---:|---:|
| 0,5 giây | 88,72% | 86,63% | 47,16% | 1.629 / 3.454 |
| 1 giây | 89,10% | 87,25% | 47,10% | 1.627 / 3.454 |
| 2 giây | 89,52% | 88,14% | 45,92% | 1.586 / 3.454 |

**Có đạt mục tiêu cho mọi người không?** Không. Trên D3, độ phủ chỉ 82,76% và 80,53% ở 1 và 2 giây, ngoài khoảng 85–95% đã đặt. Ở 1 giây, 390.016/469.780 mốc chưa có nhãn trong phạm vi nên tỷ lệ gộp không đại diện cho phanh. Với 3.454 mốc phanh, số lần phanh riêng biệt trong dữ liệu chỉ là 136. Các điểm gần nhau có thể chung lịch sử và chung sự kiện.

**Tại sao không gọi đây là bảo đảm 90%?** Các cửa sổ chồng lấn, tập xác thực đã dùng chọn epoch và người kiểm thử có thể có phân bố khác. Không chỉnh q sau khi xem lỗi trên D3. Muốn xác nhận khả năng áp dụng ngoài dữ liệu hiện tại cần người và phương tiện mới, tách riêng tập hiệu chỉnh với tập chọn mô hình.

**Tự kiểm tra.** Có thể nới dải riêng cho mọi mốc sắp phanh dựa trên nhãn thật ở đích không? Không. Khi phát dự báo chưa biết nhãn đó. [Độ phủ từng người](results/qm21/bands/coverage.csv) · [Độ phủ theo nhãn](results/qm21/bands/by_label.csv) · [Biểu đồ tại 1 giây](results/qm21/do_phu_1_giay.png).

Tái lập cả hai mốc bằng `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_upgrade.ps1 -Package` từ thư mục V2. Dùng [bảng kiểm độc lập](results/qm21/verification.json) và [thử thay mẫu tương lai](results/qm21/causality.json) để tự kiểm chứng. Các mục từ 1 đến 8 bên dưới ghi nghiên cứu nền V2.

## 1. Đọc lại hệ thống cũ

Câu hỏi đầu tiên là một mẫu độc lập là gì. V1 có 169 đoạn, nhưng cả ba chuyến thuộc một tài xế. Tệp tổng hợp bước 07 và analysis_manifest.json bước 09 của V1 cho thấy RF đúng 133/169, 13 lần nhầm chuyển làn trái sang phải. Con số này không phải độ chính xác trên người mới. V2 giữ nguyên người trong từng tập thay vì chia ngẫu nhiên cửa sổ.

**Vì sao không dùng lại toàn bộ 10 chương trình?** Đọc 01–02 cho thấy tên cột, 7 lớp và ba chuyến cố định. Bước 03 có bộ lọc nhân quả dùng lại được về nguyên tắc nhưng đặt lưới 400 Hz. Bước 04–06 có chẩn đoán ADF, KPSS, Ljung–Box và kiểm thử thật nhưng giả định một chuỗi huấn luyện. Bước 07–10 cho ý tưởng checksum và lưu ba seed. Khóa thiếu mã phiên ở 09 sẽ ghép nhầm cùng chỉ số của các chuyến khác nhau. V2 dùng cả phiên và thời gian.

**Tại sao số dòng lớn chưa đủ?** Hai cửa sổ 5 giây cách nhau 0,1 giây chia sẻ 49 trên 50 mẫu. Cần kiểm tra trên tài xế ngoài tập học để giảm nguy cơ học lại cùng tín hiệu.

**Tự kiểm tra.** Có thể cộng F1 và RMSE thành một điểm hay không? Không, F1 không có đơn vị và tăng là tốt, RMSE đo m/s² và giảm là tốt. Hai kết quả trả lời hai câu hỏi khác nhau.

## 2. Đếm đúng số lần lái xe, số phút và số sự kiện

**Câu hỏi.** 81 phiên có thể dùng để dạy máy nhận phanh không? Theo [Q-Motion V1 của Mariana Fernandes và cộng sự](https://data.mendeley.com/datasets/p5376m6xfc/1), dữ liệu thu trên một xe trong bốn ngày. Tệp tải về có 5.052.927.416 byte. [Danh mục nguồn](results/qmv1/audit/mendeley_files.json) và [tệp đối chiếu](results/qmv1/audit/verified.json) có cùng SHA-256 `fa739372d427929dc94d86a7ae0bf84d85bf9613aa3c891034702db8468c8121`. Có thể tự kiểm bằng `Get-FileHash .\data\raw\data.zip -Algorithm SHA256`.

**Quyết định và bằng chứng.** Mã phiên ghép ngày, kịch bản, thư mục chuyến và mã SMC. [Kiểm kê](results/qmv1/audit/sessions.csv) cho thấy 32 phiên cơ sở, 19 lái gấp và 30 thay đổi áp suất lốp. Loại đúng một phiên cơ sở `20250702_Baseline_ami_test` thiếu cặp SMC. Không đếm thêm tệp gộp của 46700. Mã thô 00001 khớp mã đã xử lý 1 qua giá trị số và timestamp. Với 46768, gia tốc bắt đầu sớm một giây nên chỉ giữ phần giao. Có 21.264.604 mẫu gia tốc và 21.264.157 mẫu con quay. Không thấy giá trị không hợp lệ, timestamp lặp, đảo thứ tự hay gián đoạn trên 50 ms trong hai kênh của 80 phiên. Tổng phần giao là 47.609,821 giây, khoảng 13,22 giờ. Chưa thể giải thích trọn vẹn chênh lệch với 12,9 giờ công bố.

| Người | Phiên dùng dự báo | Phiên có nhãn | Phút đủ điều kiện chấm nhận dạng | Tăng tốc | Phanh | Cua |
|---|---:|---:|---:|---:|---:|---:|
| D1 | 4 | 1 | 17,22 | 22 | 30 | 7 |
| D2 | 29 | 7 | 77,62 | 30 | 73 | 12 |
| D3 | 11 | 1 | 17,02 | 4 | 13 | 3 |
| D4 | 8 | 1 | 8,23 | 2 | 7 | 2 |
| D5 | 28 | 2 | 13,59 | 5 | 13 | 3 |
| Tổng | 80 | 12 | 133,665 | 63 | 136 | 27 |

Gộp các mốc 0,1 giây liền nhau cùng lớp và cùng đoạn thành một lần xảy ra. [Danh sách sự kiện](results/qmv1/audit/events.csv) dùng chỉ số cuối bao gồm trong khoảng. Khi tính độ dài, cộng một bước vào đầu mút cuối. Một lần phanh 28 mốc dài 2,8 giây.

**Nhãn nguồn có đủ đáng tin không?** Chỉ 12/19 phiên lái gấp có cột `event` của điện thoại. Tại đó, lấy ba lớp mục tiêu và chỉ ghi nền khi cùng lúc có chuỗi `None` và `driving_behaviour=normal`. Không gán nền cho ô rỗng, cột vắng, gờ giảm tốc hay zig-zag. Trước khi tạo cửa sổ, 80.472/474.500 mốc có nhãn thuộc phạm vi. So lại từ CSV ở cả 12 phiên không thấy lệch nhãn. ZIP không chứa tệp Time-Tracker riêng để xác minh độc lập việc ghi đủ mọi thao tác. Vì vậy số báo sai mỗi giờ là số không khớp chú thích trong vùng chấm, không chứng minh người lái thực tế chưa thực hiện thao tác đó.

**Sao không dùng luật để có thêm nhãn?** Từ điển mô tả `rule_event` là kết quả tự động. [Đối chiếu](results/qmv1/audit/label_comparison.csv) cho thấy hai cột trùng chuỗi ở 54.928/84.290 mốc có thể so sánh, tính cả nền. Trong 70.485 mốc nền, luật báo một loại sự kiện ở 22.194 mốc. Đây là mức đồng thuận. Chưa biết bên nào đúng khi chúng khác nhau. Dùng luật làm đáp án có nguy cơ chỉ đo khả năng bắt chước luật.

**Tự kiểm tra.** Một chuyến thiếu cột sự kiện có dùng được không? Có cho dự báo khi có đủ tín hiệu, không cho điểm đúng sai của nhận dạng. Kiểm tra lại bằng `.\.venv\Scripts\python.exe -X utf8 -m src.evidence --run-dir results/qmv1`.

## 3. Tín hiệu nào có sẵn khi đồng hồ ở t?

**Quyết định.** Khoảng cách mẫu trung vị mỗi phiên cho tần số 446,03–447,03 Hz. Mức 500 Hz là danh định và được chọn làm lưới trung gian, không tạo thêm phép đo. Từng bước 2 ms dùng mẫu gần nhất đã đến, tối đa 50 ms. Lọc Butterworth bậc 6, ngưỡng 3 Hz, chạy một chiều rồi giữ mỗi mẫu thứ 50. Bỏ 2 giây đầu sau mỗi lần khởi tạo. Không lọc qua khoảng mất tín hiệu. [Mã đồng bộ](src/ingest.py) lưu `source_us` lớn nhất của hai cảm biến. Chuẩn độ lớn gia tốc có trung vị mỗi phiên từ 9,66 đến 9,83 m/s², phù hợp với việc còn thành phần trọng lực. Không có phép hiệu chuẩn để gọi X là trục dọc xe.

**Tại sao 10 Hz?** Tần số Nyquist là 5 Hz, cao hơn ngưỡng lọc 3 Hz. Trong [ba phiên huấn luyện](results/qmv1/analysis/power.csv) năng lượng X ở trên 5 Hz chiếm khoảng 76,5%, 65,6% và 66,1%. Lấy thưa trực tiếp có nguy cơ chồng phổ. Lọc làm suy giảm cả rung và các biến động nhanh có thể có ích. [Trễ nhóm](results/qmv1/analysis/filter_delay.csv) xấp xỉ 0,214 giây ở 1 Hz và 0,335 giây ở 3 Hz. Không dịch ngược dự báo để bù trễ. Dự báo sau 0,5 giây của tín hiệu đã lọc dễ chịu ảnh hưởng quán tính bộ lọc.

**Đơn vị và thời gian có khớp không?** Dữ liệu gốc là rad/s, bản đã xử lý là độ/s. Tỷ số độ lệch chuẩn của Z góc ở 12 phiên là 57,06–57,49, gần 180/π. Trong phạm vi ±1 giây, tương quan giữa tín hiệu thô tại lưới và bản tham chiếu của từng kênh X gia tốc, Z góc cùng đạt đỉnh ở độ trễ 0 bước. [Bảng kiểm](results/qmv1/audit/alignment_check.csv) không loại trừ lệch nhỏ dưới độ phân giải 0,1 giây.

**Tự kiểm tra.** Vì sao tránh lọc xuôi rồi ngược? Giá trị tại t có thể mang thông tin từ t+1. Khi thay đổi toàn bộ phần sau t của sáu kênh, [năm ca thử](results/qmv1/forecast/qa/perturbation.json) tại 6,9, 151,3, 1.148,9, 37,9 và 47,2 giây giữ nguyên kết quả. Hai ca cuối tạo khoảng mất mẫu 40,0–40,2 giây trong bộ nhớ để thử biên, hoàn toàn tách khỏi dữ liệu huấn luyện và kết quả báo cáo. Tái lập bằng `.\.venv\Scripts\python.exe -X utf8 -m src.fc_cases --run-dir results/qmv1`.

## 4. Tách chuyển động, độ nhớ sau lọc và thay đổi trạng thái

**Quan sát.** Xem [đồ thị tăng tốc](results/qmv1/analysis/events_1.png), [phanh](results/qmv1/analysis/events_2.png) và [cua](results/qmv1/analysis/events_3.png) của lượt 1 trên D3–D5, lần lượt 10, 10 và 8 trường hợp. Chuyến 46687 có đoạn phanh 96,5–99,7 giây với X xuống khoảng −4 m/s². Nhãn tăng tốc liền trước bao gồm cả lúc X gần 0. Chuyến 46761 có đáy X khi vào cua 367,5–372,4 giây. Một ngưỡng trên X sẽ khó phân biệt. Không sửa nhãn theo hình vẽ.

**Tại sao có thể dự báo từ quá khứ?** [Notebook](notebooks/01_Tu_mot_lan_phanh.ipynb) tính lại ACF trễ 0,1 giây. Trung vị qua các đoạn là 0,238 ở mẫu thô lấy tại lưới hiển thị, 0,940 sau lọc và 0,116 ở sai phân bậc một sau lọc. Giả thuyết phụ thuộc trễ một được ủng hộ, song một phần đến từ lọc. PACF đo quan hệ còn lại sau khi loại ảnh hưởng tuyến tính của các trễ ngắn hơn. Vì vậy cần mốc AR và giữ giá trị cuối trước khi đánh giá mạng sâu. Đồ thị Welch dùng để xem phân bổ công suất. Tương quan chéo với Z góc có độ trễ dương khi xét Z muộn hơn X, có thể xuất hiện vì cả hai cùng phản ứng với một thao tác.

**Có thể tuyên bố chuỗi dừng không?** [Chẩn đoán theo đoạn](results/qmv1/analysis/diagnostics.csv) được thực hiện một lần trong lượt mà người đó ở tập học. Ở mức 5%, ADF bác bỏ nghiệm đơn vị ở 80/80 đoạn. KPSS bác bỏ dừng quanh mức cố định ở 3/80, sau sai phân là 0/80. Hai kiểm định có giả thuyết gốc khác nhau. Cả hai có thể bác bỏ nếu có thay đổi mức hoặc cấu trúc khác. Các p-value KPSS ngoài bảng chỉ là cận. Không dùng riêng kết quả này để quyết định sai phân. Xem thêm trung bình và độ lệch chuẩn trượt 10 giây.

**Tự kiểm tra.** Điểm đổi PELT có phải ranh giới phanh không? Không. Với trung bình từng giây chuẩn hóa, chi phí L2, độ dài tối thiểu 5 giây và bước tìm 2 giây, khi hệ số trước log(n) tăng từ 1 lên 3 và 6, trung vị số điểm đổi giảm từ 20 xuống 5 và 0. Phân đoạn cần cả chuỗi, chỉ dùng để giải thích. Chạy lại các phép phân tích bằng notebook hoặc `.\.venv\Scripts\python.exe -X utf8 -m src.analysis --run-dir results/qmv1`. Kết quả từng hình nằm ở [thư mục phân tích](results/qmv1/analysis/).

## 5. Khi nào một chuỗi dự đoán được tính là một lần phanh?

**Thiết kế.** Lấy 20 mẫu gần nhất để mô tả chuyển động cục bộ trong khoảng 2 giây, giữ bước phát quyết định 0,2 giây và nhãn ở cuối. Cửa sổ dài hơn có thể trộn pha tăng và giảm tốc. Khoảng 2 giây là cấu hình định trước, chưa được chứng minh tối ưu. Đặc trưng gồm trung bình, độ lệch chuẩn, cực trị, biến thiên, RMS, năng lượng trung bình, jerk và tương quan trục. Jerk gần đúng bằng hiệu gia tốc chia 0,1 giây, có đơn vị m/s³. So sánh mốc lớp phổ biến, Logistic Regression (LR) có chuẩn hóa và Random Forest (RF) 200 cây. Trọng số lớp được tính từ tập học.

Tại xác thực, thử tám ngưỡng và yêu cầu 1 hoặc 3 quyết định cùng lớp liên tiếp. Chọn Macro-F1 sự kiện cao nhất cho mỗi mô hình ở từng lượt. Nếu cần 3 lần, thông báo chỉ phát ở lần thứ ba. Không truy ngược 0,4 giây. Mỗi quyết định giữ tối đa 0,2 giây. Chỉ khi chấm mới cắt vùng không có nhãn. Ghép cùng lớp, phiên, đoạn và vùng đánh giá, chọn giao trên hợp (IoU) lớn nhất trước, mỗi khoảng chỉ ghép một lần khi IoU ≥ 0,3.

**Đo được gì?** Precision là tỷ lệ phát hiện có ghép đúng trong số đã báo. Recall là tỷ lệ phát hiện được trong số có thật theo chú thích. F1 bằng 2TP/(2TP+FP+FN). Tính bình quân F1 của ba lớp cho sự kiện, bốn lớp gồm nền cho cửa sổ. Ba cột điểm bên dưới lấy trung bình đều giữa tài xế. Ba cột cuối cộng số đếm rồi tính trên tổng 2,22775 giờ đủ điều kiện chấm.

| Mô hình | Accuracy cửa sổ | F1 vĩ mô cửa sổ | F1 vĩ mô sự kiện | Ghép đúng | Bỏ sót | Báo sai/giờ |
|---|---:|---:|---:|---:|---:|---:|
| Lớp phổ biến | 87,70% | 0,2335 | 0 | 0 | 226 | 0 |
| LR | 79,43% | 0,4379 | 0,1771 | 96 | 130 | 481,20 |
| RF | 88,41% | 0,4032 | 0,1762 | 45 | 181 | 75,86 |

**RF có chính xác 88% không?** Con số đo cửa sổ, bị chi phối bởi nền. Khi gộp mọi cửa sổ, 35.142/40.130 là nền. RF đạt 88,02% so với 87,57% khi luôn đoán nền. RF chỉ ghép được 1/63 lần tăng tốc, 38/136 phanh và 6/27 cua. Giả thuyết RF vượt mốc F1 sự kiện bằng 0 được ủng hộ, mức phát hiện thực tế còn thấp.

**LR có tốt hơn RF không?** LR nhận nhiều sự kiện hơn nhưng có 1.072 lần báo sai so với 169 của RF. Chênh lệch F1 sự kiện trung bình chỉ 0,0009. RF dao động từ 0,0606 ở D4 đến 0,4038 ở D3. Với các cặp ghép được, độ trễ trung vị và phân vị 90 là 0,8 và 2,4 giây cho LR, 0,9 và 2,42 giây cho RF. Giữ dấu âm khi báo sớm, có 11 lần ở LR và 1 lần ở RF. Các độ trễ này không bao gồm lần bỏ sót.

**Tự kiểm tra.** Vì sao thấy một dự đoán phanh đúng nhưng vẫn bị tính bỏ sót? Nếu phần thời gian trùng quá nhỏ, dự đoán không đạt điều kiện ghép. Kiểm chứng bằng `.\.venv\Scripts\python.exe -X utf8 -m src.rc_verify --run-dir results/qmv1`, [sự kiện](results/qmv1/recognition/events.csv), [ma trận](results/qmv1/recognition/confusion.csv) và [đối chiếu](results/qmv1/recognition/verification/checks.json).

## 6. Có cần mạng sâu và cả sáu kênh không?

**Thiết kế.** 50 mẫu X gần nhất cho 5 giây lịch sử, khoảng dự báo 5, 10, 20 bước. Persistence giữ nguyên giá trị cuối. AR học hồi quy từ các trễ trong từng đoạn. ARIMA cực đại hóa tổng log-likelihood các đoạn huấn luyện với tham số chung và trạng thái riêng. Hai mô hình động dự báo đệ quy dùng lại dự báo trung gian. LSTM phát ba đầu ra trực tiếp, có thể học quan hệ phi tuyến. Cả hai LSTM có một lớp 16 nút ẩn, lần lượt 1.267 và 1.587 tham số, Adam 0,001, batch 128, tối đa 60 epoch, dừng sau 10 epoch không cải thiện. Lúc học, chọn cửa sổ cách nhau 5 bước. Lúc chấm, cập nhật bằng quan sát thật mỗi 0,1 giây. Xem [cấu hình](results/qmv1/forecast/plan.json), [40 lần huấn luyện](results/qmv1/forecast/lstm.csv) và [đường học](results/qmv1/forecast/curves.csv).

**Mốc 5 giây có tốt nhất không?** [Xác thực trên cùng các mốc đủ 10 giây](results/qmv1/forecast/ablation.csv) bác bỏ kỳ vọng 5 giây tốt hơn 2 giây ở cả hai họ. Với 2, 5, 10 giây, AR cùng đạt 0,633882 vì các bậc được chọn đều ≤20. LSTM một kênh seed 42 lần lượt đạt 0,615851, 0,617171, 0,618452 m/s². Một seed chưa đủ kết luận lịch sử ngắn luôn tốt hơn. Giữ thiết kế chính 5 giây. Bậc AR qua năm lượt là 10, 20, 5, 5, 20. ARIMA(2,d,1) chọn d lần lượt 0, 0, 0, 1, 0. Cả 10 phép ước lượng hội tụ. [240 cửa sổ đối chiếu](results/qmv1/forecast/validation.csv) với Statsmodels, mỗi cấu hình mỗi lượt 24, lệch tối đa 3,22 × 10⁻¹⁵.

**Phần dư đã là nhiễu trắng chưa?** Ljung–Box xét giả thuyết không tự tương quan đến độ trễ được chọn, có trừ bậc mô hình. [Kết quả huấn luyện](results/qmv1/forecast/ljung_box.csv) có p dưới 0,05 ở 480/480 phép cho từng họ. Tín hiệu còn cấu trúc tuyến tính trong phần dư một bước. Nhiều kiểm định dùng chung dữ liệu, cỡ mẫu lớn dễ phát hiện tương quan nhỏ. Không thể suy ra mạng sâu sẽ thắng. Sai số dự báo nhiều bước còn có thể tự tương quan vì các khoảng dự báo chồng lấn.

**Đánh giá.** MAE là trung bình độ lớn sai số. RMSE là căn của trung bình bình phương sai số, nhạy với lỗi lớn. Từng người, seed và khoảng dự báo đều so trên cùng mốc. Tính cải thiện bằng 100 × (1 − RMSE mô hình / RMSE giữ giá trị cuối), để trống nếu mẫu số bằng 0, rồi mới lấy trung bình. Điều này có thể khác khi lấy tỷ số của hai điểm trung bình.

- AR giảm RMSE trung bình người so với giữ giá trị cuối ở cả ba khoảng, lần lượt 5,31%, 8,25% và 14,51%. Kết quả ủng hộ giả thuyết về AR.
- LSTM sáu kênh có RMSE 0,48136 ± 0,00279, 0,61863 ± 0,00251 và 0,74830 ± 0,00291 m/s². Đây là trung bình và độ lệch chuẩn mẫu giữa ba seed sau khi trung bình đều theo người. Không gộp dự đoán thành tổ hợp. Ở 1 giây, mức giảm so với một kênh là 0,01855 m/s², tốt hơn ở 14/15 [cặp người và seed](results/qmv1/lessons/paired_seeds.csv). Có thêm tham số nên chưa tách hoàn toàn tác động riêng của con quay.
- Ở đích 1 giây, Persistence có RMSE 2,3130 trong vùng phanh và 0,8197 ở nền. Bốn trong năm người theo chiều này, D4 ngược lại. LSTM sáu kênh có 2,0740 trên 3.454 mốc phanh so với 0,6368 trên 69.777 mốc nền. Nhãn tại đích chỉ mở khi phân tích lỗi. Theo kịch bản, LSTM sáu kênh đạt 0,8450 lúc lái gấp và 0,4414 ở cơ sở trên năm người. Nhóm áp suất lốp có 0,6799 trên ba người. Không thể quy chênh lệch này cho riêng áp suất.

**Tự kiểm tra.** AR có thể thắng LSTM không? Có. Ở 0,5 giây gộp mọi mốc, AR đạt 0,52153 và LSTM sáu kênh 0,56025. Ở 1 giây tương ứng là 0,68412 và 0,69216. Riêng D2 chiếm 193.664/470.180 mốc ở 0,5 giây và AR dự báo tốt hơn cho D2 (0,6199 so với 0,7257). Chuyển sang trung bình người cho mỗi người cùng trọng số. Đừng đổi thước đo chính sau khi thấy thứ hạng. Lệnh kiểm độc lập là `.\.venv\Scripts\python.exe -X utf8 -m src.fc_verify --run-dir results/qmv1`.

## 7. Một lần phanh từ tệp gốc đến màn hình

**Mốc đang xét.** Lượt 1 huấn luyện D3–D5, xác thực D2, kiểm thử D1. Mở [thông tin lần phanh](results/qmv1/lessons/braking.json) ở `20240730_Aggressive_ami_db_2_46680`. Trong `data.zip`, thư mục `data/original_data/2024-07-30/Aggressive Driving/ami_db_2/` chứa `acc_46680_SMC.csv` và `gyr_46680_SMC.csv`. Gốc phiên theo tệp là 10:00:59. Tại t = 246,7 giây, mẫu nguồn mới nhất ở 246,697987 giây. X thô +0,156250 và X sau lọc −2,288511 m/s² khác dấu vì bộ lọc vẫn mang ảnh hưởng phần trước. Đọc [50 mẫu](results/qmv1/lessons/braking_window.csv) để xem X đã xuống −4,272440 ở 246,5 giây sau lọc.

**Có nhận ra phanh không?** RF dùng 20 mốc từ 244,8 đến 246,7, điểm lớp phanh 0,510623, ngưỡng 0 và yêu cầu một lần ở lượt này. [Thông báo đầu tiên](results/qmv1/lessons/braking_recognition.csv) ở 246,7. Sau khi kết thúc mới biết khoảng tham chiếu [245,9 đến 247,5) và dự đoán [246,7 đến 248,5). Phần giao là 247,5 − 246,7 = 0,8 giây. Hợp là 248,5 − 245,9 = 2,6 giây. IoU 0,30769 vừa vượt 0,3. Trễ 246,7 − 245,9 = 0,8 giây. Không thể kết luận đây là phát hiện sớm.

**Dự báo chính xác đến đâu?** LSTM sáu kênh seed 42 dùng 50 mốc từ 241,8 đến 246,7. [Dữ liệu từng đích](results/qmv1/lessons/braking_forecasts.csv) dưới đây có đơn vị m/s².

| Đích (giây) | Dự báo | Quan sát | Lỗi tuyệt đối | Lỗi khi giữ giá trị cuối |
|---|---:|---:|---:|---:|
| 247,2 | −2,577276 | −1,414777 | 1,162499 | 0,873734 |
| 247,7 | −1,870961 | −0,095140 | 1,775821 | 2,193371 |
| 248,7 | −0,990091 | −1,290490 | 0,300399 | 0,998021 |

Ở 1 giây, tính tay |−1,870961 − (−0,095140)| = 1,775821. [Phép tính trên màn hình](website/evidence/qmv1/doi-chieu-phanh.png) dùng các số đã làm tròn đến 7 chữ số. Các bảng tổng hợp dùng độ chính xác gốc. Lần này giữ giá trị cuối tốt hơn ở 0,5 giây. Một ví dụ riêng không xác định thứ hạng.

**Hai thất bại.** Cũng trong chuyến đó, lần phanh [150,4 đến 153,2) chỉ được RF báo trong [151,3 đến 151,7). Hai quyết định đúng tạo khoảng 0,4 giây, IoU 0,4/2,8 = 0,1429. Kết quả chấm có một lần bỏ sót và một báo sai. Cơ chế đã xác minh là khoảng dự đoán quá ngắn. Chưa đủ bằng chứng gán nguyên nhân cho cảm biến hay người gán nhãn.

Ở D2, phiên 46767, LSTM sáu kênh seed 42 dự báo từ 877,2 đến 877,7 giây là −0,52136 trong khi quan sát +13,97573, lỗi 14,49709 m/s². Phiên này chỉ chiếm 5,31% mốc D2 nhưng đóng góp 42,57% tổng bình phương sai số của D2 ở cấu hình đó. Với AR, tỷ lệ tương ứng là 10,33%. [Bảng lỗi theo phiên](results/qmv1/forecast/qa/session_errors.csv) và [ảnh minh họa](website/evidence/qmv1/du-bao-sai.png) cho thấy ảnh hưởng của giá trị lớn. Không có nhãn thao tác ở đây. Không suy đoán va chạm, gờ giảm tốc hay hỏng máy. Giữ toàn bộ trong đánh giá.

**Tự kiểm tra.** Ở 246,7 giây đã được xem sai số tại 247,7 giây chưa? Chưa. Mô phỏng chỉ hiện đáp án sau khi đồng hồ đã đến đích. Khi tua lùi, ẩn đáp án trở lại. Chế độ toàn chuyến dùng cho phân tích hồi cứu. Xem [kiểm thử giao diện](website/tests/offline.spec.ts) và [kết quả](website/evidence/qmv1/playwright.log).

## 8. Tự phản biện trước khi bảo vệ

**Có dùng tương lai hay nhãn tự động không?** Sáu kênh duy nhất xuất phát từ SMC. Dữ liệu đã xử lý chỉ dùng cho đối chiếu và phân nhóm. Mọi phép học, kể cả chuẩn hóa, đều tách theo lượt. [Kiểm thử tích hợp](tests/test_project.py) tính lại bộ chuẩn hóa bằng ba người huấn luyện. Các ngưỡng và mô hình được khóa trước khi mở điểm kiểm thử. Tập kiểm thử nay đã được xem, không dùng lại để tối ưu hoặc đổi giả thuyết.

**Đã kiểm tra khả năng dùng trên xe khác chưa?** Chưa. Cả năm người cùng xe và vị trí điện thoại có thể chi phối hướng trục, trọng lực và rung. D2 có 115/226 sự kiện trong khi D4 có 11. Phân bố người, ngày và kịch bản không đồng đều. Tách người giúp kiểm tra chuyển sang người khác trong phạm vi dữ liệu này. Để kiểm chứng suy rộng cần dữ liệu người và xe mới cũng như ghi chú độc lập theo thời gian.

**Tự kiểm tra.** Có 12.680.460 dự đoán thì có bấy nhiêu quan sát độc lập không? Không. Đây là tổng hàng trên ba khoảng và chín cấu hình mô hình cùng seed, nhiều hàng chia sẻ lịch sử và đích. Số người là năm. Các so sánh ở đây mang tính mô tả. Chạy `.\.venv\Scripts\python.exe -X utf8 -m pytest -q` rồi đối chiếu [dự báo](results/qmv1/forecast/qa.json), [nhận dạng](results/qmv1/recognition/verification/checks.json) và [giao diện](results/qmv1/website_verification.json).
