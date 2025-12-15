# Ассеты и `assets_root` (kind = `image`)

Чтобы считать эмбеддинг изображения, пайплайн должен получить путь/URL на файл

---

## Источник пути

Для `vector_kind="image"` пайплайн берет `meta.saved_uri`; `saved_uri` формируется на этапе `processing` и может быть:
- относительным путем внутри `out/<slug>/…` (например `images/plot.png`)
- абсолютным путем
- HTTP(S) URL

---

## Нормализация через `assets_root`

Если `saved_uri` **относительный** и задан `assets_root`, пайплайн склеит путь:

```text
<assets_root>/<saved_uri>
```

Пример:

- `assets_root="out/manual_1"`
- `saved_uri="images/plot.png"`

-> payload для image-эмбеддера: `out/manual_1/images/plot.png`

---

## Практические рекомендации

- Если индексация чанков происходит **не из папки документа**, а из общего `out/`,
  нужно указать `assets_root` так, чтобы он попадал в реальный файл.
- Если `saved_uri` — URL, `assets_root` не применяется
