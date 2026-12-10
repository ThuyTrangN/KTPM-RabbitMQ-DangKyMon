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
    queue="schedule_queue",
    durable=True
)

channel.queue_bind(
    exchange="registration",
    queue="schedule_queue"
)

schedule = {}

def callback(ch, method, properties, body):
    message = json.loads(body)

    student = message["student_id"]
    course = message["course_id"]

    if student not in schedule:
        schedule[student] = []

    schedule[student].append(course)

    print(f"Sinh viên: {student}")
    print("Danh sách môn đã đăng ký:")

    for subject in schedule[student]:
        print("-", subject)

    ch.basic_ack(
        delivery_tag=method.delivery_tag
    )

channel.basic_consume(
    queue="schedule_queue",
    on_message_callback=callback
)

print("Schedule Service đang chờ thông báo...")

channel.start_consuming()