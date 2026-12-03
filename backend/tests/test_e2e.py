"""End-to-end verification tests for all DSA modules and FastAPI endpoints."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from backend.database import DATA_DIR, LOCAL_STORE_PATH
from backend.main import app


def run_all_checks() -> None:
    # Use a clean temporary backup if local_store exists so test run leaves clean seeded state
    backup_path = DATA_DIR / "local_store.backup.json"
    if LOCAL_STORE_PATH.exists():
        shutil.copy2(LOCAL_STORE_PATH, backup_path)

    try:
        client = TestClient(app)

        # 1. Health & DSA module metadata verification
        health = client.get("/api/health")
        assert health.status_code == 200, health.text
        mods = client.get("/api/meta/modules").json()
        assert len(mods["modules"]) == 4, mods
        for m in mods["modules"]:
            assert 100 <= m["line_count"] <= 600, m

        # 2. Protected route enforcement
        unauth = client.get("/api/workspace/overview")
        assert unauth.status_code == 401

        # 3. Demo login + Register + Login + Add User + Switch User
        demo = client.post("/api/auth/demo")
        assert demo.status_code == 200, demo.text
        demo_token = demo.json()["token"]
        headers = {"Authorization": f"Bearer {demo_token}"}

        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Test Reviewer",
                "email": "reviewer.e2e@editor.dev",
                "phone_number": "+1 415 555 0111",
                "password": "Password123!",
            },
        )
        assert reg.status_code == 200, reg.text
        reg_data = reg.json()
        assert reg_data["user"]["email"] == "reviewer.e2e@editor.dev"

        login = client.post(
            "/api/auth/login",
            json={"email": "reviewer.e2e@editor.dev", "password": "Password123!", "remember_me": True},
        )
        assert login.status_code == 200, login.text
        assert "bucket" in login.json()["hash_lookup"]

        added = client.post(
            "/api/users/add",
            headers=headers,
            json={
                "name": "Added Collaborator",
                "email": "added.collab@editor.dev",
                "phone_number": "+1 415 555 0122",
                "password": "CollabPass9!",
            },
        )
        assert added.status_code == 200, added.text
        added_id = added.json()["user"]["id"]

        users_res = client.get("/api/users", headers=headers)
        assert users_res.status_code == 200
        assert len(users_res.json()["users"]) >= 5

        switched = client.post("/api/users/switch", headers=headers, json={"user_id": added_id})
        assert switched.status_code == 200
        assert switched.json()["user"]["id"] == added_id

        # 4. Workspace overview, Document DLL editing, Split/Merge, Undo/Redo, Queue flush
        overview = client.get("/api/workspace/overview", headers=headers).json()
        assert len(overview["documents"]) >= 1
        d_extra = client.post(
            "/api/documents",
            headers=headers,
            json={"title": "Linked Ref", "initial_content": "Sparse notes and [[Untitled Note]]"},
        )
        assert d_extra.status_code == 200
        doc_id = overview["documents"][0]["id"]

        detail = client.get(f"/api/documents/{doc_id}", headers=headers).json()
        first_line_id = detail["lines"][0]["line_id"]

        upd = client.post(
            f"/api/documents/{doc_id}/line/update",
            headers=headers,
            json={"line_id": first_line_id, "content": "# Updated Title Line", "cursor_col": 12},
        )
        assert upd.status_code == 200
        assert upd.json()["undo_redo"]["undo_count"] >= 1

        split = client.post(
            f"/api/documents/{doc_id}/line/split",
            headers=headers,
            json={"line_id": first_line_id, "col": 7},
        )
        assert split.status_code == 200
        new_lid = split.json()["split"]["new_line_id"]

        merge = client.post(
            f"/api/documents/{doc_id}/line/merge",
            headers=headers,
            json={"line_id": new_lid},
        )
        assert merge.status_code == 200 and merge.json()["merge"]["merged"] is True

        undo_res = client.post(f"/api/documents/{doc_id}/undo", headers=headers)
        assert undo_res.status_code == 200 and undo_res.json()["applied"] is True

        redo_res = client.post(f"/api/documents/{doc_id}/redo", headers=headers)
        assert redo_res.status_code == 200 and redo_res.json()["applied"] is True

        flushed = client.post(f"/api/documents/{doc_id}/save-flush", headers=headers)
        assert flushed.status_code == 200 and flushed.json()["saved"] is True

        # 5. Unit 1 - 6 DSA Inspector Endpoints
        kmp = client.post(
            "/api/dsa/kmp",
            headers=headers,
            json={"doc_id": doc_id, "pattern": "Stack", "replacement": None},
        )
        assert kmp.status_code == 200 and len(kmp.json()["lps"]) == 5

        tp = client.post(
            "/api/dsa/two-pointer",
            headers=headers,
            json={"text": "Madam", "tokens": ["b", "a", "b"], "jump_indices": [1, 2, 0]},
        )
        assert tp.status_code == 200 and tp.json()["palindrome"]["is_palindrome"] is True
        assert tp.json()["jump_cycle"]["has_cycle"] is True

        sp = client.get("/api/dsa/sparse-matrix", headers=headers)
        assert sp.status_code == 200 and sp.json()["non_zero_terms"] > 0

        for alg in ("merge", "quick"):
            sr = client.post("/api/dsa/sort-documents", headers=headers, json={"algorithm": alg, "sort_by": "word_count"})
            assert sr.status_code == 200 and len(sr.json()["sorted_documents"]) >= 2

        for mode in ("chaining", "linear_probing", "quadratic_probing"):
            hi = client.get(f"/api/dsa/hash-inspector?mode={mode}", headers=headers)
            assert hi.status_code == 200

        sc = client.post("/api/dsa/spell-check", headers=headers, json={"text": "algoritm stack"})
        assert sc.status_code == 200

        vd = client.post("/api/dsa/vector-demo", headers=headers, json={"items": ["a", "b", "c", "d", "e"]})
        assert vd.status_code == 200 and vd.json()["capacity"] >= 8

        dll_diag = client.get(f"/api/dsa/dll/{doc_id}?simulate_corrupt_idx=0", headers=headers)
        assert dll_diag.status_code == 200 and dll_diag.json()["cycle_check"]["cycle_detected"] is True

        rev = client.post("/api/dsa/clipboard/reverse", headers=headers)
        assert rev.status_code == 200 and rev.json()["reversed"] is True

        merged_lists = client.post(
            "/api/dsa/merge-sorted-lists",
            headers=headers,
            json={"list_a": ["delta", "alpha"], "list_b": ["charlie", "bravo"]},
        )
        assert merged_lists.status_code == 200
        assert merged_lists.json()["merged_lines"] == ["alpha", "bravo", "charlie", "delta"]

        formula = client.post("/api/dsa/formula", headers=headers, json={"expression": "= (12 + 8) * 3"})
        assert formula.status_code == 200 and formula.json()["result"] == 60

        queues = client.get("/api/dsa/queues", headers=headers)
        assert queues.status_code == 200
        depq_res = client.post("/api/dsa/depq", headers=headers, json={"action": "pop_max"})
        assert depq_res.status_code == 200

        jos = client.post("/api/dsa/josephus", headers=headers, json={"step_k": 2})
        assert jos.status_code == 200 and jos.json()["winner"] is not None

        bst = client.get("/api/dsa/bst", headers=headers)
        assert bst.status_code == 200 and len(bst.json()["svg"]["nodes"]) >= 2

        heaps = client.get("/api/dsa/heaps?decrease_target_to=1", headers=headers)
        assert heaps.status_code == 200 and heaps.json()["fibonacci"]["min"]["key"] == 1

        graph = client.get("/api/dsa/graph", headers=headers)
        assert graph.status_code == 200 and len(graph.json()["graph"]["nodes"]) >= 2

        # 6. Image Upload, Fetch, Validation & Delete (OCR & Screen Snap)
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
        bad_mime = client.post(
            "/api/images",
            headers=headers,
            files={"file": ("note.txt", b"hello", "text/plain")},
        )
        assert bad_mime.status_code == 400

        too_big = client.post(
            "/api/images",
            headers=headers,
            files={"file": ("huge.png", b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10), "image/png")},
        )
        assert too_big.status_code == 413

        up_img = client.post(
            "/api/images",
            headers=headers,
            data={"document_id": doc_id},
            files={"file": ("snap.png", png_bytes, "image/png")},
        )
        assert up_img.status_code == 200, up_img.text
        img_id = up_img.json()["id"]
        assert up_img.json()["url"] == f"/api/images/{img_id}"

        get_img = client.get(f"/api/images/{img_id}")
        assert get_img.status_code == 200 and get_img.content == png_bytes

        list_imgs = client.get("/api/images", headers=headers)
        assert list_imgs.status_code == 200 and any(i["id"] == img_id for i in list_imgs.json()["images"])

        del_img = client.delete(f"/api/images/{img_id}", headers=headers)
        assert del_img.status_code == 200 and del_img.json()["deleted"] is True

        gone_img = client.get(f"/api/images/{img_id}")
        assert gone_img.status_code == 404

        # 7. AI Assistant endpoint validation (supports 6 writing tasks)
        bad_ai = client.post("/api/ai/assist", headers=headers, json={"task": "unknown", "text": "hello"})
        assert bad_ai.status_code == 400
        empty_ai = client.post("/api/ai/assist", headers=headers, json={"task": "grammar", "text": "   "})
        assert empty_ai.status_code == 400

        print("ALL E2E CHECKS PASSED SUCCESSFULLY!")
    finally:
        if backup_path.exists():
            shutil.move(str(backup_path), str(LOCAL_STORE_PATH))
        elif LOCAL_STORE_PATH.exists():
            LOCAL_STORE_PATH.unlink()


if __name__ == "__main__":
    run_all_checks()
