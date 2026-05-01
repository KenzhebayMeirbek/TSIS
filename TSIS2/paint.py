"""
Paint — TSIS 2
Extended drawing app: pencil, line, shapes, fill, text, brush sizes, Ctrl+S save.
Run: python paint.py
"""

import pygame
import sys
from datetime import datetime
from tools import (
    PencilTool, EraserTool, LineTool,
    RectangleTool, CircleTool, SquareTool,
    RightTriangleTool, EqTriangleTool, RhombusTool,
    FillTool, TextTool,
)

# ── Constants ──────────────────────────────────────────────────────────────────

WINDOW_W   = 1100
WINDOW_H   = 700
TOOLBAR_W  = 160
CANVAS_X   = TOOLBAR_W
CANVAS_W   = WINDOW_W - TOOLBAR_W
CANVAS_H   = WINDOW_H

FPS        = 60
WHITE      = (255, 255, 255)
BLACK      = (  0,   0,   0)
DARK_BG    = ( 30,  30,  30)
PANEL_BG   = ( 45,  45,  45)
HOVER_COL  = ( 70,  70,  70)
SEL_COL    = ( 90, 140, 220)
TEXT_COL   = (220, 220, 220)

BRUSH_SIZES = [2, 5, 10]   # small / medium / large

PALETTE = [
    (  0,   0,   0), (255, 255, 255), (200,  50,  50), ( 50, 180,  50),
    ( 50,  50, 220), (220, 180,   0), (180,  60, 180), (  0, 180, 200),
    (255, 140,   0), (140,  80,  20), (100, 100, 100), (180, 180, 180),
]

TOOL_NAMES = [
    "Pencil", "Eraser", "Line",
    "Rectangle", "Circle", "Square",
    "Rt.Triangle", "Eq.Triangle", "Rhombus",
    "Fill", "Text",
]

TOOL_INSTANCES = {
    "Pencil":      PencilTool(),
    "Eraser":      EraserTool(),
    "Line":        LineTool(),
    "Rectangle":   RectangleTool(),
    "Circle":      CircleTool(),
    "Square":      SquareTool(),
    "Rt.Triangle": RightTriangleTool(),
    "Eq.Triangle": EqTriangleTool(),
    "Rhombus":     RhombusTool(),
    "Fill":        FillTool(),
    "Text":        TextTool(),
}


# ── UI helpers ─────────────────────────────────────────────────────────────────

def draw_toolbar(screen, font, active_tool, active_color, brush_idx, mouse_pos):
    pygame.draw.rect(screen, PANEL_BG, (0, 0, TOOLBAR_W, WINDOW_H))

    # Title
    title = font.render("Paint", True, TEXT_COL)
    screen.blit(title, (TOOLBAR_W // 2 - title.get_width() // 2, 8))

    # Tool buttons
    btn_h   = 28
    btn_gap = 4
    start_y = 36

    for i, name in enumerate(TOOL_NAMES):
        y    = start_y + i * (btn_h + btn_gap)
        rect = pygame.Rect(6, y, TOOLBAR_W - 12, btn_h)
        is_hover = rect.collidepoint(mouse_pos)
        is_sel   = name == active_tool

        color = SEL_COL if is_sel else (HOVER_COL if is_hover else PANEL_BG)
        pygame.draw.rect(screen, color, rect, border_radius=4)
        pygame.draw.rect(screen, (80, 80, 80), rect, 1, border_radius=4)

        label = font.render(name, True, WHITE if is_sel else TEXT_COL)
        screen.blit(label, (rect.x + 6, rect.y + 6))

    # Brush size buttons
    sep_y = start_y + len(TOOL_NAMES) * (btn_h + btn_gap) + 6
    pygame.draw.line(screen, (70, 70, 70), (6, sep_y), (TOOLBAR_W - 6, sep_y))
    sz_label = font.render("Brush [1/2/3]", True, (160, 160, 160))
    screen.blit(sz_label, (6, sep_y + 4))

    size_labels = ["S", "M", "L"]
    for i, sl in enumerate(size_labels):
        bx = 10 + i * 46
        by = sep_y + 22
        brect = pygame.Rect(bx, by, 38, 26)
        is_sel = brush_idx == i
        pygame.draw.rect(screen, SEL_COL if is_sel else PANEL_BG, brect, border_radius=4)
        pygame.draw.rect(screen, (80, 80, 80), brect, 1, border_radius=4)
        bl = font.render(f"{sl} {BRUSH_SIZES[i]}", True, WHITE if is_sel else TEXT_COL)
        screen.blit(bl, (brect.x + 4, brect.y + 5))

    # Color palette
    pal_y = sep_y + 56
    pygame.draw.line(screen, (70, 70, 70), (6, pal_y - 4), (TOOLBAR_W - 6, pal_y - 4))
    cl = font.render("Color", True, (160, 160, 160))
    screen.blit(cl, (6, pal_y))
    for idx, c in enumerate(PALETTE):
        cx = 10 + (idx % 4) * 34
        cy = pal_y + 18 + (idx // 4) * 34
        prect = pygame.Rect(cx, cy, 28, 28)
        pygame.draw.rect(screen, c, prect)
        if c == active_color:
            pygame.draw.rect(screen, WHITE, prect, 2)
        else:
            pygame.draw.rect(screen, (80, 80, 80), prect, 1)

    # Active color preview
    preview_y = pal_y + 18 + ((len(PALETTE) - 1) // 4 + 1) * 34 + 6
    pygame.draw.line(screen, (70, 70, 70), (6, preview_y), (TOOLBAR_W - 6, preview_y))
    al = font.render("Active:", True, (160, 160, 160))
    screen.blit(al, (6, preview_y + 4))
    pygame.draw.rect(screen, active_color, pygame.Rect(70, preview_y + 2, 80, 22))
    pygame.draw.rect(screen, (80, 80, 80), pygame.Rect(70, preview_y + 2, 80, 22), 1)

    # Hint
    hint_y = WINDOW_H - 38
    pygame.draw.line(screen, (70, 70, 70), (6, hint_y - 4), (TOOLBAR_W - 6, hint_y - 4))
    h1 = font.render("Ctrl+S: save", True, (130, 130, 130))
    h2 = font.render("Del: clear", True, (130, 130, 130))
    screen.blit(h1, (6, hint_y))
    screen.blit(h2, (6, hint_y + 14))


def toolbar_click(pos, active_tool, brush_idx, active_color, font):
    """Returns (new_tool, new_brush_idx, new_color) based on click position."""
    btn_h   = 28
    btn_gap = 4
    start_y = 36

    # Tool buttons
    for i, name in enumerate(TOOL_NAMES):
        y    = start_y + i * (btn_h + btn_gap)
        rect = pygame.Rect(6, y, TOOLBAR_W - 12, btn_h)
        if rect.collidepoint(pos):
            return name, brush_idx, active_color

    # Brush size buttons
    sep_y = start_y + len(TOOL_NAMES) * (btn_h + btn_gap) + 6
    for i in range(3):
        bx = 10 + i * 46
        by = sep_y + 22
        brect = pygame.Rect(bx, by, 38, 26)
        if brect.collidepoint(pos):
            return active_tool, i, active_color

    # Palette
    pal_y = sep_y + 56
    for idx, c in enumerate(PALETTE):
        cx = 10 + (idx % 4) * 34
        cy = pal_y + 18 + (idx // 4) * 34
        prect = pygame.Rect(cx, cy, 28, 28)
        if prect.collidepoint(pos):
            return active_tool, brush_idx, c

    return active_tool, brush_idx, active_color


def canvas_pos(pos):
    """Convert screen pos to canvas-local pos."""
    return (pos[0] - CANVAS_X, pos[1])


def is_on_canvas(pos):
    return pos[0] >= CANVAS_X


# ── Save ───────────────────────────────────────────────────────────────────────

def save_canvas(canvas):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"canvas_{timestamp}.png"
    pygame.image.save(canvas, filename)
    print(f"Saved: {filename}")
    return filename


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("Paint — TSIS 2")
    clock  = pygame.font.SysFont("monospace", 11)  # reuse as clock
    clock  = pygame.time.Clock()
    font   = pygame.font.SysFont("monospace", 11)

    # Canvas is a separate surface — toolbar is never painted on it
    canvas = pygame.Surface((CANVAS_W, CANVAS_H))
    canvas.fill(WHITE)

    # Preview surface (same size) drawn over canvas each frame without committing
    preview = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)

    active_tool   = "Pencil"
    brush_idx     = 0           # 0=small, 1=medium, 2=large
    active_color  = BLACK
    drawing       = False
    save_msg      = ""
    save_msg_time = 0

    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # ── Keyboard ──
            elif event.type == pygame.KEYDOWN:
                tool_obj = TOOL_INSTANCES[active_tool]

                # Text tool gets priority on keypresses when active
                if active_tool == "Text" and tool_obj.active:
                    tool_obj.handle_key(event, canvas, active_color, BRUSH_SIZES[brush_idx])
                    continue

                # Brush size shortcuts
                if event.key == pygame.K_1:
                    brush_idx = 0
                elif event.key == pygame.K_2:
                    brush_idx = 1
                elif event.key == pygame.K_3:
                    brush_idx = 2

                # Ctrl+S → save
                elif event.key == pygame.K_s and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                    fname = save_canvas(canvas)
                    save_msg      = f"Saved: {fname}"
                    save_msg_time = pygame.time.get_ticks()

                # Delete / clear canvas
                elif event.key == pygame.K_DELETE:
                    canvas.fill(WHITE)

            # ── Mouse Down ──
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if is_on_canvas(mouse_pos):
                    cp = canvas_pos(mouse_pos)

                    if active_tool == "Text":
                        drawing = False
                        TOOL_INSTANCES[active_tool].on_mouse_down(
                        canvas, cp, active_color, BRUSH_SIZES[brush_idx]
                        )
                    else:
                        drawing = True
                        TOOL_INSTANCES[active_tool].on_mouse_down(
                        canvas, cp, active_color, BRUSH_SIZES[brush_idx]
                        )
                else:
                    # Click on toolbar
                    active_tool, brush_idx, active_color = toolbar_click(
                        mouse_pos, active_tool, brush_idx, active_color, font
                    )
                    drawing = False

            # ── Mouse Drag ──
            elif event.type == pygame.MOUSEMOTION:
                if drawing and is_on_canvas(mouse_pos):
                    cp = canvas_pos(mouse_pos)
                    TOOL_INSTANCES[active_tool].on_mouse_drag(
                        canvas, cp, active_color, BRUSH_SIZES[brush_idx]
                    )

            # ── Mouse Up ──
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if drawing:
                    cp = canvas_pos(mouse_pos)
                    TOOL_INSTANCES[active_tool].on_mouse_up(
                        canvas, cp, active_color, BRUSH_SIZES[brush_idx]
                    )
                drawing = False

        # ── Render ──────────────────────────────────────────────────────────
        screen.fill(DARK_BG)

        # Draw canvas
        screen.blit(canvas, (CANVAS_X, 0))

        # Draw live preview on a transparent surface
        preview.fill((0, 0, 0, 0))
        if active_tool == "Text":
            TOOL_INSTANCES[active_tool].draw_preview(
            preview, canvas_pos(mouse_pos), active_color, BRUSH_SIZES[brush_idx]
            )
        else:
            TOOL_INSTANCES[active_tool].draw_preview(
            preview, canvas_pos(mouse_pos), active_color, BRUSH_SIZES[brush_idx]
            )

        screen.blit(preview, (CANVAS_X, 0))

        # Toolbar
        draw_toolbar(screen, font, active_tool, active_color, brush_idx, mouse_pos)

        # Canvas border
        pygame.draw.rect(screen, (80, 80, 80), (CANVAS_X - 1, 0, CANVAS_W + 1, CANVAS_H), 1)

        # Save notification
        if save_msg and pygame.time.get_ticks() - save_msg_time < 2500:
            notif = font.render(save_msg, True, (50, 220, 50))
            screen.blit(notif, (CANVAS_X + 8, 6))

        # Cursor indicator (tool name + brush size)
        cur_label = font.render(
            f"{active_tool}  sz={BRUSH_SIZES[brush_idx]}", True, (140, 140, 140)
        )
        screen.blit(cur_label, (CANVAS_X + 8, WINDOW_H - 18))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()