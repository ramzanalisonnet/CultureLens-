"""
Annotation Manager - In-memory store for collaborative annotations.
Supports sessions, CRUD, and real-time broadcast via WebSocket connections.
"""

import uuid
import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set
from fastapi import WebSocket

# ─── Singleton ────────────────────────────────────────────────────────────────

_annotation_manager: Optional["AnnotationManager"] = None


def get_annotation_manager() -> "AnnotationManager":
    global _annotation_manager
    if _annotation_manager is None:
        _annotation_manager = AnnotationManager()
    return _annotation_manager


# ─── Manager ─────────────────────────────────────────────────────────────────

class AnnotationManager:
    """Thread-safe, in-memory annotation store with WebSocket fan-out."""

    def __init__(self):
        # session_id  → session metadata dict
        self._sessions: Dict[str, dict] = {}
        # session_id  → list of annotation dicts
        self._annotations: Dict[str, List[dict]] = {}
        # session_id  → set of connected WebSocket objects
        self._connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    # ── Session helpers ──────────────────────────────────────────────────

    async def create_session(
        self, title: str, source_text: str, user_name: str
    ) -> dict:
        session_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        session = {
            "session_id": session_id,
            "title": title,
            "source_text": source_text,
            "created_at": now,
            "participants": [user_name],
        }
        async with self._lock:
            self._sessions[session_id] = session
            self._annotations[session_id] = []
            self._connections[session_id] = set()
        return session

    async def get_session(self, session_id: str) -> Optional[dict]:
        async with self._lock:
            return self._sessions.get(session_id)

    async def list_sessions(self) -> List[dict]:
        async with self._lock:
            result = []
            for sid, sess in self._sessions.items():
                result.append(
                    {
                        **sess,
                        "annotation_count": len(self._annotations.get(sid, [])),
                    }
                )
            return result

    # ── Annotation CRUD ──────────────────────────────────────────────────

    async def add_annotation(
        self,
        session_id: str,
        user_name: str,
        text: str,
        start_offset: int,
        end_offset: int,
        selected_text: str,
        note: str,
        color: str = "#ffeb3b",
        ai_insight: Optional[str] = None,
    ) -> dict:
        annotation = {
            "id": uuid.uuid4().hex[:10],
            "session_id": session_id,
            "user_name": user_name,
            "text": text,
            "start_offset": start_offset,
            "end_offset": end_offset,
            "selected_text": selected_text,
            "note": note,
            "color": color,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "ai_insight": ai_insight,
        }
        async with self._lock:
            if session_id not in self._annotations:
                self._annotations[session_id] = []
            self._annotations[session_id].append(annotation)

            # track participant
            sess = self._sessions.get(session_id)
            if sess and user_name not in sess["participants"]:
                sess["participants"].append(user_name)

        # broadcast to connected clients
        await self._broadcast(
            session_id,
            {"type": "annotation_added", "annotation": annotation},
        )
        return annotation

    async def update_annotation(
        self, session_id: str, annotation_id: str, note: str
    ) -> Optional[dict]:
        updated = None
        async with self._lock:
            for ann in self._annotations.get(session_id, []):
                if ann["id"] == annotation_id:
                    ann["note"] = note
                    updated = dict(ann)
                    break
        if updated:
            await self._broadcast(
                session_id,
                {"type": "annotation_updated", "annotation": updated},
            )
        return updated

    async def delete_annotation(
        self, session_id: str, annotation_id: str
    ) -> bool:
        deleted = False
        async with self._lock:
            annots = self._annotations.get(session_id, [])
            for i, ann in enumerate(annots):
                if ann["id"] == annotation_id:
                    annots.pop(i)
                    deleted = True
                    break
        if deleted:
            await self._broadcast(
                session_id,
                {
                    "type": "annotation_deleted",
                    "annotation_id": annotation_id,
                },
            )
        return deleted

    async def get_annotations(self, session_id: str) -> List[dict]:
        async with self._lock:
            return list(self._annotations.get(session_id, []))

    # ── WebSocket connection management ──────────────────────────────────

    async def connect(self, session_id: str, ws: WebSocket):
        await ws.accept()
        async with self._lock:
            if session_id not in self._connections:
                self._connections[session_id] = set()
            self._connections[session_id].add(ws)
        # immediately send current state
        annots = await self.get_annotations(session_id)
        await ws.send_json({"type": "sync", "annotations": annots})

    async def disconnect(self, session_id: str, ws: WebSocket):
        async with self._lock:
            conns = self._connections.get(session_id)
            if conns:
                conns.discard(ws)

    async def _broadcast(self, session_id: str, message: dict):
        conns = self._connections.get(session_id, set()).copy()
        dead: List[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.get(session_id, set()).discard(ws)
