import json
import random
import sys
from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "projects" / "data.json"
SCREEN_SIZE = (960, 640)
BACKGROUND_COLOR = (20, 20, 28)
PANEL_COLOR = (16, 16, 22, 225)
TEXT_COLOR = (245, 245, 245)
CHOICE_COLOR = (55, 75, 110)
CHOICE_HOVER_COLOR = (78, 105, 150)


class VisualNovel:
    def __init__(self, project_path):
        self.project_path = Path(project_path).resolve()
        with self.project_path.open(encoding="utf-8") as project_file:
            data = json.load(project_file)

        self.game_title = data.get("title") or "A STORY AWAITS"
        self.nodes = {node["id"]: node for node in data["nodes"]}
        if len(self.nodes) != len(data["nodes"]):
            raise ValueError("The project contains duplicate node IDs.")

        self.scenes = {scene["id"]: scene for scene in data.get("scenes", [])}
        self.node_scenes = {}
        for scene in self.scenes.values():
            for node_id in scene.get("child_node_ids", []):
                if node_id not in self.nodes:
                    raise ValueError(
                        f"Scene {scene['id']!r} refers to missing node {node_id!r}."
                    )
                self.node_scenes[node_id] = scene["id"]

        self.outputs = {}
        for connection in data["connections"]:
            source_id = connection["source_node"]
            target_id = connection["target_node"]
            port_index = connection["source_port_index"]
            if source_id not in self.nodes or target_id not in self.nodes:
                raise ValueError(f"Connection refers to a missing node: {connection}")
            output = (source_id, port_index)
            if output in self.outputs:
                raise ValueError(
                    f"Node {source_id!r} has more than one connection on port "
                    f"{port_index}."
                )
            self.outputs[output] = target_id

        start_nodes = [
            node_id
            for node_id, node in self.nodes.items()
            if node["type"] == "Start"
        ]
        if len(start_nodes) != 1:
            raise ValueError(
                f"Expected exactly one Start node; found {len(start_nodes)}."
            )

        pygame.init()
        self.screen = pygame.display.set_mode(SCREEN_SIZE)
        pygame.display.set_caption("Visual Novel")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.title_font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.menu_title_font = pygame.font.Font(None, 64)
        self.menu_button_font = pygame.font.Font(None, 30)

        self.start_node_id = start_nodes[0]
        self.game_state = "home"
        self.current_id = None
        self.current_scene_id = None
        self.background_cache = {}
        self.choice_rects = []
        self.menu_button_rects = {}
        self.finished = False
        self.running = True
        self._randomize_home_background()

    def _randomize_home_background(self):
        scene_ids = [
            scene_id
            for scene_id, scene in self.scenes.items()
            if scene.get("background")
        ]
        self.home_scene_id = random.choice(scene_ids) if scene_ids else None

    def _start_story(self):
        self.game_state = "story"
        self.finished = False
        self.current_scene_id = None
        self._enter_node(self.start_node_id)
        if self.finished:
            self._return_home()

    def _return_home(self):
        self.game_state = "home"
        self.finished = False
        self.current_scene_id = None
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
        self._randomize_home_background()

    def _enter_node(self, node_id):
        visited_starts = set()
        while True:
            if node_id not in self.nodes:
                raise ValueError(f"Project refers to missing node {node_id!r}.")
            node = self.nodes[node_id]
            self.current_id = node_id

            scene_id = self.node_scenes.get(node_id)
            if scene_id is not None and scene_id != self.current_scene_id:
                self.current_scene_id = scene_id
                self._start_scene_music(self.scenes[scene_id])

            if node["type"] != "Start":
                return
            if node_id in visited_starts:
                raise ValueError("The Start node is part of a cycle.")
            visited_starts.add(node_id)
            next_id = self.outputs.get((node_id, 0))
            if next_id is None:
                self.finished = True
                return
            node_id = next_id

    def _asset_path(self, value):
        path = Path(value)
        if not path.is_absolute():
            path = self.project_path.parent / path
        return path.resolve()

    def _start_scene_music(self, scene):
        music = scene.get("music")
        if not music:
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
            return

        path = self._asset_path(music)
        if path.suffix.lower() not in {".mp3", ".ogg", ".wav", ".flac"}:
            print(f"Skipping scene music; unsupported audio file: {path}", file=sys.stderr)
            return
        if not path.is_file():
            print(f"Scene music file not found: {path}", file=sys.stderr)
            return

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play(-1)
        except pygame.error as error:
            print(f"Could not play scene music {path}: {error}", file=sys.stderr)

    def _background(self):
        return self._scene_background(self.current_scene_id)

    def _scene_background(self, scene_id):
        scene = self.scenes.get(scene_id)
        background = scene.get("background") if scene else None
        if not background:
            return None

        path = self._asset_path(background)
        if path not in self.background_cache:
            if not path.is_file():
                raise FileNotFoundError(f"Scene background file not found: {path}")
            self.background_cache[path] = pygame.image.load(str(path)).convert()
        return self.background_cache[path]

    def _next(self, port_index=0):
        next_id = self.outputs.get((self.current_id, port_index))
        if next_id is None:
            self._return_home()
            return
        self.finished = False
        self._enter_node(next_id)
        if self.finished:
            self._return_home()

    def _wrap(self, text, font, max_width):
        lines = []
        for paragraph in text.splitlines() or [""]:
            words = paragraph.split()
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if line and font.size(candidate)[0] > max_width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
        return lines

    def _draw_background(self, scene_id=None):
        self.screen.fill(BACKGROUND_COLOR)
        image = self._scene_background(
            self.current_scene_id if scene_id is None else scene_id
        )
        if image is None:
            return

        width, height = SCREEN_SIZE
        scale = max(width / image.get_width(), height / image.get_height())
        scaled_size = (
            round(image.get_width() * scale),
            round(image.get_height() * scale),
        )
        image = pygame.transform.smoothscale(image, scaled_size)
        position = (
            (width - scaled_size[0]) // 2,
            (height - scaled_size[1]) // 2,
        )
        self.screen.blit(image, position)

    def _draw_menu_button(self, key, label, rect):
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        button = pygame.Surface(rect.size, pygame.SRCALPHA)
        fill = (48, 48, 56, 225) if hovered else (10, 10, 14, 150)
        border = (235, 235, 240, 190) if hovered else (190, 190, 200, 105)
        pygame.draw.rect(button, fill, button.get_rect(), border_radius=6)
        pygame.draw.rect(
            button,
            border,
            button.get_rect(),
            1,
            border_radius=6,
        )
        self.screen.blit(button, rect)
        text = self.menu_button_font.render(label, True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=rect.center))
        self.menu_button_rects[key] = rect

    def _draw_home(self):
        self._draw_background(self.home_scene_id)
        overlay = pygame.Surface(SCREEN_SIZE, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 95))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Surface((740, 500), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        panel_rect = panel.get_rect(center=(SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] // 2))
        self.screen.blit(panel, panel_rect)

        title = self.menu_title_font.render(self.game_title, True, TEXT_COLOR)
        title_rect = title.get_rect(center=(panel_rect.centerx, panel_rect.y + 105))
        self.screen.blit(title, title_rect)
        subtitle = self.small_font.render(
            "AN INTERACTIVE VISUAL NOVEL", True, (225, 215, 195)
        )
        self.screen.blit(
            subtitle,
            subtitle.get_rect(center=(panel_rect.centerx, title_rect.bottom + 18)),
        )

        self.menu_button_rects = {}
        button_width, button_height, gap = 340, 50, 14
        first_y = panel_rect.y + 235
        for index, (key, label) in enumerate(
            (("play", "Play"), ("settings", "Settings"), ("saves", "Saves"))
        ):
            rect = pygame.Rect(
                panel_rect.centerx - button_width // 2,
                first_y + index * (button_height + gap),
                button_width,
                button_height,
            )
            self._draw_menu_button(key, label, rect)

    def _draw_info_screen(self, title, message):
        self._draw_background(self.home_scene_id)
        overlay = pygame.Surface(SCREEN_SIZE, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 95))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Surface((880, 300), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        panel_rect = panel.get_rect(
            midbottom=(SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] - 20)
        )
        self.screen.blit(panel, panel_rect)

        padding = 28
        heading = self.title_font.render(title, True, TEXT_COLOR)
        self.screen.blit(heading, (panel_rect.x + padding, panel_rect.y + 20))
        message_surface = self.font.render(message, True, TEXT_COLOR)
        self.screen.blit(message_surface, (panel_rect.x + padding, panel_rect.y + 65))

        self.menu_button_rects = {}
        back_rect = pygame.Rect(
            panel_rect.right - padding - 180,
            panel_rect.bottom - 58,
            180,
            38,
        )
        self._draw_menu_button("back", "Back", back_rect)

    def _draw(self):
        if self.game_state == "home":
            self._draw_home()
            return
        if self.game_state == "settings":
            self._draw_info_screen("SETTINGS", "Settings are not available yet.")
            return
        if self.game_state == "saves":
            self._draw_info_screen("SAVES", "Save and load are not available yet.")
            return

        self._draw_background()
        self.choice_rects = []

        panel = pygame.Surface((880, 300), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        panel_rect = panel.get_rect(midbottom=(SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] - 20))
        self.screen.blit(panel, panel_rect)

        if self.finished:
            label = self.title_font.render("The End", True, TEXT_COLOR)
            self.screen.blit(label, label.get_rect(center=panel_rect.center))
            hint = self.small_font.render("Press Esc to exit", True, TEXT_COLOR)
            self.screen.blit(
                hint,
                hint.get_rect(center=(panel_rect.centerx, panel_rect.centery + 38)),
            )
            return

        node = self.nodes[self.current_id]
        padding = 28
        title = self.title_font.render(node.get("title", ""), True, TEXT_COLOR)
        self.screen.blit(title, (panel_rect.x + padding, panel_rect.y + 20))

        text_y = panel_rect.y + 65
        lines = self._wrap(node.get("text", ""), self.font, panel_rect.width - 2 * padding)
        for line in lines:
            self.screen.blit(
                self.font.render(line, True, TEXT_COLOR),
                (panel_rect.x + padding, text_y),
            )
            text_y += 32

        if node["type"] == "Choice":
            choices = node.get("choices", [])
            choice_y = max(text_y + 12, panel_rect.y + 145)
            for index, choice in enumerate(choices):
                rect = pygame.Rect(
                    panel_rect.x + padding,
                    choice_y,
                    panel_rect.width - 2 * padding,
                    42,
                )
                color = (
                    CHOICE_HOVER_COLOR
                    if rect.collidepoint(pygame.mouse.get_pos())
                    else CHOICE_COLOR
                )
                pygame.draw.rect(self.screen, color, rect, border_radius=6)
                label = self.font.render(f"{index + 1}. {choice}", True, TEXT_COLOR)
                self.screen.blit(label, (rect.x + 12, rect.y + 8))
                self.choice_rects.append(rect)
                choice_y += 50
        else:
            hint = self.small_font.render("Click or press Space to continue", True, TEXT_COLOR)
            self.screen.blit(
                hint,
                (panel_rect.right - hint.get_width() - padding, panel_rect.bottom - 34),
            )

    def _handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.game_state == "home":
                    self.running = False
                elif self.game_state == "story":
                    self._return_home()
                else:
                    self.game_state = "home"
            elif self.game_state == "home" and event.key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
            ):
                self._start_story()
            elif self.game_state == "story" and not self.finished:
                node = self.nodes[self.current_id]
                if node["type"] == "Choice" and pygame.K_1 <= event.key <= pygame.K_9:
                    choice_index = event.key - pygame.K_1
                    if choice_index < len(node.get("choices", [])):
                        self._next(choice_index)
                elif node["type"] != "Choice" and event.key in (
                    pygame.K_SPACE,
                    pygame.K_RETURN,
                ):
                    self._next()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.game_state != "story":
                for key, rect in self.menu_button_rects.items():
                    if not rect.collidepoint(event.pos):
                        continue
                    if key == "play":
                        self._start_story()
                    elif key == "settings":
                        self.game_state = "settings"
                    elif key == "saves":
                        self.game_state = "saves"
                    elif key == "back":
                        self.game_state = "home"
                    break
                return

            if self.finished:
                return
            node = self.nodes[self.current_id]
            if node["type"] == "Choice":
                for index, rect in enumerate(self.choice_rects):
                    if rect.collidepoint(event.pos):
                        self._next(index)
                        break
            else:
                self._next()

    def run(self):
        while self.running:
            for event in pygame.event.get():
                self._handle_event(event)
            self._draw()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()


def main():
    project_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROJECT
    VisualNovel(project_path).run()


if __name__ == "__main__":
    main()
