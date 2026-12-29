# Распознавание активности по акселерометру смартфона (синтетика + бутстрэп)

Учебный научный проект по предмету «Имитационное и статистическое моделирование».

**Текущий этап.** Реальные данные не используются. Сигналы акселерометра (50 Гц,
4 класса активности: `sitting`, `walking`, `running`, `stairs`) генерируются
параметрической сигнальной моделью, после чего устойчивость классификатора
оценивается бутстрэпом **по субъектам**. Архитектура проекта заложена так, чтобы
реальные данные (UCI HAR / MotionSense) подключить на следующем этапе без
изменения основного кода.

## Структура проекта

```
project/
├── data/                     # пусто (реальные данные позже)
├── models/                   # сохранённые модели + метаданные (после train.py)
├── src/
│   ├── generator.py          # SyntheticAccelerometerGenerator + профили субъектов
│   ├── data_loader.py        # load_real_data (NotImplementedError) + load_synthetic
│   ├── models.py             # baseline (RandomForest) + deep (CNN+LSTM), get_model, save/load
│   ├── bootstrap.py          # bootstrap_evaluation
│   ├── train.py              # обучение один раз + сохранение модели в models/
│   ├── predict.py            # демо-распознавание: класс + вероятности
│   └── experiment.py         # главный скрипт (только синтетика)
├── results/
│   ├── figures/              # boxplot, гистограмма, примеры сигналов
│   ├── demo_predictions.csv  # предсказания демо-окон
│   └── metrics.csv           # результаты бутстрэпа
├── configs/
│   └── generator_params.json # параметры ОДУ-модели
├── requirements.txt
└── README.md
```

## Установка

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
```

Для CPU-версии PyTorch (легче и быстрее ставится):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## Запуск

Полный эксперимент (значения по умолчанию из ТЗ: 500 окон/класс, 20 субъектов,
окна 2.56 с, 30 бутстрэп-итераций, обе модели):

```bash
python -m src.experiment
```

Быстрая проверка пайплайна (несколько минут):

```bash
python -m src.experiment --n-per-class 40 --n-subjects 6 --n-bootstrap 3
```

Только baseline без deep-модели:

```bash
python -m src.experiment --models baseline
```

Артефакты: `results/metrics.csv`, графики в `results/figures/`
(`signal_examples.png`, `bootstrap_boxplot.png`, `bootstrap_histogram.png`).

## Как распознать активность (демо)

Обучение один раз (модель сохраняется в `models/`):

```bash
python -m src.train --model baseline   # быстро, ~1 с
python -m src.train --model deep       # ~10 с на CPU
python -m src.train --model both       # обе модели
```

Обучение идёт только на 80% субъектов; остальные 20% откладываются для демо,
поэтому демо показывает обобщение на «новых пользователей».

Распознавание (печатает класс и вероятности всех четырёх классов):

```bash
python -m src.predict --model baseline --demo all
python -m src.predict --model deep --demo walking
python -m src.predict --model baseline --demo stairs --n-windows 5
```

Пример вывода:

```
истинный | предсказание |  P(sitting) |  P(walking) |  P(running) |   P(stairs) |   верно
sitting  | sitting      |       1.000 |       0.000 |       0.000 |       0.000 |   12/12
walking  | walking      |       0.000 |       0.758 |       0.000 |       0.242 |   10/12
running  | running      |       0.000 |       0.005 |       0.965 |       0.030 |   12/12
stairs   | stairs       |       0.000 |       0.221 |       0.013 |       0.766 |   10/12
```

Предсказания по каждому окну сохраняются в `results/demo_predictions.csv`.
Окна и субъекты для демо генерируются свежими (seed отличается от обучения).

> **Важно.** Модель обучена на синтетике, поэтому демо работает на
> синтетических окнах. Реальная запись с телефона потребует этапа 2
> (см. раздел ниже): модель нужно обучать на реальных данных.

## Модель сигнала (частота дискретизации 50 Гц)

| Класс   | freq, Гц | amp, м/с² | noise_std | Примечание             |
|---------|----------|-----------|-----------|------------------------|
| sitting | —        | —         | 0.05–0.15 | только гравитация+шум  |
| walking | 1.5–2.5  | 2–5       | 0.3–0.8   |                        |
| running | 2.5–4.0  | 8–15      | 0.8–1.5   |                        |
| stairs  | 1.0–2.0  | 3–7       | 0.4–1.0   | асимметрия (пила)      |

Формулы:

- `sitting`: `a(t) = g_proj + ε(t)`;
- `walking` / `running`: `a_i(t) = g_proj_i + A_i·sin(2πft+φ_i) + B_i·sin(4πft+ψ_i) + ε(t)`
- `stairs`: `a_i(t) = g_proj_i + A_i·(sin(2πft+φ_i) + 0.3·sawtooth(2πft+φ_i, 0.3)) + ε(t)`

Для каждой оси свои амплитуды (вертикальная обычно в 2–3 раза больше
горизонтальных). `freq`, `amp`, `phase`, `noise_std` сэмплируются из нормальных
распределений с обрезкой снизу на каждом окне. Все параметры вынесены в
`configs/generator_params.json`.

### Профили субъектов

При инициализации генератора создаётся пул из `n_subjects` профилей: у каждого
«пользователя» свои средние частота, амплитуда, фаза и шум, а также ориентация
телефона. Окна внутри субъекта варьируются вокруг его профиля. Это делает
бутстрэп **по субъектам** осмысленным (иначе он вырождается в бутстрэп по окнам).

## Методика оценки

1. `bootstrap_evaluation` делит **субъектов** на train/test один раз (70/30,
   фиксированный seed).
2. На каждой из `n_bootstrap` итераций train-субъекты ресемплируются с
   возвращением, модель обучается на окнах этих субъектов и оценивается на
   неизменном test-наборе.
3. Считаются accuracy и macro-F1; строятся boxplot, гистограмма и 95% CI
   (перцентили).
4. baseline и deep сравниваются попарно (Wilcoxon signed-rank) по совпадающим
   бутстрэп-итерациям: ресемплирование детерминировано seed'ом, поэтому обе
   модели обучаются на одних и тех же наборах train-субъектов.

Модели:

- **baseline** — `RandomForestClassifier` на статистических признаках
  (mean, std, min, max, energy, zero-crossing rate по каждой оси);
- **deep** — 1D-CNN + LSTM: `Conv1D(64,5,relu) → BN → MaxPool(2)` ×2 →
  `LSTM(128)` → `Dropout(0.3)` → `Dense(4)`. Adam, cross-entropy,
  early stopping по val_loss (patience=10).

## Как подключить реальные данные (следующий этап)

Реализуйте `load_real_data` в `src/data_loader.py` (UCI HAR / MotionSense) так,
чтобы функция возвращала тот же формат `(X (n, window_len, 3), y (n,),
subject_ids (n,))`; затем в `src/experiment.py` добавьте режим, где параметры
генератора оцениваются на реальном train (например, FFT + low-pass), синтетика
генерируется из этих параметров, а augmented-модель обучается на
`real_train + synth`. `bootstrap.py` при этом **не меняется**: он уже принимает
любой набор `(X, y, subject_ids)` и любую фабрику моделей, поэтому в
`results/metrics.csv` просто появится вторая строка `model_type` (`augmented`),
которую можно сравнивать с `baseline`.

Для распознавания собственной записи с телефона в `src/predict.py` достаточно
добавить режим `--input file.csv`: прочитать колонки x/y/z, при необходимости
ресемплировать к 50 Гц (`scipy.signal.resample_poly`), нарезать на окна 2.56 с и
подать в ту же `model.predict_proba`. Сейчас такого режима нет, так как модель
обучена на синтетике и на реальной записи без переобучения работать не будет.
