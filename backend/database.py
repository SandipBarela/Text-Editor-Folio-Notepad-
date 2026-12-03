"""
Persistence layer for Folio Notepad using the 4 Supabase tables
(`users`, `registration`, `user_texts`, `images`) with local JSON fallback.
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
    """Verify plaintext password against stored `salt$sha256` hash."""
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    return secrets.compare_digest(hash_password(password, salt), stored_hash)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_doc_dict(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "workspace_id": "default-workspace", "folder_id": None,
        "owner_id": row["user_id"], "title": row["title"],
        "access_count": row.get("access_count", 1), "word_count": row.get("word_count", 0),
        "char_count": row.get("char_count", 0), "is_shared": False,
        "created_at": row.get("created_at", _now_iso()), "updated_at": row.get("updated_at", _now_iso()),
    }


class DatabaseManager:
    """Unified 4-table Supabase (`users`, `registration`, `user_texts`, `images`) + Local JSON store."""

    STORAGE_BUCKET = "images"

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
                for tbl in ("users", "registration", "user_texts", "images"):
                    self.client.table(tbl).select("id").limit(1).execute()
                self.mode = "supabase"
            except Exception as exc:
                self.last_supabase_error, self.client, self.mode = str(exc), None, "local_json"

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        self._store = self._load_or_seed_local()
        for key in ("registration", "user_texts", "images"):
            self._store.setdefault(key, [])
        self._edit_history_mem: list[dict[str, Any]] = []
        self._benchmarks_mem: list[dict[str, Any]] = []

    @property
    def _use_supa(self) -> bool:
        return self.mode == "supabase" and self.client is not None

    def _load_or_seed_local(self) -> dict[str, Any]:
        if LOCAL_STORE_PATH.exists():
            try:
                data = json.loads(LOCAL_STORE_PATH.read_text(encoding="utf-8"))
                if "documents" in data and "user_texts" not in data:
                    lines_by_doc: dict[str, list[dict[str, Any]]] = {}
                    for ln in data.get("document_lines", []):
                        lines_by_doc.setdefault(ln["document_id"], []).append(ln)
                    data["user_texts"] = [
                        {
                            "id": d["id"], "user_id": d["owner_id"], "title": d["title"],
                            "content": "\n".join(l.get("content", "") for l in sorted(lines_by_doc.get(d["id"], []), key=lambda x: x.get("line_order", 0))),
                            "lines_json": sorted(lines_by_doc.get(d["id"], []), key=lambda x: x.get("line_order", 0)),
                            "access_count": d.get("access_count", 1), "word_count": d.get("word_count", 0),
                            "char_count": d.get("char_count", 0), "created_at": d.get("created_at", _now_iso()),
                            "updated_at": d.get("updated_at", _now_iso()),
                        }
                        for d in data.get("documents", [])
                    ]
                return data
            except Exception:
                pass
        seeded = self._build_seed_data()
        self._save_local(seeded)
        return seeded

    def _save_local(self, store: Optional[dict[str, Any]] = None) -> None:
        LOCAL_STORE_PATH.write_text(json.dumps(store or self._store, indent=2), encoding="utf-8")

    def _build_seed_data(self) -> dict[str, Any]:
        demo_id, now, pw_hash = str(uuid.uuid4()), _now_iso(), hash_password("Demo@1234")
        return {
            "users": [{
                "id": demo_id, "name": "Aarav Mehta", "email": "demo@editor.dev",
                "phone_number": "+1 415 555 0142", "password_hash": pw_hash, "role": "lead_editor",
                "session_token": None, "remember_me": False, "session_expires_at": None, "created_at": now,
            }],
            "registration": [{
                "id": str(uuid.uuid4()), "user_id": demo_id, "name": "Aarav Mehta",
                "email": "demo@editor.dev", "phone_number": "+1 415 555 0142",
                "password_hash": pw_hash, "registered_at": now,
            }],
            "user_texts": [{
                "id": str(uuid.uuid4()), "user_id": demo_id, "title": "Untitled Note", "content": "",
                "lines_json": [{"line_id": "ln-0001", "line_order": 0, "content": ""}],
                "access_count": 1, "word_count": 0, "char_count": 0, "created_at": now, "updated_at": now,
            }],
            "images": [],
        }

    # --- Users, Registration & Sessions ---
    def get_all_users(self) -> list[dict[str, Any]]:
        if self._use_supa:
            res = self.client.table("users").select("*").order("created_at").execute()
            if res.data is not None:
                return res.data
        return list(self._store["users"])

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        normalized = email.strip().lower()
        if self._use_supa:
            res = self.client.table("users").select("*").eq("email", normalized).limit(1).execute()
            return res.data[0] if res.data else None
        return next((u for u in self._store["users"] if u["email"].lower() == normalized), None)

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        if self._use_supa:
            res = self.client.table("users").select("*").eq("id", user_id).limit(1).execute()
            return res.data[0] if res.data else None
        return next((u for u in self._store["users"] if u["id"] == user_id), None)

    def create_user(self, name: str, email: str, phone_number: str, password: str, role: str = "editor") -> dict[str, Any]:
        user_id, now, pw_hash, clean_email = str(uuid.uuid4()), _now_iso(), hash_password(password), email.strip().lower()
        user = {
            "id": user_id, "name": name.strip(), "email": clean_email, "phone_number": phone_number.strip(),
            "password_hash": pw_hash, "role": role, "session_token": None, "remember_me": False,
            "session_expires_at": None, "created_at": now,
        }
        reg_row = {
            "id": str(uuid.uuid4()), "user_id": user_id, "name": name.strip(), "email": clean_email,
            "phone_number": phone_number.strip(), "password_hash": pw_hash, "registered_at": now,
        }
        if self._use_supa:
            self.client.table("users").insert(user).execute()
            self.client.table("registration").insert(reg_row).execute()
        else:
            self._store["users"].append(user)
            self._store["registration"].append(reg_row)
            self._save_local()
        return user

    def create_session(self, user_id: str, remember_me: bool = False) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(timezone.utc) + timedelta(days=30 if remember_me else 2)).isoformat()
        if self._use_supa:
            self.client.table("users").update({"session_token": token, "remember_me": remember_me, "session_expires_at": expires_at}).eq("id", user_id).execute()
        else:
            for u in self._store["users"]:
                if u["id"] == user_id:
                    u.update({"session_token": token, "remember_me": remember_me, "session_expires_at": expires_at})
                    break
            self._save_local()
        return {"token": token, "user_id": user_id, "remember_me": remember_me, "expires_at": expires_at}

    def get_session(self, token: str) -> Optional[dict[str, Any]]:
        if self._use_supa:
            res = self.client.table("users").select("id, session_token, remember_me").eq("session_token", token).limit(1).execute()
            return {"token": res.data[0]["session_token"], "user_id": res.data[0]["id"], "remember_me": res.data[0].get("remember_me", False)} if res.data else None
        return next(({"token": token, "user_id": u["id"], "remember_me": u.get("remember_me", False)} for u in self._store["users"] if u.get("session_token") == token), None)

    def delete_session(self, token: str) -> None:
        if self._use_supa:
            self.client.table("users").update({"session_token": None, "session_expires_at": None}).eq("session_token", token).execute()
        else:
            for u in self._store["users"]:
                if u.get("session_token") == token:
                    u["session_token"] = u["session_expires_at"] = None
            self._save_local()

    # --- Workspace / Notes (`user_texts` table) ---
    def get_default_workspace(self) -> dict[str, Any]:
        return {"id": "default-workspace", "name": "My Notes"}

    def list_folders(self) -> list[dict[str, Any]]:
        return []

    def create_folder(self, name: str, parent_id: Optional[str] = None) -> dict[str, Any]:
        return {"id": str(uuid.uuid4()), "workspace_id": "default-workspace", "parent_id": parent_id, "name": name.strip()}

    def list_documents(self, user_id: Optional[str] = None) -> list[dict[str, Any]]:
        if self._use_supa:
            q = self.client.table("user_texts").select("id, user_id, title, access_count, word_count, char_count, created_at, updated_at")
            if user_id:
                q = q.eq("user_id", user_id)
            return [_to_doc_dict(r) for r in (q.order("updated_at", desc=True).execute().data or [])]
        rows = [r for r in self._store["user_texts"] if not user_id or r["user_id"] == user_id]
        return [_to_doc_dict(r) for r in rows]

    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        if self._use_supa:
            res = self.client.table("user_texts").select("*").eq("id", doc_id).limit(1).execute()
            return _to_doc_dict(res.data[0]) if res.data else None
        return next((_to_doc_dict(r) for r in self._store["user_texts"] if r["id"] == doc_id), None)

    def create_document(self, title: str, owner_id: str, folder_id: Optional[str] = None, initial_lines: Optional[list[str]] = None) -> dict[str, Any]:
        doc_id, now = str(uuid.uuid4()), _now_iso()
        lines = initial_lines if initial_lines is not None else [""]
        full_text = "\n".join(lines)
        row = {
            "id": doc_id, "user_id": owner_id, "title": title.strip(), "content": full_text,
            "lines_json": [{"line_id": f"ln-{i + 1:04d}", "line_order": i, "content": txt} for i, txt in enumerate(lines)],
            "access_count": 1, "word_count": len(full_text.split()), "char_count": len(full_text),
            "created_at": now, "updated_at": now,
        }
        if self._use_supa:
            self.client.table("user_texts").insert(row).execute()
        else:
            self._store["user_texts"].append(row)
            self._save_local()
        return _to_doc_dict(row)

    def delete_document(self, doc_id: str) -> bool:
        if self._use_supa:
            return bool(self.client.table("user_texts").delete().eq("id", doc_id).execute().data)
        before = len(self._store["user_texts"])
        self._store["user_texts"] = [r for r in self._store["user_texts"] if r["id"] != doc_id]
        self._save_local()
        return len(self._store["user_texts"]) < before

    def get_document_lines(self, doc_id: str) -> list[dict[str, Any]]:
        if self._use_supa:
            res = self.client.table("user_texts").select("id, content, lines_json").eq("id", doc_id).limit(1).execute()
            row = res.data[0] if res.data else None
        else:
            row = next((r for r in self._store["user_texts"] if r["id"] == doc_id), None)
        if not row:
            return []
        lines = list(row.get("lines_json") or []) or [
            {"line_id": f"ln-{i + 1:04d}", "line_order": i, "content": txt}
            for i, txt in enumerate((row.get("content") or "").split("\n"))
        ]
        for i in range(1, len(lines)):  # Explicit insertion sort by line_order
            key_item, j = lines[i], i - 1
            while j >= 0 and lines[j].get("line_order", 0) > key_item.get("line_order", 0):
                lines[j + 1] = lines[j]
                j -= 1
            lines[j + 1] = key_item
        return lines

    def save_document_lines(self, doc_id: str, serialized_lines: list[dict[str, Any]], stats: dict[str, int]) -> None:
        payload = {
            "content": "\n".join(l["content"] for l in serialized_lines),
            "lines_json": [{"line_id": l["line_id"], "line_order": idx, "content": l["content"]} for idx, l in enumerate(serialized_lines)],
            "word_count": stats["word_count"], "char_count": stats["char_count"], "updated_at": _now_iso(),
        }
        if self._use_supa:
            self.client.table("user_texts").update(payload).eq("id", doc_id).execute()
        else:
            for r in self._store["user_texts"]:
                if r["id"] == doc_id:
                    r.update(payload)
                    break
            self._save_local()

    def increment_access_count(self, doc_id: str) -> None:
        doc = self.get_document(doc_id)
        if not doc:
            return
        new_count = doc.get("access_count", 0) + 1
        if self._use_supa:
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
        rows = (self.client.table("user_texts").select("id, title, content").execute().data or []) if self._use_supa else self._store["user_texts"]
        title_map = {r["title"].strip().lower(): r["id"] for r in rows}
        links, seen = [], set()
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
    def _storage_public_url(self, storage_path: str) -> Optional[str]:
        try:
            pub = self.client.storage.from_(self.STORAGE_BUCKET).get_public_url(storage_path)
            return pub if isinstance(pub, str) and pub.startswith("http") else None
        except Exception:
            return None

    def save_image(self, name: str, mime_type: str, raw_bytes: bytes, user_id: Optional[str] = None, document_id: Optional[str] = None) -> dict[str, Any]:
        image_id = str(uuid.uuid4())
        clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", name.strip() or "snap.png")
        meta = {"id": image_id, "user_id": user_id, "text_id": document_id, "name": clean_name, "mime_type": mime_type, "size_bytes": len(raw_bytes), "created_at": _now_iso()}
        if self._use_supa:
            storage_path = f"{user_id or 'shared'}/{image_id}_{clean_name}"
            public_url = f"/api/images/{image_id}"
            try:
                self.client.storage.from_(self.STORAGE_BUCKET).upload(path=storage_path, file=raw_bytes, file_options={"content-type": mime_type, "upsert": "true"})
                stored_ref = f"storage:{storage_path}"
                public_url = self._storage_public_url(storage_path) or public_url
            except Exception:
                stored_ref = base64.b64encode(raw_bytes).decode("ascii")
            self.client.table("images").insert({**meta, "data_base64": stored_ref}).execute()
            return {**meta, "url": public_url}
        (IMAGES_DIR / image_id).write_bytes(raw_bytes)
        self._store.setdefault("images", []).append(meta)
        self._save_local()
        return {**meta, "url": f"/api/images/{image_id}"}

    def list_images(self, user_id: Optional[str] = None) -> list[dict[str, Any]]:
        if self._use_supa:
            q = self.client.table("images").select("id, user_id, text_id, name, mime_type, size_bytes, data_base64, created_at")
            if user_id:
                q = q.eq("user_id", user_id)
            out = []
            for r in q.order("created_at", desc=True).execute().data or []:
                payload = r.get("data_base64") or ""
                url = (self._storage_public_url(payload[len("storage:"):]) if payload.startswith("storage:") else None) or f"/api/images/{r['id']}"
                out.append({k: r.get(k) for k in ("id", "user_id", "text_id", "name", "mime_type", "size_bytes", "created_at")} | {"url": url})
            return out
        rows = [r for r in self._store.get("images", []) if not user_id or r.get("user_id") == user_id]
        return [{**r, "url": f"/api/images/{r['id']}"} for r in reversed(rows)]

    def get_image(self, image_id: str) -> Optional[tuple[dict[str, Any], bytes]]:
        if self._use_supa:
            res = self.client.table("images").select("*").eq("id", image_id).limit(1).execute()
            if not res.data:
                return None
            row, payload = res.data[0], res.data[0].get("data_base64") or ""
            raw = self.client.storage.from_(self.STORAGE_BUCKET).download(payload[len("storage:"):]) if payload.startswith("storage:") else base64.b64decode(payload)
            return row, raw
        file_path = IMAGES_DIR / image_id
        img = next((i for i in self._store.get("images", []) if i["id"] == image_id), None)
        return (img, file_path.read_bytes()) if img and file_path.exists() else None

    def delete_image(self, image_id: str) -> bool:
        if self._use_supa:
            existing = self.client.table("images").select("id, data_base64").eq("id", image_id).limit(1).execute()
            if existing.data:
                payload = existing.data[0].get("data_base64") or ""
                if payload.startswith("storage:"):
                    try:
                        self.client.storage.from_(self.STORAGE_BUCKET).remove([payload[len("storage:"):]])
                    except Exception:
                        pass
            return bool(self.client.table("images").delete().eq("id", image_id).execute().data)
        file_path, existed = IMAGES_DIR / image_id, False
        if file_path.exists():
            file_path.unlink()
            existed = True
        before = len(self._store.get("images", []))
        self._store["images"] = [img for img in self._store.get("images", []) if img["id"] != image_id]
        if len(self._store["images"]) < before:
            existed = True
            self._save_local()
        return existed
