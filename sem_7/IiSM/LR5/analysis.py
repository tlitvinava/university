# -*- coding: utf-8 -*-
"""
Модуль analysis.py — анализ сетей Петри.

Строит граф (диаграмму) достижимости по алгоритму coverability (Карпа–Миллера),
вычисляет динамические свойства (ограниченность, безопасность, живость,
обратимость, тупики), проверяет достижимость целевой маркировки, находит
параллельные и конфликтующие переходы, формирует текстовый отчёт со сравнением
полученных и теоретически ожидаемых свойств.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from petri_net import PetriNet, OMEGA


# --------------------------------------------------------------------- #
#  Граф достижимости
# --------------------------------------------------------------------- #
@dataclass
class ReachabilityGraph:
    root: Tuple
    nodes: Set[Tuple]
    edges: List[Tuple[Tuple, str, Tuple]]        # (откуда, переход, куда)
    adj: Dict[Tuple, List[Tuple[str, Tuple]]]    # откуда -> [(переход, куда)]
    truncated: bool = False                      # достигнут лимит маркировок
    has_omega: bool = False                      # есть ω => сеть неограниченная


def _cover(m2: Tuple, current: Tuple, parent: Dict) -> Tuple:
    """Карп–Миллер: если m2 покрывает предка на пути из корня,
    то в «растущие» места ставим ω (гарантирует конечность графа)."""
    path = []
    node = current
    while node is not None:
        path.append(node)
        node = parent.get(node)

    result = list(m2)
    changed = True
    while changed:
        changed = False
        for anc in path:
            if anc is None:
                continue
            if all(result[i] >= anc[i] for i in range(len(result))):
                for i in range(len(result)):
                    if result[i] > anc[i] and result[i] != OMEGA:
                        result[i] = OMEGA
                        changed = True
    return tuple(result)


def build_reachability_graph(
    net: PetriNet,
    max_markings: int = 100_000,
    max_tokens: int = 100_000,
) -> ReachabilityGraph:
    """Строит coverability-граф из начальной маркировки.

    Защита от бесконечного роста:
      * coverability-компоненты (ω) — стандартный способ для P/T-сетей;
      * лимиты max_markings (число маркировок) и max_tokens (макс. фишек в месте).
    """
    root = net._to_tuple(net.initial_marking)
    nodes = {root}
    adj: Dict[Tuple, List] = {root: []}
    parent: Dict[Tuple, Optional[Tuple]] = {root: None}
    edges: List[Tuple[Tuple, str, Tuple]] = []
    queue = deque([root])
    truncated = False

    while queue:
        m = queue.popleft()
        if len(nodes) > max_markings:
            truncated = True
            break
        for t_name in net.transition_names():
            if not net._enabled_tuple(t_name, m):
                continue
            m2 = net._fire_tuple(t_name, m)
            # страховка: чрезмерный рост отдельного места трактуем как ω
            m2 = tuple(OMEGA if 0 < v < OMEGA and v > max_tokens else v for v in m2)
            # coverability: сравниваем с предками на пути из корня
            m2 = _cover(m2, m, parent)
            if m2 not in nodes:
                nodes.add(m2)
                parent[m2] = m
                adj[m2] = []
                queue.append(m2)
            edges.append((m, t_name, m2))
            adj[m].append((t_name, m2))

    has_omega = any(OMEGA in node for node in nodes)
    return ReachabilityGraph(root, nodes, edges, adj, truncated, has_omega)


# --------------------------------------------------------------------- #
#  Результат анализа
# --------------------------------------------------------------------- #
@dataclass
class AnalysisResult:
    net: PetriNet
    graph: ReachabilityGraph
    deadlock_markings: List[Tuple]
    dead_transitions: List[str]
    bounded: bool
    bound_k: Optional[int]          # макс. число фишек в месте (если ограничена)
    safe: bool
    live_transitions: Dict[str, bool]
    live: bool
    reversible: bool
    parallel_markings: List[Tuple[Tuple, List[str]]]
    commuting_pairs: Dict[Tuple[str, str], bool]
    conflicts_structural: List[Tuple[str, str]]
    conflicts_observed: List[Tuple[Tuple, Tuple[str, str]]]


def _reachable_from(graph: ReachabilityGraph, start: Tuple) -> Set[Tuple]:
    """Множество маркировок, достижимых из start (BFS по графу)."""
    seen = {start}
    dq = deque([start])
    while dq:
        cur = dq.popleft()
        for _t, nxt in graph.adj.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                dq.append(nxt)
    return seen


def _is_live(net: PetriNet, graph: ReachabilityGraph, t_name: str) -> bool:
    """Живость L4: из любой достижимой маркировки можно добраться до маркировки,
    где переход t_name разрешён."""
    for m in graph.nodes:
        if not any(net._enabled_tuple(t_name, r) for r in _reachable_from(graph, m)):
            return False
    return True


def analyze(
    net: PetriNet,
    max_markings: int = 100_000,
    max_tokens: int = 100_000,
) -> AnalysisResult:
    """Полный динамический анализ сети."""
    graph = build_reachability_graph(net, max_markings, max_tokens)
    nodes = graph.nodes
    tnames = net.transition_names()

    # Тупиковые маркировки (нет ни одного разрешённого перехода).
    deadlocks = [
        m for m in nodes
        if not any(net._enabled_tuple(t, m) for t in tnames)
    ]

    # Мёртвые переходы (не разрешены ни в одной достижимой маркировке).
    dead_trans = [
        t for t in tnames
        if not any(net._enabled_tuple(t, m) for m in nodes)
    ]

    # Ограниченность / безопасность.
    if graph.has_omega:
        bounded, bound_k, safe = False, None, False
    else:
        bound_k = max((max(m) for m in nodes), default=0)
        bounded = True
        safe = bound_k <= 1

    # Живость каждого перехода и сети в целом.
    live_transitions = {t: _is_live(net, graph, t) for t in tnames}
    live = all(live_transitions.values())

    # Обратимость: из любой достижимой маркировки достижима M0.
    reversible = all(graph.root in _reachable_from(graph, m) for m in nodes)

    # Маркировки, где одновременно разрешено несколько переходов.
    parallel: List[Tuple[Tuple, List[str]]] = []
    for m in nodes:
        en = [t for t in tnames if net._enabled_tuple(t, m)]
        if len(en) >= 2:
            parallel.append((m, en))

    # Коммутативность пар параллельно разрешённых переходов.
    commuting: Dict[Tuple[str, str], bool] = {}
    for m, en in parallel:
        for i in range(len(en)):
            for j in range(i + 1, len(en)):
                a, b = en[i], en[j]
                key = tuple(sorted((a, b)))
                if key in commuting:
                    continue
                m_ab = net._fire_tuple(b, net._fire_tuple(a, m))
                m_ba = net._fire_tuple(a, net._fire_tuple(b, m))
                commuting[key] = (m_ab == m_ba)

    # Структурные конфликты (общее входное место у пары переходов).
    conflicts_struct: List[Tuple[str, str]] = []
    for i in range(len(tnames)):
        for j in range(i + 1, len(tnames)):
            a, b = tnames[i], tnames[j]
            if set(net.transitions[a]["in"]) & set(net.transitions[b]["in"]):
                conflicts_struct.append((a, b))

    # Наблюдаемые конфликты (оба разрешены в одной маркировке и делят вход).
    conflicts_obs: List[Tuple[Tuple, Tuple[str, str]]] = []
    for m in nodes:
        en = [t for t in tnames if net._enabled_tuple(t, m)]
        for a, b in conflicts_struct:
            if a in en and b in en:
                conflicts_obs.append((m, (a, b)))

    return AnalysisResult(
        net=net,
        graph=graph,
        deadlock_markings=deadlocks,
        dead_transitions=dead_trans,
        bounded=bounded,
        bound_k=bound_k,
        safe=safe,
        live_transitions=live_transitions,
        live=live,
        reversible=reversible,
        parallel_markings=parallel,
        commuting_pairs=commuting,
        conflicts_structural=conflicts_struct,
        conflicts_observed=conflicts_obs,
    )


# --------------------------------------------------------------------- #
#  Достижимость целевой маркировки
# --------------------------------------------------------------------- #
def check_target(net: PetriNet, result: AnalysisResult, target: Dict[str, int]):
    """Проверяет, достижима ли целевая маркировка.

    Возвращает (exact, coverable):
      * exact     — точное совпадение с маркировкой в графе;
      * coverable — покрывается какой-либо маркировкой (в т.ч. ω-маркировкой).
    """
    tgt = net._to_tuple(net.normalize(target))
    exact = tgt in result.graph.nodes
    coverable = any(
        all(node[i] >= tgt[i] for i in range(len(tgt)))
        for node in result.graph.nodes
    )
    return exact, coverable


# --------------------------------------------------------------------- #
#  Классификация
# --------------------------------------------------------------------- #
def classify(net: PetriNet, result: AnalysisResult) -> List[str]:
    """Совокупная классификация сети (структурная + динамическая)."""
    labels = [
        "обыкновенная" if net.is_ordinary() else "обобщённая (есть кратности)",
        "чистая" if net.is_pure() else "нечистая (есть петли)",
        "state machine" if net.is_state_machine() else "не state machine",
        "marked graph (T-граф)" if net.is_marked_graph() else "не marked graph",
        "свободного выбора" if net.is_free_choice() else "не свободного выбора",
    ]
    if result.bounded:
        labels.append(f"{result.bound_k}-ограниченная")
        labels.append("безопасная (1-ограниченная)" if result.safe else "не безопасная")
    else:
        labels.append("неограниченная")
        labels.append("не безопасная")
    labels.append("живая" if result.live else "не живая")
    labels.append("обратимая" if result.reversible else "не обратимая")
    return labels


# --------------------------------------------------------------------- #
#  Отчёт
# --------------------------------------------------------------------- #
def _cmp(label: str, computed, expected) -> str:
    ok = "СОВПАДАЕТ" if computed == expected else "НЕ СОВПАДАЕТ"
    return f"      {label:24s} получено={str(computed):8s} ожидалось={str(expected):8s} -> {ok}"


def format_report(
    net: PetriNet,
    result: AnalysisResult,
    target_marking: Optional[Dict[str, int]] = None,
    show_graph: bool = False,
) -> str:
    """Полный текстовый отчёт по сети."""
    g = result.graph
    L: List[str] = []
    sep = "=" * 72
    L.append(sep)
    L.append(f"ОТЧЁТ ПО СЕТИ: {net.name}")
    L.append(sep)
    if net.description:
        L.append("Описание: " + net.description)
        L.append("")

    # --- структурные характеристики --- #
    L.append("Характеристики сети:")
    L.append(f"  число мест:      {net.n_places}")
    L.append(f"  число переходов: {net.n_transitions}")
    L.append(f"  число дуг:       {net.n_arcs}")
    L.append(f"  начальная маркировка M0: {net.format_marking(net.initial_marking)}")
    L.append("")
    L.append("Принятые дуги (•t -> t -> t•):")
    L.append(net.describe_arcs())
    L.append("")

    # --- граф достижимости --- #
    L.append("Граф достижимости:")
    L.append(f"  число достижимых маркировок: {len(g.nodes)}")
    if g.truncated:
        L.append("  ВНИМАНИЕ: достигнут лимит маркировок — граф усечён.")
    if g.has_omega:
        L.append("  ВНИМАНИЕ: в графе есть ω-компоненты — сеть НЕОГРАНИЧЕННАЯ.")

    # --- сравнение с теорией --- #
    exp = net.expected
    if exp:
        L.append("")
        L.append("Сравнение с теоретическими ожиданиями:")
        if "n_reachable" in exp:
            L.append(_cmp("число достижимых", len(g.nodes), exp["n_reachable"]))
        if "bounded" in exp:
            L.append(_cmp("ограниченность", result.bounded, exp["bounded"]))
        if "k" in exp:
            L.append(_cmp("k-ограниченность", result.bound_k, exp["k"]))
        if "safe" in exp:
            L.append(_cmp("безопасность", result.safe, exp["safe"]))
        if "live" in exp:
            L.append(_cmp("живость", result.live, exp["live"]))
        if "reversible" in exp:
            L.append(_cmp("обратимость", result.reversible, exp["reversible"]))
        if "n_deadlocks" in exp:
            L.append(_cmp("число тупиков", len(result.deadlock_markings), exp["n_deadlocks"]))
        if "class" in exp:
            L.append(f"      {'класс сети':24s} (см. ниже список классов)")
            L.append(f"      {'':24s} теоретически: {exp['class']}")

    # --- свойства --- #
    L.append("")
    L.append("Свойства:")
    L.append(f"  ограниченность: {result.bounded} "
             + (f"({result.bound_k}-ограниченная)" if result.bounded else ""))
    L.append(f"  безопасность:   {result.safe}")
    L.append("  живость переходов:")
    for t, lv in result.live_transitions.items():
        L.append(f"      {t}: жив = {lv}")
    L.append(f"  сеть живая:     {result.live}")
    L.append(f"  обратимость:    {result.reversible}")
    L.append(f"  мёртвые переходы: {result.dead_transitions if result.dead_transitions else 'нет'}")

    L.append("")
    L.append("Тупиковые маркировки (нет разрешённых переходов):")
    if result.deadlock_markings:
        for m in result.deadlock_markings:
            L.append(f"    {net.format_marking(m)}")
    else:
        L.append("    нет")

    # --- классификация --- #
    L.append("")
    L.append("Классы сети:")
    for i, c in enumerate(classify(net, result), 1):
        L.append(f"    {i}. {c}")

    # --- параллелизм --- #
    L.append("")
    L.append("Параллельное срабатывание:")
    if result.parallel_markings:
        for m, en in result.parallel_markings:
            L.append(f"    в {net.format_marking(m)} разрешены одновременно: {', '.join(en)}")
        for (a, b), comm in result.commuting_pairs.items():
            L.append(f"    пара ({a}, {b}) коммутирует (независимы): {comm}")
    else:
        L.append("    нет маркировок с несколькими одновременно разрешёнными переходами")

    # --- конфликты --- #
    L.append("")
    L.append("Конфликты переходов:")
    if result.conflicts_structural:
        L.append("  структурные (общее входное место): " + ", ".join(map(str, result.conflicts_structural)))
        if result.conflicts_observed:
            for m, (a, b) in result.conflicts_observed:
                L.append(f"    наблюдаемый конфликт в {net.format_marking(m)}: {a} vs {b}")
        else:
            L.append("  фактических конфликтов в достижимых маркировках не возникает")
    else:
        L.append("    нет (переходы не имеют общих входных мест)")

    # --- целевая маркировка --- #
    if target_marking is not None:
        tgt = net.normalize(target_marking)
        exact, coverable = check_target(net, result, target_marking)
        L.append("")
        L.append("Проверка целевой маркировки:")
        L.append(f"  целевая маркировка: {net.format_marking(tgt)}")
        if exact:
            L.append("  РЕЗУЛЬТАТ: ДОСТИЖИМА (точное совпадение в графе достижимости).")
        elif coverable:
            L.append("  РЕЗУЛЬТАТ: ПОКРЫВАЕТСЯ (достижима по coverability, через ω-компоненту).")
        else:
            L.append("  РЕЗУЛЬТАТ: НЕДОСТИЖИМА.")

    # --- граф в текстовом виде --- #
    if show_graph:
        L.append("")
        L.append("Граф достижимости (маркировка --переход--> маркировка):")
        for src, t, dst in g.edges:
            L.append(f"    {net.format_marking(src):22s} --{t}--> {net.format_marking(dst)}")
        L.append("")
        L.append("Все достижимые маркировки:")
        for m in sorted(g.nodes, key=lambda x: (str(x),)):
            L.append(f"    {net.format_marking(m)}")

    L.append(sep)
    return "\n".join(L)
