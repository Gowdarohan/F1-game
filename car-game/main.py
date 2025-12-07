import pygame
import time
import math
from random import randint

# Utility functions
def scale_image(img, factor):
    size = round(img.get_width() * factor), round(img.get_height() * factor)
    return pygame.transform.scale(img, size)

def blit_rotate_center(screen, image, top_left, angle):
    rotated_image = pygame.transform.rotate(image, angle)
    new_rect = rotated_image.get_rect(center=image.get_rect(topleft=top_left).center)
    screen.blit(rotated_image, new_rect.topleft)

# Initialize Pygame
try:
    pygame.init()
except Exception as e:
    print(f"Error initializing Pygame: {e}")
    exit()

# Screen setup
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("F1 Racing")
clock = pygame.time.Clock()

# Load images
try:
    GRASS = scale_image(pygame.image.load("grass.jpg"), 2.5)
    TRACK = scale_image(pygame.image.load("track.png"), 0.9)
    TRACK_BORDER = scale_image(pygame.image.load("track-border.png"), 0.9)
    TRACK_BORDER_MASK = pygame.mask.from_surface(TRACK_BORDER)
    FINISH = scale_image(pygame.image.load("finish.png"), 0.9)
    FINISH_MASK = pygame.mask.from_surface(FINISH)
    RED_CAR = scale_image(pygame.image.load("red-car.png"), 0.47)
    GREEN_CAR = scale_image(pygame.image.load("green-car.png"), 0.47)
    f1img = pygame.image.load("f1img.png")
    f1img = pygame.transform.scale(f1img, (160, 160))
    f1img_rect = f1img.get_rect(center=(WIDTH/2, 200))
    icon = pygame.image.load("f1.png")
    pygame.display.set_icon(icon)
except pygame.error as e:
    print(f"Error loading image: {e}")
    pygame.quit()
    exit()

FINISH_POSITION = (130, 250)
FPS = 60
PATH = [(175, 119), (110, 70), (56, 133), (70, 481), (318, 731), (404, 680), (418, 521), (507, 475), (600, 551), (613, 715), (736, 713),
        (734, 399), (611, 357), (409, 343), (433, 257), (697, 258), (738, 123), (581, 71), (303, 78), (275, 377), (176, 388), (178, 260)]

# Font setup
try:
    text_font = pygame.font.SysFont("arial", 50)
    text_continue_font = pygame.font.SysFont("arial", 18)
except Exception as e:
    print(f"Error loading font: {e}")
    pygame.quit()
    exit()

# Game variables
game_active = False
start_time = 0
score = 0
player_won = False
blink_speed = 350
show_text = True
last_blink_time = pygame.time.get_ticks()

def display_score():
    current_time = int(pygame.time.get_ticks() / 1000) - start_time
    score_surf = text_font.render(f"Score: {current_time}", True, (65, 135, 255))
    score_rect = score_surf.get_rect(center=(WIDTH/2, 50))
    screen.blit(score_surf, score_rect)
    return current_time

def show_start_page():
    screen.fill((94, 129, 162))
    text_surface = text_font.render("F1 Racing", True, (255, 0, 0))
    screen.blit(text_surface, (WIDTH/2 - text_surface.get_width()/2, 100))
    screen.blit(f1img, f1img_rect)
    if show_text:
        text_press = text_continue_font.render("press 'SPACE BAR' to start", True, (0, 0, 0))
        text_rect = text_press.get_rect(center=(WIDTH/2, 350))
        screen.blit(text_press, text_rect)

def show_game_over():
    screen.fill((94, 129, 162))
    screen.blit(f1img, f1img_rect)
    score_message = text_continue_font.render(f"Your Score: {score}", True, (0, 0, 0))
    score_rect = score_message.get_rect(center=(WIDTH/2, 300))
    screen.blit(score_message, score_rect)
    text_surface = text_font.render("F1 Racing", True, (255, 0, 0))
    screen.blit(text_surface, (WIDTH/2 - text_surface.get_width()/2, 100))
    if not player_won:
        lose_message = text_font.render("You Lose", True, (255, 0, 0))
        lose_rect = lose_message.get_rect(center=(WIDTH/2, 330))
        screen.blit(lose_message, lose_rect)
    if show_text:
        text_press = text_continue_font.render("press 'SPACE BAR' to start", True, (0, 0, 0))
        text_rect = text_press.get_rect(center=(WIDTH/2, 360))
        screen.blit(text_press, text_rect)

class AbstractCar:
    def __init__(self, max_vel, rotation_vel):
        self.img = self.IMG
        self.max_vel = max_vel
        self.vel = 0
        self.rotation_vel = rotation_vel
        self.angle = 0
        self.x, self.y = self.START_POS
        self.acceleration = 0.1

    def rotate(self, left=False, right=False):
        if left:
            self.angle += self.rotation_vel
        elif right:
            self.angle -= self.rotation_vel

    def draw(self, win, game):
        adjusted_pos = game.apply_camera((self.x, self.y))
        blit_rotate_center(win, self.img, adjusted_pos, self.angle)

    def move_forward(self):
        self.vel = min(self.vel + self.acceleration, self.max_vel)
        self.move()

    def move_backward(self):
        self.vel = max(self.vel - self.acceleration, -self.max_vel/2)
        self.move()

    def move(self):
        radians = math.radians(self.angle)
        vertical = math.cos(radians) * self.vel
        horizontal = math.sin(radians) * self.vel
        self.y -= vertical
        self.x -= horizontal

    def collide(self, mask, x=0, y=0):
        car_mask = pygame.mask.from_surface(self.img)
        offset = (int(self.x - x), int(self.y - y))
        poi = mask.overlap(car_mask, offset)
        return poi

    def reset(self):
        self.x, self.y = self.START_POS
        self.angle = 0
        self.vel = 0

class Game:
    def __init__(self, smoothness=0.1):
        self.camera_x = 0
        self.camera_y = 0
        self.smoothness = smoothness

    def update(self, target, target1):
        target_x = target.x - WIDTH / 2
        target_y = target.y - HEIGHT / 2
        self.camera_x += (target_x - self.camera_x) * self.smoothness
        self.camera_y += (target_y - self.camera_y) * self.smoothness
        max_x = max(0, TRACK.get_width() - WIDTH)
        max_y = max(0, TRACK.get_height() - HEIGHT)
        self.camera_x = max(0, min(self.camera_x, max_x))
        self.camera_y = max(0, min(self.camera_y, max_y))

    def apply_camera(self, position):
        return (position[0] - int(self.camera_x), position[1] - int(self.camera_y))

    def reset(self):
        self.camera_x = 0
        self.camera_y = 0

class PlayerCar(AbstractCar):
    IMG = RED_CAR
    START_POS = (180, 200)

    def reduce_speed(self):
        self.vel = max(self.vel - self.acceleration / 2, 0)
        self.move()

    def bounce(self):
        self.vel = -self.vel / 2
        self.move()

class ComputerCar(AbstractCar):
    IMG = GREEN_CAR
    START_POS = (150, 200)

    def __init__(self, max_vel, rotation_vel, path=[]):
        super().__init__(max_vel, rotation_vel)
        self.path = path
        self.current_point = 0
        self.vel = max_vel

    def draw_points(self, win, game):
        for point in self.path:
            adjusted_point = game.apply_camera(point)
            pygame.draw.circle(win, (255, 0, 0), adjusted_point, 5)

    def draw(self, win, game):
        super().draw(win, game)

    def calculate_angle(self):
        target_x, target_y = self.path[self.current_point]
        x_diff = target_x - self.x
        y_diff = target_y - self.y
        if y_diff == 0:
            desired_radian_angle = math.pi / 2
        else:
            desired_radian_angle = math.atan(x_diff / y_diff)
        if target_y > self.y:
            desired_radian_angle += math.pi
        difference_in_angle = self.angle - math.degrees(desired_radian_angle)
        if difference_in_angle >= 180:
            difference_in_angle -= 360
        if difference_in_angle > 0:
            self.angle -= min(self.rotation_vel, abs(difference_in_angle))
        else:
            self.angle += min(self.rotation_vel, abs(difference_in_angle))

    def update_path_point(self):
        target = self.path[self.current_point]
        rect = pygame.Rect(self.x, self.y, self.img.get_width(), self.img.get_height())
        if rect.collidepoint(*target):
            self.current_point += 1

    def move(self):
        if self.current_point >= len(self.path):
            self.current_point = 0
        self.calculate_angle()
        self.update_path_point()
        super().move()

    def reset(self):
        super().reset()
        self.current_point = 0
        self.vel = self.max_vel

def draw(win, images, player_car, computer_car, game):
    win.fill((0, 0, 0))
    for img, pos in images:
        win.blit(img, game.apply_camera(pos))
    player_car.draw(win, game)
    computer_car.draw(win, game)
    pygame.display.update()

def move_player(player_car):
    keys = pygame.key.get_pressed()
    moved = False
    if keys[pygame.K_LEFT]:
        player_car.rotate(left=True)
    if keys[pygame.K_RIGHT]:
        player_car.rotate(right=True)
    if keys[pygame.K_UP]:
        moved = True
        player_car.move_forward()
    if keys[pygame.K_DOWN]:
        moved = True
        player_car.move_backward()
    if not moved:
        player_car.reduce_speed()

def handle_collision(player_car, computer_car, game):
    global game_active, score, player_won
    if player_car.collide(TRACK_BORDER_MASK) != None:
        player_car.bounce()
    computer_finish_poi_collide = computer_car.collide(FINISH_MASK, *FINISH_POSITION)
    if computer_finish_poi_collide != None:
        score = int(pygame.time.get_ticks() / 1000) - start_time
        game_active = False
        player_won = False
        player_car.reset()
        computer_car.reset()
    player_finish_poi_collide = player_car.collide(FINISH_MASK, *FINISH_POSITION)
    if player_finish_poi_collide != None:
        if player_car.vel > 0 and abs(player_car.angle % 360) < 90:
            score = int(pygame.time.get_ticks() / 1000) - start_time
            game_active = False
            player_won = True
            player_car.reset()
            computer_car.reset()
        else:
            player_car.bounce()

def reset_game(player_car, computer_car, game):
    global game_active, score, start_time, player_won
    game_active = True
    start_time = int(pygame.time.get_ticks() / 1000)
    score = 0
    player_won = False
    player_car.reset()
    computer_car.reset()
    game.reset()

# Main game loop
run = True
images = [(GRASS, (0, 0)), (TRACK, (0, 0)), (FINISH, FINISH_POSITION), (TRACK_BORDER, (0, 0))]
player_car = PlayerCar(6, 4)
computer_car = ComputerCar(4, 4, PATH)
game = Game(smoothness=0.1)

while run:
    clock.tick(FPS)
    current_time = pygame.time.get_ticks()

    if game_active:
        game.update(player_car, computer_car)
        draw(screen, images, player_car, computer_car, game)
        move_player(player_car)
        computer_car.move()
        handle_collision(player_car, computer_car, game)
        score = display_score()
    else:
        if score == 0:
            show_start_page()
        else:
            show_game_over()
        if current_time - last_blink_time > blink_speed:
            show_text = not show_text
            last_blink_time = current_time

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
            break
        if not game_active and event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            reset_game(player_car, computer_car, game)

    pygame.display.update()

pygame.quit()