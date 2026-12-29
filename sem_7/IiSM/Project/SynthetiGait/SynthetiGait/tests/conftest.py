"""Общая настройка тестов: корень проекта в ``sys.path``.

Благодаря этому тесты можно запускать из любого каталога командой
``python -m pytest`` без установки пакета.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
