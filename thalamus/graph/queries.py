from .interfaces import GraphQuery, PathSpec, Step

path_asset_docs_via_model = PathSpec(
    seed_type="Asset",
    steps=[Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")]
)

path_asset_docs_direct = PathSpec(
    seed_type="Asset",
    steps=[Step("DESCRIBED_BY","out","Document")]
)

def documents_for_assets(q: GraphQuery, asset_ids):
    ids1 = q.traverse(asset_ids, path_asset_docs_via_model)
    ids2 = q.traverse(asset_ids, path_asset_docs_direct)
    return sorted(set(ids1) | set(ids2))
