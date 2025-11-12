# Профили типов и связей

Базовый профиль: `thalamus/graph/profiles/core.yml`

```yaml
nodes:
  - Asset
  - Model
  - Document
  - Site

relations:
  - {name: PART_OF,      dir: out, src: Asset,    dst: Asset}
  - {name: LOCATED_AT,   dir: out, src: Asset,    dst: Site}
  - {name: USES,         dir: out, src: Asset,    dst: Model}
  - {name: DESCRIBED_BY, dir: out, src: "*",      dst: Document}
  - {name: SUPERSEDES,   dir: out, src: Document, dst: Document}
  - {name: TRANSLATES,   dir: out, src: Document, dst: Document}
  - {name: REFERS_TO,    dir: out, src: "*",      dst: "*"}
```

# Расширение профиля
Создайте свой YAML (например, docs/graph/refinery.yml) и добавьте новые nodes/relations
Рекомендуется доменную специфику держать в props.kind у Node(type="Asset")