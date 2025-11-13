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

## Как активировать профиль
* Способ 1 (через ENV):
```bash
export THALAMUS_GRAPH_PROFILE=/abs/path/to/your.yml
export THALAMUS_GRAPH_ENFORCE=1  # включить строгую проверку
```

* Способ 2 (в коде):
```python
from thalamus.graph.profile import load_profile_from_path, set_active_profile
set_active_profile(load_profile_from_path("docs/graph/refinery.yml"))
```

## Как расширить профиль проекта
Создайте `your.yml`, например:
```yaml
nodes:
  - Asset
  - Model
  - Document
  - Site
  - Supplier

relations:
  - {name: USES,         dir: out, src: Asset,    dst: Model}
  - {name: DESCRIBED_BY, dir: out, src: Asset,    dst: Document}
  - {name: DESCRIBED_BY, dir: out, src: Model,    dst: Document}
  - {name: PROVIDED_BY,  dir: out, src: Model,    dst: Supplier}
```
!Если включен ENFORCE, любые ребра вне списка вызовут ValueError
