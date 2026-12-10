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
    queue="statistics_queue",
    durable=True
)

channel.queue_bind(
    exchange="registration",
    queue="statistics_queue"
)

statistics = {}

def callback(ch, method, properties, body):
    message = json.loads(body)

    course = message["course_id"]
    student = message["student_id"]

    if course not in statistics:
        statistics[course] = set()

    statistics[course].add(student)

    print(f"Mã môn: {course}")
    print(f"Sĩ số: {len(statistics[course])}")

    ch.basic_ack(
        delivery_tag=method.delivery_tag
    )

channel.basic_consume(
    queue="statistics_queue",
    on_message_callback=callback
)

print("Thống kê đang chờ thông báo...")

channel.start_consuming()