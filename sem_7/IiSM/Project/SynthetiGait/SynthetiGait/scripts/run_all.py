"""
Единый запуск пайплайна SynthetiGait.

Каждый шаг выполняется отдельным процессом. Это принципиально после
калибровки: ``src/simulator.py`` читает ``reports/simulator_params.json``
при импорте, поэтому следующий скрипт должен стартовать заново, чтобы
подхватить свежие параметры.

Шаги по умолчанию и их порядок заданы в ``configs/experiment.json``
(``run_all.steps``). Все скрипты, которые это поддерживают, получают
``--config``, поэтому единый конфиг управляет реальными расчётами.

Запуск:
    python scripts/run_all.py                     # все шаги из конфига
    python scripts/run_all.py --list              # перечислить шаги
    python scripts/run_all.py --only bootstrap repeated_splits
    python scripts/run_all.py --skip download explore
    python scripts/run_all.py --dry-run           # показать команды
    python scripts/run_all.py --keep-going        # не останавливаться на ошибке
"""
import argparse
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))

from src.config import DEFAULT_PATH, KNOWN_STEPS, load_config

STEP_DESCRIPTIONS = {
    "download": "скачать и распаковать MotionSense",
    "explore": "графики реальных сигналов",
    "calibrate": "калибровка имитатора по train-испытуемым",
    "validate": "валидация синтетики по распределениям",
    "generate": "сохранить синтетический датасет",
    "baseline": "baseline на реальном тесте",
    "experiment": "real vs real+synthetic на чистом тесте",
    "bootstrap": "bootstrap по испытуемым на сдвинутом тесте",
    "repeated_splits": "повторные GroupKFold-разбиения по людям",
    "figures": "графики для отчёта",
    "train_model": "обучить и сохранить модель для live-демо",
    "notebook": "выполнить notebooks/main.ipynb",
}

CONFIG_SCRIPTS = {
    "calibrate": "scripts/calibrate_simulator.py",
    "validate": "scripts/validate_synthetic.py",
    "generate": "scripts/generate_synthetic.py",
    "baseline": "scripts/run_baseline.py",
    "experiment": "scripts/run_experiment.py",
    "bootstrap": "scripts/run_bootstrap.py",
    "repeated_splits": "scripts/run_repeated_splits.py",
    "figures": "scripts/make_report_figures.py",
    "train_model": "scripts/train_model.py",
}

PLAIN_SCRIPTS = {
    "download": "scripts/download_data.py",
    "explore": "scripts/explore_data.py",
}

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--only", nargs="+", metavar="STEP", default=None,
        help="выполнить только перечисленные шаги",
    )
    parser.add_argument(
        "--skip", nargs="+", metavar="STEP", default=None,
        help="исключить перечисленные шаги",
    )
    parser.add_argument(
        "--list", action="store_true",
        help="показать шаги и выйти",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="показать команды, ничего не выполняя",
    )
    parser.add_argument(
        "--keep-going", action="store_true",
        help="продолжать после ошибки шага",
    )
    return parser.parse_args()

def resolve_config_path(path) -> Path:
    """Разрешает путь к конфигу от текущего каталога."""
    if path is None:
        return DEFAULT_PATH
    path = Path(path)
    return path if path.is_absolute() else (Path.cwd() / path).resolve()

def notebook_command() -> list:
    """Команда headless-выполнения ноутбука."""
    notebook = ROOT / "notebooks" / "main.ipynb"
    if importlib.util.find_spec("nbconvert") is not None:
        base = [sys.executable, "-m", "nbconvert"]
    else:
        executable = shutil.which("jupyter")
        if executable is None:
            raise RuntimeError(
                "Не найден nbconvert/jupyter. Установите jupyter из requirements.txt."
            )
        base = [executable]
    return base + [
        "--to", "notebook", "--execute", "--inplace", str(notebook),
    ]

def build_command(step: str, config_path: Path) -> list:
    """Собирает команду запуска для шага."""
    if step in CONFIG_SCRIPTS:
        return [
            sys.executable,
            str(ROOT / CONFIG_SCRIPTS[step]),
            "--config", str(config_path),
        ]
    if step in PLAIN_SCRIPTS:
        return [sys.executable, str(ROOT / PLAIN_SCRIPTS[step])]
    if step == "notebook":
        return notebook_command()
    raise ValueError(f"Неизвестный шаг: {step}")

def select_steps(args: argparse.Namespace, config: dict) -> list:
    """Определяет порядок шагов с учётом --only/--skip."""
    default_steps = list(config["run_all"]["steps"])
    steps = list(args.only) if args.only else default_steps

    for name, values in (("--only", args.only), ("--skip", args.skip)):
        if not values:
            continue
        unknown = [step for step in values if step not in KNOWN_STEPS]
        if unknown:
            raise SystemExit(f"{name}: неизвестные шаги {unknown}")
    if not args.only and not args.skip:
        return steps

    skipped = set(args.skip or [])
    result = [step for step in steps if step not in skipped]
    if not args.only:
        # Сохраняем порядок конфига, даже если --skip перечислен в другом.
        result = [step for step in default_steps if step in set(result)]
    return result

def print_steps(steps: list) -> None:
    """Печатает пронумерованный список шагов."""
    for index, step in enumerate(steps, 1):
        print(f"{index:2d}. {step:16s} {STEP_DESCRIPTIONS[step]}")

def main() -> int:
    args = parse_args()
    config_path = resolve_config_path(args.config)
    config = load_config(config_path)

    steps = select_steps(args, config)
    if args.list:
        print_steps(steps)
        return 0

    if not steps:
        print("Нет шагов для выполнения.")
        return 0

    keep_going = args.keep_going or bool(
        config["run_all"]["continue_on_error"]
    )
    print(f"Конфиг: {config_path}")
    print(f"Шагов: {len(steps)}")
    if args.dry_run:
        print("Режим dry-run: команды не выполняются.")

    failures = []
    for index, step in enumerate(steps, 1):
        print(
            f"\n[{index}/{len(steps)}] {step}: "
            f"{STEP_DESCRIPTIONS[step]}"
        )
        try:
            command = build_command(step, config_path)
        except RuntimeError as error:
            print(f"[error] {error}")
            if args.dry_run:
                continue
            failures.append((step, "не удалось собрать команду"))
            if not keep_going:
                return 1
            continue

        print("  " + " ".join(f'"{part}"' if " " in part else part
                              for part in command))
        if args.dry_run:
            continue

        result = subprocess.run(command, cwd=ROOT)
        if result.returncode != 0:
            failures.append((step, result.returncode))
            print(
                f"[error] шаг {step} завершился с кодом {result.returncode}"
            )
            if not keep_going:
                print(
                    "Остановка. Используйте --keep-going или "
                    "run_all.continue_on_error=true, чтобы продолжить."
                )
                return result.returncode

    if failures:
        print("\nЗавершено с ошибками:")
        for step, code in failures:
            print(f"  - {step}: {code}")
        return 1

    print("\nВсе шаги выполнены успешно.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())