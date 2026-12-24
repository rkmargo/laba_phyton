# Лабораторная «Три бизнеса, один релиз» — Вариант 1. «Последняя коробка»

Сервис резервирования товара для магазина настольных игр «Третий ход»:
создаёт и отменяет резервы, показывает доступные остатки.
Состояние хранится в памяти процесса, начальные данные — `examples/config.json`.

## Структура

- `inventory.py` — класс `Inventory` (бизнес-логика, без HTTP)
- `app.py` — FastAPI-приложение (`app:app`)
- `tests/` — pytest-тесты (логика и HTTP)
- `.github/workflows/ci.yml` — pytest + Ruff на push и pull_request

## Установка

Нужен Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

## Запуск

```bash
python -m uvicorn app:app
```

По умолчанию читается `examples/config.json`. Свой файл:

```bash
APP_CONFIG=/path/to/config.json python -m uvicorn app:app
```

Интерактивная документация: http://127.0.0.1:8000/docs

## Тесты и линтер

```bash
python -m pytest -q
ruff check .
```

## Демонстрационный сценарий (свежий запуск, `{"stock":{"A":5}}`)

1. Начальное состояние:
   ```bash
   curl -s localhost:8000/state
   ```
   → `200` `{"available":{"A":5},"active_ids":[]}`

2. Зарезервировать все 5 единиц:
   ```bash
   curl -s -X POST localhost:8000/reservations -H 'Content-Type: application/json' \
     -d '{"id":"r1","sku":"A","quantity":5}'
   ```
   → `201` `{"id":"r1"}`

3. Попробовать ещё одну под `r2`:
   ```bash
   curl -s -X POST localhost:8000/reservations -H 'Content-Type: application/json' \
     -d '{"id":"r2","sku":"A","quantity":1}'
   ```
   → `409` `{"detail":"insufficient_stock"}`

4. Отменить `r1`:
   ```bash
   curl -s -i -X DELETE localhost:8000/reservations/r1
   ```
   → `204`, тело пустое

5. Повторить запрос `r2` из шага 3 → `201` `{"id":"r2"}`

6. Итоговое состояние:
   ```bash
   curl -s localhost:8000/state
   ```
   → `200` `{"available":{"A":4},"active_ids":["r2"]}`

## Коды ошибок

| Запрос | Статус | detail |
|---|---|---|
| `POST /reservations`, ID уже использован | 409 | `duplicate_id` |
| неизвестный артикул | 404 | `unknown_sku` |
| `quantity < 1` | 422 | `invalid_quantity` |
| не хватает остатка | 409 | `insufficient_stock` |
| `DELETE /reservations/{id}`, резерва нет | 404 | `not_active` |

Отсутствует обязательное поле или некорректный JSON → `422` со стандартным телом FastAPI.

## GitHub Actions в одном PR

- Запуск с ошибкой: _ВСТАВЬТЕ ССЫЛКУ_
- Запуск после исправления: _ВСТАВЬТЕ ССЫЛКУ_
