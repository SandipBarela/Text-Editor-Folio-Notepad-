"""
FastAPI entrypoint for the Text Editor System powered by explicit Units 1–6
Data Structures & Algorithms across four member modules.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import DatabaseManager, verify_password  # noqa: E402
from dsa_modules import (  # noqa: E402
    BinomialHeap,
    CircularArrayQueue,
    ClipboardHistorySLL,
    CustomVector,
    DelimiterValidator,
    DocumentBST,
    DocumentDLL,
    DocumentGraph,
    DocumentSorter,
    DocumentTree,
    DoubleEndedPriorityQueue,
    FibonacciHeap,
    FormulaEvaluator,
    JosephusReviewRotator,
    KMPSearcher,
    LeftistHeap,
    LinkedQueue,
    MaxHeap,
    MinHeap,
    PointerDiagnostics,
    SparseMatrixEngine,
    SymbolHashTable,
    TabRingCLL,
    TaskPriorityQueue,
    TwoPointerAnalyzers,
    UndoRedoEngine,
)

app = FastAPI(title="Text Editor System — DSA Units 1–6", version="1.0.0")

cors_origins_env = os.getenv("CORS_ORIGINS", "*").strip()
allow_origins = ["*"] if cors_origins_env == "*" else [o.strip() for o in cors_origins_env.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# In-memory DSA Engine State backed by Member 1-4 modules & Supabase/JSON DB
# ---------------------------------------------------------------------------
db = DatabaseManager()
auth_email_index = SymbolHashTable(capacity=32, mode="chaining")
session_token_index = SymbolHashTable(capacity=64, mode="chaining")
spell_index = SymbolHashTable(capacity=512, mode="chaining")

doc_buffers: dict[str, DocumentDLL] = {}
doc_undo_engines: dict[str, UndoRedoEngine] = {}
tab_ring = TabRingCLL()
clipboard_sll = ClipboardHistorySLL()
autosave_queue = LinkedQueue()
recent_events_ring = CircularArrayQueue(capacity=12)
task_pq = TaskPriorityQueue()
depq = DoubleEndedPriorityQueue()


def _seed_spell_dictionary() -> None:
    vocab = (
        "the be to of and a in that have i it for not on with he as you do at this but his by from "
        "they we say her she or an will my one all would there their what so up out if about who get "
        "which go me when make can like time no just him know take people into year your good some "
        "could them see other than then now look only come its over think also back after use two "
        "how our work first well way even new want because any these give day most us algorithm "
        "array vector matrix sparse transpose sorting merge quick hash table collision chaining "
        "probing linked list singly doubly circular pointer cursor fast slow stack queue priority "
        "infix postfix prefix josephus tree binary search traversal inorder preorder postorder "
        "heap min max leftist binomial fibonacci graph breadth depth cycle spanning prim kruskal "
        "dijkstra shortest path editor document workspace folder markdown heading formula notes "
        "architecture system buffer undo redo clipboard search replace spell check index node "
        "collaborative review user email password session token database supabase fastapi react "
        "welcome studio writing distraction free editorial design warm paper craft lines words "
        "characters complexity time space linear logarithmic constant quadratic verify validate"
    )
    for word in vocab.split():
        spell_index.insert(word, True)


def _sync_auth_hash_table() -> None:
    for user in db.get_all_users():
        auth_email_index.insert(user["email"].lower(), user)


def _init_workspace_dsa() -> None:
    _sync_auth_hash_table()
    _seed_spell_dictionary()
    docs = db.list_documents()
    for d in docs[:3]:
        tab_ring.open_tab(d["id"], d["title"])
    clipboard_sll.push_clip("= (12 + 8) * 3", "Formula Evaluator")
    clipboard_sll.push_clip("[[Doubly Linked Buffer]]", "Welcome & Architecture")
    task_pq.enqueue(1, "Verify Supabase Schema Sync", {"target": "users"})
    task_pq.enqueue(2, "Index Wikilink Knowledge Graph", {"nodes": len(docs)})
    task_pq.enqueue(3, "Warm Spell-Check Hash Dictionary", {"words": spell_index.size})
    depq.insert(1, "Critical Auto-Save Snapshot")
    depq.insert(3, "Spell-Check Background Pass")
    depq.insert(5, "Sparse Matrix Term Refresh")
    depq.insert(8, "Archive Cold Revisions")


_init_workspace_dsa()


def _get_doc_state(doc_id: str) -> tuple[DocumentDLL, UndoRedoEngine]:
    if doc_id not in doc_buffers:
        doc = db.get_document(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        dll = DocumentDLL(doc_id=doc_id)
        dll.load_lines(db.get_document_lines(doc_id))
        doc_buffers[doc_id] = dll
        doc_undo_engines[doc_id] = UndoRedoEngine()
    return doc_buffers[doc_id], doc_undo_engines[doc_id]


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "phone_number": user["phone_number"],
        "role": user.get("role", "editor"),
        "created_at": user.get("created_at"),
    }


def _require_user(authorization: Optional[str]) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization.split(" ", 1)[1].strip()
    user_id = session_token_index.get(token)
    if not user_id:
        sess = db.get_session(token)
        if not sess:
            raise HTTPException(status_code=401, detail="Session expired or invalid")
        user_id = sess["user_id"]
        session_token_index.insert(token, user_id)
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    phone_number: str = Field(..., min_length=7, max_length=25)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


class SwitchUserRequest(BaseModel):
    user_id: str


class CreateFolderRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    parent_id: Optional[str] = None


class CreateDocRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    folder_id: Optional[str] = None
    initial_content: Optional[str] = None


class LineUpdateRequest(BaseModel):
    line_id: str
    content: str
    cursor_col: Optional[int] = None


class LineSplitRequest(BaseModel):
    line_id: str
    col: int


class LineMergeRequest(BaseModel):
    line_id: str


class CursorMoveRequest(BaseModel):
    line_id: Optional[str] = None
    direction: Optional[str] = None  # "up" | "down"
    col: int = 0


class SyncContentRequest(BaseModel):
    content: str


class KMPRequest(BaseModel):
    doc_id: str
    pattern: str
    replacement: Optional[str] = None
    replace_all: bool = True


class TwoPointerRequest(BaseModel):
    text: str = ""
    tokens: list[str] = Field(default_factory=list)
    jump_indices: list[int] = Field(default_factory=list)


class SortDocsRequest(BaseModel):
    algorithm: str = "merge"  # "merge" | "quick"
    sort_by: str = "word_count"  # "word_count" | "access_count" | "title"
    reverse: bool = True


class VectorDemoRequest(BaseModel):
    items: list[str]


class SpellCheckRequest(BaseModel):
    text: str


class ClipboardPushRequest(BaseModel):
    text: str
    source_doc: str = "Editor"


class MergeListsRequest(BaseModel):
    list_a: list[str]
    list_b: list[str]


class FormulaRequest(BaseModel):
    expression: str


class DEPQRequest(BaseModel):
    action: str  # "insert" | "pop_min" | "pop_max"
    priority: int = 5
    label: str = "Background Task"


class JosephusRequest(BaseModel):
    step_k: int = 2
    participant_ids: Optional[list[str]] = None


# ---------------------------------------------------------------------------
# Health & Module Verification
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "storage_mode": db.mode, "users_indexed": auth_email_index.size}


@app.get("/api/meta/modules")
def module_line_verification() -> dict[str, Any]:
    mod_dir = BACKEND_DIR / "dsa_modules"
    files = [
        ("member1_arrays_hashing.py", "Unit 1 & 2: Arrays, KMP, Two-Pointer, Sparse Matrix, Sorting, Hash Table"),
        ("member2_linked_lists.py", "Unit 2: Doubly LL Buffer, Singly LL Clipboard, Circular Tab Ring, Fast/Slow Pointers"),
        ("member3_stacks_queues.py", "Unit 3: Array/Linked Stacks, Undo/Redo, Formula Eval, Queues, PQ/DEPQ, Josephus"),
        ("member4_trees_heaps_graphs.py", "Units 4, 5 & 6: Trees, BST, Min/Max/Leftist/Binomial/Fib Heaps, Knowledge Graph"),
    ]
    report = []
    all_valid = True
    for fname, desc in files:
        fpath = mod_dir / fname
        lines = fpath.read_text(encoding="utf-8").splitlines()
        count = len(lines)
        valid = 500 <= count <= 600
        if not valid:
            all_valid = False
        report.append({"file": fname, "line_count": count, "within_500_600": valid, "description": desc})
    return {"all_within_500_600": all_valid, "modules": report}


# ---------------------------------------------------------------------------
# Auth & User Management (Member 1 SymbolHashTable + Supabase/JSON)
# ---------------------------------------------------------------------------
def _validate_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
        raise HTTPException(status_code=400, detail="Please enter a valid email address")
    return cleaned


def _validate_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 7 or len(digits) > 15:
        raise HTTPException(status_code=400, detail="Phone number must contain 7 to 15 digits")
    return phone.strip()


@app.post("/api/auth/register")
def register(req: RegisterRequest) -> dict[str, Any]:
    email = _validate_email(req.email)
    phone = _validate_phone(req.phone_number)
    if auth_email_index.get(email) is not None or db.get_user_by_email(email) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = db.create_user(req.name, email, phone, req.password)
    hash_trace = auth_email_index.insert(email, user)
    session = db.create_session(user["id"], remember_me=True)
    session_token_index.insert(session["token"], user["id"])
    return {
        "token": session["token"],
        "user": _public_user(user),
        "hash_lookup": hash_trace,
        "hash_table": auth_email_index.inspector_snapshot(),
    }


@app.post("/api/auth/login")
def login(req: LoginRequest) -> dict[str, Any]:
    email = _validate_email(req.email)
    start = time.perf_counter()
    user = auth_email_index.get(email)
    if user is None:
        user = db.get_user_by_email(email)
        if user is not None:
            auth_email_index.insert(email, user)
    lookup_ms = round((time.perf_counter() - start) * 1000, 4)
    if user is None or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    session = db.create_session(user["id"], remember_me=req.remember_me)
    session_token_index.insert(session["token"], user["id"])
    raw_hash, bucket = auth_email_index.polynomial_hash(email)
    return {
        "token": session["token"],
        "user": _public_user(user),
        "hash_lookup": {"email": email, "raw_hash": raw_hash, "bucket": bucket, "lookup_ms": lookup_ms},
        "hash_table": auth_email_index.inspector_snapshot(),
    }


@app.post("/api/auth/demo")
def demo_login() -> dict[str, Any]:
    user = auth_email_index.get("demo@editor.dev") or db.get_user_by_email("demo@editor.dev")
    if not user:
        user = db.create_user("Aarav Mehta", "demo@editor.dev", "+1 415 555 0142", "Demo@1234", role="lead_editor")
        auth_email_index.insert("demo@editor.dev", user)
    session = db.create_session(user["id"], remember_me=False)
    session_token_index.insert(session["token"], user["id"])
    raw_hash, bucket = auth_email_index.polynomial_hash(user["email"])
    return {
        "token": session["token"],
        "user": _public_user(user),
        "hash_lookup": {"email": user["email"], "raw_hash": raw_hash, "bucket": bucket, "lookup_ms": 0.01},
        "hash_table": auth_email_index.inspector_snapshot(),
    }


@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
        session_token_index.delete(token)
        db.delete_session(token)
    return {"logged_out": True}


@app.get("/api/auth/me")
def get_me(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    return {"user": _public_user(user), "storage_mode": db.mode}


@app.get("/api/users")
def list_users(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    users = [_public_user(u) for u in db.get_all_users()]
    return {"users": users, "hash_table": auth_email_index.inspector_snapshot()}


@app.post("/api/users/add")
def add_user(req: RegisterRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    email = _validate_email(req.email)
    phone = _validate_phone(req.phone_number)
    if auth_email_index.get(email) is not None or db.get_user_by_email(email) is not None:
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = db.create_user(req.name, email, phone, req.password, role="collaborator")
    hash_trace = auth_email_index.insert(email, user)
    return {"user": _public_user(user), "hash_lookup": hash_trace, "hash_table": auth_email_index.inspector_snapshot()}


@app.post("/api/users/switch")
def switch_user(req: SwitchUserRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    target = db.get_user_by_id(req.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Target user not found")
    session = db.create_session(target["id"], remember_me=False)
    session_token_index.insert(session["token"], target["id"])
    return {"token": session["token"], "user": _public_user(target)}


# ---------------------------------------------------------------------------
# Workspace, Documents & DLL Live Editor
# ---------------------------------------------------------------------------
def _top_accessed_docs() -> list[dict[str, Any]]:
    mh = MaxHeap()
    for d in db.list_documents():
        mh.push(float(d.get("access_count", 1)), {"id": d["id"], "title": d["title"], "access_count": d.get("access_count", 1)})
    return mh.top_k(5)


@app.get("/api/workspace/overview")
def workspace_overview(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    ws = db.get_default_workspace()
    folders = db.list_folders()
    docs = db.list_documents(user_id=user["id"])
    if not docs:
        first_doc = db.create_document("Untitled Note", user["id"], None, [""])
        docs = [first_doc]
    tree = DocumentTree.build_workspace_tree(ws["name"], folders, docs)
    return {
        "workspace": ws,
        "folders": folders,
        "documents": docs,
        "tree": tree,
        "top_accessed": _top_accessed_docs(),
        "tab_ring": tab_ring.snapshot(),
        "autosave_queue": autosave_queue.snapshot(),
    }


@app.post("/api/folders")
def create_folder(req: CreateFolderRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    folder = db.create_folder(req.name, req.parent_id)
    return {"folder": folder}


@app.post("/api/documents")
def create_document(req: CreateDocRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    lines = req.initial_content.split("\n") if req.initial_content else None
    doc = db.create_document(req.title, user["id"], req.folder_id, lines)
    tab_ring.open_tab(doc["id"], doc["title"])
    recent_events_ring.enqueue({"event": "CREATE_DOC", "doc": doc["title"]})
    return {"document": doc, "tab_ring": tab_ring.snapshot()}


@app.get("/api/documents/{doc_id}")
def get_document_detail(doc_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    db.increment_access_count(doc_id)
    doc = db.get_document(doc_id) or doc
    dll, undo_engine = _get_doc_state(doc_id)
    tab_ring.open_tab(doc_id, doc["title"])
    serialized = dll.serialize_lines()
    return {
        "document": doc,
        "lines": serialized,
        "stats": dll.stats(),
        "dll_snapshot": dll.pointer_window_snapshot(),
        "heading_outline": DocumentTree.extract_heading_outline(doc["title"], serialized),
        "undo_redo": undo_engine.snapshot(),
        "delimiters": DelimiterValidator.validate_lines(serialized),
        "tab_ring": tab_ring.snapshot(),
        "top_accessed": _top_accessed_docs(),
    }


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    deleted = db.delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    doc_buffers.pop(doc_id, None)
    doc_undo_engines.pop(doc_id, None)
    tab_ring.close_tab(doc_id)
    return {"deleted": True, "tab_ring": tab_ring.snapshot()}


@app.post("/api/tabs/cycle")
def cycle_tabs(direction: str = Query("next"), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    snap = tab_ring.prev_tab() if direction == "prev" else tab_ring.next_tab()
    return {"tab_ring": snap}


@app.post("/api/tabs/close")
def close_tab(doc_id: str = Query(...), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return {"tab_ring": tab_ring.close_tab(doc_id)}


def _build_edit_response(doc_id: str, doc_title: str, dll: DocumentDLL, undo_engine: UndoRedoEngine) -> dict[str, Any]:
    serialized = dll.serialize_lines()
    stats = dll.stats()
    return {
        "lines": serialized,
        "stats": stats,
        "dll_snapshot": dll.pointer_window_snapshot(),
        "heading_outline": DocumentTree.extract_heading_outline(doc_title, serialized),
        "undo_redo": undo_engine.snapshot(),
        "delimiters": DelimiterValidator.validate_lines(serialized),
        "autosave_queue": autosave_queue.snapshot(),
    }


@app.post("/api/documents/{doc_id}/line/update")
def update_line(doc_id: str, req: LineUpdateRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    change = dll.update_line(req.line_id, req.content, req.cursor_col)
    if change["old_content"] != change["new_content"]:
        undo_engine.record("UPDATE_LINE", change)
        autosave_queue.enqueue({"doc_id": doc_id, "line_id": req.line_id, "op": "UPDATE_LINE", "queued_at": round(time.time(), 2)})
        recent_events_ring.enqueue({"event": "EDIT", "line_id": req.line_id})
        task_pq.enqueue(1, f"Sync {doc['title']} ({req.line_id})", {"doc_id": doc_id})
        db.log_edit_history(doc_id, user["id"], "UPDATE_LINE", {"line_id": req.line_id})
    return _build_edit_response(doc_id, doc["title"], dll, undo_engine)


@app.post("/api/documents/{doc_id}/line/split")
def split_line(doc_id: str, req: LineSplitRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    split_info = dll.split_line_enter(req.line_id, req.col)
    undo_engine.record("SPLIT_LINE", split_info)
    autosave_queue.enqueue({"doc_id": doc_id, "line_id": split_info["new_line_id"], "op": "SPLIT_LINE"})
    db.log_edit_history(doc_id, user["id"], "SPLIT_LINE", split_info)
    return {**_build_edit_response(doc_id, doc["title"], dll, undo_engine), "split": split_info}


@app.post("/api/documents/{doc_id}/line/merge")
def merge_line(doc_id: str, req: LineMergeRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    merge_info = dll.merge_line_backspace(req.line_id)
    if merge_info.get("merged"):
        undo_engine.record("MERGE_LINE", merge_info)
        autosave_queue.enqueue({"doc_id": doc_id, "line_id": merge_info["target_line_id"], "op": "MERGE_LINE"})
        db.log_edit_history(doc_id, user["id"], "MERGE_LINE", merge_info)
    return {**_build_edit_response(doc_id, doc["title"], dll, undo_engine), "merge": merge_info}


@app.post("/api/documents/{doc_id}/cursor")
def move_cursor(doc_id: str, req: CursorMoveRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    dll, _ = _get_doc_state(doc_id)
    if req.direction == "up":
        dll.move_cursor_up()
    elif req.direction == "down":
        dll.move_cursor_down()
    elif req.line_id:
        dll.move_cursor_to(req.line_id, req.col)
    return {"dll_snapshot": dll.pointer_window_snapshot()}


@app.post("/api/documents/{doc_id}/sync-content")
def sync_full_content(doc_id: str, req: SyncContentRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    before = dll.serialize_lines()
    raw_lines = req.content.split("\n")
    new_rows = [{"line_id": f"ln-{i + 1:04d}", "content": txt, "cursor_col": len(txt)} for i, txt in enumerate(raw_lines)]
    dll.load_lines(new_rows)
    after = dll.serialize_lines()
    undo_engine.record("REPLACE_ALL", {"before_lines": before, "after_lines": after})
    autosave_queue.enqueue({"doc_id": doc_id, "op": "BULK_SYNC"})
    db.save_document_lines(doc_id, after, dll.stats())
    return _build_edit_response(doc_id, doc["title"], dll, undo_engine)


@app.post("/api/documents/{doc_id}/undo")
def undo_edit(doc_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    res = undo_engine.undo(dll)
    return {**res, **_build_edit_response(doc_id, doc["title"], dll, undo_engine)}


@app.post("/api/documents/{doc_id}/redo")
def redo_edit(doc_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(doc_id)
    res = undo_engine.redo(dll)
    return {**res, **_build_edit_response(doc_id, doc["title"], dll, undo_engine)}


@app.post("/api/documents/{doc_id}/save-flush")
def flush_autosave(doc_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    start = time.perf_counter()
    dll, _ = _get_doc_state(doc_id)
    flushed = 0
    while autosave_queue.size > 0:
        autosave_queue.dequeue()
        flushed += 1
    while len(task_pq.snapshot()["items"]) > 0:
        task_pq.dequeue_highest()
    serialized = dll.serialize_lines()
    db.save_document_lines(doc_id, serialized, dll.stats())
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "saved": True,
        "storage_mode": db.mode,
        "flushed_jobs": flushed,
        "elapsed_ms": elapsed_ms,
        "autosave_queue": autosave_queue.snapshot(),
    }


# ---------------------------------------------------------------------------
# DSA Inspector Endpoints (Units 1 – 6)
# ---------------------------------------------------------------------------
@app.post("/api/dsa/kmp")
def run_kmp(req: KMPRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    doc = db.get_document(req.doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    dll, undo_engine = _get_doc_state(req.doc_id)
    before = dll.serialize_lines()
    res = KMPSearcher.find_and_replace_lines(before, req.pattern, req.replacement, req.replace_all)
    if req.replacement is not None and res["replaced_count"] > 0:
        dll.load_lines(res["updated_lines"])
        after = dll.serialize_lines()
        undo_engine.record("REPLACE_ALL", {"before_lines": before, "after_lines": after})
        db.save_document_lines(req.doc_id, after, dll.stats())
        res["lines"] = after
        res["stats"] = dll.stats()
        res["undo_redo"] = undo_engine.snapshot()
    db.log_benchmark("member1", "kmp_search", len(before), res["elapsed_ms"], res["comparisons"])
    return res


@app.post("/api/dsa/two-pointer")
def run_two_pointer(req: TwoPointerRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return {
        "palindrome": TwoPointerAnalyzers.check_palindrome(req.text or "A man a plan a canal Panama"),
        "deduplicated": TwoPointerAnalyzers.deduplicate_sorted_tokens(req.tokens or ["stack", "array", "stack", "heap", "array", "graph"]),
        "jump_cycle": TwoPointerAnalyzers.analyze_line_jumps(req.jump_indices or [1, 2, 3, 4, 2]),
    }


@app.get("/api/dsa/sparse-matrix")
def sparse_matrix(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    docs = db.list_documents()
    corpus = []
    for d in docs:
        lines = db.get_document_lines(d["id"])
        corpus.append({"title": d["title"], "text": " ".join(l["content"] for l in lines)})
    engine = SparseMatrixEngine.from_documents(corpus)
    summary = engine.summary()
    db.log_benchmark("member1", "sparse_fast_transpose", summary["non_zero_terms"], summary["fast_transpose"]["elapsed_ms"], summary["fast_transpose"]["operations"])
    return summary


@app.post("/api/dsa/sort-documents")
def sort_documents(req: SortDocsRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    docs = list(db.list_documents())
    key_map = {
        "word_count": lambda d: d.get("word_count", 0),
        "access_count": lambda d: d.get("access_count", 0),
        "title": lambda d: d.get("title", "").lower(),
    }
    key_fn = key_map.get(req.sort_by, key_map["word_count"])
    sorter = DocumentSorter()
    if req.algorithm == "quick":
        metrics = sorter.quick_sort_inplace(docs, key_fn=key_fn, reverse=req.reverse)
        sorted_docs = docs
    else:
        sorted_docs, metrics = sorter.merge_sort(docs, key_fn=key_fn, reverse=req.reverse)
    db.log_benchmark("member1", f"sort_{req.algorithm}", len(sorted_docs), metrics["elapsed_ms"], metrics["comparisons"])
    return {"sorted_documents": sorted_docs, "metrics": metrics}


@app.get("/api/dsa/hash-inspector")
def hash_inspector(mode: str = Query("chaining"), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    if mode not in ("chaining", "linear_probing", "quadratic_probing"):
        mode = "chaining"
    demo_table = SymbolHashTable(capacity=16, mode=mode)
    for user in db.get_all_users():
        demo_table.insert(user["email"], user["name"])
    for kw in ["array", "stack", "queue", "tree", "heap", "graph", "dijkstra", "kruskal", "kmp", "sparse"]:
        demo_table.insert(kw, True)
    return {
        "auth_index": auth_email_index.inspector_snapshot(),
        "spell_index_stats": {"size": spell_index.size, "capacity": spell_index.capacity, "load_factor": spell_index.load_factor(), "collisions": spell_index.collision_count},
        "probe_comparison_table": demo_table.inspector_snapshot(),
    }


@app.post("/api/dsa/spell-check")
def spell_check(req: SpellCheckRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    misspelled: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in req.text.split():
        word = "".join(ch.lower() for ch in raw if ch.isalpha())
        if len(word) >= 3 and word not in seen and spell_index.get(word) is None:
            seen.add(word)
            misspelled.append({"word": word, "suggestions": spell_index.suggest_spelling(word)})
            if len(misspelled) >= 12:
                break
    return {"checked_against_words": spell_index.size, "misspelled": misspelled}


@app.post("/api/dsa/vector-demo")
def vector_demo(req: VectorDemoRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    vec = CustomVector(initial_capacity=2)
    for item in req.items[:24]:
        vec.append(item)
    return vec.memory_snapshot()


@app.get("/api/dsa/dll/{doc_id}")
def dll_diagnostics(doc_id: str, simulate_corrupt_idx: Optional[int] = Query(default=None), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    dll, _ = _get_doc_state(doc_id)
    return {
        "pointer_window": dll.pointer_window_snapshot(radius=4),
        "midpoint": PointerDiagnostics.find_middle_line(dll),
        "cycle_check": PointerDiagnostics.detect_cycle(dll, simulate_corrupt_tail_to_idx=simulate_corrupt_idx),
    }


@app.get("/api/dsa/clipboard")
def get_clipboard(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return clipboard_sll.snapshot()


@app.post("/api/dsa/clipboard/push")
def push_clipboard(req: ClipboardPushRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return clipboard_sll.push_clip(req.text, req.source_doc)


@app.post("/api/dsa/clipboard/reverse")
def reverse_clipboard(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return clipboard_sll.reverse_history()


@app.delete("/api/dsa/clipboard/{clip_id}")
def delete_clipboard(clip_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    clipboard_sll.delete_clip(clip_id)
    return clipboard_sll.snapshot()


@app.post("/api/dsa/merge-sorted-lists")
def merge_sorted_lists(req: MergeListsRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return PointerDiagnostics.merge_sorted_line_lists(req.list_a, req.list_b)


@app.post("/api/dsa/formula")
def evaluate_formula(req: FormulaRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    try:
        return FormulaEvaluator.evaluate_expression(req.expression)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/dsa/queues")
def inspect_queues(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    return {
        "circular_array_queue": recent_events_ring.snapshot(),
        "linked_autosave_queue": autosave_queue.snapshot(),
        "priority_queue": task_pq.snapshot(),
        "depq": depq.snapshot(),
    }


@app.post("/api/dsa/depq")
def mutate_depq(req: DEPQRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    popped = None
    if req.action == "insert":
        depq.insert(req.priority, req.label)
    elif req.action == "pop_min":
        popped = depq.pop_min()
    elif req.action == "pop_max":
        popped = depq.pop_max()
    return {"popped": popped, "depq": depq.snapshot()}


@app.post("/api/dsa/josephus")
def run_josephus(req: JosephusRequest, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    all_users = [_public_user(u) for u in db.get_all_users()]
    if req.participant_ids:
        selected = [u for u in all_users if u["id"] in req.participant_ids]
        if selected:
            all_users = selected
    return JosephusReviewRotator.simulate(all_users, step_k=req.step_k)


@app.get("/api/dsa/bst")
def inspect_bst(search_key: Optional[int] = Query(default=None), delete_key: Optional[int] = Query(default=None), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    bst = DocumentBST()
    for d in db.list_documents():
        bst.insert(d.get("word_count", 0), d["id"], d["title"])
    deleted = bst.delete(delete_key) if delete_key is not None else None
    search_res = bst.search(search_key) if search_key is not None else None
    return {
        "svg": bst.svg_snapshot(),
        "traversals": bst.traversals(),
        "search_result": search_res,
        "deleted": deleted,
    }


@app.get("/api/dsa/heaps")
def inspect_heaps(decrease_target_to: Optional[float] = Query(default=None), authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    docs = db.list_documents()
    max_heap = MaxHeap()
    pairs: list[tuple[float, Any]] = []
    leftist_a, leftist_b = LeftistHeap(), LeftistHeap()
    binom = BinomialHeap()
    fib = FibonacciHeap()

    fib_nodes = []
    for idx, d in enumerate(docs):
        max_heap.push(float(d.get("access_count", 1)), {"id": d["id"], "title": d["title"], "access_count": d.get("access_count", 1)})
        wc = float(d.get("word_count", 10))
        pairs.append((wc, d["title"]))
        (leftist_a if idx % 2 == 0 else leftist_b).insert(wc, d["title"])
        binom.insert(wc, d["title"])
        fib_nodes.append(fib.insert(wc, d["title"]))

    if decrease_target_to is not None and fib_nodes:
        fib.decrease_key(fib_nodes[-1], min(decrease_target_to, fib_nodes[-1].key))

    melded_root = LeftistHeap.merge_nodes(leftist_a.root, leftist_b.root)
    melded = LeftistHeap()
    melded.root = melded_root
    heapsorted = [{"word_count": p, "title": t} for p, t in MinHeap.heapsort(pairs)]
    return {
        "max_heap_top": max_heap.top_k(6),
        "min_heapsort": heapsorted,
        "leftist_melded": melded.snapshot(),
        "binomial_roots": binom.snapshot(),
        "fibonacci": fib.snapshot(),
    }


@app.get("/api/dsa/graph")
def inspect_graph(
    start_id: Optional[str] = Query(default=None),
    target_id: Optional[str] = Query(default=None),
    authorization: Optional[str] = Header(default=None),
) -> dict[str, Any]:
    _require_user(authorization)
    docs = db.list_documents()
    links = db.list_document_links()
    graph = DocumentGraph()
    graph.build(docs, links)
    src = start_id or (docs[0]["id"] if docs else "")
    dst = target_id or (docs[-1]["id"] if len(docs) > 1 else src)
    return {
        "graph": graph.snapshot(),
        "bfs": graph.bfs(src, dst),
        "dfs_cycles": graph.dfs_and_cycles(),
        "prims_mst": graph.prims_mst(),
        "kruskals_mst": graph.kruskals_mst(),
        "dijkstra": graph.dijkstra(src, dst),
    }


# ---------------------------------------------------------------------------
# Image Upload, Retrieval & Deletion (OCR & Screen Snap Storage)
# ---------------------------------------------------------------------------
MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}


@app.get("/api/images")
def list_images(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    user = _require_user(authorization)
    return {"images": db.list_images(user_id=user["id"])}


@app.post("/api/images")
async def upload_image(
    file: UploadFile = File(...),
    document_id: Optional[str] = Form(default=None),
    authorization: Optional[str] = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(authorization)
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Allowed formats: PNG, JPEG, WEBP, GIF.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 5MB upload limit.")

    saved = db.save_image(
        name=file.filename or "snap.png",
        mime_type=content_type,
        raw_bytes=raw_bytes,
        user_id=user["id"],
        document_id=document_id,
    )
    return {"id": saved["id"], "name": saved["name"], "url": saved["url"]}


@app.get("/api/images/{image_id}")
def get_image(image_id: str) -> Response:
    found = db.get_image(image_id)
    if not found:
        raise HTTPException(status_code=404, detail="Image not found")
    meta, raw_bytes = found
    return Response(content=raw_bytes, media_type=meta["mime_type"])


@app.delete("/api/images/{image_id}")
def delete_image(image_id: str, authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    _require_user(authorization)
    deleted = db.delete_image(image_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Image not found")
    return {"deleted": True, "id": image_id}
