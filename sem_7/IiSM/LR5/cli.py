# -*- coding: utf-8 -*-
"""
cli.py — консольный вариант лабораторной работы №5 «Сети Петри»
(без графической оболочки; графическая версия запускается через python main.py).

Примеры запуска:
    python cli.py                       # интерактивное меню
    python cli.py --net left            # отчёт по левой сети
    python cli.py --net right --graph   # отчёт + граф достижимости
    python cli.py --net all --report    # отчёты по обеим сетям
    python cli.py --net left --target "p5=1"
    python cli.py --net right --target "p6=2"
"""
from __future__ import annotations

import argparse
import sys
from typing import Dict, Optional

# Вывод в UTF-8, чтобы кириллица корректно отображалась в любом терминале.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import analysis
import networks


# --------------------------------------------------------------------- #
#  Разбор целевой маркировки из строки "p5=1,p1=2"
# --------------------------------------------------------------------- #
def parse_target(s: str) -> Dict[str, int]:
    result: Dict[str, int] = {}
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"Неверный формат маркировки: {part!r} (нужно место=число)")
        k, v = part.split("=", 1)
        result[k.strip()] = int(v.strip())
    return result


# --------------------------------------------------------------------- #
#  Итоговый отчёт по всем сетям (сводка)
# --------------------------------------------------------------------- #
def run_all(targets: Optional[Dict[str, Dict[str, int]]] = None,
            show_graph: bool = False) -> None:
    targets = targets or {}
    for key, net in networks.NETS.items():
        tgt = targets.get(key, networks.DEFAULT_TARGETS[key])
        result = analysis.analyze(net)
        exact, coverable = analysis.check_target(net, result, tgt)
        print(analysis.format_report(net, result, tgt, show_graph))
        print()
        # Итоговая сводка
        print("ИТОГ:")
        print(f"  целевая маркировка {net.format_marking(net.normalize(tgt))}: "
              + ("ДОСТИЖИМА" if exact else ("ПОКРЫВАЕТСЯ" if coverable else "НЕДОСТИЖИМА")))
        print(f"  параллельные переходы: "
              + ("есть" if result.parallel_markings else "нет"))
        print(f"  тупики: " + ("есть" if result.deadlock_markings else "нет"))
        print(f"  класс: " + "; ".join(analysis.classify(net, result)))
        print()


# --------------------------------------------------------------------- #
#  Интерактивное меню
# --------------------------------------------------------------------- #
def menu() -> None:
    while True:
        print()
        print("=== Лабораторная работа №5 «Сети Петри» ===")
        print("  1 — отчёт по левой сети")
        print("  2 — отчёт по правой сети")
        print("  3 — отчёты по обеим сетям")
        print("  4 — граф достижимости левой сети")
        print("  5 — граф достижимости правой сети")
        print("  6 — проверить свою целевую маркировку")
        print("  0 — выход")
        choice = input("Выбор: ").strip()

        if choice == "0":
            print("До свидания!")
            break
        elif choice == "1":
            result = analysis.analyze(networks.LEFT_NET)
            print(analysis.format_report(
                networks.LEFT_NET, result, networks.DEFAULT_TARGETS["left"]))
        elif choice == "2":
            result = analysis.analyze(networks.RIGHT_NET)
            print(analysis.format_report(
                networks.RIGHT_NET, result, networks.DEFAULT_TARGETS["right"]))
        elif choice == "3":
            run_all()
        elif choice == "4":
            result = analysis.analyze(networks.LEFT_NET)
            print(analysis.format_report(
                networks.LEFT_NET, result, networks.DEFAULT_TARGETS["left"], show_graph=True))
        elif choice == "5":
            result = analysis.analyze(networks.RIGHT_NET)
            print(analysis.format_report(
                networks.RIGHT_NET, result, networks.DEFAULT_TARGETS["right"], show_graph=True))
        elif choice == "6":
            net_key = input("Сеть (left/right): ").strip().lower()
            if net_key not in networks.NETS:
                print("Неизвестная сеть, попробуйте left или right.")
                continue
            s = input("Целевая маркировка (пример: p5=1 или p6=2): ").strip()
            try:
                tgt = parse_target(s)
            except ValueError as e:
                print(f"Ошибка: {e}")
                continue
            net = networks.NETS[net_key]
            result = analysis.analyze(net)
            print(analysis.format_report(net, result, tgt))
        else:
            print("Неизвестный пункт меню.")


# --------------------------------------------------------------------- #
#  CLI
# --------------------------------------------------------------------- #
def main() -> None:
    parser = argparse.ArgumentParser(description="Лабораторная работа №5: сети Петри")
    parser.add_argument("--net", choices=["left", "right", "all"], default=None,
                        help="какую сеть анализировать")
    parser.add_argument("--target", default=None,
                        help='целевая маркировка, например "p5=1" или "p6=2"')
    parser.add_argument("--graph", action="store_true",
                        help="показать граф достижимости в текстовом виде")
    parser.add_argument("--report", action="store_true",
                        help="вывести полный отчёт")
    args = parser.parse_args()

    # Без аргументов — меню.
    if args.net is None and args.target is None and not args.graph and not args.report:
        menu()
        return

    # Целевая маркировка
    target_override = None
    if args.target:
        try:
            target_override = parse_target(args.target)
        except ValueError as e:
            print(f"Ошибка разбора --target: {e}")
            sys.exit(1)

    net_keys = ["left", "right"] if args.net == "all" else \
               ([args.net] if args.net else ["left", "right"])

    if len(net_keys) == 2:
        targets = {k: target_override or networks.DEFAULT_TARGETS[k] for k in net_keys}
        run_all(targets, show_graph=args.graph)
    else:
        net = networks.NETS[net_keys[0]]
        tgt = target_override or networks.DEFAULT_TARGETS[net_keys[0]]
        result = analysis.analyze(net)
        print(analysis.format_report(net, result, tgt, show_graph=args.graph))
        print()
        exact, coverable = analysis.check_target(net, result, tgt)
        print("ИТОГ:")
        print(f"  целевая маркировка {net.format_marking(net.normalize(tgt))}: "
              + ("ДОСТИЖИМА" if exact else ("ПОКРЫВАЕТСЯ" if coverable else "НЕДОСТИЖИМА")))
        print(f"  параллельные переходы: " + ("есть" if result.parallel_markings else "нет"))
        print(f"  тупики: " + ("есть" if result.deadlock_markings else "нет"))
        print(f"  класс: " + "; ".join(analysis.classify(net, result)))


if __name__ == "__main__":
    main()
