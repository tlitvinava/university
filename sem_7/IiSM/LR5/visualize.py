# -*- coding: utf-8 -*-
"""
visualize.py — НЕобязательная графическая визуализация сетей Петри
и их графов достижимости.

Требует установки (только для этого модуля):
    pip install networkx matplotlib

Основная программа работает и без них (текстовый вывод).
"""
from __future__ import annotations

from typing import Optional

from analysis import AnalysisResult
from petri_net import OMEGA, PetriNet


def draw_net(net: PetriNet, filename: Optional[str] = None) -> None:
    """Рисует структуру сети: места — круги, переходы — прямоугольники."""
    import matplotlib.pyplot as plt
    import networkx as nx

    g = nx.DiGraph()
    for p in net.places:
        g.add_node(("p", p), kind="place", label=p)
    for t in net.transition_names():
        g.add_node(("t", t), kind="trans", label=t)
    for t_name, t in net.transitions.items():
        for p, w in t["in"].items():
            g.add_edge(("p", p), ("t", t_name), weight=w)
        for p, w in t["out"].items():
            g.add_edge(("t", t_name), ("p", p), weight=w)

    pos = nx.spring_layout(g, seed=42)
    place_nodes = [n for n, d in g.nodes(data=True) if d["kind"] == "place"]
    trans_nodes = [n for n, d in g.nodes(data=True) if d["kind"] == "trans"]

    plt.figure(figsize=(8, 6))
    nx.draw_networkx_nodes(g, pos, nodelist=place_nodes, node_shape="o",
                           node_color="#aec7e8", node_size=1200)
    nx.draw_networkx_nodes(g, pos, nodelist=trans_nodes, node_shape="s",
                           node_color="#ffbb78", node_size=900)
    nx.draw_networkx_edges(g, pos, arrows=True, arrowsize=18)
    nx.draw_networkx_labels(g, pos, labels={n: d["label"] for n, d in g.nodes(data=True)})
    edge_labels = {(u, v): d.get("weight", "") for u, v, d in g.edges(data=True)}
    edge_labels = {k: (v if v != 1 else "") for k, v in edge_labels.items()}
    nx.draw_networkx_edge_labels(g, pos, edge_labels=edge_labels, font_color="red")

    plt.title(f"Сеть Петри: {net.name}\nM0 = {net.format_marking(net.initial_marking)}")
    plt.axis("off")
    if filename:
        plt.savefig(filename)
        print(f"Сохранено: {filename}")
    else:
        plt.show()


def draw_reachability(result: AnalysisResult, filename: Optional[str] = None) -> None:
    """Рисует граф достижимости сети."""
    import matplotlib.pyplot as plt
    import networkx as nx

    net = result.net
    g = nx.DiGraph()
    labels = {}
    for node in result.graph.nodes:
        labels[node] = net.format_marking(node)
        g.add_node(node)
    for src, t, dst in result.graph.edges:
        g.add_edge(src, dst, transition=t)

    pos = nx.spring_layout(g, seed=7)
    plt.figure(figsize=(8, 6))
    nx.draw_networkx_nodes(g, pos, node_color="#98df8a", node_size=1600)
    nx.draw_networkx_edges(g, pos, arrows=True, arrowsize=18)
    nx.draw_networkx_labels(g, pos, labels=labels)
    edge_labels = {(u, v): d["transition"] for u, v, d in g.edges(data=True)}
    nx.draw_networkx_edge_labels(g, pos, edge_labels=edge_labels, font_color="blue")

    plt.title(f"Граф достижимости: {net.name}")
    plt.axis("off")
    if filename:
        plt.savefig(filename)
        print(f"Сохранено: {filename}")
    else:
        plt.show()
