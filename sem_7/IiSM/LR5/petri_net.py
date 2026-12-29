# -*- coding: utf-8 -*-
"""
Модуль petri_net.py — ядро модели классических P/T-сетей Петри.

Содержит:
  * OMEGA — специальное значение, обозначающее «бесконечно много фишек» (ω),
    используется в coverability-графе для обнаружения неограниченности;
  * класс PetriNet — места, переходы, дуги с кратностями, начальная маркировка,
    разрешённость и срабатывание переходов, структурная классификация.

Представление данных:
  * Маркировка снаружи — словарь {имя_места: число_фишек};
  * внутри (для графа достижимости) — кортеж чисел в фиксированном порядке мест.

Переход задаётся словарём:
    { "имя_перехода": {"in": {место: кратность}, "out": {место: кратность}} }
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

# ω — «бесконечность» для coverability-графа (сеть неограниченная).
OMEGA = float("inf")

# Маркировка — словарь: имя места -> число фишек.
Marking = Dict[str, int]


class PetriNet:
    """Классическая P/T-сеть Петри (места, переходы, взвешенные дуги)."""

    def __init__(
        self,
        name: str,
        places: List[str],
        transitions: Dict[str, Dict[str, Dict[str, int]]],
        initial: Dict[str, int],
        description: str = "",
        expected: Optional[Dict] = None,
    ):
        self.name = name
        self.places = list(places)              # фиксированный порядок мест
        self.transitions = transitions          # сохраняет порядок вставки
        self.initial_marking = self.normalize(initial)
        self.description = description
        self.expected = expected or {}          # теоретически ожидаемые свойства

        self._pidx = {p: i for i, p in enumerate(self.places)}
        self._validate()

    # ------------------------------------------------------------------ #
    #  Валидация и служебные методы
    # ------------------------------------------------------------------ #
    def _validate(self) -> None:
        for t_name, t in self.transitions.items():
            for p, w in list(t["in"].items()) + list(t["out"].items()):
                if p not in self._pidx:
                    raise ValueError(f"Переход {t_name}: неизвестное место {p!r}")
                if w <= 0:
                    raise ValueError(
                        f"Переход {t_name}: кратность дуги к месту {p} должна быть > 0"
                    )
        for p, v in self.initial_marking.items():
            if p not in self._pidx:
                raise ValueError(f"Начальная маркировка: неизвестное место {p!r}")
            if v < 0:
                raise ValueError(f"Начальная маркировка: отрицательное число фишек в {p}")

    def normalize(self, marking: Marking) -> Marking:
        """Возвращает маркировку со всеми местами (недостающие места — 0 фишек)."""
        return {p: marking.get(p, 0) for p in self.places}

    def transition_names(self) -> List[str]:
        return list(self.transitions.keys())

    # --- размерность сети --- #
    @property
    def n_places(self) -> int:
        return len(self.places)

    @property
    def n_transitions(self) -> int:
        return len(self.transitions)

    @property
    def n_arcs(self) -> int:
        """Число дуг: каждая пара (место, переход) считается один раз."""
        return sum(len(t["in"]) + len(t["out"]) for t in self.transitions.values())

    # --- пред-/пост-множества мест --- #
    def place_inputs(self, place: str) -> List[str]:
        """Переходы, для которых place — выходное место (т.е. входные дуги в место)."""
        return [t for t, d in self.transitions.items() if place in d["out"]]

    def place_outputs(self, place: str) -> List[str]:
        """Переходы, для которых place — входное место (выходные дуги из места)."""
        return [t for t, d in self.transitions.items() if place in d["in"]]

    # ------------------------------------------------------------------ #
    #  Разрешённость и срабатывание
    # ------------------------------------------------------------------ #
    def _to_tuple(self, marking: Marking) -> Tuple:
        return tuple(marking.get(p, 0) for p in self.places)

    def _from_tuple(self, t: Tuple) -> Marking:
        return {p: t[i] for i, p in enumerate(self.places)}

    def _enabled_tuple(self, t_name: str, m: Tuple) -> bool:
        t = self.transitions[t_name]
        for p, w in t["in"].items():
            if m[self._pidx[p]] < w:
                return False
        return True

    def _fire_tuple(self, t_name: str, m: Tuple) -> Tuple:
        t = self.transitions[t_name]
        result = list(m)
        for p, w in t["in"].items():
            result[self._pidx[p]] -= w
        for p, w in t["out"].items():
            result[self._pidx[p]] += w
        return tuple(result)

    def is_enabled(self, t_name: str, marking: Marking) -> bool:
        """Переход разрешён, если во всех входных местах фишек >= кратности дуги."""
        return self._enabled_tuple(t_name, self._to_tuple(marking))

    def enabled_transitions(self, marking: Marking) -> List[str]:
        """Список всех разрешённых переходов (в порядке объявления)."""
        m = self._to_tuple(marking)
        return [t for t in self.transitions if self._enabled_tuple(t, m)]

    def fire(self, t_name: str, marking: Marking) -> Marking:
        """Срабатывание перехода: M' = M − •t + t•. Требует разрешённости."""
        assert t_name in self.transitions, f"Нет такого перехода: {t_name}"
        m = self._to_tuple(marking)
        assert self._enabled_tuple(t_name, m), f"Переход {t_name} не разрешён"
        new_m = self._fire_tuple(t_name, m)
        assert all(v >= 0 for v in new_m), "После срабатывания маркировка отрицательна!"
        return self._from_tuple(new_m)

    def fire_sequence(
        self, seq: Iterable[str], marking: Optional[Marking] = None
    ) -> Marking:
        """Последовательное срабатывание переходов из списка seq."""
        m = self.normalize(marking if marking is not None else self.initial_marking)
        for t in seq:
            m = self.fire(t, m)
        return m

    # ------------------------------------------------------------------ #
    #  Структурная классификация
    # ------------------------------------------------------------------ #
    def is_ordinary(self) -> bool:
        """Обыкновенная сеть: все кратности дуг равны 1 (иначе — обобщённая)."""
        for t in self.transitions.values():
            for w in list(t["in"].values()) + list(t["out"].values()):
                if w != 1:
                    return False
        return True

    def is_pure(self) -> bool:
        """Чистая сеть: нет петель (место не входит одновременно в •t и t•)."""
        for t in self.transitions.values():
            if set(t["in"]) & set(t["out"]):
                return False
        return True

    def is_state_machine(self) -> bool:
        """State machine: каждый переход имеет ровно одно входное и одно выходное место."""
        for t in self.transitions.values():
            if len(t["in"]) != 1 or len(t["out"]) != 1:
                return False
        return True

    def is_marked_graph(self) -> bool:
        """Marked graph (T-граф): каждое место имеет ровно один входной и один выходной переход."""
        for p in self.places:
            if len(self.place_inputs(p)) != 1 or len(self.place_outputs(p)) != 1:
                return False
        return True

    def is_free_choice(self) -> bool:
        """Сеть свободного выбора: для любой дуги (p, t) либо |p•| = 1, либо |•t| = 1."""
        for t_name, t in self.transitions.items():
            for p in t["in"]:
                if len(self.place_outputs(p)) > 1 and len(t["in"]) > 1:
                    return False
        return True

    # ------------------------------------------------------------------ #
    #  Печать
    # ------------------------------------------------------------------ #
    def describe_arcs(self) -> str:
        """Текстовое описание дуг для отчёта."""
        lines = []
        for t_name, t in self.transitions.items():
            ins = ", ".join(f"{p}×{w}" if w != 1 else p for p, w in t["in"].items()) or "∅"
            outs = ", ".join(f"{p}×{w}" if w != 1 else p for p, w in t["out"].items()) or "∅"
            lines.append(f"    {t_name}: {{{ins}}}  ->  {{{outs}}}")
        return "\n".join(lines)

    def format_marking(self, m) -> str:
        """Печать маркировки (словарь или кортеж): только непустые места, ω — бесконечность."""
        if isinstance(m, dict):
            items = list(m.items())
        else:
            items = [(self.places[i], v) for i, v in enumerate(m)]
        parts = []
        for p, v in items:
            if v == 0:
                continue
            s = "ω" if v == OMEGA else str(v)
            parts.append(f"{p}={s}")
        return "{" + ", ".join(parts) + "}" if parts else "{∅}"

    def __repr__(self) -> str:
        return (
            f"<PetriNet {self.name}: {self.n_places} мест, "
            f"{self.n_transitions} переходов>"
        )
