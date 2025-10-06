import pygame, sys, socket, random, threading

WIDTH, HEIGHT = 600, 400
pygame.init()
win = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Client")
font = pygame.font.SysFont("Arial", 24)

# **** สร้าง socket และเชื่อมต่อไปที่ server ****
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # **** สร้าง TCP socket ****
client.connect(("localhost", 21632))  # **** เชื่อมต่อไปยัง server ที่ localhost:21632 ****


# ตั้งชื่อผู้เล่น
player_name = input("Enter your player name: ").strip()
if not player_name:
    player_name = f"Player{random.randint(1000,9999)}"

try:  # **** ส่งชื่อผู้เล่นไปที่ server และ server จะตอบกลับ "WELCOME:ชื่อผู้เล่น" ****
    client.send(f"HELLO:{player_name}".encode())
except:
    print("ไม่สามารถเชื่อมต่อกับ server ได้")
    pygame.quit()
    sys.exit()


# **** รับข้อความจาก server (thread แยก) ****
def receive_server_messages():
    while True:
        try:
            msg = client.recv(4096).decode()  # **** รอรับข้อมูลจาก server ****
            if not msg:
                break
            print(f"[Server] {msg}")  # **** พิมพ์ข้อความจาก server ลง terminal ****
        except:
            break


threading.Thread(
    target=receive_server_messages, daemon=True
).start()  # **** ใช้ thread แยกการรับข้อมูล เพราะ pygame loop ต้องทำงานพร้อมกัน daemon=True → thread จะปิดตัวเองเมื่อ main program ปิด ****

# ----- Snake game -----
snake = [
    (WIDTH // 2, HEIGHT // 2),
    (WIDTH // 2 - 20, HEIGHT // 2),
    (WIDTH // 2 - 40, HEIGHT // 2),
]
snake_dir = (0, 0)
food = (random.randrange(0, WIDTH, 20), random.randrange(0, HEIGHT, 20))
score = 0
clock = pygame.time.Clock()
started = False
running = True
rank_text = ""

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                snake_dir = (0, -20)
                started = True
            elif event.key == pygame.K_DOWN:
                snake_dir = (0, 20)
                started = True
            elif event.key == pygame.K_LEFT:
                snake_dir = (-20, 0)
                started = True
            elif event.key == pygame.K_RIGHT:
                snake_dir = (20, 0)
                started = True

    if not started:
        win.fill((0, 0, 0))
        text = font.render("Press any arrow key to start", True, (255, 255, 255))
        win.blit(text, (WIDTH // 2 - 150, HEIGHT // 2))
        pygame.display.update()
        clock.tick(10)
        continue

    if snake_dir != (0, 0):
        new_head = (snake[0][0] + snake_dir[0], snake[0][1] + snake_dir[1])
        snake.insert(0, new_head)
        if new_head == food:
            score += 1
            food = (random.randrange(0, WIDTH, 20), random.randrange(0, HEIGHT, 20))

            # **** ส่งคะแนนไปที่ server ****
            try:
                client.send(f"SCORE:{score}".encode())
            except:
                pass
        else:
            snake.pop()

    if (
        snake[0][0] < 0
        or snake[0][0] >= WIDTH
        or snake[0][1] < 0
        or snake[0][1] >= HEIGHT
        or (len(snake) > 1 and len(snake) != len(set(snake)))
    ):
        try:
            client.send(
                f"GAME_OVER:{score}".encode()
            )  # **** ส่งไปแจ้งที่ server ว่าเกมจบพร้อมคะแนนล่าสุด ****
        except:
            pass
        text = font.render("GAME OVER", True, (255, 0, 0))
        win.blit(text, (WIDTH // 2 - 60, HEIGHT // 2))
        pygame.display.update()
        pygame.time.wait(2000)
        break

    win.fill((0, 0, 0))
    for pos in snake:
        pygame.draw.rect(win, (0, 255, 0), (*pos, 20, 20))
    pygame.draw.rect(win, (255, 0, 0), (*food, 20, 20))
    score_text = font.render(f"Score: {score}", True, (255, 255, 255))
    win.blit(score_text, (10, 10))

    pygame.display.update()
    clock.tick(7)

pygame.quit()

# **** ปิดการเชื่อมต่อกับ server ****
try:
    client.close()
except:
    pass
sys.exit()
