"""
Persistence layer for the Text Editor System.
Connects to Supabase (PostgreSQL) when SUPABASE_URL and SUPABASE_KEY are
configured, and gracefully falls back to a seeded local JSON datastore for
zero-config offline execution.
"""

from __future__ import annotations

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

load_dotenv()

try:
    from supabase import Client, create_client
except Exception:  # pragma: no cover
    Client = Any  # type: ignore
    create_client = None  # type: ignore


DATA_DIR = Path(__file__).resolve().parent / "data"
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


class DatabaseManager:
    """Unified Supabase + Local JSON persistence manager."""

    def __init__(self) -> None:
        self.supabase_url = os.getenv("SUPABASE_URL", "").strip()
        self.supabase_key = os.getenv("SUPABASE_KEY", "").strip()
        self.client: Optional[Client] = None
        self.mode: str = "local_json"

        is_real_url = self.supabase_url.startswith("https://") and "your-project" not in self.supabase_url
        is_real_key = bool(self.supabase_key) and "your-supabase" not in self.supabase_key
        if create_client and is_real_url and is_real_key:
            try:
                self.client = create_client(self.supabase_url, self.supabase_key)
                # Lightweight connectivity check
                self.client.table("users").select("id").limit(1).execute()
                self.mode = "supabase"
            except Exception:
                self.client = None
                self.mode = "local_json"

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._store = self._load_or_seed_local()

    def _load_or_seed_local(self) -> dict[str, Any]:
        if LOCAL_STORE_PATH.exists():
            try:
                return json.loads(LOCAL_STORE_PATH.read_text(encoding="utf-8"))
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
        maya_id = str(uuid.uuid4())
        liam_id = str(uuid.uuid4())
        ws_id = str(uuid.uuid4())
        f_arch = str(uuid.uuid4())
        f_dsa = str(uuid.uuid4())
        now = _now_iso()

        users = [
            {
                "id": demo_id,
                "name": "Aarav Mehta",
                "email": "demo@editor.dev",
                "phone_number": "+1 415 555 0142",
                "password_hash": hash_password("Demo@1234"),
                "role": "lead_editor",
                "created_at": now,
            },
            {
                "id": maya_id,
                "name": "Maya Lin",
                "email": "maya@editor.dev",
                "phone_number": "+1 415 555 0188",
                "password_hash": hash_password("Maya@1234"),
                "role": "reviewer",
                "created_at": now,
            },
            {
                "id": liam_id,
                "name": "Liam Patel",
                "email": "liam@editor.dev",
                "phone_number": "+1 415 555 0195",
                "password_hash": hash_password("Liam@1234"),
                "role": "collaborator",
                "created_at": now,
            },
        ]

        docs_seed = [
            ("Untitled Note", f_arch, 1, [""]),
        ]

        documents: list[dict[str, Any]] = []
        document_lines: list[dict[str, Any]] = []
        title_to_id: dict[str, str] = {}

        for title, folder_id, accesses, lines in docs_seed:
            doc_id = str(uuid.uuid4())
            title_to_id[title.lower()] = doc_id
            full_text = "\n".join(lines)
            documents.append({
                "id": doc_id,
                "workspace_id": ws_id,
                "folder_id": folder_id,
                "owner_id": demo_id,
                "title": title,
                "access_count": accesses,
                "word_count": len(full_text.split()),
                "char_count": len(full_text),
                "is_shared": True,
                "created_at": now,
                "updated_at": now,
            })
            for order_idx, content in enumerate(lines):
                document_lines.append({
                    "id": str(uuid.uuid4()),
                    "document_id": doc_id,
                    "line_id": f"ln-{order_idx + 1:04d}",
                    "line_order": order_idx,
                    "content": content,
                    "updated_at": now,
                })

        # Extract initial wikilinks
        links: list[dict[str, Any]] = []
        seen_pairs: set[tuple[str, str]] = set()
        for doc in documents:
            doc_lines = [l["content"] for l in document_lines if l["document_id"] == doc["id"]]
            for match in re.findall(r"\[\[([^\]]+)\]\]", "\n".join(doc_lines)):
                target_id = title_to_id.get(match.strip().lower())
                if target_id and target_id != doc["id"] and (doc["id"], target_id) not in seen_pairs:
                    seen_pairs.add((doc["id"], target_id))
                    links.append({
                        "id": str(uuid.uuid4()),
                        "source_doc_id": doc["id"],
                        "target_doc_id": target_id,
                        "weight": round(1.0 + (len(match) % 4) * 0.5, 1),
                        "created_at": now,
                    })

        return {
            "users": users,
            "user_sessions": [],
            "workspaces": [{"id": ws_id, "name": "Editorial Studio", "owner_id": demo_id, "created_at": now}],
            "folders": [
                {"id": f_arch, "workspace_id": ws_id, "parent_id": None, "name": "Editorial Guides", "created_at": now},
                {"id": f_dsa, "workspace_id": ws_id, "parent_id": None, "name": "DSA Architecture", "created_at": now},
            ],
            "documents": documents,
            "document_lines": document_lines,
            "edit_history": [],
            "document_links": links,
            "benchmark_runs": [],
        }

    # --- Users & Sessions ---
    def get_all_users(self) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").order("created_at").execute()
            if res.data:
                return res.data
        return list(self._store["users"])

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        normalized = email.strip().lower()
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").eq("email", normalized).limit(1).execute()
            if res.data:
                return res.data[0]
        for u in self._store["users"]:
            if u["email"].lower() == normalized:
                return u
        return None

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("users").select("*").eq("id", user_id).limit(1).execute()
            if res.data:
                return res.data[0]
        for u in self._store["users"]:
            if u["id"] == user_id:
                return u
        return None

    def create_user(self, name: str, email: str, phone_number: str, password: str, role: str = "editor") -> dict[str, Any]:
        user = {
            "id": str(uuid.uuid4()),
            "name": name.strip(),
            "email": email.strip().lower(),
            "phone_number": phone_number.strip(),
            "password_hash": hash_password(password),
            "role": role,
            "created_at": _now_iso(),
        }
        if self.mode == "supabase" and self.client:
            self.client.table("users").insert(user).execute()
        self._store["users"].append(user)
        self._save_local()
        return user

    def create_session(self, user_id: str, remember_me: bool = False) -> dict[str, Any]:
        days = 30 if remember_me else 2
        session = {
            "token": secrets.token_urlsafe(32),
            "user_id": user_id,
            "remember_me": remember_me,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
            "created_at": _now_iso(),
        }
        if self.mode == "supabase" and self.client:
            self.client.table("user_sessions").insert(session).execute()
        self._store["user_sessions"].append(session)
        self._save_local()
        return session

    def get_session(self, token: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("user_sessions").select("*").eq("token", token).limit(1).execute()
            if res.data:
                return res.data[0]
        for s in self._store["user_sessions"]:
            if s["token"] == token:
                return s
        return None

    def delete_session(self, token: str) -> None:
        if self.mode == "supabase" and self.client:
            self.client.table("user_sessions").delete().eq("token", token).execute()
        self._store["user_sessions"] = [s for s in self._store["user_sessions"] if s["token"] != token]
        self._save_local()

    # --- Workspaces, Folders & Documents ---
    def get_default_workspace(self) -> dict[str, Any]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("workspaces").select("*").limit(1).execute()
            if res.data:
                return res.data[0]
        return self._store["workspaces"][0]

    def list_folders(self) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("folders").select("*").order("created_at").execute()
            if res.data is not None:
                return res.data
        return list(self._store["folders"])

    def create_folder(self, name: str, parent_id: Optional[str] = None) -> dict[str, Any]:
        ws = self.get_default_workspace()
        folder = {
            "id": str(uuid.uuid4()),
            "workspace_id": ws["id"],
            "parent_id": parent_id,
            "name": name.strip(),
            "created_at": _now_iso(),
        }
        if self.mode == "supabase" and self.client:
            self.client.table("folders").insert(folder).execute()
        self._store["folders"].append(folder)
        self._save_local()
        return folder

    def list_documents(self) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("documents").select("*").order("updated_at", desc=True).execute()
            if res.data is not None:
                return res.data
        return list(self._store["documents"])

    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("documents").select("*").eq("id", doc_id).limit(1).execute()
            if res.data:
                return res.data[0]
        for d in self._store["documents"]:
            if d["id"] == doc_id:
                return d
        return None

    def create_document(self, title: str, owner_id: str, folder_id: Optional[str] = None, initial_lines: Optional[list[str]] = None) -> dict[str, Any]:
        ws = self.get_default_workspace()
        doc_id = str(uuid.uuid4())
        lines = initial_lines or [f"# {title}", "Start writing here..."]
        full_text = "\n".join(lines)
        now = _now_iso()
        doc = {
            "id": doc_id,
            "workspace_id": ws["id"],
            "folder_id": folder_id,
            "owner_id": owner_id,
            "title": title.strip(),
            "access_count": 1,
            "word_count": len(full_text.split()),
            "char_count": len(full_text),
            "is_shared": True,
            "created_at": now,
            "updated_at": now,
        }
        line_rows = [
            {
                "id": str(uuid.uuid4()),
                "document_id": doc_id,
                "line_id": f"ln-{i + 1:04d}",
                "line_order": i,
                "content": content,
                "updated_at": now,
            }
            for i, content in enumerate(lines)
        ]
        if self.mode == "supabase" and self.client:
            self.client.table("documents").insert(doc).execute()
            self.client.table("document_lines").insert(line_rows).execute()
        self._store["documents"].append(doc)
        self._store["document_lines"].extend(line_rows)
        self._save_local()
        self.sync_document_links(doc_id, full_text)
        return doc

    def delete_document(self, doc_id: str) -> bool:
        if self.mode == "supabase" and self.client:
            self.client.table("documents").delete().eq("id", doc_id).execute()
        before = len(self._store["documents"])
        self._store["documents"] = [d for d in self._store["documents"] if d["id"] != doc_id]
        self._store["document_lines"] = [l for l in self._store["document_lines"] if l["document_id"] != doc_id]
        self._store["document_links"] = [lnk for lnk in self._store["document_links"] if lnk["source_doc_id"] != doc_id and lnk["target_doc_id"] != doc_id]
        self._save_local()
        return len(self._store["documents"]) < before

    def get_document_lines(self, doc_id: str) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("document_lines").select("*").eq("document_id", doc_id).order("line_order").execute()
            if res.data:
                return res.data
        lines = [l for l in self._store["document_lines"] if l["document_id"] == doc_id]
        # Explicit insertion sort by line_order (avoiding list.sort())
        for i in range(1, len(lines)):
            key_item = lines[i]
            j = i - 1
            while j >= 0 and lines[j]["line_order"] > key_item["line_order"]:
                lines[j + 1] = lines[j]
                j -= 1
            lines[j + 1] = key_item
        return lines

    def save_document_lines(self, doc_id: str, serialized_lines: list[dict[str, Any]], stats: dict[str, int]) -> None:
        now = _now_iso()
        rows = [
            {
                "id": str(uuid.uuid4()),
                "document_id": doc_id,
                "line_id": l["line_id"],
                "line_order": idx,
                "content": l["content"],
                "updated_at": now,
            }
            for idx, l in enumerate(serialized_lines)
        ]
        if self.mode == "supabase" and self.client:
            self.client.table("document_lines").delete().eq("document_id", doc_id).execute()
            if rows:
                self.client.table("document_lines").insert(rows).execute()
            self.client.table("documents").update({
                "word_count": stats["word_count"],
                "char_count": stats["char_count"],
                "updated_at": now,
            }).eq("id", doc_id).execute()

        self._store["document_lines"] = [l for l in self._store["document_lines"] if l["document_id"] != doc_id] + rows
        for d in self._store["documents"]:
            if d["id"] == doc_id:
                d["word_count"] = stats["word_count"]
                d["char_count"] = stats["char_count"]
                d["updated_at"] = now
                break
        self._save_local()
        self.sync_document_links(doc_id, "\n".join(l["content"] for l in serialized_lines))

    def increment_access_count(self, doc_id: str) -> None:
        doc = self.get_document(doc_id)
        if not doc:
            return
        new_count = doc.get("access_count", 0) + 1
        if self.mode == "supabase" and self.client:
            self.client.table("documents").update({"access_count": new_count}).eq("id", doc_id).execute()
        for d in self._store["documents"]:
            if d["id"] == doc_id:
                d["access_count"] = new_count
                break
        self._save_local()

    def log_edit_history(self, doc_id: str, user_id: Optional[str], action_type: str, payload: dict[str, Any]) -> None:
        row = {
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "user_id": user_id,
            "action_type": action_type,
            "payload": payload,
            "created_at": _now_iso(),
        }
        if self.mode == "supabase" and self.client:
            self.client.table("edit_history").insert(row).execute()
        self._store["edit_history"].append(row)
        if len(self._store["edit_history"]) > 300:
            self._store["edit_history"] = self._store["edit_history"][-300:]
        self._save_local()

    def list_document_links(self) -> list[dict[str, Any]]:
        if self.mode == "supabase" and self.client:
            res = self.client.table("document_links").select("*").execute()
            if res.data is not None:
                return res.data
        return list(self._store["document_links"])

    def sync_document_links(self, source_doc_id: str, full_text: str) -> None:
        docs = self.list_documents()
        title_map = {d["title"].strip().lower(): d["id"] for d in docs}
        now = _now_iso()
        new_links: list[dict[str, Any]] = []
        seen: set[str] = set()
        for match in re.findall(r"\[\[([^\]]+)\]\]", full_text):
            target_id = title_map.get(match.strip().lower())
            if target_id and target_id != source_doc_id and target_id not in seen:
                seen.add(target_id)
                new_links.append({
                    "id": str(uuid.uuid4()),
                    "source_doc_id": source_doc_id,
                    "target_doc_id": target_id,
                    "weight": round(1.0 + (len(match) % 4) * 0.5, 1),
                    "created_at": now,
                })
        if self.mode == "supabase" and self.client:
            self.client.table("document_links").delete().eq("source_doc_id", source_doc_id).execute()
            if new_links:
                self.client.table("document_links").insert(new_links).execute()
        self._store["document_links"] = [l for l in self._store["document_links"] if l["source_doc_id"] != source_doc_id] + new_links
        self._save_local()

    def log_benchmark(self, module_name: str, operation: str, input_size: int, elapsed_ms: float, comparisons: int = 0, metadata: Optional[dict[str, Any]] = None) -> None:
        row = {
            "id": str(uuid.uuid4()),
            "module_name": module_name,
            "operation": operation,
            "input_size": input_size,
            "elapsed_ms": elapsed_ms,
            "comparisons": comparisons,
            "metadata": metadata or {},
            "created_at": _now_iso(),
        }
        if self.mode == "supabase" and self.client:
            try:
                self.client.table("benchmark_runs").insert(row).execute()
            except Exception:
                pass
        self._store["benchmark_runs"].append(row)
        if len(self._store["benchmark_runs"]) > 100:
            self._store["benchmark_runs"] = self._store["benchmark_runs"][-100:]
        self._save_local()
