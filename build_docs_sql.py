"""Собирает Задания_SQL.docx и Разбор_SQL.docx + PDF."""

from __future__ import annotations

import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from content_sql import TASKS

OUT = Path(__file__).parent
ACCENT = RGBColor(0x1F, 0x4E, 0x5F)
ACCENT2 = RGBColor(0x2E, 0x6B, 0x7A)
MUTED = RGBColor(0x59, 0x59, 0x59)


def setup(doc: Document, header_text: str):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = Cm(1.9)
    sec.bottom_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    pf = normal.paragraph_format
    pf.space_after = Pt(4)
    pf.line_spacing = 1.12

    for name, size, color, before, after in [
        ("Heading 1", 15, ACCENT, 14, 6),
        ("Heading 2", 11, ACCENT2, 8, 3),
    ]:
        st = doc.styles[name]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True

    hp = sec.header.paragraphs[0]
    hp.text = header_text
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.size = Pt(8)
        r.font.color.rgb = MUTED

    add_page_number(sec.footer.paragraphs[0])


def add_page_number(p):
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Стр. ")
    run.font.size = Pt(8)
    run.font.color.rgb = MUTED
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "16")
    rpr.append(sz)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    p._p.append(fld)


def shade(paragraph, fill: str = "F2F4F5"):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def add_code(doc: Document, code: str):
    lines = code.strip("\n").split("\n")
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(6) if i == 0 else Pt(0)
        pf.space_after = Pt(6) if i == len(lines) - 1 else Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.4)
        pf.keep_with_next = i < len(lines) - 1
        shade(p)
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        run.font.size = Pt(8.8)


def add_rich(p, text: str):
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        run = p.add_run(part)
        if i % 2 == 1:
            run.bold = True


def add_bullet(doc: Document, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.3)
    p.paragraph_format.line_spacing = 1.08
    add_rich(p, text)
    return p


def para(doc: Document, text: str, muted: bool = False, space_after: float = 4):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    add_rich(p, text)
    if muted:
        for r in p.runs:
            r.font.color.rgb = MUTED
            r.font.size = Pt(9.5)
    return p


def table(doc: Document, header: list[str], rows: list[list[str]], widths: list[float]):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)

    hdr = t.rows[0]
    trpr = hdr._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))
    trpr.append(OxmlElement("w:tblHeader"))
    for i, text in enumerate(header):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(9)
        shade_cell(cell, "DCE6EA")

    for row_data in rows:
        row = t.add_row()
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        for i, text in enumerate(row_data):
            cell = row.cells[i]
            cell.width = Cm(widths[i])
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            add_rich(p, text)
            for r in p.runs:
                r.font.size = Pt(8.8)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def shade_cell(cell, fill: str):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


LEVELS = [
    ("Уровень 1. Строки и уникальность", [1, 2, 3, 4]),
    ("Уровень 2. Группы и соединения", [5, 6, 7, 8]),
    ("Уровень 3. NULL, топ и окна", [9, 10, 11, 12]),
]


def build_tasks_doc():
    doc = Document()
    setup(doc, "Практикум SQL · задания")

    h = doc.add_heading("Практикум SQL: пишем запросы", level=0)
    h.runs[0].font.color.rgb = ACCENT
    h.runs[0].font.size = Pt(22)
    p = doc.add_paragraph()
    r = p.add_run("12 задач по мотивам тестового задания аналитика")
    r.font.size = Pt(12)
    r.font.color.rgb = MUTED

    para(
        doc,
        "Этот практикум не про то, чтобы посчитать ответ. Он про то, чтобы научиться "
        "писать запросы и понимать, почему здесь WHERE, а не HAVING, почему LEFT JOIN, "
        "а не INNER, и почему COUNT(*) и COUNT(DISTINCT code) — разные вопросы. "
        "Данные маленькие: 21 запись и 5 подразделений, поэтому всё внимание уходит "
        "на логику запроса, а не на арифметику.",
    )
    para(
        doc,
        "Проверка автоматическая. Ты пишешь запрос, запускаешь проверку и видишь, "
        "что именно не сошлось: число строк, колонки, значения или порядок. "
        "Готовые запросы и разбор лежат в отдельном файле «Разбор_SQL.docx» — "
        "его лучше открывать после попытки.",
    )

    doc.add_heading("Две таблицы", level=1)
    table(
        doc,
        ["Колонка", "Тип", "Что это"],
        [
            ["id", "INTEGER", "номер записи"],
            ["code", "TEXT", "штрих-код документа"],
            ["status", "TEXT", "Зарегистрирован / Отклонён / В обработке"],
            ["date", "TEXT", "дата операции, ГГГГ-ММ-ДД"],
            ["term", "INTEGER", "срок хранения, лет"],
            ["vsp", "TEXT", "код подразделения"],
        ],
        [3.4, 3.2, 10.4],
    )
    para(doc, "Таблица DOCS — журнал операций, 21 запись.", muted=True)
    table(
        doc,
        ["Колонка", "Тип", "Что это"],
        [
            ["vsp", "TEXT", "код подразделения"],
            ["city", "TEXT", "город"],
        ],
        [3.4, 3.2, 10.4],
    )
    para(doc, "Таблица PLACE — справочник подразделений, 5 записей.", muted=True)
    para(
        doc,
        "Две ловушки заложены специально. В DOCS есть подразделение 00499, которого нет "
        "в справочнике, — на нём видно, зачем нужен LEFT JOIN и почему INNER JOIN теряет "
        "строки. В PLACE есть Самара, где нет ни одного документа, — на ней проверяется "
        "COUNT(*) против COUNT(DISTINCT code).",
    )

    doc.add_heading("Как работать", level=1)
    doc.add_heading("С телефона", level=2)
    para(
        doc,
        "Открой https://diantus.mooo.com/sql/ — SQLite работает прямо в браузере, "
        "ничего устанавливать не нужно. Пиши запрос в карточке, нажимай «Проверить "
        "запрос». Кнопка «Показать решение и разбор» раскрывает эталонный запрос "
        "и объяснение. Прогресс сохраняется в браузере.",
    )
    doc.add_heading("На компьютере", level=2)
    for i, text in enumerate([
        "Открой папку с практикумом в терминале.",
        "Пиши запросы в файле answers.sql под строками -- ЗАДАЧА 1, -- ЗАДАЧА 2 и так далее.",
        "Запусти python3 check_sql.py — увидишь, какие задачи сошлись.",
        "Одну задачу можно проверить отдельно: python3 check_sql.py --task 5.",
    ], 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.75)
        pf.first_line_indent = Cm(-0.75)
        pf.space_after = Pt(3)
        r = p.add_run(f"{i}. ")
        r.bold = True
        add_rich(p, text)

    doc.add_heading("Правила", level=1)
    for text in [
        "Один SELECT на задачу. Несколько операторов через точку с запятой не принимаются.",
        "Диалект — SQLite. Основа та же, что в PostgreSQL и MS SQL: WHERE, GROUP BY, HAVING, JOIN, оконные функции.",
        "Имена колонок в результате — как в задании. Порядок колонок тоже важен.",
        "Если в задании сказано «по возрастанию» — ORDER BY обязателен. Без сортировки порядок строк не гарантирован.",
        "Если сказано «без повторов» — нужен DISTINCT или GROUP BY, иначе строк будет больше.",
        "Разбор каждого запроса — в отдельном файле, по номеру задачи.",
    ]:
        add_bullet(doc, text)

    doc.add_heading("Задачи", level=1)
    by_num = {t["num"]: t for t in TASKS}
    for level_title, nums in LEVELS:
        doc.add_heading(level_title, level=2)
        for n in nums:
            t = by_num[n]
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(f"Задача {n}. {t['title']}")
            r.bold = True
            r.font.color.rgb = ACCENT2

            p2 = doc.add_paragraph()
            p2.paragraph_format.space_after = Pt(1)
            p2.paragraph_format.left_indent = Cm(0.3)
            add_rich(p2, t["ask"])

            p3 = doc.add_paragraph()
            p3.paragraph_format.space_after = Pt(3)
            p3.paragraph_format.left_indent = Cm(0.3)
            r3 = p3.add_run("Вернуть: " + ", ".join(t["cols"]))
            r3.font.size = Pt(9)
            r3.font.color.rgb = MUTED

    doc.add_heading("Что считается решённым", level=1)
    para(
        doc,
        "Все 12 задач помечены OK и внизу написано «12 из 12 задач решено полностью». "
        "Если задача не сошлась, проверка называет причину: «строк 10 вместо 9 — лишние 1», "
        "«все строки те же, но порядок другой», «должно быть 3 колонки, получено 2».",
    )
    para(
        doc,
        "После первого круга сделай второй: добавь в data.sql строку с новым статусом, "
        "код с четырьмя операциями и ещё одно подразделение без города — и прогони "
        "проверку снова. Если ответы остались верными на новых данных, ты написал запрос, "
        "а не подогнал его под пример.",
        muted=True,
    )

    doc.add_heading("Чек-лист перед проверкой", level=1)
    for text in [
        "**WHERE или HAVING** — условие на строку или на группу.",
        "**COUNT(*) или COUNT(DISTINCT)** — считаем строки или уникальные значения.",
        "**INNER или LEFT** — нужны ли строки без совпадений.",
        "**IS NULL** — пустые значения сравниваются только так, не через =.",
        "**ORDER BY** — если в задании сказано «по возрастанию».",
        "**Один запрос** — без второго SELECT через точку с запятой.",
    ]:
        add_bullet(doc, text)

    path = OUT / "Задания_SQL.docx"
    doc.save(path)
    return path


def build_review_doc():
    doc = Document()
    setup(doc, "Практикум SQL · разбор")

    h = doc.add_heading("Разбор: почему запрос такой", level=0)
    h.runs[0].font.color.rgb = ACCENT
    h.runs[0].font.size = Pt(22)
    p = doc.add_paragraph()
    r = p.add_run("12 задач: логика запроса, альтернативы и типичные ошибки")
    r.font.size = Pt(12)
    r.font.color.rgb = MUTED

    para(
        doc,
        "В каждом задании пять блоков: что просят, почему запрос устроен именно так, "
        "почему не подходит соседний вариант, как это пишется, и где обычно ошибаются. "
        "Читать подряд смысла мало: сначала реши задачу сам, запусти проверку, и только "
        "потом открой разбор по её номеру.",
    )

    doc.add_heading("Три правила, которые здесь тренируются", level=1)
    for text in [
        "**Строка или группа.** WHERE фильтрует строки до группировки, HAVING — группы после. "
        "Если в условии есть «количество», «сумма», «среднее» — это почти всегда HAVING.",
        "**NULL — это не значение.** NULL нельзя сравнить через =, только через IS NULL; "
        "COUNT(колонка) не считает NULL, а COUNT(*) считает; NOT IN с NULL возвращает пусто.",
        "**Порядок и тип — часть ответа.** Без ORDER BY порядок строк не гарантирован, "
        "а целочисленное деление 13/21 даёт 0, а не 0.619.",
    ]:
        add_bullet(doc, text)

    for t in TASKS:
        doc.add_heading(f"Задача {t['num']}. {t['title']}", level=1)
        doc.add_heading("Что просят", level=2)
        para(doc, t["ask"])

        doc.add_heading("Почему запрос устроен именно так", level=2)
        para(doc, t["why"])

        doc.add_heading("Почему не другой вариант", level=2)
        for text in t["why_not"]:
            add_bullet(doc, text)

        doc.add_heading("Как это пишется", level=2)
        add_code(doc, t["ref"])

        doc.add_heading("Типичные ошибки", level=2)
        for text in t["mistakes"]:
            add_bullet(doc, text)

        doc.add_heading("Что проверяет тест", level=2)
        para(doc, t["check"], muted=True)

    doc.add_heading("Шпаргалка: что когда писать", level=1)
    table(
        doc,
        ["Вопрос", "Инструмент", "Почему"],
        [
            ["Условие на строку", "WHERE", "Работает до группировки, видит каждую строку"],
            ["Условие на количество в группе", "HAVING", "Считает уже сгруппированные строки"],
            ["Убрать повторы", "DISTINCT", "Уникальность по всем выбранным колонкам"],
            ["Посчитать строки", "COUNT(*)", "Считает строки, включая строки с NULL"],
            ["Посчитать значения", "COUNT(col)", "Не считает NULL"],
            ["Посчитать уникальные", "COUNT(DISTINCT col)", "Считает разные значения, а не строки"],
            ["Соединить таблицы", "JOIN ... ON", "Совпадения по ключу; без ON — декартово произведение"],
            ["Сохранить строки без пары", "LEFT JOIN", "Правая часть становится NULL"],
            ["Найти «чего нет»", "LEFT JOIN + IS NULL или NOT EXISTS", "NOT IN ломается на NULL"],
            ["Взять N строк", "ORDER BY + LIMIT", "LIMIT без сортировки — произвольные строки"],
            ["Последняя запись в группе", "ROW_NUMBER() OVER (PARTITION BY ...)", "Нумерует строки внутри группы"],
            ["Доля в процентах", "100.0 * ... / ...", "Точка включает дробное деление"],
        ],
        [5.0, 4.6, 7.4],
    )

    doc.add_heading("Что могут спросить на собеседовании", level=1)
    qa = [
        ("Чем WHERE отличается от HAVING?",
         "WHERE фильтрует строки до группировки, HAVING — группы после. Агрегаты в WHERE "
         "запрещены, потому что в момент фильтрации групп ещё нет."),
        ("Чем COUNT(*) отличается от COUNT(column)?",
         "COUNT(*) считает строки, COUNT(column) — непустые значения этой колонки. "
         "Если в колонке есть NULL, числа разойдутся."),
        ("Когда нужен LEFT JOIN?",
         "Когда в отчёт должны попасть строки левой таблицы без совпадений: город без "
         "документов, клиент без заказов, сотрудник без задач."),
        ("Почему NOT IN может вернуть пустой результат?",
         "Если в подзапросе есть NULL, сравнение с ним даёт «неизвестно», и условие не "
         "выполняется. NOT EXISTS или LEFT JOIN + IS NULL надёжнее."),
        ("Как найти последнюю запись в группе?",
         "ROW_NUMBER() OVER (PARTITION BY ключ ORDER BY дата DESC) и фильтр rn = 1; "
         "либо коррелированный подзапрос с MAX(дата)."),
        ("Почему 13/21 даёт 0?",
         "Деление целых в SQL даёт целое. Нужно 100.0 * 13 / 21 или CAST(... AS REAL)."),
    ]
    for q, a in qa:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.keep_with_next = True
        add_rich(p, f"**{q}**")
        para(doc, a, muted=True)

    doc.add_heading("Если что-то не идёт", level=1)
    for text in [
        "**«Синтаксическая ошибка»** — проверь запятые между колонками и кавычки: строки в одинарных.",
        "**«Нет такой колонки»** — сверься со схемой: date, term, vsp, city.",
        "**«Строк 21 вместо 16»** — забыл DISTINCT или GROUP BY.",
        "**«Все строки те же, но порядок другой»** — добавь ORDER BY с тем же набором колонок.",
        "**«0 строк»** — чаще всего INNER JOIN вместо LEFT или = NULL вместо IS NULL.",
    ]:
        add_bullet(doc, text)

    doc.add_paragraph()
    para(
        doc,
        "Когда все 12 задач зелёные, вернись к тестовому заданию: там те же четыре идеи — "
        "DISTINCT, COUNT(DISTINCT), HAVING и подзапрос с MAX. Практикум закрывает именно их, "
        "плюс JOIN и NULL, которые спрашивают на собеседовании.",
        muted=True,
    )

    path = OUT / "Разбор_SQL.docx"
    doc.save(path)
    return path


def to_pdf(path: Path):
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(path)],
        check=True, capture_output=True, timeout=300,
    )
    return path.with_suffix(".pdf")


if __name__ == "__main__":
    for p in (build_tasks_doc(), build_review_doc()):
        print("saved", p)
        print("pdf  ", to_pdf(p))
