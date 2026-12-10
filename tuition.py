import pika
import json

connection = pika.BlockingConnection(
    pika.ConnectionParameters("localhost")
)
channel = connection.channel()

channel.exchange_declare(
    exchange="registration",
    exchange_type="fanout",
    durable=True
)

channel.queue_declare(
    queue="tuition_queue",
    durable=True
)

channel.queue_bind(
    exchange="registration",
    queue="tuition_queue"
)

PRICE = 500000
tuition = {}
processed_ids = set()

def callback(ch, method, properties, body):
    message = json.loads(body)

    message_id = message["message_id"]
    student = message["student_id"]
    credits = message["credits"]

    # Kiểm tra thông báo trùng
    if message_id in processed_ids:
        print("Thông báo trùng, bỏ qua.")

        ch.basic_ack(
            delivery_tag=method.delivery_tag
        )
        return

    # Tính học phí
    if student not in tuition:
        tuition[student] = 0

    tuition[student] += credits * PRICE

    # Lưu mã thông báo đã xử lý
    processed_ids.add(message_id)

    print(f"Sinh viên: {student}")
    print(f"Số tín chỉ: {credits}")
    print(f"Tổng học phí: {tuition[student]:,} VND")

    ch.basic_ack(
        delivery_tag=method.delivery_tag
    )

channel.basic_consume(
    queue="tuition_queue",
    on_message_callback=callback
)

print("Tuition Service đang chờ thông báo...")

channel.start_consuming()