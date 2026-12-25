# Dữ liệu Q-Motion V1

Kho này đã có [80 chuyến đã xử lý](../results/qmv1/data/) và [danh sách sự kiện](../results/qmv1/audit/events.csv). Chỉ cần tải dữ liệu gốc khi muốn xử lý lại từ đầu.

## Tải bảng tổng hợp

Trong [bản phát hành v2.4.0](https://github.com/khoa140512citydlo/driving-behavior-vku/releases/tag/v2.4.0), tải `QMotion_V1_80_chuyen_10Hz.zip` rồi mở `Du_lieu_10Hz.csv`. Tệp hướng dẫn trong gói giải thích các cột, nhãn và cách đối chiếu với từng chuyến.

## Khôi phục dữ liệu gốc

1. Tải cả 10 phần từ `data.zip.001` đến `data.zip.010` ở [mục Assets](https://github.com/khoa140512citydlo/driving-behavior-vku/releases/tag/v2.4.0). Giữ nguyên tên và đặt cùng thư mục `data/raw/` trong kho. Tạo thư mục `raw` nếu chưa có.
2. Đứng ở thư mục gốc của kho, chạy `python data/join_raw.py` với Python 3.11. Cần thêm khoảng 5,1 GB trống để ghép tệp.
3. Chương trình kiểm tra SHA-256 của từng phần và của tệp hoàn chỉnh trước khi lưu `data/raw/data.zip`. Tệp này giữ nguyên dữ liệu gốc từ Mendeley.

Nếu đã có `data.zip` từ [Mendeley Data](https://data.mendeley.com/datasets/p5376m6xfc/1), đặt trực tiếp vào `data/raw/`. Chạy cùng lệnh để kiểm tra tệp.

Mariana Fernandes và cộng sự, *Q-Motion: A Multi-Sensor Micro-EV Dataset for Urban Mobility*, phiên bản 1, DOI [10.17632/p5376m6xfc.1](https://doi.org/10.17632/p5376m6xfc.1). Dữ liệu được cấp phép [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Nhóm đã đồng bộ, lọc, lấy mẫu lại tín hiệu điện thoại ở 10 Hz và chuẩn hóa nhãn. [Thông tin ghi công](../GIAY_PHEP.txt).
