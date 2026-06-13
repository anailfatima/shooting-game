import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import pygame
import math
import uuid
import threading

from shared.constants import (
    SERVER_IP, TCP_PORT, UDP_PORT,
    SCREEN_W, SCREEN_H, FPS,
    PLAYER_SPEED, BULLET_SPEED,
    PLAYER_RADIUS, BULLET_RADIUS, BULLET_DAMAGE
)
from tcp_client import TCPClient
from udp_client import UDPClient

# ── Colours ──────────────────────────────────────────────────
WHITE      = (255, 255, 255)
GREEN      = (0,   200, 80)
RED        = (220, 50,  50)
YELLOW     = (255, 220, 0)
DARK_GRAY  = (60,  60,  60)
BG_COLOR   = (18,  22,  36)
GRID_COLOR = (30,  36,  55)
HUD_BG     = (0,   0,   0)
ENEMY_COL  = RED

# ── Shared state ─────────────────────────────────────────────
lock          = threading.Lock()
other_players = {}
bullets       = []
kill_log      = []
MY_HEALTH     = 100
MY_KILLS      = 0
MY_ID         = str(uuid.uuid4())[:8]
YOU_WIN       = False


def on_tcp_message(msg):
    global MY_HEALTH, MY_KILLS, YOU_WIN
    t = msg.get('type')
    with lock:
        if t == 'player_joined':
            pid = msg['id']
            if pid != MY_ID and pid not in other_players:
                other_players[pid] = {'x': 400, 'y': 300, 'health': 100}

        elif t == 'player_left':
            other_players.pop(msg.get('id'), None)
            if len(other_players) == 0 and MY_HEALTH > 0:
                YOU_WIN = True

        elif t == 'health_update':
            pid = msg['id']
            if pid == MY_ID:
                MY_HEALTH = msg['health']
            elif pid in other_players:
                other_players[pid]['health'] = msg['health']

        elif t == 'kill':
            killer = msg.get('killer', '?')
            victim = msg.get('victim', '?')
            if killer == MY_ID:
                MY_KILLS += 1
            if victim in other_players and len(other_players) <= 1 and MY_HEALTH > 0:
                YOU_WIN = True
            kill_log.append(f"{killer[:6]} killed {victim[:6]}")
            if len(kill_log) > 5:
                kill_log.pop(0)


def on_udp_message(msg):
    t   = msg.get('type')
    pid = msg.get('id')
    with lock:
        if t == 'move' and pid != MY_ID:
            if pid not in other_players:
                other_players[pid] = {'x': msg['x'], 'y': msg['y'], 'health': 100}
            else:
                other_players[pid]['x'] = msg['x']
                other_players[pid]['y'] = msg['y']
        elif t == 'bullet' and pid != MY_ID:
            bullets.append({'owner': pid,
                            'x': msg['x'], 'y': msg['y'],
                            'dx': msg['dx'], 'dy': msg['dy']})


def draw_grid(surface):
    for x in range(0, SCREEN_W, 50):
        pygame.draw.line(surface, GRID_COLOR, (x, 0), (x, SCREEN_H))
    for y in range(0, SCREEN_H, 50):
        pygame.draw.line(surface, GRID_COLOR, (0, y), (SCREEN_W, y))


def draw_health_bar(surface, cx, cy, health, max_hp=100):
    w, h = 40, 6
    x = cx - w // 2
    y = cy - PLAYER_RADIUS - 14
    ratio = max(0, health / max_hp)
    bar_col = GREEN if health > 50 else (255, 165, 0) if health > 25 else RED
    pygame.draw.rect(surface, DARK_GRAY, (x, y, w, h))
    pygame.draw.rect(surface, bar_col,   (x, y, int(w * ratio), h))


def draw_player(surface, cx, cy, color, label, health, font):
    pygame.draw.circle(surface, color, (cx, cy), PLAYER_RADIUS)
    draw_health_bar(surface, cx, cy, health)
    lbl = font.render(label, True, WHITE)
    surface.blit(lbl, (cx - lbl.get_width() // 2, cy - PLAYER_RADIUS - 26))


def draw_hud(surface, font, font_big, player_count):
    box_w, box_h = 170, 70
    pygame.draw.rect(surface, HUD_BG, (5, 5, box_w, box_h))
    pygame.draw.rect(surface, (80, 80, 80), (5, 5, box_w, box_h), 1)

    hp_color = GREEN if MY_HEALTH > 50 else (255, 165, 0) if MY_HEALTH > 25 else RED
    hp  = font_big.render(f"HP:  {max(0, MY_HEALTH)}", True, hp_color)
    kls = font_big.render(f"Kills: {MY_KILLS}",        True, YELLOW)
    idf = font.render(    f"ID:  {MY_ID}",             True, (160, 160, 160))

    surface.blit(hp,  (12, 10))
    surface.blit(kls, (12, 33))
    surface.blit(idf, (12, 56))

    pl = font.render(f"Players: {player_count}", True, WHITE)
    surface.blit(pl, (SCREEN_W - pl.get_width() - 10, 10))

    # Instructions panel top-right
    instructions = [
        "HOW TO PLAY",
        "W A S D  -- Move",
        "Mouse    -- Aim",
        "R-Click  -- Shoot",
        "6 hits   -- Kill",
    ]
    panel_w = 160
    panel_h = 10 + len(instructions) * 18 + 6
    panel_x = SCREEN_W - panel_w - 8
    panel_y = 30
    pygame.draw.rect(surface, HUD_BG, (panel_x, panel_y, panel_w, panel_h))
    pygame.draw.rect(surface, (80, 80, 80), (panel_x, panel_y, panel_w, panel_h), 1)
    for i, line in enumerate(instructions):
        color = YELLOW if i == 0 else WHITE
        txt = font.render(line, True, color)
        surface.blit(txt, (panel_x + 8, panel_y + 6 + i * 18))


def main():
    pygame.init()
    screen   = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption(f"Shooting Game -- {MY_ID}")
    clock    = pygame.time.Clock()
    font     = pygame.font.SysFont('Arial', 14)
    font_big = pygame.font.SysFont('Arial', 20, bold=True)
    font_end = pygame.font.SysFont('Arial', 48, bold=True)

    tcp = TCPClient(SERVER_IP, TCP_PORT, on_tcp_message)
    udp = UDPClient(SERVER_IP, UDP_PORT, on_udp_message)
    tcp.start_receiving()
    udp.start_receiving()
    tcp.send_join(MY_ID, udp.local_port)

    px, py     = SCREEN_W // 2, SCREEN_H // 2
    my_bullets = []

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                mx, my = pygame.mouse.get_pos()
                dist = math.hypot(mx - px, my - py) or 1
                dx = (mx - px) / dist * BULLET_SPEED
                dy = (my - py) / dist * BULLET_SPEED
                my_bullets.append({'owner': MY_ID, 'x': float(px), 'y': float(py), 'dx': dx, 'dy': dy})
                udp.send_bullet(MY_ID, px, py, dx, dy)

        keys = pygame.key.get_pressed()
        if keys[pygame.K_w] or keys[pygame.K_UP]:    py -= PLAYER_SPEED
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  py += PLAYER_SPEED
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  px -= PLAYER_SPEED
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: px += PLAYER_SPEED
        px = max(PLAYER_RADIUS, min(SCREEN_W - PLAYER_RADIUS, px))
        py = max(PLAYER_RADIUS, min(SCREEN_H - PLAYER_RADIUS, py))
        udp.send_move(MY_ID, px, py)

        with lock:
            snapshot = dict(other_players)

        for b in my_bullets[:]:
            b['x'] += b['dx']; b['y'] += b['dy']
            hit = False
            for pid, pdata in snapshot.items():
                if math.hypot(b['x'] - pdata['x'], b['y'] - pdata['y']) < PLAYER_RADIUS + BULLET_RADIUS:
                    tcp.report_hit(MY_ID, pid, BULLET_DAMAGE)
                    if b in my_bullets: my_bullets.remove(b)
                    hit = True
                    break
            if not hit and (b['x'] < 0 or b['x'] > SCREEN_W or b['y'] < 0 or b['y'] > SCREEN_H):
                if b in my_bullets: my_bullets.remove(b)

        with lock:
            for b in bullets[:]:
                b['x'] += b['dx']; b['y'] += b['dy']
                # Check if this incoming bullet hits ME
                if math.hypot(b['x'] - px, b['y'] - py) < PLAYER_RADIUS + BULLET_RADIUS:
                    tcp.report_hit(b['owner'], MY_ID, BULLET_DAMAGE)
                    bullets.remove(b)
                elif b['x'] < 0 or b['x'] > SCREEN_W or b['y'] < 0 or b['y'] > SCREEN_H:
                    bullets.remove(b)

        # ── DRAW ─────────────────────────────────────────────
        screen.fill(BG_COLOR)
        draw_grid(screen)

        with lock:
            players_copy = dict(other_players)
            bullets_copy = list(bullets)

        for pid, pdata in players_copy.items():
            draw_player(screen, int(pdata['x']), int(pdata['y']),
                        ENEMY_COL, "enemy", pdata.get('health', 100), font)

        draw_player(screen, int(px), int(py), GREEN, "YOU", MY_HEALTH, font)

        # Aim line
        mx, my = pygame.mouse.get_pos()
        dist = math.hypot(mx - px, my - py)
        if dist > 0:
            steps = int(dist // 12)
            for i in range(steps):
                t = i / max(steps, 1)
                dot_x = int(px + (mx - px) * t)
                dot_y = int(py + (my - py) * t)
                pygame.draw.circle(screen, (180, 180, 60), (dot_x, dot_y), 2)
            pygame.draw.circle(screen, YELLOW, (mx, my), 4)

        for b in bullets_copy + my_bullets:
            pygame.draw.circle(screen, YELLOW, (int(b['x']), int(b['y'])), BULLET_RADIUS)

        draw_hud(screen, font, font_big, len(players_copy) + 1)

        for i, entry in enumerate(reversed(kill_log)):
            klog = font.render(entry, True, (255, 180, 0))
            screen.blit(klog, (10, SCREEN_H - 15 - i * 18))

        # Dead overlay
        if MY_HEALTH <= 0:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((180, 0, 0, 100))
            screen.blit(overlay, (0, 0))
            dead = font_end.render("YOU DIED", True, WHITE)
            msg2 = font.render("Close window to exit.", True, WHITE)
            screen.blit(dead, (SCREEN_W // 2 - dead.get_width() // 2, SCREEN_H // 2 - 30))
            screen.blit(msg2, (SCREEN_W // 2 - msg2.get_width() // 2, SCREEN_H // 2 + 30))

        # Win overlay
        elif YOU_WIN:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((0, 140, 0, 120))
            screen.blit(overlay, (0, 0))
            win  = font_end.render("YOU WIN!", True, YELLOW)
            msg2 = font.render("All enemies defeated. Close window to exit.", True, WHITE)
            screen.blit(win,  (SCREEN_W // 2 - win.get_width()  // 2, SCREEN_H // 2 - 30))
            screen.blit(msg2, (SCREEN_W // 2 - msg2.get_width() // 2, SCREEN_H // 2 + 30))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
