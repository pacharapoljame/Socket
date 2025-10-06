import socket
import threading

players = {}
client_list = []
lock = threading.Lock()  # สำหรับจัดการหลาย thread


def handle_client(conn, addr):
    name = None
    try:
        while True:
            data = conn.recv(1024).decode().strip()  # **** รอรับข้อความจาก client ****
            if not data:  # **** ถ้า client ปิดการเชื่อมต่อ จะหยุด loop ****
                break

            if data.startswith("HELLO:"):  # **** รับชื่อผู้เล่นจาก client ****
                name = data.split(":")[1]
                with lock:
                    players[name] = 0
                conn.send(
                    f"WELCOME:{name}".encode()
                )  # **** ส่งข้อความต้อนรับกลับไปที่ client ****
                print(f"[SERVER] {name} connected from {addr}")

            elif data.startswith("SCORE:") and name:  # **** รับคะแนนจาก client ****
                score = int(data.split(":")[1])
                with lock:
                    players[name] = score
                print(f"[{name}] score = {score}")
                try:
                    conn.send(
                        f"SCORE_UPDATE:{score}".encode()
                    )  # **** ส่งยืนยันการอัพเดตคะแนนกลับไปที่ client ****
                except:
                    pass

            elif (
                data.startswith("GAME_OVER:") and name
            ):  # **** รับแจ้งว่าเกมจบจาก client ****
                final_score = int(data.split(":")[1])
                with lock:
                    players[name] = final_score
                print(f"[GAME OVER] {name} finished with {final_score}")
                try:
                    conn.send(
                        f"FINAL_SCORE:{final_score}".encode()
                    )  # **** ส่งคะแนนสุดท้ายกลับไปที่ client ****
                except:
                    pass
                send_rank_to_all()
                break

    except Exception as e:
        print(f"[ERROR] {addr}: {e}")
    # **** ปิด connection ของ client ****
    finally:
        with lock:
            if conn in client_list:
                client_list.remove(conn)
        conn.close()  # **** ปิด socket ของ client คนนี้ ****


def send_rank_to_all():
    with lock:
        rank_text = "\n".join(
            [f"{n}: {s}" for n, s in sorted(players.items(), key=lambda x: -x[1])]
        )
        for client in client_list[:]:
            # **** ใช้ป้องกัน client ปิด connection แล้ว crash ****
            try:
                client.send(f"RANK:{rank_text}".encode())
            except:
                client_list.remove(
                    client
                )  # **** ลบ client ที่ไม่สามารถส่งข้อมูลได้ออกจาก list ****


# **** สร้าง socket และรัน server ****
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
# **** ผูก socket กับ IP และ port ที่จะรอ client เชื่อมต่อ ****
server.bind(("localhost", 21632))
# **** ตั้งค่า queue สำหรับ client ที่รอ connect (สูงสุด 5 คน) ****
server.listen(5)
print("[SERVER] Waiting for connections...")

# **** รอรับ client และสร้าง thread ใหม่สำหรับแต่ละ client ****
while True:
    conn, addr = server.accept()
    with lock:
        client_list.append(conn)
    threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
