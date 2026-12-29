"""Обучение классификатора на синтетике с сохранением на диск (один раз).

Отделяет обучение от инференса: модель обучается на окнах train-субъектов,
сохраняется в ``models/`` вместе с метаданными, а :mod:`src.predict` только
загружает её и делает предсказания.

Часть субъектов откладывается (по умолчанию 20%) и в обучении **не участвует** --
именно на их окнах работает демо-распознавание в ``predict.py``, поэтому демо
показывает честное обобщение на новых пользователей.

Примеры
-------
    python -m src.train --model baseline
    python -m src.train --model deep
    python -m src.train --model both
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.data_loader import load_synthetic
from src.generator import CLASS_NAMES, DEFAULT_PARAMS_PATH
from src.models import get_model

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"

# Расширения файлов моделей
_EXTENSIONS: dict[str, str] = {"baseline": ".joblib", "deep": ".pt"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Обучение модели на синтетических данных с сохранением в models/."
    )
    parser.add_argument("--config", type=str, default=str(DEFAULT_PARAMS_PATH),
                        help="Путь к JSON с параметрами генератора.")
    parser.add_argument("--model", type=str, default="both",
                        choices=["baseline", "deep", "both"],
                        help="Какую модель обучать.")
    parser.add_argument("--n-per-class", type=int, default=500, help="Окон на класс.")
    parser.add_argument("--n-subjects", type=int, default=20, help="Число субъектов.")
    parser.add_argument("--duration-sec", type=float, default=2.56, help="Длительность окна, с.")
    parser.add_argument("--holdout-frac", type=float, default=0.2,
                        help="Доля субъектов, откладываемых для демо (не участвуют в обучении).")
    parser.add_argument("--seed", type=int, default=42, help="Seed генератора и моделей.")
    parser.add_argument("--out-dir", type=str, default=str(MODELS_DIR),
                        help="Каталог для сохранения моделей.")
    return parser.parse_args()


def split_subjects(
    subject_ids: np.ndarray, holdout_frac: float, seed: int
) -> tuple[list[int], list[int]]:
    """Делит субъектов на train и отложенных для демо.

    Returns
    -------
    train_subjects : list[int]
        Субъекты, окна которых используются для обучения.
    demo_subjects : list[int]
        Отложенные субъекты -- на их окнах проверяется демо-распознавание.
    """
    unique = np.unique(subject_ids)
    rng = np.random.default_rng(seed)
    shuffled = rng.permutation(unique)
    n_demo = max(1, int(round(len(unique) * holdout_frac)))
    demo_subjects = sorted(int(s) for s in shuffled[:n_demo])
    train_subjects = sorted(int(s) for s in shuffled[n_demo:])
    return train_subjects, demo_subjects


def main() -> None:
    # Корректный вывод кириллицы в консоль Windows
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):  # pragma: no cover
            pass

    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Параметры генератора и данные -- только через data_loader
    with Path(args.config).open("r", encoding="utf-8") as f:
        params = json.load(f)

    X, y, subject_ids = load_synthetic(
        params=params,
        n_per_class=args.n_per_class,
        duration_sec=args.duration_sec,
        n_subjects=args.n_subjects,
        seed=args.seed,
    )
    fs = int(params.get("fs", 50))
    print(f"Датасет: X={X.shape}, y={y.shape}, субъектов: {len(np.unique(subject_ids))}")

    # 2. Разбиение по субъектам: отложенные не попадают в обучение
    train_subjects, demo_subjects = split_subjects(subject_ids, args.holdout_frac, args.seed)
    train_mask = np.isin(subject_ids, train_subjects)
    X_train, y_train = X[train_mask], y[train_mask]
    print(
        f"Обучение: {len(train_subjects)} субъектов, {len(y_train)} окон; "
        f"демо (отложены): {len(demo_subjects)} субъектов {demo_subjects}"
    )

    # Общие метаданные для инференса
    metadata: dict[str, Any] = {
        "class_names": CLASS_NAMES,
        "fs": fs,
        "duration_sec": args.duration_sec,
        "generator_seed": args.seed,
        "n_subjects": args.n_subjects,
        "train_subject_ids": train_subjects,
        "demo_subject_ids": demo_subjects,
        "n_train_windows": int(len(y_train)),
        "generator_params": params,
    }

    models_to_train = ["baseline", "deep"] if args.model == "both" else [args.model]

    for model_name in models_to_train:
        print(f"\n--- Обучение: {model_name} ---")
        model = get_model(model_name, random_state=args.seed)
        t0 = time.perf_counter()
        model.fit(X_train, y_train)
        elapsed = time.perf_counter() - t0

        model_path = out_dir / f"{model_name}{_EXTENSIONS[model_name]}"
        model.save(model_path)

        meta_path = out_dir / f"{model_name}.metadata.json"
        with meta_path.open("w", encoding="utf-8") as f:
            json.dump({**metadata, "model": model_name}, f, ensure_ascii=False, indent=2)

        # Проверка на обучающих окнах -- только sanity check, не научная метрика
        train_acc = float(np.mean(model.predict(X_train) == y_train))
        print(f"Обучено за {elapsed:.1f} с; accuracy на train-окнах (sanity): {train_acc:.4f}")
        print(f"Модель сохранена:  {model_path}")
        print(f"Метаданные сохранены: {meta_path}")

    print("\nГотово. Для демо-распознавания запустите:")
    print(f"  python -m src.predict --model {models_to_train[0]} --demo all")


if __name__ == "__main__":
    main()
