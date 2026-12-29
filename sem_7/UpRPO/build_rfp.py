# -*- coding: utf-8 -*-
"""
RFP презентация: «Выбор подрядчика для MVP клиентского портала Auto Insurance».
Ре-дизайн: спокойный, дорогой, минималистичный стиль.
Кремово-оливково-шалфейно-бежевая палитра, плоская графика, без теней/градиентов/неона.
Текст контента сохранён без изменений.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---------------- Палитра ----------------
CREAM       = RGBColor(0xF5, 0xF2, 0xEB)  # основной фон (сливочно-кремовый)
OLIVE       = RGBColor(0x30, 0x36, 0x28)  # основной текст / акценты (тёмно-оливковый)
OLIVE_SOFT  = RGBColor(0x6B, 0x71, 0x58)  # вторичный текст
SAGE        = RGBColor(0xC1, 0xD0, 0xC3)  # приглушённый шалфейный
SAGE_LIGHT  = RGBColor(0xE0, 0xE7, 0xDC)  # светло-шалфейная подложка
BEIGE       = RGBColor(0xD4, 0xC7, 0xB5)  # тёплый бежевый
BEIGE_LIGHT = RGBColor(0xEA, 0xE0, 0xD1)  # светло-бежевая подложка
BEIGE_DARK  = RGBColor(0xA9, 0x96, 0x7C)  # тёмно-бежевый (маркеры «не входит»)
CARD        = RGBColor(0xFB, 0xF9, 0xF3)  # карточка (светлее фона, не чисто белая)
HAIRLINE    = RGBColor(0xDD, 0xD6, 0xC8)  # тонкие линии

HEAD_FONT = "Montserrat"
BODY_FONT = "Inter"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN  = Inches(0.5)
CONTENT_W = SLIDE_W - 2 * MARGIN

prs = Presentation()
prs.slide_width  = Emu(12192000)
prs.slide_height = Emu(6858000)
BLANK = prs.slide_layouts[6]

# ---------------- Хелперы ----------------

def _no_shadow(sh):
    sh.shadow.inherit = False
    return sh


def solid(shape, color, alpha=None):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if alpha is not None:
        spPr = shape._element.spPr
        srgb = spPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
        a = srgb.makeelement(qn('a:alpha'), {'val': str(int(alpha * 1000))})
        srgb.append(a)
    return shape


def rect(slide, x, y, w, h, fill=CREAM, line_color=None, line_w=0.75,
         rounded=False, radius=0.08, alpha=None):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(st, x, y, w, h)
    if fill is None:
        sh.fill.background()
    else:
        solid(sh, fill, alpha=alpha)
    if line_color is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_w)
    if rounded:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    return _no_shadow(sh)


def add_box(slide, x, y, w, h, lines, anchor=MSO_ANCHOR.TOP, wrap=True):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ln.get("align", PP_ALIGN.LEFT)
        p.line_spacing = ln.get("line_spacing", 1.0)
        if "space_before" in ln:
            p.space_before = Pt(ln["space_before"])
        if "space_after" in ln:
            p.space_after = Pt(ln["space_after"])
        runs = ln.get("runs") or [ln]
        for r in runs:
            run = p.add_run()
            run.text = r["text"]
            f = run.font
            f.size = Pt(r.get("size", 16))
            f.bold = r.get("bold", False)
            f.italic = r.get("italic", False)
            f.color.rgb = r.get("color", OLIVE)
            f.name = r.get("font", BODY_FONT)
            if r.get("spacing"):
                run._r.get_or_add_rPr().set("spc", str(r["spacing"]))
    return box


def txt(slide, x, y, w, h, text, size=16, color=OLIVE, bold=False,
        font=BODY_FONT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
        line_spacing=1.0, space_after=0, italic=False, spacing=None):
    return add_box(slide, x, y, w, h,
                   [{"text": text, "size": size, "color": color, "bold": bold,
                     "font": font, "align": align, "line_spacing": line_spacing,
                     "space_after": space_after, "italic": italic, "spacing": spacing}],
                   anchor=anchor)


def circle(slide, cx, cy, d, fill, text, text_color=CREAM, size=14,
           bold=True, font=BODY_FONT, line_color=None, line_w=1.5):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx - d / 2, cy - d / 2, d, d)
    solid(sh, fill)
    if line_color:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_w)
    else:
        sh.line.fill.background()
    _no_shadow(sh)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = text_color
    run.font.name = font
    return sh


def outline_circle(slide, cx, cy, d, color, w=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx - d / 2, cy - d / 2, d, d)
    sh.fill.background()
    sh.line.color.rgb = color
    sh.line.width = Pt(w)
    return _no_shadow(sh)


def blob(slide, cx, cy, w, h, color, alpha):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx - w / 2, cy - h / 2, w, h)
    solid(sh, color, alpha=alpha)
    sh.line.fill.background()
    return _no_shadow(sh)


def tile(slide, x, y, d, fill, text, text_color=OLIVE, size=14, bold=True):
    """Плоская квадратная плашка-номер."""
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, d, d)
    solid(sh, fill)
    sh.line.fill.background()
    try:
        sh.adjustments[0] = 0.18
    except Exception:
        pass
    _no_shadow(sh)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = text_color
    run.font.name = HEAD_FONT
    return sh


def header(slide, title, kicker=None, subtitle=None):
    if kicker:
        txt(slide, MARGIN, Inches(0.42), CONTENT_W, Inches(0.28),
            kicker.upper(), 11, OLIVE_SOFT, bold=True, spacing=220)
        ty = Inches(0.72)
    else:
        ty = Inches(0.5)
    txt(slide, MARGIN, ty, CONTENT_W, Inches(0.75), title,
        27, OLIVE, bold=True, font=HEAD_FONT)
    rect(slide, MARGIN, ty + Inches(0.72), Inches(0.5), Pt(4), fill=SAGE, line_color=None)
    if subtitle:
        txt(slide, MARGIN, ty + Inches(0.86), CONTENT_W, Inches(0.35),
            subtitle, 14, OLIVE_SOFT)
    return None


def footer(slide, num):
    rect(slide, MARGIN, Inches(6.95), CONTENT_W, Pt(1), fill=HAIRLINE, line_color=None)
    txt(slide, MARGIN, Inches(7.06), Inches(7), Inches(0.3),
        "Auto Insurance — RFP MVP", 10, OLIVE_SOFT)
    txt(slide, SLIDE_W - MARGIN - Inches(1.5), Inches(7.06), Inches(1.5), Inches(0.3),
        f"{num} / 14", 10, OLIVE_SOFT, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def new_slide():
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, fill=CREAM, line_color=None)  # фон
    # декоративные «кляксы» по углам
    blob(s, Inches(12.4), Inches(0.35), Inches(4.6), Inches(4.6), SAGE, alpha=22)
    blob(s, Inches(0.55), Inches(7.45), Inches(4.2), Inches(4.2), BEIGE, alpha=26)
    return s


def rising_steps(slide, x, y, w, h, n=4):
    """Плоская иллюстрация: восходящие ступени на базовой линии."""
    bar_w = w / (n * 1.35)
    gap = bar_w * 0.35
    baseline = y + h
    for i in range(n):
        bh = h * (0.38 + 0.21 * i)
        bx = x + i * (bar_w + gap)
        col = SAGE if i % 2 == 0 else BEIGE
        rect(slide, bx, baseline - bh, bar_w, bh, fill=col, line_color=None)
    rect(slide, x, baseline, w, Pt(1.5), fill=OLIVE, line_color=None)


# ================================================================
# СЛАЙД 1 — Титульный
# ================================================================
s = new_slide()
# line-art справа: концентрические окружности поверх кляксы
outline_circle(s, Inches(11.9), Inches(1.7), Inches(2.2), OLIVE, w=1.0)
outline_circle(s, Inches(11.9), Inches(1.7), Inches(1.5), SAGE, w=1.0)
# восходящие ступени внизу справа
rising_steps(s, Inches(9.6), Inches(5.05), Inches(3.0), Inches(1.15), n=4)

txt(s, MARGIN, Inches(1.45), Inches(8.5), Inches(0.4),
    "REQUEST FOR PROPOSAL  ·  ЗАПРОС ПРЕДЛОЖЕНИЙ", 13, OLIVE_SOFT, bold=True, spacing=180)
rect(s, MARGIN, Inches(1.92), Inches(0.5), Pt(4), fill=SAGE, line_color=None)
txt(s, MARGIN, Inches(2.15), Inches(9.2), Inches(1.9),
    "RFP: выбор подрядчика для MVP\nклиентского портала Auto Insurance",
    35, OLIVE, bold=True, font=HEAD_FONT, line_spacing=1.08)
txt(s, MARGIN, Inches(4.1), Inches(8.2), Inches(0.9),
    "Защищённый портал для клиентов и компаний-посредников: управление "
    "страховыми планами и регистрация страховых случаев.",
    17, OLIVE_SOFT, line_spacing=1.3)

meta = [("Документ", "RFP MVP"),
        ("Этап", "Discovery завершён"),
        ("Статус", "К утверждению руководством"),
        ("Дата", "Ноябрь 2026")]
col_w = Inches(2.1)
for i, (k, v) in enumerate(meta):
    col = MARGIN + Inches(i * 2.55)
    rect(s, col + Inches(1.9), Inches(5.55), Pt(1), Inches(0.85), fill=HAIRLINE, line_color=None)
    txt(s, col, Inches(5.5), col_w, Inches(0.3), k, 11, OLIVE_SOFT)
    txt(s, col, Inches(5.82), col_w, Inches(0.35), v, 15, OLIVE, bold=True)
notes(s, "Добрый день. Сегодня представляем RFP — запрос предложений на разработку MVP клиентского портала. "
         "Документ адресован одновременно руководству и потенциальным подрядчикам. Его цель — зафиксировать рамки "
         "проекта и выбрать надёжного партнёра на прозрачной основе.")

# ================================================================
# СЛАЙД 2 — Зачем нужен RFP
# ================================================================
s = new_slide()
header(s, "Зачем нам RFP", kicker="Обоснование", subtitle="Один процесс — одинаковые правила для всех участников.")
cards = [
    ("Прозрачный выбор", "Все подрядчики оцениваются по единым, заранее объявленным критериям. Никаких «договорённостей в личку».", "01"),
    ("Сравнимые предложения", "Одинаковая структура ответов позволяет сопоставлять цену, сроки и подход на равных условиях.", "02"),
    ("Снижение рисков", "Чёткие рамки MVP, NDA и права на IP защищают компанию до подписания договора.", "03"),
    ("Общая картина", "Руководство и подрядчики видят одну и ту же цель и границы проекта — меньше разночтений.", "04"),
]
cw = Inches(2.93)
gap = (CONTENT_W - 4 * cw) / 3
y0 = Inches(1.85)
h = Inches(4.3)
for i, (t, d, num) in enumerate(cards):
    x = MARGIN + i * (cw + gap)
    rect(s, x, y0, cw, h, fill=CARD, line_color=HAIRLINE, line_w=0.75, rounded=True, radius=0.06)
    txt(s, x + Inches(0.28), y0 + Inches(0.32), cw - Inches(0.5), Inches(0.65),
        num, 30, SAGE, bold=True, font=HEAD_FONT)
    rect(s, x + Inches(0.28), y0 + Inches(1.12), Inches(0.42), Pt(3), fill=SAGE, line_color=None)
    txt(s, x + Inches(0.28), y0 + Inches(1.3), cw - Inches(0.56), Inches(1.1),
        t, 16, OLIVE, bold=True, font=HEAD_FONT, line_spacing=1.05)
    txt(s, x + Inches(0.28), y0 + Inches(2.35), cw - Inches(0.56), Inches(1.8),
        d, 12.5, OLIVE_SOFT, line_spacing=1.2)
footer(s, 2)
notes(s, "Зачем вообще нужен RFP? Он делает выбор подрядчика прозрачным и сопоставимым. "
         "Мы оцениваем всех по одинаковым критериям, а не по личным предпочтениям. "
         "Фиксированные рамки и юридические условия снижают риски для компании.")

# ================================================================
# СЛАЙД 3 — Контекст и результаты discovery
# ================================================================
s = new_slide()
header(s, "Контекст и результаты discovery", kicker="Где мы сейчас", subtitle="От разрозненных документов — к единому защищённому порталу.")
lx = MARGIN
lw = Inches(5.4)
txt(s, lx, Inches(1.85), lw, Inches(0.35), "СЕГОДНЯ", 12, OLIVE_SOFT, bold=True, spacing=180)
rect(s, lx, Inches(2.2), lw, Inches(1.35), fill=BEIGE_LIGHT, line_color=None, rounded=True, radius=0.08)
txt(s, lx + Inches(0.28), Inches(2.42), lw - Inches(0.56), Inches(1.0),
    "Работа ведётся в Google Docs и Google-папках: нет единого доступа, "
    "сложно контролировать данные и процессы.", 14, OLIVE, line_spacing=1.15)

txt(s, lx, Inches(3.75), lw, Inches(0.35), "ЦЕЛЬ", 12, OLIVE_SOFT, bold=True, spacing=180)
rect(s, lx, Inches(4.1), lw, Inches(1.55), fill=SAGE_LIGHT, line_color=None, rounded=True, radius=0.08)
txt(s, lx + Inches(0.28), Inches(4.32), lw - Inches(0.56), Inches(1.2),
    "Защищённый клиентский портал для физлиц, юрлиц и посредников: "
    "управление страховыми планами и регистрация страховых случаев.",
    14, OLIVE, line_spacing=1.18)

rx = MARGIN + lw + Inches(0.6)
rw = CONTENT_W - lw - Inches(0.6)
txt(s, rx, Inches(1.85), rw, Inches(0.35), "РЕЗУЛЬТАТЫ DISCOVERY", 12, OLIVE_SOFT, bold=True, spacing=180)
items = [
    "Видение продукта и ценность для клиентов",
    "Карта пользователей и их потребностей",
    "Рамки MVP и границы объёма",
    "Приоритизированные требования",
    "Риски и критерии успеха",
]
iy = Inches(2.28)
for it in items:
    circle(s, rx + Inches(0.11), iy + Inches(0.13), Inches(0.16), SAGE, "", size=1)
    txt(s, rx + Inches(0.4), iy - Inches(0.02), rw - Inches(0.4), Inches(0.32), it, 14, OLIVE)
    iy += Inches(0.42)
rect(s, rx, Inches(4.6), rw, Inches(1.0), fill=SAGE_LIGHT, line_color=None, rounded=True, radius=0.1)
add_box(s, rx + Inches(0.24), Inches(4.72), rw - Inches(0.48), Inches(0.8), [
    {"runs": [{"text": "[ДОПУЩЕНИЕ]  ", "size": 12, "color": OLIVE, "bold": True},
              {"text": "Детальные материалы discovery (репозиторий, протоколы) не приложены к этой презентации — "
                       "ключевые выводы обобщены на этом слайде.", "size": 12.5, "color": OLIVE_SOFT}],
     "line_spacing": 1.15},
])
footer(s, 3)
notes(s, "Discovery-этап завершён: мы понимаем, кто наши пользователи и что им нужно. "
         "Полные материалы хранятся в проектном репозитории, на слайде — только ключевые выводы. "
         "Стартовая точка — разрозненные Google-документы, цель — единый защищённый портал.")

# ================================================================
# СЛАЙД 4 — Границы MVP
# ================================================================
s = new_slide()
header(s, "Границы MVP", kicker="Что входит и что нет", subtitle="Все подрядчики оценивают один и тот же объём работ.")
colw = Inches(5.95)
gap = CONTENT_W - 2 * colw
y0 = Inches(1.85)
# Входит
rect(s, MARGIN, y0, colw, Inches(4.45), fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.05)
rect(s, MARGIN, y0, colw, Inches(0.6), fill=SAGE, line_color=None, rounded=True, radius=0.14)
txt(s, MARGIN + Inches(0.25), y0 + Inches(0.13), colw - Inches(0.5), Inches(0.4),
    "ВХОДИТ В MVP", 15, OLIVE, bold=True)
inc = [
    "Веб-портал для клиентов и посредников",
    "Управление страховыми планами",
    "Регистрация и отслеживание страховых случаев",
    "Роли и безопасный доступ",
    "Интеграция с ключевыми внутренними системами",
]
iy = y0 + Inches(0.85)
for it in inc:
    txt(s, MARGIN + Inches(0.28), iy, colw - Inches(0.6), Inches(0.5),
        "✓   " + it, 13.5, OLIVE, line_spacing=1.05)
    iy += Inches(0.68)
txt(s, MARGIN + Inches(0.25), y0 + Inches(3.95), colw - Inches(0.5), Inches(0.35),
    "[ДОПУЩЕНИЕ] точный список интеграций", 11, OLIVE_SOFT, italic=True)
# Не входит
x2 = MARGIN + colw + gap
rect(s, x2, y0, colw, Inches(4.45), fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.05)
rect(s, x2, y0, colw, Inches(0.6), fill=BEIGE, line_color=None, rounded=True, radius=0.14)
txt(s, x2 + Inches(0.25), y0 + Inches(0.13), colw - Inches(0.5), Inches(0.4),
    "НЕ ВХОДИТ (БЭКЛОГ)", 15, OLIVE, bold=True)
exc = [
    "Мобильные приложения iOS / Android",
    "Онлайн-оплата страховых премий",
    "AI-чатбот и голосовой ассистент",
    "Полная аналитика и отчётность",
    "Миграция всех исторических данных сразу",
]
iy = y0 + Inches(0.85)
for it in exc:
    txt(s, x2 + Inches(0.28), iy, colw - Inches(0.6), Inches(0.5),
        "—   " + it, 13.5, OLIVE_SOFT, line_spacing=1.05)
    iy += Inches(0.68)
txt(s, x2 + Inches(0.25), y0 + Inches(3.95), colw - Inches(0.5), Inches(0.35),
    "[ДОПУЩЕНИЕ] объём отложенных функций", 11, OLIVE_SOFT, italic=True)
footer(s, 4)
notes(s, "Фиксируем границы MVP, чтобы подрядчики оценивали одинаковый объём. "
         "В периметр входит веб-портал, управление планами, страховые случаи и безопасный доступ. "
         "Всё остальное уходит в бэклог на последующие фазы.")

# ================================================================
# СЛАЙД 5 — Обзор 3 epics
# ================================================================
s = new_slide()
header(s, "Функциональные требования: 3 epics", kicker="Обзор", subtitle="Весь функциональный объём MVP укладывается в три epic и пятнадцать stories.")
epics = [
    ("EPIC 1", "Страховые планы", "Клиент видит, продлевает и скачивает свои полисы; посредник управляет планами от имени клиентов.", SAGE, SAGE_LIGHT),
    ("EPIC 2", "Страховые случаи", "Клиент быстро регистрирует случай и отслеживает статус; сотрудник обрабатывает заявки по приоритету.", BEIGE, BEIGE_LIGHT),
    ("EPIC 3", "Доступ и безопасность", "Безопасный вход, роли и учётные записи организаций и их сотрудников.", SAGE, SAGE_LIGHT),
]
cw = Inches(3.9)
gap = (CONTENT_W - 3 * cw) / 2
y0 = Inches(1.85)
h = Inches(3.3)
for i, (tag, t, d, bar, fill) in enumerate(epics):
    x = MARGIN + i * (cw + gap)
    rect(s, x, y0, cw, h, fill=fill, line_color=None, rounded=True, radius=0.05)
    txt(s, x + Inches(0.24), y0 + Inches(0.28), cw - Inches(0.48), Inches(0.3),
        tag, 12, OLIVE_SOFT, bold=True, spacing=160)
    txt(s, x + Inches(0.24), y0 + Inches(0.62), cw - Inches(0.48), Inches(0.8),
        t, 20, OLIVE, bold=True, font=HEAD_FONT, line_spacing=1.0)
    txt(s, x + Inches(0.24), y0 + Inches(1.55), cw - Inches(0.48), Inches(1.6),
        d, 13.5, OLIVE_SOFT, line_spacing=1.2)
rect(s, MARGIN, Inches(5.5), CONTENT_W, Inches(1.1), fill=SAGE_LIGHT, line_color=None, rounded=True, radius=0.1)
add_box(s, MARGIN + Inches(0.3), Inches(5.66), CONTENT_W - Inches(0.6), Inches(0.85), [
    {"runs": [{"text": "Ключевая мысль:  ", "size": 14, "color": OLIVE, "bold": True},
              {"text": "Ограничение «3 epics / 15 stories» снижает риск расползания объёма MVP и "
                       "удерживает проект в управляемых рамках.", "size": 14, "color": OLIVE}],
     "line_spacing": 1.15},
])
footer(s, 5)
notes(s, "Все функциональные требования укладываются в три epic и пятнадцать stories. "
         "Это осознанное ограничение: оно защищает нас от расползания объёма. "
         "Детально каждый epic раскрыт на следующих трёх слайдах.")

# ================================================================
# СЛАЙДЫ 6–8 — Epic + 5 stories
# ================================================================
EPIC_DATA = [
    {
        "num": "EPIC 1 ИЗ 3",
        "title": "Управление страховыми планами",
        "goal": "Клиент видит, продлевает и скачивает свои полисы; посредник управляет планами клиентов.",
        "fill": SAGE_LIGHT,
        "stories": [
            ("клиент-физлицо", "видеть список своих действующих полисов", "контролировать покрытие"),
            ("клиент", "открывать детали плана — покрытие, сроки, суммы", "понимать условия страхования"),
            ("клиент", "продлевать полис в пару кликов", "не остаться без покрытия"),
            ("клиент", "скачивать документы по плану (полис, счёт)", "хранить их локально"),
            ("посредник", "управлять планами своих клиентов", "обслуживать их быстрее"),
        ],
    },
    {
        "num": "EPIC 2 ИЗ 3",
        "title": "Регистрация страховых случаев",
        "goal": "Клиент быстро регистрирует случай и отслеживает статус; сотрудник обрабатывает заявки по приоритету.",
        "fill": BEIGE_LIGHT,
        "stories": [
            ("клиент", "регистрировать страховой случай через форму", "сообщить о происшествии"),
            ("клиент", "прикреплять фото и документы к случаю", "ускорить рассмотрение"),
            ("клиент", "отслеживать статус своего случая", "знать, на каком этапе рассмотрение"),
            ("сотрудник", "видеть очередь случаев по приоритету", "обрабатывать их вовремя"),
            ("клиент", "получать уведомления об изменении статуса", "быть в курсе"),
        ],
    },
    {
        "num": "EPIC 3 ИЗ 3",
        "title": "Доступ и безопасность",
        "goal": "Безопасный вход, управление ролями и учётными записями организаций и их сотрудников.",
        "fill": SAGE_LIGHT,
        "stories": [
            ("клиент", "регистрироваться и входить по логину и паролю", "получить доступ к данным"),
            ("клиент", "самостоятельно восстанавливать пароль", "не ждать поддержку"),
            ("клиент", "включать двухфакторную аутентификацию", "защитить аккаунт"),
            ("юрлицо", "создавать учётные записи сотрудников", "работать под одной организацией"),
            ("администратор", "управлять ролями и правами", "разграничить доступ к данным"),
        ],
    },
]


def epic_slide(data, slide_no):
    s = new_slide()
    header(s, data["title"], kicker=data["num"])
    rect(s, MARGIN, Inches(1.62), CONTENT_W, Inches(0.72), fill=data["fill"], line_color=None, rounded=True, radius=0.12)
    add_box(s, MARGIN + Inches(0.28), Inches(1.73), CONTENT_W - Inches(0.56), Inches(0.5), [
        {"runs": [{"text": "Цель:  ", "size": 14, "color": OLIVE, "bold": True},
                  {"text": data["goal"], "size": 14, "color": OLIVE}], "line_spacing": 1.1},
    ])
    ry = Inches(2.55)
    rh = Inches(0.78)
    rg = Inches(0.1)
    for i, (role, action, value) in enumerate(data["stories"], start=1):
        y = ry + (i - 1) * (rh + rg)
        rect(s, MARGIN, y, CONTENT_W, rh, fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.09)
        tile(s, MARGIN + Inches(0.22), y + rh / 2 - Inches(0.17), Inches(0.34), data["fill"], str(i), size=13)
        add_box(s, MARGIN + Inches(0.78), y + Inches(0.06), CONTENT_W - Inches(1.06), rh - Inches(0.12), [
            {"runs": [
                {"text": f"Как {role}, ", "size": 14, "color": OLIVE, "bold": True},
                {"text": f"я хочу {action}, ", "size": 14, "color": OLIVE},
                {"text": f"чтобы {value}.", "size": 14, "color": OLIVE_SOFT, "italic": True},
            ], "line_spacing": 1.08},
        ], anchor=MSO_ANCHOR.MIDDLE)
    footer(s, slide_no)
    return s


notes_map = {
    6: "Первый epic — управление страховыми планами. Это ядро ценности для клиента: видеть, продлевать и "
        "скачивать полисы. Посредники получают возможность обслуживать своих клиентов из одного окна.",
    7: "Второй epic — страховые случаи. Клиент подаёт заявку с документами и следит за статусом, "
        "сотрудник видит очередь по приоритету. Это заметно сокращает время обработки обращений.",
    8: "Третий epic — доступ и безопасность. Безопасный вход, роли и учётные записи организаций — "
        "фундамент доверия, без которого портал невозможен.",
}

for idx, data in enumerate(EPIC_DATA):
    s = epic_slide(data, 6 + idx)
    notes(s, notes_map[6 + idx])

# ================================================================
# СЛАЙД 9 — Нефункциональные требования
# ================================================================
s = new_slide()
header(s, "Нефункциональные требования", kicker="Качество и надёжность", subtitle="Функции — не всё: портал должен быть безопасным, быстрым и доступным.")
nfr = [
    ("Безопасность", "Шифрование данных в покое и при передаче, ролевой доступ, журнал аудита действий."),
    ("Доступность", "Доступность сервиса 99.5%, резервное копирование и план восстановления."),
    ("Интеграции", "REST API, интеграция с CRM и страховым ядром [ДОПУЩЕНИЕ]."),
    ("Производительность", "Отклик ключевых экранов до 3 секунд, устойчивость к пиковым нагрузкам."),
]
cw = Inches(5.95)
ch = Inches(1.95)
gapx = CONTENT_W - 2 * cw
gapy = Inches(0.3)
y0 = Inches(1.85)
for i, (t, d) in enumerate(nfr):
    r = i // 2
    c = i % 2
    x = MARGIN + c * (cw + gapx)
    y = y0 + r * (ch + gapy)
    rect(s, x, y, cw, ch, fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.05)
    tile(s, x + Inches(0.3), y + Inches(0.3), Inches(0.5), SAGE if i % 2 == 0 else BEIGE, f"{i+1:02d}", size=15)
    txt(s, x + Inches(1.0), y + Inches(0.34), cw - Inches(1.3), Inches(0.5),
        t, 18, OLIVE, bold=True, font=HEAD_FONT)
    txt(s, x + Inches(1.0), y + Inches(1.0), cw - Inches(1.35), Inches(0.85), d, 13, OLIVE_SOFT, line_spacing=1.18)
footer(s, 9)
notes(s, "Помимо функций есть нефункциональные требования: безопасность, доступность, интеграции и производительность. "
         "Они не менее важны для качества продукта и доверия клиентов. "
         "Подрядчик должен подтвердить, как он обеспечит каждый из этих параметров.")

# ================================================================
# СЛАЙД 10 — Ожидаемые результаты и deliverables
# ================================================================
s = new_slide()
header(s, "Ожидаемые результаты и deliverables", kicker="Что мы получаем", subtitle="Подрядчик передаёт не только код, но и документацию, план запуска и поддержку.")
dels = [
    ("Работающий MVP-портал", "Развёрнутый веб-портал с тремя epic функциональности."),
    ("Исходный код", "Репозиторий с кодом, окружениями и инструкцией по сборке."),
    ("Документация", "Пользовательская и техническая документация."),
    ("План запуска", "План развёртывания и миграции данных."),
    ("Обучение", "Обучение сотрудников работе с порталом."),
    ("Гарантийная поддержка", "Исправление дефектов после запуска (3 месяца [ДОПУЩЕНИЕ])."),
]
cw = Inches(3.9)
ch = Inches(2.0)
gapx = (CONTENT_W - 3 * cw) / 2
gapy = Inches(0.25)
y0 = Inches(1.85)
for i, (t, d) in enumerate(dels):
    r = i // 3
    c = i % 3
    x = MARGIN + c * (cw + gapx)
    y = y0 + r * (ch + gapy)
    rect(s, x, y, cw, ch, fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.06)
    txt(s, x + Inches(0.28), y + Inches(0.26), cw - Inches(0.56), Inches(0.4),
        f"{i+1:02d}", 20, SAGE if i % 2 == 0 else BEIGE, bold=True, font=HEAD_FONT)
    txt(s, x + Inches(0.28), y + Inches(0.78), cw - Inches(0.56), Inches(0.6),
        t, 16, OLIVE, bold=True, font=HEAD_FONT, line_spacing=1.02)
    txt(s, x + Inches(0.28), y + Inches(1.28), cw - Inches(0.56), Inches(0.65),
        d, 12, OLIVE_SOFT, line_spacing=1.15)
footer(s, 10)
notes(s, "Подрядчик должен передать не только код, но и документацию, план развёртывания и гарантийную поддержку. "
         "Это страхует нас от ситуации «код есть, а запустить некому». "
         "Срок гарантийной поддержки — допущение, финальное значение зафиксируем в договоре.")

# ================================================================
# СЛАЙД 11 — Критерии оценки (таблица с весами)
# ================================================================
s = new_slide()
header(s, "Критерии оценки предложений", kicker="Как выбираем", subtitle="Опыт и команда суммарно важнее цены — 60% против 15%.")
rows_data = [
    ("Критерий", "Что оцениваем", "Вес"),
    ("Опыт и портфолио", "Похожие проекты, страхование / финтех", "25%"),
    ("Команда и методология", "Состав команды, процессы, коммуникация", "20%"),
    ("Понимание задачи", "Качество предложения, уточняющие вопросы", "15%"),
    ("Сроки и план", "Реалистичность графика и этапов", "15%"),
    ("Стоимость", "Полная стоимость владения (TCO)", "15%"),
    ("Гарантии и поддержка", "SLA, гарантийный срок, сопровождение", "10%"),
    ("Итого", "—", "100%"),
]
tbl_shape = s.shapes.add_table(8, 3, MARGIN, Inches(1.95), CONTENT_W, Inches(4.3))
tbl = tbl_shape.table
tbl.columns[0].width = Inches(3.6)
tbl.columns[1].width = Inches(6.5)
tbl.columns[2].width = Inches(2.23)
tbl.first_row = False
tbl.horz_banding = False
for ri, (c1, c2, c3) in enumerate(rows_data):
    for ci, val in enumerate([c1, c2, c3]):
        cell = tbl.cell(ri, ci)
        cell.margin_left = Inches(0.16)
        cell.margin_right = Inches(0.1)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        if ri == 0:
            cell.fill.fore_color.rgb = SAGE
        elif ri == len(rows_data) - 1:
            cell.fill.fore_color.rgb = SAGE_LIGHT
        elif ri % 2 == 0:
            cell.fill.fore_color.rgb = CREAM
        else:
            cell.fill.fore_color.rgb = CARD
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if ci != 2 else PP_ALIGN.RIGHT
        run = p.add_run()
        run.text = val
        f = run.font
        f.name = BODY_FONT
        if ri == 0:
            f.size = Pt(14); f.bold = True; f.color.rgb = OLIVE
        elif ri == len(rows_data) - 1:
            f.size = Pt(14); f.bold = True; f.color.rgb = OLIVE
        elif ci == 2:
            f.size = Pt(14); f.bold = True; f.color.rgb = OLIVE
        else:
            f.size = Pt(13); f.bold = (ci == 0); f.color.rgb = OLIVE if ci == 0 else OLIVE_SOFT
txt(s, MARGIN, Inches(6.5), CONTENT_W, Inches(0.35),
    "Минимальный порог для участия — портфолио с 2+ проектами в страховании или финтехе [ДОПУЩЕНИЕ].",
    11.5, OLIVE_SOFT, italic=True)
footer(s, 11)
notes(s, "Предложения оцениваются по шести критериям с весами, сумма которых — сто процентов. "
         "Обратите внимание: опыт и команда в сумме дают 60%, тогда как цена — 15%. "
         "Мы выбираем надёжность, а не самую низкую цену.")

# ================================================================
# СЛАЙД 12 — Процесс выбора и сроки (таймлайн)
# ================================================================
s = new_slide()
header(s, "Процесс выбора и сроки", kicker="Таймлайн", subtitle="Шесть недель от публикации RFP до подписания договора.")
stages = [
    ("Публикация RFP", "Неделя 0"),
    ("Вопросы / Q&A", "Неделя 1"),
    ("Приём предложений", "Недели 2–3"),
    ("Оценка и шорт-лист", "Неделя 4"),
    ("Презентации финалистов", "Неделя 5"),
    ("Выбор и контракт", "Неделя 6"),
]
n = len(stages)
step = CONTENT_W / n
line_y = Inches(3.4)
rect(s, MARGIN, line_y - Pt(1), CONTENT_W, Pt(2), fill=HAIRLINE, line_color=None)
for i, (name, week) in enumerate(stages):
    cx = MARGIN + step * (i + 0.5)
    col = SAGE if i < 3 else (BEIGE if i < 5 else OLIVE)
    circle(s, cx, line_y, Inches(0.5), col, str(i + 1), text_color=OLIVE if col != OLIVE else CREAM, size=14)
    txt(s, cx - Inches(1.05), line_y - Inches(0.92), Inches(2.1), Inches(0.3), week, 12, OLIVE_SOFT, bold=True, align=PP_ALIGN.CENTER)
    txt(s, cx - Inches(1.05), line_y + Inches(0.42), Inches(2.1), Inches(0.85), name, 13.5, OLIVE, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.02)
footer(s, 12)
notes(s, "Процесс занимает шесть недель от публикации до контракта. "
         "Ключевые вехи — сбор вопросов на первой неделе и презентации финалистов на пятой. "
         "Сроки — допущение, их можно сжать или растянуть по решению руководства.")

# ================================================================
# СЛАЙД 13 — Инструкции по подаче, Q&A, контакты + рамочные условия
# ================================================================
s = new_slide()
header(s, "Как подать предложение", kicker="Инструкции и контакты", subtitle="Всё, что нужно подрядчику для подготовки заявки.")
left = [
    ("Формат предложения", "Понимание задачи, подход, команда, план, цена — по шаблону RFP."),
    ("Срок подачи", "В течение 3 недель после публикации [ДОПУЩЕНИЕ]."),
    ("Канал Q&A", "Вопросы по email до конца Недели 1; ответы публикуются для всех участников."),
]
cw = Inches(5.9)
ch = Inches(1.15)
y0 = Inches(1.85)
for i, (t, d) in enumerate(left):
    y = y0 + i * (ch + Inches(0.2))
    rect(s, MARGIN, y, cw, ch, fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.08)
    tile(s, MARGIN + Inches(0.24), y + Inches(0.32), Inches(0.5), SAGE if i % 2 == 0 else BEIGE, f"{i+1:02d}", size=14)
    txt(s, MARGIN + Inches(0.92), y + Inches(0.2), cw - Inches(1.15), Inches(0.35),
        t, 15, OLIVE, bold=True, font=HEAD_FONT)
    txt(s, MARGIN + Inches(0.92), y + Inches(0.55), cw - Inches(1.15), Inches(0.5),
        d, 12.5, OLIVE_SOFT, line_spacing=1.1)
rect(s, MARGIN, Inches(5.9), cw, Inches(0.85), fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.1)
add_box(s, MARGIN + Inches(0.28), Inches(6.02), cw - Inches(0.5), Inches(0.6), [
    {"runs": [{"text": "Контакты:  ", "size": 13, "color": OLIVE, "bold": True},
              {"text": "procurement@auto-insurance.example  ·  +7 (000) 000-00-00", "size": 12.5, "color": OLIVE_SOFT}],
     "line_spacing": 1.1},
])
rx = MARGIN + cw + Inches(0.45)
rw = CONTENT_W - cw - Inches(0.45)
rect(s, rx, y0, rw, Inches(4.9), fill=SAGE_LIGHT, line_color=None, rounded=True, radius=0.06)
txt(s, rx + Inches(0.28), y0 + Inches(0.25), rw - Inches(0.56), Inches(0.4),
    "РАМОЧНЫЕ УСЛОВИЯ", 13, OLIVE_SOFT, bold=True, spacing=160)
ram = [
    "Подписание NDA до раскрытия деталей",
    "Все права на IP переходят заказчику",
    "Оплата по этапам (milestone-платежи)",
    "Гарантийная поддержка после запуска",
]
iy = y0 + Inches(0.82)
for it in ram:
    circle(s, rx + Inches(0.32), iy + Inches(0.1), Inches(0.14), OLIVE, "", size=1)
    txt(s, rx + Inches(0.6), iy - Inches(0.02), rw - Inches(0.88), Inches(0.9), it, 13, OLIVE, line_spacing=1.08)
    iy += Inches(0.95)
footer(s, 13)
notes(s, "Здесь всё, что нужно подрядчику: формат заявки, срок подачи и канал вопросов. "
         "Отдельно выделены рамочные условия — NDA, права на IP, оплата по этапам и гарантийная поддержка. "
         "Это обязательные условия для всех участников без исключений.")

# ================================================================
# СЛАЙД 14 — Следующие шаги / ключевое решение
# ================================================================
s = new_slide()
header(s, "Следующие шаги", kicker="Что дальше", subtitle="От утверждения RFP — к запуску процесса отбора.")
steps = [
    ("Утвердить RFP", "Руководство согласует документ и рамки MVP."),
    ("Назначить комиссию", "Сформировать оценочную комиссию из 3–5 человек."),
    ("Опубликовать RFP", "Разослать приглашения и открыть канал Q&A."),
    ("Оценить и выбрать", "Собрать предложения, провести оценку, подписать договор."),
]
cw = Inches(2.93)
gap = (CONTENT_W - 4 * cw) / 3
y0 = Inches(1.85)
h = Inches(2.9)
for i, (t, d) in enumerate(steps):
    x = MARGIN + i * (cw + gap)
    rect(s, x, y0, cw, h, fill=CARD, line_color=HAIRLINE, rounded=True, radius=0.05)
    circle(s, x + cw / 2, y0 + Inches(0.5), Inches(0.56), SAGE if i % 2 == 0 else BEIGE, str(i + 1), text_color=OLIVE, size=17)
    txt(s, x + Inches(0.2), y0 + Inches(1.02), cw - Inches(0.4), Inches(0.7), t, 15, OLIVE, bold=True, font=HEAD_FONT, align=PP_ALIGN.CENTER, line_spacing=1.0)
    txt(s, x + Inches(0.22), y0 + Inches(1.75), cw - Inches(0.44), Inches(1.0), d, 12, OLIVE_SOFT, align=PP_ALIGN.CENTER, line_spacing=1.12)
# callout ключевого решения — инверсия (оливковый фон, кремовый текст)
rect(s, MARGIN, Inches(5.15), CONTENT_W, Inches(1.35), fill=OLIVE, line_color=None, rounded=True, radius=0.08)
add_box(s, MARGIN + Inches(0.35), Inches(5.38), CONTENT_W - Inches(0.7), Inches(0.95), [
    {"runs": [{"text": "Ключевое решение:  ", "size": 15, "color": SAGE, "bold": True},
              {"text": "утвердить RFP и запустить процесс отбора уже сейчас, чтобы выйти на контракт в течение шести недель.",
               "size": 15, "color": CREAM}], "line_spacing": 1.15},
])
footer(s, 14)
notes(s, "Решение за руководством — утвердить RFP и запустить процесс. "
         "Рекомендуем назначить оценочную комиссию до публикации, чтобы не терять время. "
         "При согласии мы можем выйти на контракт с подрядчиком в течение шести недель.")

# ---------------- Сохранение ----------------
out = "RFP_Auto_Insurance_MVP.pptx"
prs.save(out)
print("Saved:", out)
print("Slides:", len(prs.slides._sldIdLst))
