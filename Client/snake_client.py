import pygame
import sys
import socket
import random
import threading

# ตั้งค่าเริ่มต้น
WIDTH, HEIGHT = 600, 400
GRID_SIZE = 20
SNAKE_SPEED = 7

pygame.init()
win = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Client")
font = pygame.font.SysFont("Arial", 24)

# **** สร้าง socket และเชื่อมต่อไปที่ server ****
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # **** สร้าง TCP socket ****
client.connect(("localhost", 21632))  # **** เชื่อมต่อไปยัง server ที่ localhost:21632 ****

# ตั้งชื่อผู้เล่น
player_name = (
    input("Enter your player name: ").strip() or f"Player{random.randint(1000,9999)}"
)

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


def send_to_server(message):
    try:
        client.send(message.encode())
    except:
        pass


def random_food_position():
    return (
        random.randrange(0, WIDTH, GRID_SIZE),
        random.randrange(0, HEIGHT, GRID_SIZE),
    )


def is_collision(snake):
    head = snake[0]
    return (
        head[0] < 0
        or head[0] >= WIDTH
        or head[1] < 0
        or head[1] >= HEIGHT
        or len(snake) != len(set(snake))
    )


def draw_game(snake, food, score):
    win.fill((0, 0, 0))
    for pos in snake:
        pygame.draw.rect(win, (0, 255, 0), (*pos, GRID_SIZE, GRID_SIZE))
    pygame.draw.rect(win, (255, 0, 0), (*food, GRID_SIZE, GRID_SIZE))
    score_text = font.render(f"Score: {score}", True, (255, 255, 255))
    win.blit(score_text, (10, 10))
    pygame.display.update()


def show_start_screen():
    win.fill((0, 0, 0))
    text = font.render("Press any arrow key to start", True, (255, 255, 255))
    win.blit(text, (WIDTH // 2 - 150, HEIGHT // 2))
    pygame.display.update()


def show_game_over(score):
    text = font.render("GAME OVER", True, (255, 0, 0))
    win.blit(text, (WIDTH // 2 - 60, HEIGHT // 2))
    pygame.display.update()
    pygame.time.wait(2000)


# เริ่มเกม Snake
snake = [
    (WIDTH // 2, HEIGHT // 2),
    (WIDTH // 2 - GRID_SIZE, HEIGHT // 2),
    (WIDTH // 2 - GRID_SIZE * 2, HEIGHT // 2),
]
snake_dir = (0, 0)
food = random_food_position()
score = 0
clock = pygame.time.Clock()
started = False
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            break
        elif event.type == pygame.KEYDOWN:
            key_map = {
                pygame.K_UP: (0, -GRID_SIZE),
                pygame.K_DOWN: (0, GRID_SIZE),
                pygame.K_LEFT: (-GRID_SIZE, 0),
                pygame.K_RIGHT: (GRID_SIZE, 0),
            }
            if event.key in key_map:
                snake_dir = key_map[event.key]
                started = True

    if not started:
        show_start_screen()
        clock.tick(10)
        continue

    if snake_dir != (0, 0):
        new_head = (snake[0][0] + snake_dir[0], snake[0][1] + snake_dir[1])
        snake.insert(0, new_head)

        if new_head == food:
            score += 1
            food = random_food_position()
            send_to_server(f"SCORE:{score}")  # **** ส่งคะแนนไปที่ server ****
        else:
            snake.pop()

    if is_collision(snake):
        send_to_server(
            f"GAME_OVER:{score}"
        )  # **** ส่งไปแจ้งที่ server ว่าเกมจบพร้อมคะแนนล่าสุด ****
        show_game_over(score)
        break

    draw_game(snake, food, score)
    clock.tick(SNAKE_SPEED)

pygame.quit()

# **** ปิดการเชื่อมต่อกับ server ****
try:
    client.close()
except:
    pass
sys.exit()
