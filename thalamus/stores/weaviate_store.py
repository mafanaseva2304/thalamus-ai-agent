from __future__ import annotations
from typing import Iterable, List, Dict, Any, Optional
import json
from urllib.parse import urlparse

import weaviate
from weaviate.classes.init import Auth
from weaviate.classes.config import (
    Property,
    DataType,
    Configure,
    VectorDistances,
)
from weaviate.classes.query import MetadataQuery
from weaviate.classes.query import Filter as WvFilter

from .vector_base import VectorStore
from ..schemas.retrieval import Hit


def _list_collections(client: weaviate.WeaviateClient) -> List[str]:
    try:
        raw = client.collections.list_all()
    except Exception:
        return []
    out: List[str] = []
    for c in raw:
        name = getattr(c, "name", None) or str(c)
        out.append(name)
    return out
    
def _parse_url(url: str):
    u = urlparse(url)
    host = u.hostname or "localhost"
    port = u.port or (443 if u.scheme == "https" else 8080)
    secure = (u.scheme == "https")
    return host, port, secure

def _to_filter(where):
    if where is None or isinstance(where, WvFilter):
        return where
    prop = where.get("property") or (where.get("path") or [None])[-1]
    op = (where.get("operator") or "").lower()
    f = WvFilter.by_property(prop)
    if op == "equal":
        val = where.get("valueText") or where.get("valueString") or where.get("value")
        return f.equal(val)
    if op in ("containsany", "in"):
        arr = where.get("valueTextArray") or where.get("valueArray") or []
        return f.contains_any(arr)
    if op == "notequal":
        val = where.get("valueText") or where.get("valueString") or where.get("value")
        return f.not_equal(val)
    return None


class WeaviateStore(VectorStore):
    """стор под Weaviate v4 (collections API)
    - поддерживает single-vector (без named vectors)
    - поддерживает named vectors (мультимодальность)

    ожидается одна коллекция (по умолчанию 'ThalamusChunk') со схемой:
    properties:
        thid: TEXT
        text: TEXT
        meta_json: TEXT
        doc_id: TEXT
        chunk_type: TEXT
        modality: TEXT
        section_path_str: TEXT

    params:
      - url: 'http://localhost:8080' или 'https://...' или 'local'
      - class_name: имя коллекции
      - vector_index_config: None -> single-vector; иначе dict[str, Configure.VectorIndex]
        пример:
          {
            "text": Configure.VectorIndex.hnsw(distance=VectorDistances.COSINE, vector_size=1024),
            "image": Configure.VectorIndex.hnsw(distance=VectorDistances.COSINE, vector_size=512),
          }
    """

    def __init__(
        self,
        url: str,
        api_key: Optional[str] = None,
        class_name: str = "ThalamusChunk",
        vector_index_config: Optional[Dict[str, Any]] = None,  # None -> single-vector
    ):
        if url == "local":
            client = weaviate.connect_to_local()
        else:
            http_host, http_port, http_secure = _parse_url(url)
            grpc_host = http_host
            grpc_port = 50051
            grpc_secure = http_secure

            client = weaviate.connect_to_custom(
                http_host=http_host,
                http_port=http_port,
                http_secure=http_secure,
                grpc_host=grpc_host,
                grpc_port=grpc_port,
                grpc_secure=grpc_secure,
                auth_credentials=Auth.api_key(api_key) if api_key else None,
            )

        self.client = client
        self.class_name = class_name
        # None -> single-vector; dict[name -> VectorIndex config] -> named vectors
        self._named_vectors_config: Optional[Dict[str, Any]] = vector_index_config
        self._ensure_collection()
        self.coll = self.client.collections.get(self.class_name)

    @property
    def raw_client(self):
        return self.client

    @property
    def collection(self):
        return self.coll

    def close(self):
        try:
            self.client.close()
        except Exception:
            pass

    ### schema
    def _ensure_collection(self):
        existing = _list_collections(self.client)
        if self.class_name in existing:
            #TODO: дополнительно проверять совместимость размеров и кидать
            # понятную ошибку, но пока ответственность на вызывающем
            return

        #TODO: добавить возможность расширить или полнстью заменить схему
        props = [
            Property(name="thid", data_type=DataType.TEXT),      # детерминированный ID
            Property(name="text", data_type=DataType.TEXT),
            Property(name="meta_json", data_type=DataType.TEXT),
            Property(name="doc_id", data_type=DataType.TEXT),
            Property(name="chunk_type", data_type=DataType.TEXT),
            Property(name="modality", data_type=DataType.TEXT),
            Property(name="section_path_str", data_type=DataType.TEXT),
        ]

        if self._named_vectors_config is None:
            # single-vector режим
            vec_cfg = Configure.Vectors.self_provided(
                vector_index_config=Configure.VectorIndex.hnsw(
                    distance_metric=VectorDistances.COSINE
                )
            )
            self.client.collections.create(
                name=self.class_name,
                properties=props,
                vector_config=vec_cfg,
            )
        else:
            # named vectors
            vec_cfgs = []
            for name, idx_cfg in self._named_vectors_config.items():
                # если idx_cfg не задан явно, HNSW+COSINE
                if idx_cfg is None:
                    idx_cfg = Configure.VectorIndex.hnsw(
                        distance_metric=VectorDistances.COSINE
                    )
                vec_cfgs.append(
                    Configure.Vectors.self_provided(
                        name=name,
                        vector_index_config=idx_cfg,
                    )
                )

            self.client.collections.create(
                name=self.class_name,
                properties=props,
                vector_config=vec_cfgs,
            )

    def available_vector_kinds(self) -> List[str]:
        """
        return: list доступных named vectors для коллекции
        Если single-vector — list []
        """
        if self._named_vectors_config is None:
            return []
        return sorted(self._named_vectors_config.keys())

    def _is_named_vectors(self) -> bool:
        return self._named_vectors_config is not None
    
    ### VectorStore API
    
    # Single-vector add
    def add(
        self,
        ids: List[str],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        embeddings: List[List[float]],
    ) -> None:
        if self._is_named_vectors():
            # если коллекция настроена под named vectors,
            # single-vector add не имеет смысла — просит вызывать add_multivectors
            raise RuntimeError(
                "Collection is configured with named vectors. "
                "Use add_multivectors() instead.")
        with self.coll.batch.dynamic() as batch:
            for i, uid in enumerate(ids):
                m = metadatas[i]
                props = {
                    "thid": ids[i],                                 # ID как свойство
                    "text": documents[i],
                    "meta_json": json.dumps(m, ensure_ascii=False),
                    "doc_id": str(m.get("doc_id") or ""),
                    "chunk_type": str(m.get("chunk_type") or ""),
                    "modality": str(m.get("modality") or ""),
                    "section_path_str": str(m.get("section_path_str") or ""),
                }
                batch.add_object(properties=props, vector=embeddings[i])

    # Named-vectors add
    def add_multivectors(
        self,
        ids: List[str],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        vectors_by_kind: Dict[str, List[List[float]]],
    ) -> None:
        if not self._is_named_vectors():
            raise RuntimeError(
                "Collection has no named vectors configured. "
                "Provide vector_index_config at init or use add() for single-vector.")
        # sanity: длины списков должны совпадать
        n = len(ids)
        for kind, mat in vectors_by_kind.items():
            if len(mat) != n:
                raise ValueError(f"vectors_by_kind['{kind}'] length {len(mat)} != ids length {n}")

        with self.coll.batch.dynamic() as batch:
            for i in range(n):
                m = metadatas[i]
                props = {
                    "thid": ids[i],                                 # ID как свойство
                    "text": documents[i],
                    "meta_json": json.dumps(m, ensure_ascii=False),
                    "doc_id": str(m.get("doc_id") or ""),
                    "chunk_type": str(m.get("chunk_type") or ""),
                    "modality": str(m.get("modality") or ""),
                    "section_path_str": str(m.get("section_path_str") or ""),
                }
                # dict: имя named-вектора -> эмбеддинг
                vecs = {k: mat[i] for k, mat in vectors_by_kind.items() if mat[i] is not None}
                batch.add_object(properties=props, vector=vecs)

    def delete(self, ids: Iterable[str]) -> None:
        ids = list(ids)
        if not ids:
            return
        # chunkуем список, чтобы не упереться в лимит length of operands
        CHUNK = 200
        for i in range(0, len(ids), CHUNK):
            part = ids[i:i+CHUNK]
            flt = WvFilter.by_property("thid").contains_any(part)
            try:
                self.coll.data.delete_many(where=flt)
            except Exception:
                pass

    def count(self) -> int:
        agg = self.coll.aggregate.over_all(total_count=True)
        return int(agg.total_count or 0)
    
    def query(
        self,
        query_embedding: List[float],
        k: int,
        where: Optional[Dict[str, Any]] = None,
        vector_kind: Optional[str] = None,  # имя named vector при мультимодальности
        return_vectors: bool = False,
    ) -> List[Hit]:
        """
        Если return_vectors=True, пытаемся проставить Hit.vector эмбеддингом того же vector_kind
        """
        # если named vectors есть, но vector_kind не указан — взять первый по алфавиту, чтобы не падать
        #TODO: (наверное стоит поставить 'text' дефолт)
        target: Optional[str] = None
        if self._is_named_vectors():
            if vector_kind:
                target = vector_kind
            else:
                kinds = self.available_vector_kinds()
                target = "text" if "text" in kinds else (kinds[0] if kinds else None)

        flt = _to_filter(where)
        res = self.coll.query.near_vector(
            near_vector=query_embedding,
            limit=k,
            target_vector=target,
            filters=flt,
            return_metadata=MetadataQuery(distance=True),
            include_vector=return_vectors,
        )

        hits: List[Hit] = []
        for o in res.objects or []:
            props = o.properties or {}
            meta = json.loads((props.get("meta_json") or "{}"))
            text = props.get("text") or ""
            dist = float(o.metadata.distance or 0.0)
            score = max(0.0, 1.0 - dist)
            thid = props.get("thid") or ""
            try:
                wv_uuid = str(o.uuid) if getattr(o, "uuid", None) is not None else None
            except Exception:
                wv_uuid = None
            if wv_uuid is not None:
                meta.setdefault("weaviate_uuid", wv_uuid)   # достать именно weaviate-UUID
            
            vec: Optional[List[float]] = None
            if return_vectors:
                v = getattr(o, "vector", None)
                # для named-vectors вектор может быть dict{name -> vector}
                if isinstance(v, dict) and target is not None:
                    v = v.get(target)
                if v is not None:
                    vec = list(v)
            
            hits.append(Hit(id=thid, text=text, meta=meta, score=score, vector=vec))
        
        return hits
    
    def hybrid_query(
        self,
        query_text: str,
        query_embedding: Optional[List[float]],
        k: int,
        vector_kind: Optional[str] = None,
        alpha: float = 0.5,
        where: Optional[Dict[str, Any]] = None,
        return_vectors: bool = False,
    ) -> List[Hit]:
        target: Optional[str] = None
        if self._is_named_vectors():
            if vector_kind:
                target = vector_kind
            else:
                kinds = self.available_vector_kinds()
                target = "text" if "text" in kinds else (kinds[0] if kinds else None)

        flt = _to_filter(where)
        res = self.coll.query.hybrid(
            query=query_text,
            vector=query_embedding,   # может быть None -> чистый BM25
            alpha=alpha,
            target_vector=target,
            limit=k,
            filters=flt,
            return_metadata=MetadataQuery(score=True, distance=True),
            include_vector=return_vectors,
        )

        hits: List[Hit] = []
        for o in res.objects or []:
            meta = json.loads((o.properties.get("meta_json") or "{}"))
            text = o.properties.get("text") or ""
            score = float(o.metadata.score or 0.0)
            thid = o.properties.get("thid") or ""

            try:
                wv_uuid = str(o.uuid) if getattr(o, "uuid", None) is not None else None
            except Exception:
                wv_uuid = None
            if wv_uuid is not None:
                meta.setdefault("weaviate_uuid", wv_uuid)

            vec: Optional[List[float]] = None
            if return_vectors:
                v = getattr(o, "vector", None)
                if isinstance(v, dict) and target is not None:
                    v = v.get(target)
                if v is not None:
                    vec = list(v)

            hits.append(Hit(id=thid, text=text, meta=meta, score=score, vector=vec))

        return hits
