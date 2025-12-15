# Ассеты: изображения и рендеры формул

Processing переносит локальные ассеты (картинки, рендеры формул) в структуру `out/<doc_slug>/…`,
чтобы downstream мог отдавать пользователю ссылки на сохраненные файлы

---

## Источники ассетов

- `ImageBlock.uri`
- `FormulaBlock.img_uri`

---

## Разрешение пути

Для `src_uri` формируются кандидаты:

1) `doc_dir / src_uri`
2) `doc_dir / images / basename(src_uri)`
3) `doc_dir / basename(src_uri)`

Берется первый существующий файл

---

## Копирование в `out_dir`

Если найден локальный файл:
- копируется в:
  - `out/<slug>/images/<name>` или
  - `out/<slug>/formulas/<name>`
- в метаданные чанка добавляется `saved_uri`:
  - `images/<name>` или `formulas/<name>`

Если `src_uri` — HTTP(S), копирование не выполняется, а `saved_uri` может ссылаться на исходный URL

---

## Использование `saved_uri`

`saved_uri` хранится в `Chunk.meta` и используется для:
- построения URL на static files,
- отдачи ссылок на изображения/рендеры в ответах ассистента
