# Kế hoạch V2.2 · Trình bày và giải thích chuỗi thời gian lái xe

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

Bản đề xuất ngày 16/12/2026 cho phần mềm nghiên cứu chạy tại máy. Người dùng chính là sinh viên trình bày và người nghe lần đầu tiếp xúc với kết quả. Mục tiêu là đọc đúng một biểu đồ ngay trên máy chiếu và giải thích được phép tính khi giảng viên hỏi sâu.

[Mở bản mẫu ngoại tuyến](LUYEN_TRINH_BAY.html) · [Kịch bản nói và phản biện](KICH_BAN_BAO_VE.md) · [Phiếu thử với người xem](THU_DOC_BIEU_DO.md) · [Từ điển 40 mục](sources/terms.vi.json)

## 1. Việc đã làm và phạm vi tiếp theo

Đã dựng sổ tay độc lập gồm 5 cảnh từ dữ liệu thật, có hướng dẫn đọc, gợi ý nói, tra thuật ngữ và bốn lộ trình. Có thể mở trực tiếp tệp HTML trên Chrome hoặc Edge khi mất mạng. Chọn **Lộ trình** để rút ngắn bài, dùng phím ← → để đi từng cảnh. Không có đồng hồ tự chuyển. Gợi ý nói mở ngay trên màn hình đang chiếu, nên dùng để tập trước.

**Phần tiếp theo là tích hợp và thử với người nghe.** Sổ tay chỉ dùng các ví dụ đã chọn. Website V2.1 hiện vẫn là nơi khám phá đầy đủ 80 chuyến. Giữ nguyên dự án cũ, các tệp đóng gói hiện có, mô hình, cách chia người và ngưỡng đã khóa. Bản mới cần có nguồn riêng cho giao diện, lưu riêng bằng chứng và gói chạy ngoại tuyến.

Ưu tiên theo thứ tự rủi ro. Sửa mọi trường hợp có thể khiến người trình bày đọc nhầm mốc, mô hình hoặc mẫu số trước. Sau đó mới thu gọn bố cục và thêm lớp diễn giải. Chưa có bằng chứng rằng thêm mô hình sẽ giúp người nghe hiểu kết quả.

## 2. Những chỗ dễ bị hỏi khi bảo vệ

| Vấn đề thấy ở V2.1 | Thay đổi trong V2.2 | Dấu hiệu hoàn thành |
|---|---|---|
| [Phát lại](../../website/evidence/qm21/replay-1366.png) đặt dự báo −1,8710 cạnh sai số 2,7889 của lần phát trước | Gom theo cùng lần phát. Mỗi hàng có lúc phát, lúc đích, dự báo, số đo, sai số. Hàng chưa tới đích ghi “Đang chờ” | [Mở kết quả 04:07,7](evidence/01-dich.png) thấy sai số đúng 1,7758 m/s². Tua về 04:06,7 thì đáp án biến mất |
| [So sánh](../../website/evidence/qm21/compare-1440.png) có hai cách tổng hợp | Hai lựa chọn bằng tiếng Việt, nêu rõ mỗi người hay mỗi mốc có trọng số bằng nhau | Chuyển cách tính thì [thứ hạng đổi](evidence/02-gop.png), số mốc và khoảng dự báo vẫn giữ nguyên |
| [Nhận dạng](../../website/evidence/qm21/recognition-1440.png) dùng nhiều chỉ số khác cấp | Tách câu hỏi “Mỗi cửa sổ có đúng không?” khỏi “Cả lần phanh có được phát hiện không?” | Học viên giải thích được vì sao RF đúng 88,0% cửa sổ gộp mà chỉ ghép đúng 45/226 sự kiện |
| [Thí nghiệm](../../website/evidence/qm21/lab-detection-1440.png) dễ gây chú ý vào F1 | Đặt số ghép đúng sát số lần báo nhầm và thời lượng được chấm | Cùng màn hình thấy ET-hold tìm 119/226, báo nhầm 297 lần trên 133,665 phút |
| [Tổng quan](../../website/evidence/qm21/overview-1366.png) đặt giờ tín hiệu cạnh số sự kiện | Tách nhánh dự báo và nhận dạng. Ghi rõ 12 chuyến có nhãn đều thuộc kịch bản lái gấp | Không gán 68 chuyến thiếu nhãn thành lái bình thường |
| [Mã điều hướng](../../website/src/main.tsx) chuyển ET hoặc ET-hold về RF khi tới Nhận dạng | Bỏ đổi ngầm. Duy trì mô hình nếu có dữ liệu, nếu thiếu thì thông báo và đề nghị mở đúng trang | Từ Phát lại ET-hold sang Nhận dạng rồi quay lại vẫn thấy đúng tên, người, chuyến và mốc |

## 3. Dẫn người nghe từ một chuyến tới kết luận

**Điểm vào.** Trang đầu nêu hai câu hỏi nghiên cứu bằng ngôn ngữ thông thường. Dưới đó là **Bắt đầu trình bày** và **Tự khám phá**. Khi trình bày, thu gọn thanh điều hướng tám trang. Mỗi cảnh chỉ có một hình hoặc bảng chính, một câu hỏi, một phần hướng dẫn đọc, một kết luận có điều kiện. Chọn “Xem bằng chứng” mở đúng dữ liệu chi tiết và có đường về cảnh cũ.

| Thời lượng tùy chọn | Thứ tự | Khi bị rút giờ |
|---|---|---|
| 90 giây | Phạm vi → 2 → 4 → kết luận | Nêu cách tính RMSE và số báo nhầm |
| 3 phút | Phạm vi → 1 → 2 → 3 → 4 → kết luận | Bỏ ví dụ ghép đoạn nếu đã giải thích bằng lời |
| 5 phút | Cả 5 cảnh | Mở đủ hai ví dụ và một hạn chế đo được |
| 8 phút | Cả 5 cảnh và ba phần phản biện | Trình bày cách chia tài xế, đối chứng cùng ngưỡng và nhãn tại đích |

Đây là các mốc luyện tập. Khi chưa biết thời lượng, bắt đầu từ bài 3 phút rồi mở sâu theo câu hỏi. Không tự cuộn hay tự phát. Trong bản tích hợp cần có nút **Đến kết luận** ở mọi cảnh và cho phép quay về chỗ bị ngắt.

### Cảnh 1 · Đọc đúng một dự báo

[Trước khi biết kết quả](evidence/01-1366.png) · [Sau một giây](evidence/01-dich.png)

1. Giới thiệu tín hiệu. Đường liền là gia tốc X đã lọc của điện thoại, trục ngang là thời gian trong chuyến, trục dọc là m/s². Một điểm âm chưa đủ để kết luận xe phanh.
2. Ở D1, chuyến 46680, lấy 50 mẫu gần nhất trong cùng đoạn liên tục ở 10 Hz. Đặt vạch tại 04:06,7 và một hình thoi tại 04:07,7. LSTM sáu kênh, seed 42, dự báo −1,8709608 m/s². Chưa vẽ số đo ở đích.
3. Bấm **Xem thực tế** để đồng hồ tiến một giây. Số đo tại đích bằng −0,0951399. Lấy độ lớn hiệu được 1,7758209 m/s² theo dữ liệu xuất web. Tính bằng dữ liệu đủ độ chính xác trước khi làm tròn.
4. Nhắc rằng đây là sai số của một dự báo. Tại lúc phát đang phanh, tại đích là nền. Không dùng ví dụ này để minh họa nhóm “đích đang phanh” ở cảnh 5.

### Cảnh 2 · Từ một sai số đến nhiều dự báo

[Trung bình theo người](evidence/02-1366.png) · [Gộp mốc](evidence/02-gop.png) · [Bảng đối chiếu](../../results/qmv1/forecast/summary.csv)

Thanh ngắn hơn nghĩa là sai số nhỏ hơn. Nêu cách tính RMSE bằng lời trước khi mở công thức. Ở 1 giây, với mỗi người có trọng số bằng nhau, LSTM sáu kênh đạt 0,6186, AR đạt 0,6433 và giữ nguyên đạt 0,7020 m/s². Khi gộp 469.780 mốc, AR đạt 0,6841, thấp hơn 0,6922 m/s² của LSTM. D2 đóng góp 193.519 mốc. LSTM lấy trung bình điểm ba seed, cùng các mốc kiểm thử.

Câu chốt phù hợp là “Cả hai đều giảm RMSE so với giữ nguyên sau một giây. Mô hình đứng đầu phụ thuộc vào cách tính.” Không gọi 0,6186 là 61,86% hay suy diễn khác biệt có ý nghĩa thống kê.

### Cảnh 3 · Tại sao báo phanh vẫn bị tính bỏ sót?

[Ba khoảng trên cùng trục](evidence/03-1366.png) · [Kết quả RF](../../results/qmv1/recognition/events.csv) · [Kết quả ET-hold](../../results/qm21/recognition/events.csv)

Chuyển sang **một sự kiện khác** của cùng chuyến. Hai vạch đứt đánh dấu 150,4–153,2 giây. RF báo 151,3–151,7. Phần giao dài 0,4 giây, phần hợp dài 2,8 giây, IoU đạt 14,3%. Đoạn thật không được ghép và đoạn dự báo cũng không được ghép. ET-hold kéo dài đến 153,9 giây, đạt 1,9 / 3,5 = 54,3%, qua ngưỡng 30% nhưng trễ 0,9 giây. Chỉ ghép một lần giữa các đoạn đủ điều kiện cùng chuyến và cùng lớp.

Bản tích hợp nên cho bật phần giao và phần hợp để minh họa phép chia. Các mốc kết thúc thật chỉ hiện trong chế độ xem lại hoặc khi đã đến hạn. Tránh dùng kết quả ghép cuối chuyến làm nhãn dự đoán trực tuyến.

### Cảnh 4 · Một mô hình tìm thêm bao nhiêu sự kiện và báo nhầm bao nhiêu?

[Bảng rút gọn](evidence/04-1366.png) · [Chỉ số theo người](../../results/qm21/recognition/metrics.csv) · [Thử cùng ngưỡng](../../results/qm21/shared_validation.csv)

Đọc ET-hold theo hai mẫu số. Trong 226 sự kiện thật có 119 lần tìm được, tức Recall 52,65%. Trong 416 lần báo có 119 lần ghép đúng, tức Precision 28,61%. Đây là hai tỷ lệ gộp. Macro-F1 0,4270 được tính theo từng lớp trong mỗi người rồi lấy trung bình người. Không thể tái tạo điểm đó chỉ từ hai tỷ lệ gộp.

Đặt ET-hold cạnh ET để thấy 16 lần phát hiện thêm và 159 báo nhầm ít đi. Đặt cạnh RF để thấy thêm 74 lần phát hiện và thêm 128 báo nhầm. Ngưỡng của ET và ET-hold khác nhau ở 4/5 lượt. Đối chiếu riêng cùng ngưỡng trên tập xác thực khi giải thích vai trò của việc duy trì trạng thái.

### Cảnh 5 · Khi nào dải dự báo kém hữu ích?

[Độ phủ 1 giây](evidence/05-1366.png) · [Theo nhãn tại đích](../../results/qm21/bands/by_label.csv)

Mức 90% là mục tiêu hiệu chỉnh dựa trên sai số tuyệt đối ở người xác thực. Trên LSTM sáu kênh seed 42, số đo nằm trong dải tại 418.594/469.780 mốc, đạt 89,10%. Riêng đích có nhãn phanh chỉ có 1.627/3.454 mốc, đạt 47,10%. Có 390.016 mốc chưa biết nhãn hành vi trong tổng số mốc. Tránh nhầm 3.454 mốc với 3.454 lần phanh hoặc diễn giải độ phủ thành độ chính xác nhận dạng.

## 4. Cải thiện tám trang và hệ thống thuật ngữ

| Trang | Mặc định người nghe nhìn thấy | Mở sâu khi được hỏi |
|---|---|---|
| Tổng quan | Hai câu hỏi, hai phạm vi dữ liệu, một ví dụ có thể phát lại | 81 phiên nguồn → 80 phiên hợp lệ → 12 phiên có nhãn. Giải thích 12,9 giờ công bố và 13,18 giờ tính từ dữ liệu đã xử lý vẫn chênh nhau |
| Khám phá dữ liệu | Một tín hiệu gia tốc X, khoảng đang xem, mã chuyến ngắn và đơn vị | So trước và sau lọc, sáu kênh, khoảng mất mẫu, tác động của trọng lực. Dùng màu xám có chữ cho vùng chưa rõ nhãn |
| Phân tích chuỗi | Câu hỏi “Số đo hiện tại giống các số đo gần đây đến mức nào?” và đồ thị tự tương quan | Nối 1 bước trễ với 0,1 giây. Cho xem trung bình trượt, ACF/PACF, ADF/KPSS, phổ, tương quan chéo, điểm thay đổi theo từng câu hỏi. Ghi lượt học, đoạn phân tích và ảnh hưởng của lọc |
| Phát lại | Một lần phát và đúng mốc đích, có nút chậm, dừng, lùi, mở kết quả | Chọn chuyến, mô hình, seed, khoảng 0,5/1/2 giây, tốc độ, nhảy sự kiện. Chuyển rõ giữa mô phỏng tuần tự và xem lại |
| Dự báo | Đơn vị, số đo, dự báo, sai số tại cùng đích | Đường sai số, dải thực nghiệm, bảng mốc, cách ghép lúc phát và lúc đích. Dải chỉ hiện đúng mô hình và seed có kết quả |
| So sánh | Giữ nguyên, AR, LSTM sáu kênh, cùng khoảng và cùng cách gộp | ARIMA, LSTM một kênh, tách người, kịch bản, seed và MAE. Hiện số người thực có trong mỗi nhóm, kể cả nhóm áp suất lốp chỉ có ba người |
| Nhận dạng | Ghép đoạn, đúng, bỏ sót và báo nhầm, bộ chọn mô hình nhất quán | Ma trận có nhãn hàng thật, cột dự đoán. Bấm một ô mở số đếm, công thức và ví dụ đúng bộ lọc. Lớp nền chỉ tham gia chấm cửa sổ |
| Thí nghiệm | So sánh ET với ET-hold và độ phủ lúc phanh, kèm nhãn “Thăm dò” | Độ nhạy khi đổi ngưỡng ghép, đối chứng cùng ngưỡng trên xác thực, ví dụ thất bại và phạm vi khái quát |

**Cách dùng từ.** Viết tên dễ hiểu trước chữ viết tắt, chẳng hạn “Độ trùng thời gian (IoU)”. Mỗi chỉ số có ba mức đọc. Mức đầu là câu ngắn ngay cạnh hình, nêu đơn vị và chiều tốt hơn nếu có. Bấm hoặc nhấn Enter mở cách tính và ví dụ. Mức cuối dẫn tới dòng dữ liệu, công thức và trường hợp dễ hiểu sai. Không bắt buộc rê chuột. Tìm được cả “bao nham” và “báo nhầm”. Các ví dụ cố định phải ghi rõ chuyến minh họa, không khoác lên chúng bộ lọc đang chọn.

**Bố cục trình chiếu.** Giữ Manrope cục bộ và màu chủ đạo của dự án. Tiêu đề 30–44 px, nội dung 16–20 px, số chính 30–38 px, nhãn trục hướng tới 16 px trên máy chiếu. Cảnh cốt lõi vừa khung 1024×768 và 1366×768 ở mức phóng 100%. Màn nhỏ chuyển thành một cột. Dùng đường liền và chấm tròn cho số đo, hình thoi cho dự báo đơn, nét đứt cho đường dự báo nhiều mốc. Đơn vị ngay trên hình. Cột so sánh xuất phát từ 0. Phím bấm cao ít nhất 44 px, tương phản chữ thường tối thiểu 4,5:1, tiêu điểm rõ, có bảng thay thế hình và hỗ trợ giảm chuyển động. Không thu nhỏ toàn bộ giao diện để ép vừa máy chiếu.

## 5. Thiết kế triển khai

- **Trạng thái.** Trong [main.tsx](../../website/src/main.tsx) tách chế độ trình bày và khám phá. Lưu cảnh, chế độ, mã lần chạy, chuyến, đoạn, mốc hiện tại, bộ nhận dạng, mô hình dự báo, seed, khoảng và cách gộp. Khôi phục khi trở về từ bằng chứng. Đường dẫn hỏng hoặc thiếu mô hình phải có thông báo, không tự đổi sang dữ liệu khác.
- **Dữ liệu.** Nối [data.ts](../../website/src/data.ts) và [experiment.ts](../../website/src/experiment.ts) bằng khóa nguồn và mô hình. Bổ sung ma trận và điểm theo lớp ET/ET-hold từ [ma trận](../../results/qm21/recognition/confusion.csv) và [bảng lớp](../../results/qm21/recognition/metrics_per_class.csv). Nếu chỉ có bản qmv1, giữ nguyên các tính năng V2 và ẩn lựa chọn chưa có. Không chép số của cảnh mẫu vào các trang có bộ lọc.
- **Trục thời gian.** Dùng số bước nguyên 10 Hz. Khóa mỗi dự báo bằng chuyến, đoạn, mốc phát, khoảng, mô hình và seed. Chỉ so khi mốc đích trùng mốc phát cộng số bước và nằm cùng đoạn. Không nối qua chỗ mất mẫu. Khi lùi thời gian phải xóa số đo, sai số và nhãn tương lai khỏi hình, bảng, chú giải, gợi ý nói và văn bản hỗ trợ đọc màn hình.
- **Thành phần dùng lại.** Trong [chart.tsx](../../website/src/chart.tsx) và [ui.tsx](../../website/src/ui.tsx) dùng chung tiêu đề câu hỏi, đơn vị, chú giải, giải nghĩa và liên kết bằng chứng. [replay.tsx](../../website/src/replay.tsx) quản lý đồng hồ. [results.tsx](../../website/src/results.tsx) và [lab.tsx](../../website/src/lab.tsx) dùng chung hàm định dạng và phát biểu theo bộ lọc. Nếu không có mẫu, ghi “Chưa đủ dữ liệu” và lý do. Không hiển thị 0 thay cho giá trị thiếu.
- **Vận hành.** Chỉ phục vụ trên 127.0.0.1. Không thêm API ngoài, bản đồ mạng hoặc CDN. Trang trình bày không cần suy luận trực tiếp. Dùng bản xuất đã kiểm chứng. Tạm dừng khi mở hộp thoại, trả tiêu điểm khi đóng. Không chiếm phím mũi tên của thanh kéo hay ô nhập.

## 6. Thứ tự và thời gian dự kiến

Ước tính 3 ngày cho luồng trình bày tích hợp tối thiểu, 4–5 ngày cho cả tám trang nếu các phép đối chiếu đạt và có người thử. Có thể hoàn tất sớm khi đạt tiêu chí. Ngày 6–7 trong khung ban đầu chỉ dùng xử lý lỗi. Đây là ước tính khối lượng từ lúc bắt đầu đợt tích hợp, chưa ấn định ngày bảo vệ.

| Mốc | Việc chính | Việc có thể chạy song song | Điều kiện chuyển bước |
|---|---|---|---|
| Nửa đầu ngày 1 | Khóa phạm vi 5 cảnh, xác nhận bảng nguồn và cách tính. Ghi nhận người thử đọc V2.1 | Viết kiểm thử tái hiện lỗi chọn ET-hold và nhầm mốc | Có ví dụ sai tái hiện được và đáp án đối chiếu riêng |
| Nửa sau ngày 1 | Sửa chọn mô hình, tách thời điểm và trạng thái chờ | Dựng khung trình chiếu, bộ thuật ngữ, hình và bàn phím | Tua lùi không lộ đáp án. Đổi trang không mất lựa chọn |
| Ngày 2 | Tích hợp cảnh 1–3 với dữ liệu, liên kết bằng chứng và khôi phục vị trí | Nối bảng nhận dạng bổ sung, mẫu số và bộ lọc | Khớp hai ví dụ, đảo hạng RMSE đúng, cùng ngưỡng IoU |
| Ngày 3 | Tích hợp cảnh 4–5, chọn thời lượng, vào thẳng kết luận | Chạy kiểm thử ngoại tuyến, rà màn chiếu và điện thoại | Có thể đi hết bài 90 giây hoặc 5 phút ngay cả khi mất mạng |
| Ngày 4 | Áp dụng cách đọc và giải nghĩa vào tám trang | Thử với người nghe, ghi nhận lỗi diễn giải | Ưu tiên sửa nhầm khái niệm trước lỗi thẩm mỹ |
| Ngày 5 | Sửa theo kết quả, chạy lại toàn bộ, giải nén thử gói mới | Tập bảo vệ, lưu ảnh và biên bản so sánh | Đạt kiểm thử khoa học, giao diện và mức hiểu. Thiếu phản hồi người thật thì ghi rõ chưa xác nhận |
| Ngày 6–7 nếu cần | Chỉ sửa lỗi chặn trình bày, dữ liệu hoặc tái lập | Giữ bản 2.1 và sổ tay làm phương án dự phòng | Không thay mô hình để giải quyết lỗi giao diện |

## 7. Điều kiện nghiệm thu bản tích hợp

- [ ] Tính lại từ tệp dự đoán, đúng mốc và đúng đơn vị. Kiểm thử riêng hai cách tính RMSE, F1 cửa sổ/sự kiện, F1 trung bình người/gộp, 226 sự kiện, 133,665 phút và độ phủ theo nhãn đích.
- [ ] Tua lùi qua đích, đi qua khoảng mất mẫu, đổi chuyến khi dữ liệu đang tải, chuyển mô hình, đổi bộ lọc rồi quay lại. Không còn số cũ, nhãn giả, kết luận sai phạm vi hoặc tác vụ tự chạy lại.
- [ ] Khôi phục sau khi tải lại trang. Chạy được khi thiếu mô-đun thí nghiệm. Chọn cửa sổ không đủ lịch sử phải có lý do. Chuyến thiếu nhãn vẫn xem dự báo.
- [ ] Duy trì các phép thử cũ đã ghi ở [STATUS.md](../../STATUS.md), gồm 80 bài pytest và 7 nhóm Playwright của V2.1. Thêm kiểm thử mới, dựng bản phát hành từ mã sạch, chặn mạng ngoài, giải nén thử trong thư mục mới và đối chiếu mã băm. Không ghi đè hai ZIP cũ.
- [ ] Chạy các lộ trình trên 1024×768, 1366×768 và 1440×900, kiểm tra 820, 768, 390 và 320 px, dùng bàn phím, kiểm tra phóng to và độ tương phản thực tế trên máy chiếu.
- [ ] Hoàn tất [bài thử đọc biểu đồ](THU_DOC_BIEU_DO.md) với người xem mới. Đánh giá riêng khả năng trình bày của người thực hiện. Không suy ra mức hiểu từ số kiểm thử phần mềm.
- [ ] Ghi rõ chỉ 5 tài xế cùng một xe, 12 chuyến có nhãn tập trung ở lái gấp, V2.1 thăm dò trên các lượt đã biết. Chưa có cơ sở dùng để cảnh báo thực tế.

## 8. Hướng nghiên cứu sau khi bài trình bày ổn định

Mục tiêu tăng độ đa dạng người, xe và tình huống. Chỉ tăng số cửa sổ chồng lấn sẽ không trả lời được câu hỏi mô hình có dùng được trên xe mới hay không.

1. **Ưu tiên ngay trong dữ liệu hiện có.** Cho xem thất bại theo người và lớp, thêm đối chiếu ngưỡng IoU 0,1 / 0,3 / 0,5 từ [bảng độ nhạy](../../results/qm21/sensitivity.csv). Giữ 0,3 là quy tắc chính đã công bố. Không chọn ngưỡng có điểm kiểm thử cao nhất.
2. **Đợt độc lập cho dự báo.** Khảo sát [IO-VNBD](https://github.com/onyekpeu/IO-VNBD) như ứng viên. Kiểm tra quyền sử dụng, cảm biến điện thoại, hướng trục, trọng lực, tần số, đơn vị và khoảng mất mẫu. Chỉ đánh giá chuyển giao khi xác định được đích tương đương. Định trước cách áp dụng các mô hình đã khóa, tiêu chuẩn hóa từ tập học gốc và so giữ nguyên trên cùng mốc. Nếu khác cách đo, báo cáo riêng.
3. **Đợt độc lập cho sự kiện.** Khảo sát [driverBehaviorDataset](https://github.com/jair-jr/driverBehaviorDataset). Đối chiếu định nghĩa phanh, tăng tốc, vào cua, mốc bắt đầu/kết thúc và độ bao phủ chú thích. Nếu chỉ có đoạn sự kiện thì không tính báo nhầm mỗi giờ trên phần chưa được gán nhãn.
4. **Quy tắc quyết định.** Viết giao thức trước khi xem điểm, tách tập phát triển khỏi kiểm chứng, báo cả thất bại và dữ liệu bị loại. Chưa cộng thêm giờ hay nhãn của hai nguồn này vào Q-Motion. Chưa tải thêm dữ liệu trong đợt lập kế hoạch.

## 9. Tái tạo bản mẫu đã có

Chỉ cần tệp HTML để trình chiếu. Để dựng lại, từ thư mục gốc Driving Behavior V2 đã có dữ liệu web, kết quả qmv1 và qm21, môi trường Python và các thư viện website đã cài, chạy hai lệnh sau trong PowerShell.

```powershell
.\.venv\Scripts\python.exe -X utf8 planning\v2.2\sources\build.py
node planning\v2.2\sources\check.cjs
```

[Trình dựng](sources/build.py) đối chiếu dự báo gốc trong Parquet với dữ liệu web và tính lại số đếm sự kiện từ CSV. [Bài thử trình duyệt](sources/check.cjs) kiểm tra tệp mở trực tiếp ngoại tuyến. [Nhật ký lần chạy](evidence/playwright.log) và [ảnh](evidence/) chỉ áp dụng cho sổ tay, không thay thế nghiệm thu website tích hợp.
