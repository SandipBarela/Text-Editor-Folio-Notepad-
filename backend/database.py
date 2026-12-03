"""
Persistence layer for the Text Editor System (Folio Notepad).
Uses ONLY the 4 Supabase tables (`users`, `registration`, `user_texts`, `images`)
when SUPABASE_URL and SUPABASE_KEY are configured and tables are reachable,
with graceful local JSON fallback for offline execution.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv()

try:
    from supabase import Client, create_client
except Exception:  # pragma: no cover
    Client = Any  # type: ignore
    create_client = None  # type: ignore


DATA_DIR = Path(__file__).resolve().parent / "data"
IMAGES_DIR = DATA_DIR / "images"
LOCAL_STORE_PATH = DATA_DIR / "local_store.json"


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash a password with SHA-256 + per-user random salt."""
    used_salt = salt or secrets.token_hex(16)
    digest = hashlib.sha256(f"{used_salt}:{password}".encode("utf-8")).hexdigest()
    return f"{used_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored `salt$sha256` hash."""
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    return secrets.compare_digest(hash_password(password, salt), stored_hash)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_doc_dict(row: dict[str, Any]) -> dict[str, Any]:
    """Normalize a `user_texts` row into the editor document shape."""
    return {
        "id": row["id"],
        "workspace_id": "default-workspace",
        "folder_id": None,
        "owner_id": row["user_id"],
        "title": row["title"],
        "access_count": row.get("access_count", 1),
        "word_count": row.get("word_count", 0),
        "char_count": row.get("char_count", 0),
        "is_shared": False,
        "created_at": row.get("created_at", _now_iso()),
        "updated_at": row.get("updated_at", _now_iso()),
    }


class DatabaseManager:
    """Unified 4-table Supabase (`users`, `registration`, `user_texts`, `images`) + Local JSON store."""

    def __init__(self) -> None:
        self.supabase_url = os.getenv("SUPABASE_URL", "").strip()
        self.supabase_key = os.getenv("SUPABASE_KEY", "").strip()
        self.client: Optional[Client] = None
        self.mode: str = "local_json"
        self.last_supabase_error: Optional[str] = None

        is_real_url = self.supabase_url.startswith("https://") and "your-project" not in self.supabase_url
        is_real_key = bool(self.supabase_key) and "your-supabase" not in self.supabase_key
        if create_client and is_real_url and is_real_key:
            try:
                self.client = create_client(self.supabase_url, self.supabase_key)
                self.client.table("users").select("id").limit(1).execute()
                self.client.table("registration").select("id").limit(1).execute()
                self.client.table("user_texts").select("id").limit(1).execute()
                self.client.table("images").select("id").limit(1).execute()
                self.mode = "supabase"
            except Exception as exc:
                self.last_supabase_error = str(exc)
                self.client = None
                self.mode = "local_json"

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        self._store = self._load_or_seed_local()
        self._store.setdefault("registration", [])
        self._store.setdefault("user_texts", [])
        self._store.setdefault("images", [])
        self._edit_history_mem: list[dict[str, Any]] = []
        self._benchmarks_mem: list[dict[str, Any]] = []

    def _load_or_seed_local(self) -> dict[str, Any]:
        if LOCAL_STORE_PATH.exists():
            try:
                data = json.loads(LOCAL_STORE_PATH.read_text(encoding="utf-8"))
                # Migrate legacy local store shape if needed
                if "documents" in data and "user_texts" not in data:
                    lines_by_doc: dict[str, list[dict[str, Any]]] = {}
                    for ln in data.get("document_lines", []):
                        lines_by_doc.setdefault(ln["document_id"], []).append(ln)
                    texts = []
                    for doc in data.get("documents", []):
                        dlines = sorted(lines_by_doc.get(doc["id"], []), key=lambda x: x.get("line_order", 0))
                        texts.append({
                            "id": doc["id"],
                            "user_id": doc["owner_id"],
                            "title": doc["title"],
                            "content": "\n".join(l.get("content", "") for l in dlines),
                            "lines_json": dlines,
                            "access_count": doc.get("access_count", 1),
                            "word_count": doc.get("word_count", 0),
                            "char_count": doc.get("char_count", 0),
                            "created_at": doc.get("created_at", _now_iso()),
                            "updated_at": doc.get("updated_at", _now_iso()),
                        })
                    data["user_texts"] = texts
                return data
            except Exception:
                pass
        seeded = self._build_seed_data()
        self._save_local(seeded)
        return seeded

    def _save_local(self, store: Optional[dict[str, Any]] = None) -> None:
        target = store if store is not None else self._store
        LOCAL_STORE_PATH.write_text(json.dumps(target, indent=2), encoding="utf-8")

    def _build_seed_data(self) -> dict[str, Any]:
        demo_id = str(uuid.uuid4())
        now = _now_iso()
        pw_hash = hash_password("Demo@1234")
        users = [
            {
                "id": demo_id,
                "name": "Aarav Mehta",
                "email": "demo@editor.dev",
                "phone_number": "+1 415 555 0142",
                "password_hash": pw_hash,
                "role": "lead_editor",
                "session_token": None,
                "remember_me": False,
                "session_expires_at": None,
                "created_at": now,
            }
        ]
        registration = [
            {
                "id": str(uuid.uuid4()),
                "user_id": demo_id,
                "name": "Aarav Mehta",
                "email": "demo@editor.dev",
                "phone_number": "+1 415 555 0142",
                "password_hash": pw_hash,
                "registered_at": now,
            }
        ]
        note_id = str(uuid.uuid4())
        user_texts = [
            {
                "id": note_id,
                "user_id": demo_id,
                "title": "Untitled Note",
                "content": "",
                "lines_json": [{"line_id": "ln-0001", "line_order": 0, "content": ""}],
                "access_count": 1,
                "word_count": 0,
                "char_count": 0,
                "created_at": now,
                "updated_at": now,
            }
        ]
        return {
            "users": users,
            "registration": registration,
            "user_texts": user_texts,
            "images": [],
        }

    # --- Users, Registration & Sessions ---
    def get_all_users(self) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").order("created_at").execute()
            if res.data is not None:
                return res.data
        return list(self._store["users"])

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        normalized = email.strip().lower()
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").eq("email", normalized).limit(1).execute()
            if res.data:
                return res.data[0]
            return None
        for u in self._store["users"]:
            if u["email"].lower() == normalized:
                return u
        return None

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").eq("id", user_id).limit(1).execute()
            if res.data:
                return res.data[0]
            return None
        for u in self._store["users"]:
            if u["id"] == user_id:
                return u
        return None

    def create_user(self, name: str, email: str, phone_number: str, password: str, role: str = "editor") -> dict[str, Any]:
        user_id = str(uuid.uuid4())
        now = _now_iso()
        pw_hash = hash_password(password)
        clean_email = email.strip().lower()
        user = {
            "id": user_id,
            "name": name.strip(),
            "email": clean_email,
            "phone_number": phone_number.strip(),
            "password_hash": pw_hash,
            "role": role,
            "session_token": None,
            "remember_me": False,
            "session_expires_at": None,
            "created_at": now,
        }
        reg_row = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": name.strip(),
            "email": clean_email,
            "phone_number": phone_number.strip(),
            "password_hash": pw_hash,
            "registered_at": now,
        }
        if self.mode == "supabase" and self.client:
            self.client.table("users").insert(user).execute()
            self.client.table("registration").insert(reg_row).execute()
        else:
            self._store["users"].append(user)
            self._store["registration"].append(reg_row)
            self._save_local()
        return user

    def create_session(self, user_id: str, remember_me: bool = False) -> dict[str, Any]:
        days = 30 if remember_me else 2
        token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        if self.mode == "supabase" and self.client:
            self.client.table("users").update({
                "session_token": token,
                "remember_me": remember_me,
                "session_expires_at": expires_at,
            }).eq("id", user_id).execute()
        else:
            for u in self._store["users"]:
                if u["id"] == user_id:
                    u["session_token"] = token
                    u["remember_me"] = remember_me
                    u["session_expires_at"] = expires_at
                    break
            self._save_local()
        return {"token": token, "user_id": user_id, "remember_me": remember_me, "expires_at": expires_at}

    def get_session(self, token: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("id, session_token, remember_me, session_expires_at").eq("session_token", token).limit(1).execute()
            if res.data:
                u = res.data[0]
                return {"token": u["session_token"], "user_id": u["id"], "remember_me": u.get("remember_me", False)}
            return None
        for u in self._store["users"]:
            if u.get("session_token") == token:
                return {"token": token, "user_id": u["id"], "remember_me": u.get("remember_me", False)}
        return None

    def delete_session(self, token: str) -> None:
        if self.mode == "supabase" and self.client:
            self.client.table("users").update({
                "session_token": None,
                "session_expires_at": None,
            }).eq("session_token", token).execute()
        else:
            for u in self._store["users"]:
                if u.get("session_token") == token:
                    u["session_token"] = None
                    u["session_expires_at"] = None
            self._save_local()

    # --- Workspace / Notes (`user_texts` table) ---
    def get_default_workspace(self) -> dict[str, Any]:
        return {"id": "default-workspace", "name": "My Notes"}

    def list_folders(self) -> list[dict[str, Any]]:
        return []

    def create_folder(self, name: str, parent_id: Optional[str] = None) -> dict[str, Any]:
        return {"id": str(uuid.uuid4()), "workspace_id": "default-workspace", "parent_id": parent_id, "name": name.strip()}

    def list_documents(self, user_id: Optional[str] = None) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            query = self.client.table("user_texts").select("id, user_id, title, access_count, word_count, char_count, created_at, updated_at")
            if user_id:
                query = query.eq("user_id", user_id)
            res = query.order("updated_at", desc=True).execute()
            return [_to_doc_dict(r) for r in (res.data or [])]
        rows = self._store["user_texts"]
        if user_id:
            rows = [r for r in rows if r["user_id"] == user_id]
        return [_to_doc_dict(r) for r in rows]

    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("user_texts").select("*").eq("id", doc_id).limit(1).execute()
            if res.data:
                return _to_doc_dict(res.data[0])
            return None
        for r in self._store["user_texts"]:
            if r["id"] == doc_id:
                return _to_doc_dict(r)
        return None

    def create_document(
        self,
        title: str,
        owner_id: str,
        folder_id: Optional[str] = None,
        initial_lines: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        doc_id = str(uuid.uuid4())
        lines = initial_lines if initial_lines is not None else [""]
        full_text = "\n".join(lines)
        now = _now_iso()
        lines_json = [
            {"line_id": f"ln-{i + 1:04d}", "line_order": i, "content": txt}
            for i, txt in enumerate(lines)
        ]
        row = {
            "id": doc_id,
            "user_id": owner_id,
            "title": title.strip(),
            "content": full_text,
            "lines_json": lines_json,
            "access_count": 1,
            "word_count": len(full_text.split()),
            "char_count": len(full_text),
            "created_at": now,
            "updated_at": now,
        }
        if self.mode == "supabase" and self.client:
            self.client.table("user_texts").insert(row).execute()
        else:
            self._store["user_texts"].append(row)
            self._save_local()
        return _to_doc_dict(row)

    def delete_document(self, doc_id: str) -> bool:
        if self.mode == "supabase" and self.client:
            res = self.client.table("user_texts").delete().eq("id", doc_id).execute()
            return bool(res.data)
        before = len(self._store["user_texts"])
        self._store["user_texts"] = [r for r in self._store["user_texts"] if r["id"] != doc_id]
        self._save_local()
        return len(self._store["user_texts"]) < before

    def get_document_lines(self, doc_id: str) -> list[dict[str, Any]]:
        row: Optional[dict[str, Any]] = None
        if self.mode == "supabase" and self.client:
            res = self.client.table("user_texts").select("id, content, lines_json").eq("id", doc_id).limit(1).execute()
            if res.data:
                row = res.data[0]
        else:
            for r in self._store["user_texts"]:
                if r["id"] == doc_id:
                    row = r
                    break
        if not row:
            return []
        lines = list(row.get("lines_json") or [])
        if not lines:
            raw_lines = (row.get("content") or "").split("\n")
            lines = [{"line_id": f"ln-{i + 1:04d}", "line_order": i, "content": txt} for i, txt in enumerate(raw_lines)]
        # Explicit insertion sort by line_order
        for i in range(1, len(lines)):
            key_item = lines[i]
            j = i - 1
            while j >= 0 and lines[j].get("line_order", 0) > key_item.get("line_order", 0):
                lines[j + 1] = lines[j]
                j -= 1
            lines[j + 1] = key_item
        return lines

    def save_document_lines(self, doc_id: str, serialized_lines: list[dict[str, Any]], stats: dict[str, int]) -> None:
        now = _now_iso()
        lines_json = [
            {"line_id": l["line_id"], "line_order": idx, "content": l["content"]}
            for idx, l in enumerate(serialized_lines)
        ]
        full_text = "\n".join(l["content"] for l in serialized_lines)
        update_payload = {
            "content": full_text,
            "lines_json": lines_json,
            "word_count": stats["word_count"],
            "char_count": stats["char_count"],
            "updated_at": now,
        }
        if self.mode == "supabase" and self.client:
            self.client.table("user_texts").update(update_payload).eq("id", doc_id).execute()
        else:
            for r in self._store["user_texts"]:
                if r["id"] == doc_id:
                    r.update(update_payload)
                    break
            self._save_local()

    def increment_access_count(self, doc_id: str) -> None:
        doc = self.get_document(doc_id)
        if not doc:
            return
        new_count = doc.get("access_count", 0) + 1
        if self.mode == "supabase" and self.client:
            self.client.table("user_texts").update({"access_count": new_count}).eq("id", doc_id).execute()
        else:
            for r in self._store["user_texts"]:
                if r["id"] == doc_id:
                    r["access_count"] = new_count
                    break
            self._save_local()

    def log_edit_history(self, doc_id: str, user_id: Optional[str], action_type: str, payload: dict[str, Any]) -> None:
        self._edit_history_mem.append({"document_id": doc_id, "user_id": user_id, "action_type": action_type, "payload": payload, "created_at": _now_iso()})
        if len(self._edit_history_mem) > 200:
            self._edit_history_mem = self._edit_history_mem[-200:]

    def list_document_links(self) -> list[dict[str, Any]]:
        rows = self._store["user_texts"] if self.mode != "supabase" else (
            self.client.table("user_texts").select("id, title, content").execute().data or []
        )
        title_map = {r["title"].strip().lower(): r["id"] for r in rows}
        links: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for r in rows:
            for match in re.findall(r"\[\[([^\]]+)\]\]", r.get("content") or ""):
                target_id = title_map.get(match.strip().lower())
                if target_id and target_id != r["id"] and (r["id"], target_id) not in seen:
                    seen.add((r["id"], target_id))
                    links.append({"source_doc_id": r["id"], "target_doc_id": target_id, "weight": round(1.0 + (len(match) % 4) * 0.5, 1)})
        return links

    def log_benchmark(self, module_name: str, operation: str, input_size: int, elapsed_ms: float, comparisons: int = 0, metadata: Optional[dict[str, Any]] = None) -> None:
        self._benchmarks_mem.append({"module_name": module_name, "operation": operation, "input_size": input_size, "elapsed_ms": elapsed_ms, "comparisons": comparisons})

    # --- Uploaded / Snapped Images (`images` Supabase Storage bucket + `images` table) ---
    STORAGE_BUCKET = "images"

    def save_image(
        self,
        name: str,
        mime_type: str,
        raw_bytes: bytes,
        user_id: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> dict[str, Any]:
        image_id = str(uuid.uuid4())
        clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", name.strip() or "snap.png")
        now = _now_iso()
        meta = {
            "id": image_id,
            "user_id": user_id,
            "text_id": document_id,
            "name": clean_name,
            "mime_type": mime_type,
            "size_bytes": len(raw_bytes),
            "created_at": now,
        }
        if self.mode == "supabase" and self.client:
            owner_prefix = user_id or "shared"
            storage_path = f"{owner_prefix}/{image_id}_{clean_name}"
            stored_ref = None
            public_url = f"/api/images/{image_id}"
            try:
                self.client.storage.from_(self.STORAGE_BUCKET).upload(
                    path=storage_path,
                    file=raw_bytes,
                    file_options={"content-type": mime_type, "upsert": "true"},
                )
                stored_ref = f"storage:{storage_path}"
                pub = self.client.storage.from_(self.STORAGE_BUCKET).get_public_url(storage_path)
                if isinstance(pub, str) and pub.startswith("http"):
                    public_url = pub
            except Exception:
                # Fallback to storing base64 in the images table if bucket policy isn't created yet
                stored_ref = base64.b64encode(raw_bytes).decode("ascii")

            self.client.table("images").insert({
                **meta,
                "data_base64": stored_ref,
            }).execute()
            return {**meta, "url": public_url}

        (IMAGES_DIR / image_id).write_bytes(raw_bytes)
        self._store.setdefault("images", []).append(meta)
        self._save_local()
        return {**meta, "url": f"/api/images/{image_id}"}

    def list_images(self, user_id: Optional[str] = None) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            query = self.client.table("images").select("id, user_id, text_id, name, mime_type, size_bytes, data_base64, created_at")
            if user_id:
                query = query.eq("user_id", user_id)
            res = query.order("created_at", desc=True).execute()
            out: list[dict[str, Any]] = []
            for r in res.data or []:
                payload = r.get("data_base64") or ""
                url = f"/api/images/{r['id']}"
                if payload.startswith("storage:"):
                    try:
                        pub = self.client.storage.from_(self.STORAGE_BUCKET).get_public_url(payload[len("storage:"):])
                        if isinstance(pub, str) and pub.startswith("http"):
                            url = pub
                    except Exception:
                        pass
                out.append({
                    "id": r["id"],
                    "user_id": r.get("user_id"),
                    "text_id": r.get("text_id"),
                    "name": r["name"],
                    "mime_type": r["mime_type"],
                    "size_bytes": r["size_bytes"],
                    "created_at": r.get("created_at"),
                    "url": url,
                })
            return out
        rows = self._store.get("images", [])
        if user_id:
            rows = [r for r in rows if r.get("user_id") == user_id]
        return [{**r, "url": f"/api/images/{r['id']}"} for r in reversed(rows)]

    def get_image(self, image_id: str) -> Optional[tuple[dict[str, Any], bytes]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("images").select("*").eq("id", image_id).limit(1).execute()
            if res.data:
                row = res.data[0]
                payload = row.get("data_base64") or ""
                if payload.startswith("storage:"):
                    storage_path = payload[len("storage:"):]
                    raw_bytes = self.client.storage.from_(self.STORAGE_BUCKET).download(storage_path)
                    return row, raw_bytes
                return row, base64.b64decode(payload)
            return None
        file_path = IMAGES_DIR / image_id
        for img in self._store.get("images", []):
            if img["id"] == image_id and file_path.exists():
                return img, file_path.read_bytes()
        return None

    def delete_image(self, image_id: str) -> bool:
        if self.mode == "supabase" and self.client:
            existing = self.client.table("images").select("id, data_base64").eq("id", image_id).limit(1).execute()
            if existing.data:
                payload = existing.data[0].get("data_base64") or ""
                if payload.startswith("storage:"):
                    try:
                        self.client.storage.from_(self.STORAGE_BUCKET).remove([payload[len("storage:"):]])
                    except Exception:
                        pass
            res = self.client.table("images").delete().eq("id", image_id).execute()
            return bool(res.data)
        existed = False
        file_path = IMAGES_DIR / image_id
        if file_path.exists():
            file_path.unlink()
            existed = True
        before = len(self._store.get("images", []))
        self._store["images"] = [img for img in self._store.get("images", []) if img["id"] != image_id]
        if len(self._store["images"]) < before:
            existed = True
            self._save_local()
        return existed
