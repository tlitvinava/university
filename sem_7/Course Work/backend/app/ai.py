"""Заглушка ИИ-генератора роадмапа.

Когда появится реальный API-ключ (OpenAI/Claude и т.п.), достаточно заменить тело
функции generate_roadmap на обращение к модели, сохранив формат результата:
список словарей {"title": str, "description": str, "due_date": str|None}.
"""


def generate_roadmap(goal_title: str, description: str, category: str | None) -> list[dict]:
    theme = category or "тема"
    return [
        {
            "title": "Изучить тему и собрать материалы",
            "description": f"Погрузиться в тему «{goal_title}» ({theme}): найти источники и разобрать основы.",
            "due_date": None,
        },
        {
            "title": "Составить пошаговый план",
            "description": "Разбить цель на этапы и распределить их по времени. Зафиксировать сроки.",
            "due_date": None,
        },
        {
            "title": "Выполнить основную часть работы",
            "description": f"Практика по цели «{goal_title}»: регулярные занятия и фиксация прогресса.",
            "due_date": None,
        },
        {
            "title": "Закрепить и устранить пробелы",
            "description": "Повторить пройденное, разобрать ошибки и слабые места.",
            "due_date": None,
        },
        {
            "title": "Подвести итоги и зафиксировать результат",
            "description": "Оценить достигнутый результат, оформить итоговый отчёт.",
            "due_date": None,
        },
    ]
