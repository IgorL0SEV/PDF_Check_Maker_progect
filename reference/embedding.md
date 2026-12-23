# Встраивание генератора в другие проекты

> По состоянию на 2026-12-24. Проверено на Windows, Python 3.12,
> чистый venv с `pip install -e` от корня этого проекта.

Проект собирается как pip-пакет `pdf-check-maker`, чтобы другие проекты
могли импортировать генератор и создавать PDF из собственных объектов
счёта, не копируя `pdf_generator.py` и не повторяя логику fallback.

## Установка

В окружении проекта-потребителя:

```powershell
pip install -e D:\путь\к\PDF_Check_Maker_progect
```

Editable-установка рекомендуется: модуль остаётся в каталоге
проекта-владельца, поэтому его собственные `templates/`, `assets/` и
`data/` остаются доступными по относительным путям. Публикации в PyPI
у проекта нет; `pip install pdf-check-maker` из PyPI работать не будет.

## Проверенный пример

Этот код реально выполнен: PDF создан движком `xhtml2pdf`, сигнатура
`%PDF` проверена, текст извлечён `pypdf`, номер счёта и кириллическое
имя покупателя найдены в документе.

```python
import decimal
from pdf_generator import Invoice, InvoiceItem, generate_invoice, format_money

print("money:", format_money(decimal.Decimal("199.90")))  # 199,90

inv = Invoice(
    invoice_id="EMBED-TEST-001",
    customer_name="Тестовое встраивание",
    date="2026-12-24",
    items=[InvoiceItem(product="Тестовая позиция", qty=2, price=decimal.Decimal("199.90"))],
)
path, engine = generate_invoice(
    inv,
    r"D:\путь\к\PDF_Check_Maker_progect\templates\invoice.html",
    output_dir=r"D:\путь\к\вашему\проекту\out",
)
assert str(path).endswith(".pdf")
print(engine, path)  # xhtml2pdf ...\invoice_embed-test-001.pdf
```

Важная деталь окружения: пример выполнялся из каталога
проекта-владельца (см. ниже про пути и шрифт).

## Публичное API

Все имена импортируются из корневого модуля `pdf_generator`.

| Имя | Назначение |
|---|---|
| `Invoice(invoice_id, customer_name, date, items)` | Счёт; свойство `total` — итог в `Decimal` с округлением до копеек |
| `InvoiceItem(product, qty, price)` | Позиция счёта; свойство `line_total` — `price * qty` с округлением до копеек |
| `load_invoices(path)` | Загрузка по расширению: `.csv` → CSV-загрузчик, `.json` → JSON-загрузчик |
| `load_csv_invoices(path)` | CSV; строки группируются по номеру счёта; возвращает `list[Invoice]` |
| `load_json_invoices(path)` | JSON; список или объект с ключом `invoices`; возвращает `list[Invoice]` |
| `render_html(template_path, invoice)` | Подстановка счёта в Jinja2-шаблон; возвращает HTML-строку |
| `render_pdf(html_text, output_path, base_dir)` | HTML → PDF; WeasyPrint, при ошибке — xhtml2pdf; возвращает имя движка |
| `generate_invoice(invoice, template_path, output_dir=OUTPUT_DIR)` | Полный цикл: HTML + PDF; возвращает `(Path, имя_движка)` |
| `format_money(amount)` | Сумма в `str`: пробелы между тысячами, десятичная запятая, 2 знака |
| `safe_filename(text)` | Имя для файла: запрещённые символы Windows заменяются, `../` не образуется |
| `PdfCheckError` | Базовая ошибка с понятным сообщением |
| `DataError(PdfCheckError)` | Ошибка чтения или проверки исходных данных |
| `PDFGenerationError(PdfCheckError)` | Оба движка не сработали; содержит причины обеих попыток |

`Decimal` обязателен для цен: `InvoiceItem` хранит `price: Decimal`,
деньги считаются только в `Decimal`, без арифметики на `float`.

## Пути: шаблоны, шрифт, данные

Модуль пакуется как один файл `pdf_generator.py` (`py-modules`,
PEP 621/setuptools, см. `pyproject.toml`). **Шаблоны, шрифт и примеры
данных не входят в пакет** — они остаются в проекте-владельце:

- `templates/invoice.html` — путь к шаблону передаётся в
  `generate_invoice` / `render_html` явно;
- `assets/DejaVuSans.ttf` — подключён в шаблоне относительным путём
  `url("assets/DejaVuSans.ttf")`.
- `data/` — каталог примеров; в чужом проекте свои данные читаются
  через `load_invoices` с любым путём;
- `output/` — каталог результата задаётся аргументом `output_dir`.

Проект-потребитель может хранить собственный шаблон и шрифт у себя:
скопируйте связку «шаблон + `assets/`» или напишите свой шаблон —
логике генератора всё равно, где лежит файл.

## PDF-движки

Порядок тот же, что и в CLI: сначала WeasyPrint, при ошибке импорта
или рендеринга — xhtml2pdf с причиной в stderr.

- Локально на Windows без GTK3 фактический движок — **xhtml2pdf**.
- WeasyPrint на Windows требует библиотек GTK3/Pango; его ветка
  проверена в CI на Ubuntu (см. README, раздел «WeasyPrint и GTK3»).

## Важно: xhtml2pdf и рабочий каталог

Начиная с версий xhtml2pdf 0.2.28–0.2.29 (свежая установка зависит от
индекса PyPI), в xhtml2pdf появился режим ограничения чтения локальных
файлов. На Windows каталог проекта с буквой диска (`D:\...`)
распознаётся как URL со схемой, поэтому ограничение срабатывает
относительно **текущего рабочего каталога** процесса, а не каталога
проекта-владельца. Относительный `url("assets/DejaVuSans.ttf")`
в шаблоне тогда разрешается от рабочего каталога.

Практический вывод: **запускайте процесс из корня проекта-владельца**
(или из каталога, внутри которого доступен `assets/DejaVuSans.ttf`),
если PDF содержит кириллицу и вы рассчитываете на xhtml2pdf на Windows.
Иначе шрифт не встроится, и кириллица выйдет пустыми рамками.

Проверено: пример выше из корня проекта-владельца даёт PDF с
кириллицей через xhtml2pdf; тот же код из чужого каталога создаёт PDF,
но со шрифтовой подменой. На версиях xhtml2pdf без этого режима
ограничения рабочий каталог роли не играет.
