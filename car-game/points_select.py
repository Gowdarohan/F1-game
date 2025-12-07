import pygame
import math

from utils import scale_image
pygame.init()
track = scale_image(pygame.image.load("track.png"), 0.9)
screen = pygame.display.set_mode((track.get_width(), track.get_height()))
waypoints = []
run = True

while run:
    screen.fill((0, 0, 0))
    screen.blit(track, (0, 0))
    for wp in waypoints:
        pygame.draw.circle(screen, (255, 0, 0), wp, 5)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            waypoints.append(pygame.mouse.get_pos())
            print(f"Added waypoint: {waypoints[-1]}")
        if event.type == pygame.KEYDOWN and event.key == pygame.K_s:
            with open("waypoints.txt", "w") as f:
                f.write(str(waypoints))
    
    pygame.display.flip()
pygame.quit()
