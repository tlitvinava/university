# -*- coding: utf-8 -*-
"""
tests.py — assert-тесты корректности работы с сетями Петри.

Запуск:  python tests.py

Проверяются:
  * маркировки неотрицательны;
  * срабатывание корректно уменьшает входные и увеличивает выходные места
    по кратностям (баланс Δ = Σout − Σin);
  * повторный запуск анализа на тех же данных даёт те же результаты;
  * ожидаемые характеристики левой и правой сетей (число достижимых маркировок,
    ограниченность, безопасность, живость, обратимость, тупики);
  * коммутативность параллельных переходов;
  * обнаружение неограниченной сети через coverability-граф (ω).
"""
from __future__ import annotations

import sys

# Вывод в UTF-8 (см. комментарий в main.py).
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import analysis
import networks
from petri_net import PetriNet


def test_fire_left():
    """Срабатывание переходов левой сети и баланс фишек."""
    net = networks.LEFT_NET
    m0 = net.initial_marking

    # a: p3 -> p1
    m1 = net.fire("a", m0)
    assert m1 == {"p1": 1, "p2": 0, "p3": 0, "p4": 1, "p5": 0}, m1
    assert all(v >= 0 for v in m1.values()), "отрицательная маркировка"

    # баланс: суммарно фишек было 2, стало 2 (1 ушло из p3, 1 пришло в p1)
    assert sum(m0.values()) == 2 and sum(m1.values()) == 2

    # последовательность a, b даёт {p1, p2}
    m2 = net.fire_sequence(["a", "b"])
    assert m2 == {"p1": 1, "p2": 1, "p3": 0, "p4": 0, "p5": 0}, m2

    # далее c -> {p5}, затем d -> возврат к M0
    m3 = net.fire("c", m2)
    assert m3["p5"] == 1 and m3["p1"] == 0 and m3["p2"] == 0
    m4 = net.fire("d", m3)
    assert m4 == net.initial_marking, "сеть должна вернуться к начальной маркировке"


def test_enabled():
    net = networks.LEFT_NET
    assert set(net.enabled_transitions(net.initial_marking)) == {"a", "b"}
    assert not net.is_enabled("c", net.initial_marking)
    assert not net.is_enabled("d", net.initial_marking)


def test_balance_arc_multiplicity():
    """Проверка учёта кратностей на обобщённой сети."""
    net = PetriNet(
        name="тест-кратности",
        places=["p", "q"],
        transitions={"t": {"in": {"p": 2}, "out": {"q": 3}}},
        initial={"p": 5},
    )
    m = net.fire("t", net.initial_marking)
    assert m["p"] == 3 and m["q"] == 3, m
    # Δ = Σout − Σin = 3 − 2 = +1
    assert sum(m.values()) - sum(net.initial_marking.values()) == 1


def test_left_properties():
    net = networks.LEFT_NET
    r = analysis.analyze(net)
    assert len(r.graph.nodes) == 5, len(r.graph.nodes)
    assert r.bounded and r.bound_k == 1 and r.safe
    assert r.live
    assert r.reversible
    assert r.deadlock_markings == []
    assert r.dead_transitions == []
    # структурная классификация
    assert net.is_ordinary() and net.is_pure()
    assert net.is_marked_graph()
    assert net.is_free_choice()
    assert not net.is_state_machine()
    # параллелизм a||b и коммутативность
    assert r.commuting_pairs.get(("a", "b")) is True
    assert r.conflicts_structural == []


def test_right_properties():
    net = networks.RIGHT_NET
    r = analysis.analyze(net)
    assert len(r.graph.nodes) == 6, len(r.graph.nodes)
    assert r.bounded and r.bound_k == 2 and not r.safe
    assert not r.live
    assert not r.reversible
    assert len(r.deadlock_markings) == 1
    # тупик — {p6=2}
    dead = r.deadlock_markings[0]
    assert net.format_marking(dead) == "{p6=2}", net.format_marking(dead)
    assert net.is_ordinary() and net.is_pure()
    assert not net.is_marked_graph()
    assert net.is_free_choice()
    # параллелизм t2||t3
    assert r.commuting_pairs.get(("t2", "t3")) is True
    assert r.conflicts_structural == []


def test_target_reachability():
    for key, net in networks.NETS.items():
        r = analysis.analyze(net)
        tgt = networks.DEFAULT_TARGETS[key]
        exact, coverable = analysis.check_target(net, r, tgt)
        assert exact, (key, tgt)
        assert coverable
    # заведомо недостижимая маркировка для правой сети: {p1=2}
    r = analysis.analyze(networks.RIGHT_NET)
    exact, coverable = analysis.check_target(networks.RIGHT_NET, r, {"p1": 2})
    assert not exact and not coverable


def test_determinism():
    """Повторный анализ даёт те же результаты."""
    for net in (networks.LEFT_NET, networks.RIGHT_NET):
        r1 = analysis.analyze(net)
        r2 = analysis.analyze(net)
        assert len(r1.graph.nodes) == len(r2.graph.nodes)
        assert r1.bounded == r2.bounded and r1.bound_k == r2.bound_k
        assert r1.live == r2.live and r1.reversible == r2.reversible
        assert sorted(map(net.format_marking, r1.deadlock_markings)) == \
               sorted(map(net.format_marking, r2.deadlock_markings))


def test_unbounded_detection():
    """Неограниченная сеть должна обнаруживаться через ω, а не зависать."""
    net = PetriNet(
        name="тест-неограниченная",
        places=["p1", "p2"],
        transitions={"t": {"in": {"p1": 1}, "out": {"p1": 1, "p2": 1}}},
        initial={"p1": 1},
    )
    r = analysis.analyze(net)
    assert r.graph.has_omega, "должна появиться ω-компонента"
    assert not r.bounded
    # и это завершается за конечное число шагов (по построению — уже завершилось)


def main():
    tests = [
        test_fire_left,
        test_enabled,
        test_balance_arc_multiplicity,
        test_left_properties,
        test_right_properties,
        test_target_reachability,
        test_determinism,
        test_unbounded_detection,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  [PASS] {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"  [FAIL] {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  [ERROR] {t.__name__}: {type(e).__name__}: {e}")
    print()
    if failed:
        print(f"Итог: {failed} тест(ов) не пройдено из {len(tests)}")
        sys.exit(1)
    print(f"Итог: все {len(tests)} тестов пройдены.")


if __name__ == "__main__":
    main()
