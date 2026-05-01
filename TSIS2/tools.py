"""
tools.py — Drawing tool implementations for Paint (TSIS 2)
Each tool class has:
    on_mouse_down(surface, pos, color, size)
    on_mouse_drag(surface, pos, color, size)
    on_mouse_up(surface, pos, color, size)
    draw_preview(surface, pos, color, size)   ← optional live preview
"""

import pygame
from collections import deque


# ── Base ──────────────────────────────────────────────────────────────────────

class BaseTool:
    def on_mouse_down(self, surface, pos, color, size): pass
    def on_mouse_drag(self, surface, pos, color, size): pass
    def on_mouse_up(self, surface, pos, color, size):   pass
    def draw_preview(self, surface, pos, color, size):  pass


# ── Pencil ────────────────────────────────────────────────────────────────────

class PencilTool(BaseTool):
    def __init__(self):
        self._last_pos = None

    def on_mouse_down(self, surface, pos, color, size):
        self._last_pos = pos
        pygame.draw.circle(surface, color, pos, size // 2)

    def on_mouse_drag(self, surface, pos, color, size):
        if self._last_pos:
            pygame.draw.line(surface, color, self._last_pos, pos, size)
        self._last_pos = pos

    def on_mouse_up(self, surface, pos, color, size):
        self._last_pos = None


# ── Eraser ────────────────────────────────────────────────────────────────────

class EraserTool(BaseTool):
    def __init__(self):
        self._last_pos = None

    def on_mouse_down(self, surface, pos, color, size):
        self._last_pos = pos
        pygame.draw.circle(surface, (255, 255, 255), pos, size)

    def on_mouse_drag(self, surface, pos, color, size):
        if self._last_pos:
            pygame.draw.line(surface, (255, 255, 255), self._last_pos, pos, size * 2)
        self._last_pos = pos

    def on_mouse_up(self, surface, pos, color, size):
        self._last_pos = None


# ── Straight Line ─────────────────────────────────────────────────────────────

class LineTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            pygame.draw.line(surface, color, self._start, pos, size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            pygame.draw.line(surface, color, self._start, pos, size)


# ── Rectangle ─────────────────────────────────────────────────────────────────

class RectangleTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            rect = _make_rect(self._start, pos)
            pygame.draw.rect(surface, color, rect, size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            rect = _make_rect(self._start, pos)
            pygame.draw.rect(surface, color, rect, size)


# ── Circle ────────────────────────────────────────────────────────────────────

class CircleTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            cx, cy, r = _center_radius(self._start, pos)
            if r > 0:
                pygame.draw.circle(surface, color, (cx, cy), r, size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            cx, cy, r = _center_radius(self._start, pos)
            if r > 0:
                pygame.draw.circle(surface, color, (cx, cy), r, size)


# ── Square ────────────────────────────────────────────────────────────────────

class SquareTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            side = max(abs(pos[0] - self._start[0]), abs(pos[1] - self._start[1]))
            sx = self._start[0] if pos[0] >= self._start[0] else self._start[0] - side
            sy = self._start[1] if pos[1] >= self._start[1] else self._start[1] - side
            pygame.draw.rect(surface, color, pygame.Rect(sx, sy, side, side), size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            side = max(abs(pos[0] - self._start[0]), abs(pos[1] - self._start[1]))
            sx = self._start[0] if pos[0] >= self._start[0] else self._start[0] - side
            sy = self._start[1] if pos[1] >= self._start[1] else self._start[1] - side
            pygame.draw.rect(surface, color, pygame.Rect(sx, sy, side, side), size)


# ── Right Triangle ────────────────────────────────────────────────────────────

class RightTriangleTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def _points(self, start, end):
        return [start, (end[0], start[1]), end]

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)


# ── Equilateral Triangle ──────────────────────────────────────────────────────

class EqTriangleTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def _points(self, start, end):
        import math
        cx = (start[0] + end[0]) // 2
        base = abs(end[0] - start[0]) or 1
        h = int(base * math.sqrt(3) / 2)
        top_y = min(start[1], end[1]) - h
        return [(start[0], end[1]), (end[0], end[1]), (cx, top_y)]

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)


# ── Rhombus ───────────────────────────────────────────────────────────────────

class RhombusTool(BaseTool):
    def __init__(self):
        self._start = None

    def on_mouse_down(self, surface, pos, color, size):
        self._start = pos

    def _points(self, start, end):
        cx = (start[0] + end[0]) // 2
        cy = (start[1] + end[1]) // 2
        return [(cx, start[1]), (end[0], cy), (cx, end[1]), (start[0], cy)]

    def on_mouse_up(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)
        self._start = None

    def draw_preview(self, surface, pos, color, size):
        if self._start:
            pygame.draw.polygon(surface, color, self._points(self._start, pos), size)


# ── Flood Fill ────────────────────────────────────────────────────────────────

class FillTool(BaseTool):
    def on_mouse_down(self, surface, pos, color, size):
        flood_fill(surface, pos, color)


def flood_fill(surface: pygame.Surface, start: tuple, fill_color: tuple):
    """BFS flood fill — avoids recursion stack overflow on large canvases."""
    sx, sy = start
    w, h = surface.get_size()

    if not (0 <= sx < w and 0 <= sy < h):
        return

    target_color = surface.get_at((sx, sy))[:3]
    fill_rgb = fill_color[:3]

    if target_color == fill_rgb:
        return

    # Lock surface for pixel-level access
    surface.lock()
    queue = deque()
    queue.append((sx, sy))
    visited = set()
    visited.add((sx, sy))

    while queue:
        x, y = queue.popleft()
        if surface.get_at((x, y))[:3] != target_color:
            continue
        surface.set_at((x, y), fill_color)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                visited.add((nx, ny))
                queue.append((nx, ny))

    surface.unlock()


# ── Text Tool ─────────────────────────────────────────────────────────────────

class TextTool(BaseTool):
    def __init__(self):
        self.active = False
        self.pos = (0, 0)
        self.text = ""

    def on_mouse_down(self, surface, pos, color, size):
        self.active = True
        self.pos = pos
        self.text = ""

    def handle_key(self, event, surface, color, size):
        if event.key == pygame.K_RETURN:
            self._commit(surface, color)
        elif event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.key == pygame.K_ESCAPE:
            self.active = False
            self.text = ""
        else:
            if event.unicode:
                self.text += event.unicode

    def _get_font(self):
        return pygame.font.SysFont("Arial", 24)

    def _commit(self, surface, color):
        if self.text:
            font = self._get_font()
            rendered = font.render(self.text, True, color)
            surface.blit(rendered, self.pos)

        self.active = False
        self.text = ""

    def draw_preview(self, surface, pos, color, size):
        if self.active:
            font = self._get_font()
            rendered = font.render(self.text + "|", True, color)
            surface.blit(rendered, self.pos)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_rect(start, end):
    x = min(start[0], end[0])
    y = min(start[1], end[1])
    w = abs(end[0] - start[0])
    h = abs(end[1] - start[1])
    return pygame.Rect(x, y, w, h)


def _center_radius(start, end):
    cx = (start[0] + end[0]) // 2
    cy = (start[1] + end[1]) // 2
    r  = int(((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5 // 2)
    return cx, cy, r