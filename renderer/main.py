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
choice_font = pygame.font.SysFont(None, 32)
button_color = (70, 130, 180)
hover_color = (100, 160, 210)
disabled_color = (90, 90, 90)
button_width = 520
button_gap = 8
button_padding = 16


def load_background(scene):
    if scene is None or not scene.get("background"):
        return None
    image = pygame.image.load(scene["background"]).convert()
    return pygame.transform.scale(image, (WIDTH, HEIGHT))


curr_scene = scenes.get(curr_node.get("scene"))
bg_image = load_background(curr_scene)
text_surface = font.render(curr_node["text"], True, (255, 255, 255))
text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))


def choice_button_rects():
    choice_count = len(curr_node.get("choices", []))
    if not choice_count:
        return []

    available_height = HEIGHT // 2 - 32
    button_height = max(
        30,
        min(
            52,
            (available_height - button_gap * (choice_count - 1)) // choice_count,
        ),
    )
    total_height = choice_count * button_height + (choice_count - 1) * button_gap
    top = HEIGHT // 2 + max(0, (available_height - total_height) // 2)
    left = (WIDTH - button_width) // 2
    return [
        pygame.Rect(
            left,
            top + index * (button_height + button_gap),
            button_width,
            button_height,
        )
        for index in range(choice_count)
    ]


def move_to_output(port_index):
    global curr_node, curr_scene, bg_image, text_surface, text_rect

    target_id = curr_node["to"].get(port_index)
    if target_id is None:
        return

    previous_scene_id = curr_node.get("scene")
    curr_node = nodes[target_id]
    scene_id = curr_node.get("scene")
    curr_scene = scenes.get(scene_id)
    if scene_id != previous_scene_id:
        bg_image = load_background(curr_scene)

    text_surface = font.render(curr_node["text"], True, (255, 255, 255))
    text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))


def dialogue():
    screen.blit(text_surface, text_rect)


def choice():
    prompt_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 3))
    screen.blit(text_surface, prompt_rect)

    mouse_pos = pygame.mouse.get_pos()
    for index, (label, button_rect) in enumerate(
        zip(curr_node.get("choices", []), choice_button_rects())
    ):
        connected = index in curr_node["to"]
        if not connected:
            color = disabled_color
        elif button_rect.collidepoint(mouse_pos):
            color = hover_color
        else:
            color = button_color
        pygame.draw.rect(screen, color, button_rect, border_radius=8)

        label_surface = choice_font.render(label, True, (255, 255, 255))
        max_width = button_rect.width - button_padding * 2
        scale = min(
            1,
            max_width / label_surface.get_width(),
            (button_rect.height - 8) / label_surface.get_height(),
        )
        if scale < 1:
            label_surface = pygame.transform.smoothscale(
                label_surface,
                (
                    max(1, int(label_surface.get_width() * scale)),
                    max(1, int(label_surface.get_height() * scale)),
                ),
            )
        screen.blit(label_surface, label_surface.get_rect(center=button_rect.center))


while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and curr_node["type"] != "Choice":
                move_to_output(0)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if curr_node["type"] == "Choice":
                for index, button_rect in enumerate(choice_button_rects()):
                    if button_rect.collidepoint(event.pos):
                        move_to_output(index)
                        break
    screen.fill((0, 0, 0))
    if bg_image:
        screen.blit(bg_image, (0, 0))



        
    match curr_node["type"]:
        case "Dialogue":
            dialogue()
        case "Start":
            dialogue()
        case "Choice":
            choice()

    
    

    pygame.display.flip()
    clock.tick(60)
pygame.quit()