# KTPM – Thông báo đăng ký môn bằng RabbitMQ

Bài thực hành minh họa kiến trúc hướng sự kiện bằng Python và RabbitMQ: Đăng ký phát thông báo; Email, Học phí và Thời khóa biểu xử lý độc lập. Thống kê là dịch vụ mở rộng cho câu 4.

## Kiến trúc

```mermaid
flowchart LR
    R[registration.py] --> X[registration · fanout]
    X --> E[email_queue] --> ES[email_service.py]
    X --> T[tuition_queue] --> TS[tuition.py]
    X --> S[schedule_queue] --> SS[schedule.py]
    X --> C[statistics_queue] --> CS[statistics_service.py]
```

Mỗi thông báo JSON gồm `message_id` (UUID), `student_id`, `course_id`, `credits`. Khi gửi lại, chương trình giữ nguyên `message_id`.

## Chạy chương trình

Cần Python 3 và RabbitMQ chạy trên localhost, cổng AMQP 5672. Có thể chạy RabbitMQ bằng Docker:

```sh
docker run -d --name ktpm-rabbitmq -p 127.0.0.1:5672:5672 -p 127.0.0.1:15672:15672 rabbitmq:4-management
python -m pip install -r requirements.txt
```

Trang quản trị: http://localhost:15672 (tài khoản mặc định cho môi trường thực hành: `guest` / `guest`). Nếu đã có RabbitMQ đang chạy, dùng phiên đó.

Mở các terminal riêng, chạy consumer trước để tạo queue và binding:

```sh
python email_service.py
python tuition.py
python schedule.py
# Tùy chọn cho câu 4:
python statistics_service.py
```

Sau đó mở terminal khác chạy `python registration.py`. Chọn `1` để đăng ký môn mới, `2` để gửi lại thông báo trong lịch sử của phiên chạy, `0` để thoát. Email chỉ mô phỏng bằng dòng in ra màn hình. Học phí dùng đơn giá 500.000 VND/tín chỉ.

## Câu 1 – Ba dịch vụ có đều nhận thông báo không?

Có, khi mỗi dịch vụ có một queue riêng đã bind vào exchange `registration` kiểu `fanout` trước lúc gửi. Exchange chuyển một bản sao tới từng queue; các dịch vụ không tranh nhau cùng một bản tin. Minh chứng: SV001 đăng ký INT2204, 3 tín chỉ; Email báo đăng ký thành công, Học phí in 1.500.000 VND, Thời khóa biểu thêm INT2204.

![Đăng ký INT2204](cau-1-01-dang-ky-mon.png)
![Email nhận thông báo](cau-1-02-email-nhan-thong-bao.png)
![Học phí nhận thông báo](cau-1-03-hoc-phi-1500000.png)
![Thời khóa biểu nhận thông báo](cau-1-04-thoi-khoa-bieu.png)

## Câu 2 – Cả ba chương trình đọc cùng một queue

Khi cùng consume `shared_queue`, chúng trở thành các consumer cạnh tranh: một lần giao bản tin được gửi tới một consumer, không phải cả ba. RabbitMQ thường phân phối luân phiên khi điều kiện consumer tương đương; không đảm bảo mỗi chương trình nhận số lượng bằng nhau. Trong ảnh, Email nhận INT1003 và INT1006, Học phí xử lý các bản tin 2 và 3 tín chỉ, còn Thời khóa biểu nhận INT1001 và môn `4` của SV004. Mã môn `4` là dữ liệu nhập thử xuất hiện trong ảnh. Muốn cả ba xử lý mọi sự kiện, dùng lại ba queue riêng như code hiện tại.

Các ảnh dưới là thí nghiệm dùng chung queue trước đó; code đang nộp là cấu hình queue riêng. Có thể tái hiện bằng bản sao ba consumer: đổi tên queue ở cả khai báo, binding và consume thành `shared_queue`, giữ callback từng dịch vụ, rồi chạy đồng thời và phát nhiều thông báo. Không dùng queue nghiệp vụ cho thí nghiệm này.

![Phát các thông báo thử nghiệm, phần 1](cau-2-01-phat-thong-bao.png)
![Phát các thông báo thử nghiệm, phần 2](cau-2-02-phat-thong-bao-tiep.png)
![Email nhận một phần](cau-2-03-email-nhan-mot-phan.png)
![Học phí nhận một phần](cau-2-04-hoc-phi-nhan-mot-phan.png)
![Thời khóa biểu nhận một phần](cau-2-05-thoi-khoa-bieu-nhan-mot-phan.png)

## Câu 3 – Tắt Học phí, đăng ký 5 môn rồi bật lại

Có, trong thí nghiệm queue `tuition_queue` đã tồn tại và bind từ trước, nên khi tắt consumer, RabbitMQ vẫn giữ 5 bản tin chưa xử lý. Ảnh quản trị cho thấy Ready = 5; bật lại Học phí xử lý đủ 5 bản tin với số tín chỉ 3, 2, 3, 4, 3, tổng 15 tín chỉ × 500.000 = 7.500.000 VND cho SV002; queue sau đó về 0.

Nếu bị mất, cần tạo và bind queue trước khi publish, dùng queue/exchange durable, bản tin persistent (`delivery_mode=2`) và ACK thủ công sau xử lý. Code hiện có các thiết lập này. Durable exchange không tự lưu bản tin khi chưa có queue phù hợp. Để tăng độ tin cậy khi publish cần bổ sung publisher confirms và xử lý retry; các thiết lập hiện tại không bảo đảm tuyệt đối trước mọi sự cố. Bài này minh chứng việc dừng consumer, chưa chứng minh broker khởi động lại.

![Học phí dừng, có 5 bản tin chờ](cau-3-01-queue-cho-5-thong-bao.png)
![Queue Học phí đã xử lý hết](cau-3-02-queue-da-xu-ly-het.png)
![Học phí xử lý đủ 5 thông báo](cau-3-03-nhan-du-5-tong-7500000.png)

## Câu 4 – Thêm Thống kê có phải sửa Đăng ký không?

Không cần sửa `registration.py` nếu vẫn dùng cùng cấu trúc thông báo. Chỉ thêm `statistics_service.py`, khai báo `statistics_queue` và bind vào exchange `registration`. Dịch vụ dùng tập hợp mã sinh viên theo môn để đếm sĩ số; ảnh cho thấy INT2204 tăng từ 1 lên 2 rồi 3 sinh viên và queue Thống kê xuất hiện. Queue mới chỉ nhận sự kiện sau khi binding được tạo; muốn thống kê lịch sử phải có nguồn lưu trữ/phát lại riêng.

![Thống kê sĩ số INT2204](cau-4-01-thong-ke-si-so.png)
![Queue Thống kê được thêm độc lập](cau-4-02-them-statistics-queue.png)

## Câu 5 – Gửi một thông báo hai lần

Bản chưa chống trùng cộng học phí hai lần: SV100 đăng ký 3 tín chỉ có tổng từ 1.500.000 lên 3.000.000 VND sau khi gửi lại cùng `message_id`. Cách sửa trong `tuition.py`: kiểm tra `message_id` trong `processed_ids`; nếu đã xử lý thì ACK và bỏ qua, nếu chưa thì cộng học phí, lưu ID rồi ACK. Ảnh sau sửa cho thấy SV1001 có tổng 1.500.000 VND và dòng “Thông báo trùng, bỏ qua.”

![Gửi lại thông báo trước khi sửa](cau-5-01-gui-lai-truoc-khi-sua.png)
![Lỗi học phí bị cộng hai lần](cau-5-02-loi-cong-hoc-phi-hai-lan.png)
![Gửi lại cùng ID sau khi sửa](cau-5-03-gui-lai-sau-khi-sua.png)
![Đã bỏ qua thông báo trùng](cau-5-04-bo-qua-thong-bao-trung.png)

## Giới hạn của bản thực hành

- Code được lấy từ bài làm gốc; ảnh thể hiện nhiều thời điểm thử nghiệm, gồm cả phiên bản trước khi sửa.
- `processed_ids`, tổng học phí, thời khóa biểu, thống kê và lịch sử gửi lại đều nằm trong RAM, mất khi chương trình khởi động lại. Chống trùng hiện chỉ có hiệu lực trong cùng phiên Học phí. Trong ứng dụng thực tế cần lưu ID và thay đổi nghiệp vụ trong một giao dịch cơ sở dữ liệu, với ràng buộc duy nhất cho ID.
- Email và Thời khóa biểu chưa chống xử lý trùng. Thống kê dùng set để không đếm lặp cùng sinh viên trong một môn ở cùng phiên chạy.
- Chưa có validation đầu vào đầy đủ, tự kết nối lại hay cơ chế xử lý bản tin lỗi. Đây là chương trình minh họa bài học.
- Các ảnh là ảnh chụp do người làm cung cấp, đã đổi tên để phân nhóm theo câu hỏi; không phải ảnh được tạo ra từ lần kiểm tra mới.

## Tệp trong repo

| Tệp | Vai trò |
| --- | --- |
| `registration.py` | Phát sự kiện đăng ký và gửi lại thông báo |
| `email_service.py` | Mô phỏng gửi email |
| `tuition.py` | Cộng học phí và chống trùng theo ID trong RAM |
| `schedule.py` | Thêm môn vào danh sách của sinh viên |
| `statistics_service.py` | Thống kê sĩ số từng môn |
| `cau-*.png` | 18 ảnh minh chứng, tên theo câu hỏi |



