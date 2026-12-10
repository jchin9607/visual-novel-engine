import pygame
import json

pygame.init()
screen = pygame.display.set_mode((640, 640))
clock = pygame.time.Clock()
running = True


start = 0
dialogue = 1
choice = 2
end = 3

state = start

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False



    match state:
        case 0:
            pass
        case 1:
            pass
        case 2:
            pass
        case 3:
            pass
        case _:
            pass

    pygame.display.flip()
    clock.tick(60)
pygame.quit()