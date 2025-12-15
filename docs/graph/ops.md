# Построение графа из ingestion-метаданных

Модуль: `thalamus.graph.ops`

`upsert_from_ingest_meta()` — универсальный маппер: читает поля из `meta` и
создает/обновляет узлы и связи в `GraphStore`

## IngestMapping

```python
@dataclass(frozen=True)
class IngestMapping:
    asset_id: str = "asset_id"
    asset_kind: Optional[str] = "asset_kind"
    site_id: Optional[str] = "site_id"
    site_name: Optional[str] = "site_name"
    model_id: Optional[str] = "model_id"
    model_vendor: Optional[str] = "vendor"
    model_name: Optional[str] = "model_name"
    doc_id: Optional[str] = "doc_id"
    doc_title: Optional[str] = "doc_title"
    doc_lang: Optional[str] = "lang"

    rel_uses: str = "USES"
    rel_described_by: str = "DESCRIBED_BY"
    rel_located_at: str = "LOCATED_AT"
```

Назначение:
- позволяет согласовать поля метаданных ingestion (`Chunk.meta`) с графовой схемой;
- позволяет переопределить имена связей (если профиль отличается)

## upsert_from_ingest_meta(meta, store, mapping, profile)

Поведение:
1) Читает идентификаторы:
- `asset_id`, `site_id`, `model_id`, `doc_id`
2) Upsert’ит узлы (если id присутствует):
- `Asset(id=canonize_id(asset_id), props={"kind": asset_kind})`
- `Site(id=canonize_id(site_id), props={"name": site_name})`
- `Model(id=str(model_id), props={"vendor": vendor, "name": model_name})`
- `Document(id=str(doc_id), props={"title": doc_title, "lang": lang})`
3) Создает ребра (если присутствуют обе стороны):
- `Asset --USES--> Model`
- `Asset --DESCRIBED_BY--> Document`
- `Model --DESCRIBED_BY--> Document`
- `Asset --LOCATED_AT--> Site`

### Пример

```python
from thalamus.graph.ops import upsert_from_ingest_meta, IngestMapping

mapping = IngestMapping(asset_id="pak_id", site_id="installation_id")
upsert_from_ingest_meta(chunk_meta, store, mapping=mapping)
```

## Взаимодействие с Profile

`upsert_from_ingest_meta()` использует активный профиль через `get_active_profile()`
Проверка “разрешено ли ребро” может быть выполнена отдельно через `assert_allowed_edge()`
Рекомендуемая практика:
- валидировать профиль на этапе тестов/CI,
- валидировать входные метаданные на ingestion-этапе
