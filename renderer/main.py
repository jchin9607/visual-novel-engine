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


project_json_path = ""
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

    curr_node = nodes[curr_node["to"]]

    pygame.display.flip()
    clock.tick(60)
pygame.quit()