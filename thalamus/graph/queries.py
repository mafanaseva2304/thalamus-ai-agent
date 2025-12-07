from __future__ import annotations
from typing import List, Optional, Iterable
from .interfaces import GraphQuery, PathSpec, Step
from .profile import Profile, get_active_profile

#TODO: сделать универсальными под профиль которых из yml можно менять

def _has_rel(prof: Profile, name: str, src: Optional[str]=None, dst: Optional[str]=None) -> bool:
    for r in prof.relations:
        if r.name != name: 
            continue
        src_ok = (src is None) or r.src in ("*", src)
        dst_ok = (dst is None) or r.dst in ("*", dst)
        if src_ok and dst_ok:
            return True
    return False

def make_documents_path_for_assets(prof: Optional[Profile]=None) -> List[PathSpec]:
    """
    конструирует типовые пути Asset -> ... -> Document на основе профиля
    возвращает список альтернативных PathSpec, которые можно объединить
    """
    prof = prof or get_active_profile()
    paths: List[PathSpec] = []

    # вариант через модель: Asset -(USES)-> Model -(DESCRIBED_BY)-> Document
    if _has_rel(prof, "USES", src="Asset", dst="Model") and _has_rel(prof, "DESCRIBED_BY", src="Model", dst="Document"):
        paths.append(PathSpec("Asset", [Step("USES","out","Model"), Step("DESCRIBED_BY","out","Document")]))

    # прямое описание: Asset -(DESCRIBED_BY)-> Document
    if _has_rel(prof, "DESCRIBED_BY", src="Asset", dst="Document"):
        paths.append(PathSpec("Asset", [Step("DESCRIBED_BY","out","Document")]))

    return paths

def documents_for_assets(q: GraphQuery, asset_ids: Iterable[str], prof: Optional[Profile]=None) -> List[str]:
    """собирает документы для активов по всем допустимым путям из профиля"""
    paths = make_documents_path_for_assets(prof)
    found: List[str] = []
    for p in paths:
        found.extend(q.traverse(list(asset_ids), p))
    # uniq, preserve order
    seen, out = set(), []
    for x in found:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
