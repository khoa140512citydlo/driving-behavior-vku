# Website trình diễn Driving Behavior V2.4

Nhấp đúp **MO_TRINH_BAY.cmd** trong thư mục dự án hoặc chạy `python -I serve24.py --open` từ thư mục website. [Bài 5 phút](http://127.0.0.1:8774/#story) đi từ cảm biến trên điện thoại đến nhận dạng, dự báo và giới hạn của kết quả. Dùng ← và → để chuyển bước. [Kịch bản](../HUONG_DAN_BAO_VE_V24.md) ghi cách thao tác và lời gợi ý.

Trên bản đầy đủ, **Xem chi tiết** mở dữ liệu tương ứng và **Nghiên cứu** mở [trang tổng quan](http://127.0.0.1:8774/#overview). Bấm **Về bài trình bày** để tiếp tục ở đúng bước. **Mục lục** có thêm bài 3 phút. [Bản HTML](../TRINH_BAY_V24.html) hoạt động độc lập, chứa 7 màn và các ví dụ tương tác. Lời dẫn nằm trong kịch bản riêng.

Nút [So sánh mô hình](http://127.0.0.1:8774/#models) ở đầu bài trình bày và trong thanh điều hướng nghiên cứu mở trang tổng hợp. Bản HTML cũng hỗ trợ đường dẫn `#models`. Ở **Biểu đồ** và **Bảng số liệu**, phím ← và → đổi khoảng dự báo. **Cách đọc** giải thích Macro-F1, RMSE và cách ghép một sự kiện. Mũi tên trên cùng bên trái đưa người xem trở về vị trí trước đó.

## Bản dự phòng V2.3

Nhấp đúp **MO_DU_AN.cmd** trong thư mục dự án hoặc chạy `python -I serve23.py --open` từ thư mục website. [Bài nói 3 phút](http://127.0.0.1:8773/#brief) có 5 màn, hướng dẫn nói và liên kết tới dữ liệu từng màn. [Thí nghiệm V2.3](http://127.0.0.1:8773/#study) so sánh GRU với 5 cấu hình cũ và đối chiếu 3 phương án nhận dạng. Các tệp trong `public/data/v23` bổ sung cho dữ liệu gốc. Đọc [kịch bản](../HUONG_DAN_BAO_VE_V23.md) và [quy trình](../PROTOCOL_23.md).

## Bản dự phòng V2.2

Bản dựng trong `dist` đọc danh mục và phiên đang chọn từ `public/data`. Tệp của mỗi phiên phải có cùng `run_id` với danh mục. Với lần chạy đầy đủ `qmv1`, ứng dụng còn kiểm tra `lab.json` của `qm21` và `v22.json` do `src/v22.py` xuất. Tệp bổ sung lưu đoạn tín hiệu, ma trận, ví dụ ET và ET-hold cùng các số đã đối chiếu của năm cảnh. Khi thiếu tệp hoặc dữ liệu không tương thích, ứng dụng ẩn phần thí nghiệm và giữ bảy màn hình gốc.

## Mở bản V2.2 có sẵn

Chạy bằng PowerShell từ thư mục V2.

```powershell
.\start_website.ps1
```

Mở [trang cục bộ](http://127.0.0.1:8772/). Khi cổng đã được dùng, chạy `.\start_website.ps1 -Port 8773` và mở cổng tương ứng. Nhấn Ctrl+C để dừng. Bước này chỉ cần Python và các tệp đã xuất, không tải gói thư viện, phông chữ hay dữ liệu từ Internet.

## Chế độ trình bày

Mở [năm cảnh](http://127.0.0.1:8772/#present) và chọn **Lộ trình**. Phím ← và → chuyển cảnh, Esc đóng hộp thoại. **Thuật ngữ** tra được 40 mục có dấu hoặc không dấu. **Xem bằng chứng** mở đúng cấu hình minh họa. Dùng **Về bài trình bày** để trở lại cảnh đang nói. Xem [kịch bản và câu hỏi phản biện](../HUONG_DAN_BAO_VE_V22.md).

## Tự khám phá

1. Tại **Tổng quan**, đối chiếu số phiên, số giờ có tín hiệu và thời lượng có nhãn. Mở danh sách loại trừ. Bấm **Phát lại chuyến đi** để xem ví dụ phanh nếu lần chạy có ví dụ.
2. Trong **Phát lại**, xem đồng hồ và vạch dọc. Đường xanh là gia tốc X đã quan sát. Đường cam là dự báo được đặt tại đích. Ở chế độ tuần tự, bảng bên dưới chỉ hiện đáp án khi đồng hồ đã đến đích. Chọn **Xem thực tế** để đối chiếu cùng một lần phát, hoặc chọn **Ghim mốc hiện tại** khi đang phát. Dùng phím mũi tên trên thanh tua để di chuyển từng 0,1 giây. **Xem lại toàn chuyến** là chế độ xem lại, có thể thấy các quan sát sau vạch dọc.
3. Trong **Nhận dạng**, chọn mô hình và tài xế rồi mở ô có số liệu ở ma trận. So sánh nhận dạng tại một cửa sổ với kết quả ghép toàn sự kiện. Vùng chưa gán nhãn vẫn có thể có dự đoán nhưng không chấm.
4. Trong **Dự báo**, chuyển bộ dự báo, seed và khoảng dự báo. Mỗi hàng sai số có thể mở trực tiếp ở chế độ phát lại. Mục cuối trang dẫn tới trường hợp sai số lớn khi có dữ liệu.
5. Trong **So sánh dự báo**, xem hai cách tính RMSE, thay đổi cách nhóm và phạm vi. Trung bình theo tài xế cho mỗi người cùng trọng số. Với LSTM, điểm từng seed được tính riêng trước khi lấy trung bình và độ lệch chuẩn mẫu.
6. Trong **Khám phá dữ liệu**, chọn kênh và vùng thời gian. Đường gốc là mẫu đo gần nhất tại mỗi mốc hiển thị 10 Hz. Trong **Phân tích chuỗi**, mỗi lựa chọn chỉ thuộc một đoạn huấn luyện của lượt đã ghi.

## Thí nghiệm V2.1

Từ **Tổng quan**, mở **Thí nghiệm V2.1** hoặc truy cập [màn hình thí nghiệm](http://127.0.0.1:8772/#lab). Các thử nghiệm này được thực hiện sau khi xem điểm kiểm thử của `qmv1`, nên kết quả mang tính thăm dò.

* Trong **Nhận dạng**, xem Macro-F1 trung bình theo tài xế cùng tỷ lệ báo nhầm mỗi giờ. Chọn ET-hold và đổi **Đối chứng** sang ET. Ở phần đối chiếu từng sự kiện, tình huống tăng tốc của D1 lúc 08:22,3 được ET-hold ghép đúng nhưng trễ 5,2 giây. Bấm **Phát lại với ET-hold** để kiểm tra các quyết định mỗi 0,2 giây. Mốc kết thúc trên biểu đồ ghép nằm ngoài đoạn sự kiện.
* Trong **Dải dự báo**, chọn tài xế, chuyến và khoảng dự báo. Dải của LSTM 6 kênh, seed 42, lấy dự báo điểm cộng trừ phân vị 90% của sai số tuyệt đối trên tài xế xác thực. Kéo thanh tua để xem dự báo và quan sát tại cùng thời điểm đích. So sánh độ phủ khi phanh và ở vùng nền. Mục tiêu 90% không bảo đảm độ phủ trên chuyến mới. Trong **Dự báo**, có thể bật **Dải 90%** cho cùng mô hình và seed.

## Dựng lại và kiểm thử V2.4

Khi dựng, `node comparisonData.mjs` kiểm tra các lượt chạy rồi tạo `src/comparisonSnapshot.json` từ bốn bảng trong `public/data` gồm `index.json`, `lab.json`, `v23/gru/index.json` và `v23/study.json`. Cả hai bản dùng cùng số liệu. Kiểm thử `tests/comparison24.spec.ts` đối chiếu lại với điểm từng tài xế và kiểm tra cách trang hiển thị ở tám kích thước.

Lần cài đầu có thể cần Internet. Từ thư mục website, dùng phiên bản Node đã kiểm tra 26.13.1, npm 11.20.0, Python 3.11 và Chrome hoặc Edge đã có trên máy.

```powershell
npm.cmd ci --no-audit --no-fund
npm.cmd run build
npm.cmd test
```

Bản dựng nằm trong `dist24`. Lệnh build cũng chạy `standalone24.mjs` để tạo `TRINH_BAY_V24.html` ở thư mục dự án. Nếu lệnh `python` chưa có trong PATH, dùng `..\.venv\Scripts\python.exe check24.py` sau khi dựng giao diện. Mỗi lượt Playwright dùng máy chủ cục bộ tạm và lưu ảnh vào `evidence/v24/<id>/`.

Nếu cần tạo lại các ví dụ từ kết quả gốc, chạy `python -m src.story24` ở thư mục dự án trước khi dựng giao diện. Để đóng gói và kiểm tra bản giải nén, dùng các lệnh dưới đây ở thư mục dự án có sẵn dữ liệu và ZIP V2.3.

```powershell
python -m src.package24 build
python -m src.package24 verify
python website\check24.py --bundle
```

## Dữ liệu và giới hạn

Mariana Fernandes và cộng sự, [Q-Motion V1](https://data.mendeley.com/datasets/p5376m6xfc/1), DOI 10.17632/p5376m6xfc.1, CC BY-NC 4.0. Phần mềm hiển thị bản ghi điện thoại đã xử lý và kết quả mô hình tính trước. Kịch bản Pressure là thay đổi áp suất lốp. Kịch bản chỉ dùng để phân tích. Các phiên của năm tài xế đều trên cùng một xe. Dự báo trục X điện thoại gồm ảnh hưởng trọng lực. Kết quả chưa cho phép suy rộng sang xe khác hoặc khả năng dự báo tai nạn.
