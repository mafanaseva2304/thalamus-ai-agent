# Рецепты

## Документы для актива (через модель или напрямую)
```python
path_via_model = PathSpec(
  seed_type="Asset",
  steps=[Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")]
)

path_direct = PathSpec(
  seed_type="Asset",
  steps=[Step("DESCRIBED_BY","out","Document")]
)
```

## Активы, связанные с документом (обратный обход)
```python
path_assets_from_doc = PathSpec(
  seed_type="Document",
  steps=[Step("DESCRIBED_BY","in","Model"), Step("USES","in","Asset")]
)
```

## Подграф вокруг актива
```python
sg = g.subgraph(["A1"], "Asset", depth=2)
# используйте узлы/ребра для построения контекстной плашки ответа
```


# Профиль для модуля (YAML)
## `thalamus/graph/profiles/core.yml`