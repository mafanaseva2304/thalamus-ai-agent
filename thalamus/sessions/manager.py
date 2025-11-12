from __future__ import annotations
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import asyncio
import uuid

@dataclass
class DialogContext:
    session_id: str
    history: List[Dict[str, str]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active: datetime = field(default_factory=datetime.utcnow)

    def add(self, user_message: str, assistant_response: str) -> None:
        self.history.append({"user": user_message, "assistant": assistant_response})
        self.last_active = datetime.utcnow()

    def context_str(self, *, max_exchanges: int = 5, max_chars: int = 8000) -> str:
        hist = self.history[-max_exchanges:] if max_exchanges > 0 else self.history
        if not hist:
            return ""
        parts: List[str] = []
        for ex in hist:
            parts.append(f"Пользователь: {ex.get('user','')}")
            parts.append(f"Ассистент: {ex.get('assistant','')}")
        s = "\n\n".join(parts)
        if len(s) <= max_chars:
            return s
        # обрезаем с начала
        over = len(s) - max_chars
        return s[over:]

    def is_expired(self, ttl_seconds: int) -> bool:
        return (datetime.utcnow() - self.last_active) > timedelta(seconds=ttl_seconds)

class SessionManager:
    def __init__(self, session_ttl_seconds: int = 3600):
        self._sessions: Dict[str, DialogContext] = {}
        self._ttl = session_ttl_seconds
        self._cleanup_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()

    async def start_cleanup(self, *, interval_seconds: int = 60) -> None:
        if self._cleanup_task and not self._cleanup_task.done():
            return
        async def _runner():
            while True:
                try:
                    await self.cleanup_expired()
                    await asyncio.sleep(interval_seconds)
                except asyncio.CancelledError:
                    break
                except Exception:
                    # не падать из-за единичной ошибки
                    await asyncio.sleep(interval_seconds)
        self._cleanup_task = asyncio.create_task(_runner())

    async def stop_cleanup(self) -> None:
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except Exception:
                pass
            self._cleanup_task = None

    async def cleanup_expired(self) -> None:
        now = datetime.utcnow()
        async with self._lock:
            to_del = [sid for sid, ctx in self._sessions.items()
                      if (now - ctx.last_active) > timedelta(seconds=self._ttl)]
            for sid in to_del:
                self._sessions.pop(sid, None)

    async def create_session(self) -> str:
        sid = str(uuid.uuid4())
        async with self._lock:
            self._sessions[sid] = DialogContext(session_id=sid)
        return sid

    async def get_session(self, session_id: str) -> Optional[DialogContext]:
        async with self._lock:
            ctx = self._sessions.get(session_id)
            if not ctx:
                return None
            if ctx.is_expired(self._ttl):
                self._sessions.pop(session_id, None)
                return None
            return ctx

    async def add_exchange(self, session_id: str, user_message: str, assistant_response: str) -> bool:
        async with self._lock:
            ctx = self._sessions.get(session_id)
            if not ctx or ctx.is_expired(self._ttl):
                self._sessions.pop(session_id, None)
                return False
            ctx.add(user_message, assistant_response)
            return True

    async def delete_session(self, session_id: str) -> bool:
        async with self._lock:
            return self._sessions.pop(session_id, None) is not None
