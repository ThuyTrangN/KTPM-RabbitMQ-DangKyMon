import pika
import json
import uuid

connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host="localhost",
        heartbeat=0,
        blocked_connection_timeout=300
    )
)

channel = connection.channel()

channel.exchange_declare(
    exchange="registration",
    exchange_type="fanout",
    durable=True
)

history = []

def send_message(message):
    channel.basic_publish(
        exchange="registration",
        routing_key="",
        body=json.dumps(message),
        properties=pika.BasicProperties(
            delivery_mode=2
        )
    )
    print("Đã gửi thông báo:", message)

while True:
    print("\n===== ĐĂNG KÝ MÔN =====")
    print("1. Đăng ký môn mới")
    print("2. Gửi lại thông báo cũ")
    print("0. Thoát")

    choice = input("Lựa chọn: ")

    if choice == "1":
        message = {
            "message_id": str(uuid.uuid4()),
            "student_id": input("Mã sinh viên: "),
            "course_id": input("Mã môn học: "),
            "credits": int(input("Số tín chỉ: "))
        }

        history.append(message)
        send_message(message)

    elif choice == "2":
        if not history:
            print("Chưa có thông báo cũ.")
            continue

        for i, message in enumerate(history):
            print(i + 1, message)

        index = int(input("Chọn thông báo: ")) - 1

        if 0 <= index < len(history):
            send_message(history[index])
        else:
            print("Lựa chọn không hợp lệ.")

    elif choice == "0":
        break

connection.close()