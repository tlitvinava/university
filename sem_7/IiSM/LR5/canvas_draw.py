# -*- coding: utf-8 -*-
"""
canvas_draw.py — отрисовка сети Петри и графа достижимости на tkinter.Canvas.

Используется только стандартная библиотека (tkinter + math), сторонние пакеты
не нужны. Места рисуются кружками, переходы — прямоугольниками, дуги — линиями
со стрелками; фишки начальной маркировки — точками внутри мест.
"""
from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Dict, List, Optional, Tuple

from petri_net import OMEGA, PetriNet

# --- геометрия узлов ------------------------------------------------- #
PLACE_R = 18          # радиус круга-места
TRANS_W = 14          # ширина прямоугольника-перехода
TRANS_H = 32          # высота прямоугольника-перехода
ARROW = 10            # размер стрелки

PLACE_COLOR = "#aec7e8"
TRANS_COLOR = "#ffbb78"
EDGE_COLOR = "#444444"
TOKEN_COLOR = "#1f1f1f"

# Раскладка узлов (координаты центров) и размер холста для каждой сети.
NET_LAYOUTS: Dict[str, dict] = {
    "left": {
        "size": (620, 520),
        "places": {
            "p3": (110, 60), "p4": (510, 60),
            "p1": (110, 230), "p2": (510, 230),
            "p5": (310, 400),
        },
        "transitions": {
            "a": (110, 145), "b": (510, 145),
            "c": (310, 315), "d": (310, 470),
        },
    },
    "right": {
        "size": (620, 520),
        "places": {
            "p1": (310, 45),
            "p2": (150, 160), "p3": (470, 160),
            "p4": (150, 300), "p5": (470, 300),
            "p6": (310, 455),
        },
        "transitions": {
            "t1": (310, 105),
            "t2": (150, 230), "t3": (470, 230),
            "t4": (310, 380),
        },
    },
}

# Дополнительные маршруты (точки излома) для «обратных» дуг, чтобы они шли по
# краю и не пересекали узлы. Ключ — пара (источник, приёмник).
ROUTES: Dict[str, Dict[Tuple[str, str], List[Tuple[int, int]]]] = {
    "left": {
        ("d", "p3"): [(60, 470), (60, 60)],
        ("d", "p4"): [(560, 470), (560, 60)],
    },
}


# --------------------------------------------------------------------- #
#  Вспомогательные функции
# --------------------------------------------------------------------- #
def node_radius(name: str, places: Dict[str, Tuple[int, int]]) -> int:
    """Приблизительный «радиус» узла для обрезки линий у его границы."""
    return PLACE_R if name in places else TRANS_H / 2


def _arrowhead(canvas, ex, ey, ux, uy, color=EDGE_COLOR, size=ARROW):
    bx, by = ex - ux * size, ey - uy * size
    px, py = -uy, ux
    canvas.create_polygon(
        ex, ey,
        bx + px * size * 0.45, by + py * size * 0.45,
        bx - px * size * 0.45, by - py * size * 0.45,
        fill=color, outline=color,
    )


def _arrow_line(canvas, pts, r1, r2, label="", color=EDGE_COLOR, width=2, dash=None):
    """Рисует ломаную (pts) со стрелкой на конце; обрезает концы у границ узлов."""
    if len(pts) < 2:
        return
    # обрезаем начало по первому сегменту
    (x0, y0), (x1, y1) = pts[0], pts[1]
    dx, dy = x1 - x0, y1 - y0
    l0 = math.hypot(dx, dy) or 1.0
    sx, sy = x0 + dx / l0 * r1, y0 + dy / l0 * r1
    # обрезаем конец по последнему сегменту
    (a0, b0), (a1, b1) = pts[-2], pts[-1]
    dx, dy = a1 - a0, b1 - b0
    l1 = math.hypot(dx, dy) or 1.0
    ux, uy = dx / l1, dy / l1
    ex, ey = a1 - ux * r2, b1 - uy * r2

    poly = [(sx, sy)] + list(pts[1:-1]) + [(ex, ey)]
    flat = [c for p in poly for c in p]
    canvas.create_line(*flat, fill=color, width=width, dash=dash)
    _arrowhead(canvas, ex, ey, ux, uy, color)

    if label:
        mx = (pts[0][0] + pts[-1][0]) / 2
        my = (pts[0][1] + pts[-1][1]) / 2
        canvas.create_text(mx, my, text=label, fill="#b00000",
                           font=("Arial", 9, "bold"))


def _edges(net: PetriNet, net_key: str):
    """Список дуг: (источник, приёмник, маршрут-изломы или None)."""
    routes = ROUTES.get(net_key, {})
    edges = []
    for t_name, spec in net.transitions.items():
        for p in spec["in"]:
            edges.append((p, t_name, routes.get((p, t_name))))
        for p in spec["out"]:
            edges.append((t_name, p, routes.get((t_name, p))))
    return edges


def _draw_tokens(canvas, x, y, n):
    """Рисует n фишек внутри места; ω — бесконечность."""
    if n == OMEGA:
        canvas.create_text(x, y, text="ω", fill=TOKEN_COLOR,
                           font=("Arial", 12, "bold"))
        return
    if n == 0:
        return
    if n >= 5:
        canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=TOKEN_COLOR)
        canvas.create_text(x + 11, y + 11, text=str(n), fill=TOKEN_COLOR,
                           font=("Arial", 10, "bold"))
        return
    spots = {
        1: [(0, 0)],
        2: [(-7, 0), (7, 0)],
        3: [(0, -7), (-7, 7), (7, 7)],
        4: [(-7, -7), (7, -7), (-7, 7), (7, 7)],
    }[n]
    for dx, dy in spots:
        canvas.create_oval(x + dx - 4, y + dy - 4, x + dx + 4, y + dy + 4,
                           fill=TOKEN_COLOR)


# --------------------------------------------------------------------- #
#  Отрисовка сети
# --------------------------------------------------------------------- #
def draw_net(canvas, net: PetriNet, net_key: str,
             marking: Optional[dict] = None) -> None:
    """Рисует структуру сети с начальной (или заданной) маркировкой."""
    canvas.delete("all")
    layout = NET_LAYOUTS.get(net_key)
    if layout is None:
        raise ValueError(f"Нет раскладки для сети {net_key!r}")
    places: Dict[str, Tuple[int, int]] = layout["places"]
    trans: Dict[str, Tuple[int, int]] = layout["transitions"]
    w, h = layout["size"]
    canvas.config(width=w, height=h, scrollregion=(0, 0, w, h))

    marking = marking or net.initial_marking

    # дуги — под узлами
    for src, dst, route in _edges(net, net_key):
        src_pos = places.get(src) or trans.get(src)
        dst_pos = places.get(dst) or trans.get(dst)
        pts = [src_pos] + (route or []) + [dst_pos]
        _arrow_line(canvas, pts, node_radius(src, places), node_radius(dst, places))

    # переходы — прямоугольники
    for name, (x, y) in trans.items():
        canvas.create_rectangle(x - TRANS_W // 2, y - TRANS_H // 2,
                                x + TRANS_W // 2, y + TRANS_H // 2,
                                fill=TRANS_COLOR, outline="#333333")
        canvas.create_text(x, y, text=name, font=("Arial", 10, "bold"))

    # места — круги + подписи + фишки
    for name, (x, y) in places.items():
        canvas.create_oval(x - PLACE_R, y - PLACE_R, x + PLACE_R, y + PLACE_R,
                           fill=PLACE_COLOR, outline="#333333")
        canvas.create_text(x, y - PLACE_R - 12, text=name,
                           font=("Arial", 10, "bold"))
        _draw_tokens(canvas, x, y, marking.get(name, 0))

    canvas.create_text(w / 2, h - 12,
                       text=f"M0 = {net.format_marking(net.initial_marking)}",
                       fill="#555555", font=("Arial", 9, "italic"))


# --------------------------------------------------------------------- #
#  Отрисовка графа достижимости
# --------------------------------------------------------------------- #
def _layout_graph(graph) -> Dict[Tuple, Tuple[int, int]]:
    """Раскладка узлов графа достижимости по слоям (BFS от корня)."""
    depth = {graph.root: 0}
    q = deque([graph.root])
    while q:
        m = q.popleft()
        for _t, nxt in graph.adj.get(m, []):
            if nxt not in depth:
                depth[nxt] = depth[m] + 1
                q.append(nxt)

    layers = defaultdict(list)
    for m, d in depth.items():
        layers[d].append(m)

    pos = {}
    max_depth = max(layers) if layers else 0
    y_step = 460.0 / (max_depth + 1) if max_depth else 460.0
    for d in sorted(layers):
        nodes = sorted(layers[d], key=lambda m: str(m))
        n = len(nodes)
        y = 45 + d * y_step
        for i, m in enumerate(nodes):
            x = 680.0 * (i + 1) / (n + 1)
            pos[m] = (x, y)
    return pos


def draw_reachability_graph(canvas, net: PetriNet, graph) -> None:
    """Рисует граф достижимости: маркировки — узлы, переходы — подписи дуг."""
    canvas.delete("all")
    w, h = 680, 500
    canvas.config(width=w, height=h, scrollregion=(0, 0, w, h))

    pos = _layout_graph(graph)

    # дуги
    for src, t_name, dst in graph.edges:
        (x1, y1), (x2, y2) = pos[src], pos[dst]
        _arrow_line(canvas, [(x1, y1), (x2, y2)], 16, 16, label=t_name)

    # узлы
    for node, (x, y) in pos.items():
        label = net.format_marking(node)
        tw = max(74, 8 * len(label) + 10)
        th = 30
        canvas.create_rectangle(x - tw / 2, y - th / 2, x + tw / 2, y + th / 2,
                                fill="#98df8a", outline="#333333")
        canvas.create_text(x, y, text=label, font=("Arial", 9, "bold"))
