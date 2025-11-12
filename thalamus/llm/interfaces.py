from __future__ import annotations
from typing import Protocol, AsyncGenerator, Optional, Dict, Any, List

class ChatLLM(Protocol):
    async def astream(self, 
                      messages: List[Dict[str, str]], 
                      *, 
                      max_tokens: int | None = None,
                      session_id: str | None = None, 
                      extra: Optional[Dict[str, Any]] = None,
                     ) -> AsyncGenerator[str, None]: ...
    def generate(self, 
                 messages: List[Dict[str, str]], 
                 *, 
                 max_tokens: int | None = None,
                 extra: Optional[Dict[str, Any]] = None,
                 ) -> str: ...
