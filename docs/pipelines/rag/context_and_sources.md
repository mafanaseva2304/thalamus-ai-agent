# Контекст и источники

Этот файл описывает два формата, которые использует `RAGPipeline`:

1) как `Hit` превращается в текстовый контекст для LLM  
2) как `Hit` превращается в объект `sources` для ответа наружу

## Контекст для LLM

Каждый `Hit` форматируется как:

```
[TAG] <body>
```

Где:

- `TAG` выбирается по `meta["modality"]`:
  - `image_caption` -> `[IMG-CAP]`
  - `image_context` -> `[IMG-CTX]`
  - `formula` -> `[FORMULA]`
  - `formula_context` -> `[FORM-CTX]`
  - `table` -> `[TABLE]`
  - `text` или неизвестно -> `[TEXT]`
- `body` — `Hit.text`

Если включен флаг `include_asset_uris_in_prompt=True`, то для image-фрагментов добавляется приписка:

```
(asset: <saved_uri>)
```

`saved_uri` читается из `Hit.meta["saved_uri"]`

## Формат `sources` в ответе

`sources` — это список словарей, сформированных из `Hit` и его `meta`

Поле | Смысл
---|---
`id` | `Hit.id`
`thid` | детерминированный id (берется из `meta["thid"]`, иначе равен `Hit.id`)
`score` | финальный score (после всех модификаций в retrieval)
`text` | `Hit.text`
`doc` | имя документа (`meta["doc_title"]` или `meta["doc_name"]`)
`page_from`, `page_to` | страницы фрагмента
`section` | строка раздела (`meta["section_path_str"]` или join `meta["section_path"]`)
`source` | URI/путь источника (`meta["source_uri"]` / `source_uris` / `source_path`)
`doc_type` | тип документа (если есть)
`lang` | язык (если есть)
`doc_id` | id документа (если есть)
`modality` | модальность (`meta["modality"]`)
`saved_uri` | относительный или абсолютный путь к ассету (картинка/формула)
`weaviate_uuid` | UUID объекта стора (если присутствует в `meta`)

## Рекомендованная практика

- Использовать `thid` как основной ключ для “стабильных источников” при отладке и кэшировании
- В UI показывать `doc`, `page_from`, `section`, `score`, а для изображений — `saved_uri`
- Если `saved_uri` относительный, на стороне приложения иметь настройку корня ассетов (например, `ASSETS_WEB_ROOT`)
