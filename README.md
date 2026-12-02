# Folio — Text Editor System (DSA Units 1–6)

A complete, production-ready collaborative text editor built from scratch around explicit **Data Structures & Algorithms (Units 1 through 6)**—without relying on built-in shortcuts (`list.sort()`, `heapq`, `collections.deque`, or `dict` as a substitute for custom hashing) for core engine logic—paired with a **Live DSA Under-the-Hood Visualizer & Complexity Inspector**.

---

## Architecture & Tech Stack

- **Backend:** Python 3.11+ · **FastAPI** · **Uvicorn** (`backend/main.py`)
- **Database & Auth:** **Supabase (PostgreSQL)** via `supabase-py` (`supabase/schema.sql`, `backend/database.py`) with automatic **local JSON fallback** (`backend/data/local_store.json`) for offline or zero-config execution.
- **Frontend:** **React (Vite)** · **Tailwind CSS** · **Lucide Icons** (`frontend/`)
- **Deployment:** **Render** (`render.yaml`, `backend/Procfile`) · **Vercel** (`vercel.json`, `frontend/vercel.json`) · **Supabase** (`supabase/schema.sql`)

---

## Four-Member DSA Backend Split (`backend/dsa_modules/`)

Each of the four member modules is self-contained, documented, and strictly **500–600 lines** of production Python code (verified live via `GET /api/meta/modules`):

1. **`backend/dsa_modules/member1_arrays_hashing.py` (Units 1 & 2)**
   - `CustomVector`: Manual dynamic array with geometric doubling & simulated memory addressing.
   - `KMPSearcher`: Manual LPS table construction & $O(N + M)$ Find / Find-and-Replace.
   - `TwoPointerAnalyzers`: Palindrome check, sorted token deduplication, and Floyd line-jump cycle check.
   - `SparseMatrixEngine`: Document-term frequency triplets with **Simple Transpose** $O(\text{cols} \times \text{terms})$ vs. **Fast Transpose** $O(\text{cols} + \text{terms})$.
   - `DocumentSorter`: Explicit recursive **Merge Sort** and **Quick Sort** with pass snapshots & recursion depth tracking.
   - `SymbolHashTable`: Polynomial rolling hash supporting **Separate Chaining**, **Linear Probing**, and **Quadratic Probing**—powering user email/session lookups and real-time spell-check suggestions.

2. **`backend/dsa_modules/member2_linked_lists.py` (Unit 2)**
   - `DocumentDLL`: Doubly Linked List line buffer (`LineNode` with `prev`, `next`, `line_id`, `cursor_col`) supporting $O(1)$ up/down cursor movement, `Enter` line splitting, and `Backspace` line merging.
   - `ClipboardHistorySLL`: Singly Linked List snippet history with 3-pointer in-place reversal trace.
   - `TabRingCLL`: Circular Linked List open-tab ring for seamless wrap-around `Ctrl+Tab` cycling.
   - `PointerDiagnostics`: Fast & slow pointer midpoint finder, cycle corruption detector, and $O(N + M)$ sorted linked-list merge.

3. **`backend/dsa_modules/member3_stacks_queues.py` (Unit 3)**
   - `ArrayStack` & `LinkedStack`: Dual stack implementations powering `UndoRedoEngine` and `DelimiterValidator`.
   - `FormulaEvaluator`: Inline `= ...` calculator performing **Infix-to-Postfix**, **Infix-to-Prefix**, and **Postfix Evaluation** with step-by-step traces.
   - `CircularArrayQueue` & `LinkedQueue`: FIFO pipelines for recent events and async auto-save batching.
   - `TaskPriorityQueue` & `DoubleEndedPriorityQueue` (`DEPQ`): Priority scheduling with both `pop_min` and `pop_max`.
   - `JosephusReviewRotator`: Circular linked list Josephus simulator assigning peer-review turns across registered users.

4. **`backend/dsa_modules/member4_trees_heaps_graphs.py` (Units 4, 5 & 6)**
   - `DocumentTree` & `DocumentBST`: Workspace folder/heading hierarchy + word-count BST with insert, search, 3-case delete, and both **Recursive & Iterative** Inorder, Preorder, Postorder, and Level-order traversals.
   - `MinHeap`, `MaxHeap`, `LeftistHeap`, `BinomialHeap`, & `FibonacciHeap`: Top-accessed docs, $O(N \log N)$ Heapsort, mergeable Leftist/Binomial trees, and Fibonacci `decrease_key` cascading cuts.
   - `DocumentGraph`: Adjacency List & Matrix for `[[wikilink]]` notes with **BFS**, **DFS + Cycle Detection**, **Prim's MST**, **Kruskal's MST**, and **Dijkstra's Shortest Path**.

---

## Running Locally

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- Works immediately without `.env` using the seeded local JSON datastore (`demo@editor.dev` / `Demo@1234`).
- To connect Supabase, copy `.env.example` to `backend/.env` and fill in `SUPABASE_URL` and `SUPABASE_KEY`.

### 2. Frontend (React + Vite)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`. Click **Quick Demo Login** or register a new account.

---

## Step-by-Step Deployment Guide

### Step 1: Supabase (PostgreSQL Database)
1. Create a new project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** and run the full contents of [`supabase/schema.sql`](supabase/schema.sql).
3. Copy your **Project URL** (`SUPABASE_URL`) and **Service Role / Anon Key** (`SUPABASE_KEY`) from **Project Settings → API**.

### Step 2: Render (FastAPI Backend)
1. Push this repository to GitHub.
2. In [Render](https://render.com), choose **New → Blueprint** and select this repo (it reads [`render.yaml`](render.yaml)) — or create a **Web Service** with:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Add Environment Variables:
   - `SUPABASE_URL`: your Supabase URL
   - `SUPABASE_KEY`: your Supabase key
   - `CORS_ORIGINS`: your Vercel production URL (e.g. `https://folio-editor.vercel.app`)
4. Note your Render service URL (e.g. `https://text-editor-dsa-backend.onrender.com`).

### Step 3: Vercel (React Vite Frontend)
1. In [Vercel](https://vercel.com), import the GitHub repository.
2. Set **Root Directory** to `frontend` (or leave at root—both [`frontend/vercel.json`](frontend/vercel.json) and [`vercel.json`](vercel.json) are configured for Vite SPA routing).
3. Add Environment Variable:
   - `VITE_API_URL`: your Render backend URL (e.g. `https://text-editor-dsa-backend.onrender.com`)
4. Deploy and verify login, registration, Add User modal, and all 6 DSA Inspector tabs.
