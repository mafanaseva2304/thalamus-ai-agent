from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List, Dict, Any, Iterable
import os
import yaml

# python 3.11+: use importlib.resources.files
try:
    from importlib.resources import files as pkg_files
except Exception:
    pkg_files = None  # type: ignore

@dataclass
class RelationSpec:
    name: str
    dir: str
    src: str
    dst: str

@dataclass
class Profile:
    nodes: List[str]
    relations: List[RelationSpec]

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Profile":
        nodes = [str(x) for x in d.get("nodes", [])]
        rels_raw = d.get("relations", []) or []
        rels: List[RelationSpec] = []
        for r in rels_raw:
            rels.append(RelationSpec(
                name=str(r["name"]),
                dir=str(r.get("dir", "out")),
                src=str(r.get("src", "*")),
                dst=str(r.get("dst", "*")),
            ))
        return cls(nodes=nodes, relations=rels)

    def allows(self, *, rel: str, direction: str, src_type: str, dst_type: str) -> bool:
        """Проверка: разрешен ли rel между src_type и dst_type в данном направлении."""
        for spec in self.relations:
            if spec.name != rel:
                continue
            if spec.dir != direction:  # "out" или "in" (инверсию не делаем — проверяем как есть)
                continue
            src_ok = (spec.src == "*") or (spec.src == src_type)
            dst_ok = (spec.dst == "*") or (spec.dst == dst_type)
            if src_ok and dst_ok:
                return True
        return False


_ACTIVE_PROFILE: Optional[Profile] = None

def load_core_profile() -> Profile:
    """load core.yml, упакованного в пакет (thalamus.graph.profiles)"""
    if pkg_files is None:
        # fallback: попытка относительного пути
        core_path = os.path.join(os.path.dirname(__file__), "profiles", "core.yml")
        with open(core_path, "r", encoding="utf-8") as f:
            return Profile.from_dict(yaml.safe_load(f))
    data = (pkg_files("thalamus.graph").joinpath("profiles/core.yml")).read_text(encoding="utf-8")
    return Profile.from_dict(yaml.safe_load(data))

def load_profile_from_path(path: str) -> Profile:
    with open(path, "r", encoding="utf-8") as f:
        return Profile.from_dict(yaml.safe_load(f))

def set_active_profile(profile: Optional[Profile]) -> None:
    global _ACTIVE_PROFILE
    _ACTIVE_PROFILE = profile

def get_active_profile() -> Profile:
    global _ACTIVE_PROFILE
    if _ACTIVE_PROFILE is None:
        # поддержка ENV для кастомного профиля
        custom = os.getenv("THALAMUS_GRAPH_PROFILE")
        if custom:
            set_active_profile(load_profile_from_path(custom))
        else:
            set_active_profile(load_core_profile())
    return _ACTIVE_PROFILE

def assert_allowed_edge(*, rel: str, src_type: str, dst_type: str, direction: str) -> None:
    """поднять исключение, если ребро не разрешено профилем"""
    prof = get_active_profile()
    if not prof.allows(rel=rel, src_type=src_type, dst_type=dst_type, direction=direction):
        raise ValueError(
            f"Graph edge not allowed by profile: {src_type} -[{rel} {direction}]-> {dst_type}"
        )
