from dataclasses import dataclass, field
from typing import Dict, Any, Optional

@dataclass(frozen=True)
class Node:
    type: str
    id: str
    props: Dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class Edge:
    src_type: str
    src_id: str
    rel: str
    dst_type: str
    dst_id: str
    props: Dict[str, Any] = field(default_factory=dict)
