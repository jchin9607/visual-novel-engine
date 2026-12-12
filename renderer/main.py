import pygame
import json
from pathlib import Path

WIDTH, HEIGHT = 960, 540

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
running = True




project_json_path = Path(__file__).parent.parent / "projects" / "data.json"
with open(project_json_path, "r", encoding="utf-8") as file:
    data = json.load(file)

nodes = {node["id"]: node for node in data["nodes"]}
scenes = {scene["id"]: scene for scene in data["scenes"]}

for node in nodes.values():
    node["to"] = {}

for connection in data["connections"]:
    nodes[connection["source_node"]]["to"][
        connection["source_port_index"]
    ] = connection["target_node"]

for scene in scenes.values():
    for node_id in scene["child_node_ids"]:
        nodes[node_id]["scene"] = scene["id"]

curr_node = nodes["Start-0"]

font = pygame.font.SysFont(None, 48)
text_surface = font.render(curr_node["text"], True, (255,255,255))
text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))

curr_scene = scenes[curr_node["scene"]] or None
bg_image = pygame.image.load(curr_scene["background"]).convert()
bg_image = pygame.transform.scale(bg_image, (WIDTH, HEIGHT))

def dialogue() -> int:
    screen.blit(text_surface, text_rect)
    return 0

def choice() -> None | int:
    screen.blit(text_surface, text_rect)
    go_to = 0
    return go_to

go_to = 0

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE: 
            # and curr_node["type"] == "Start" or curr_node["type"] == "Dialogue":
                curr_node = nodes[curr_node["to"][go_to]]
                screen.fill((0,0,0))
                text_surface = font.render(curr_node["text"], True, (255,255,255))
                text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))
                prev = curr_scene
                try:
                    
                
                
                    curr_scene = scenes[curr_node["scene"]] or None
                    if prev != curr_scene:
                        if curr_scene is not None:
                            bg_image = pygame.image.load(curr_scene["background"]).convert()
                            bg_image = pygame.transform.scale(bg_image, (WIDTH, HEIGHT))
                except:
                    bg_image = None
    if bg_image:
        screen.blit(bg_image, (0, 0))



        
    match curr_node["type"]:
        case "Dialogue":
            go_to = dialogue()
        case "Start":
            go_to = dialogue()
        case "Choice":
            go_to = choice()
        # case 3:
        #     pass
        # case _:
        #     pass

    
    

    pygame.display.flip()
    clock.tick(60)
pygame.quit()