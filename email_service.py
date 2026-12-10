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
    queue="email_queue",
    durable=True
)

channel.queue_bind(
    exchange="registration",
    queue="email_queue"
)

def callback(ch, method, properties, body):
    message = json.loads(body)

    student = message["student_id"]
    course = message["course_id"]

    print(f"Đã gửi email cho SV {student}")
    print(f"Đăng ký thành công môn {course}")

    ch.basic_ack(
        delivery_tag=method.delivery_tag
    )

channel.basic_consume(
    queue="email_queue",
    on_message_callback=callback
)

print("Email Service đang chờ thông báo...")

channel.start_consuming()