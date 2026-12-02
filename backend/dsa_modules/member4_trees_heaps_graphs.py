"""
Member 4 Module: Trees, BST (Recursive & Iterative), Heaps (Min, Max, Leftist,
Binomial, Fibonacci), and Knowledge Graph Algorithms (BFS, DFS, MST, Dijkstra)
covering Units 4, 5, and 6 without built-in heapq, collections, or list.sort().
"""

from __future__ import annotations

import math
from typing import Any, Optional


class TreeNode:
    """General N-ary tree node for workspace folders and Markdown headings."""
    def __init__(self, node_id: str, label: str, kind: str = "folder", meta: Optional[dict[str, Any]] = None) -> None:
        self.node_id, self.label, self.kind = node_id, label, kind
        self.meta: dict[str, Any] = meta or {}
        self.children: list[TreeNode] = []

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.node_id, "label": self.label, "kind": self.kind, "meta": self.meta, "children": [c.to_dict() for c in self.children]}


class DocumentTree:
    """Builds hierarchical folder/document trees and Markdown heading outlines."""

    @staticmethod
    def build_workspace_tree(workspace_name: str, folders: list[dict[str, Any]], documents: list[dict[str, Any]]) -> dict[str, Any]:
        root = TreeNode("ws-root", workspace_name, kind="workspace")
        folder_map = {f["id"]: TreeNode(f["id"], f["name"], kind="folder") for f in folders}
        for f in folders:
            pid = f.get("parent_id")
            (folder_map[pid] if pid and pid in folder_map else root).children.append(folder_map[f["id"]])
        for d in documents:
            doc_node = TreeNode(d["id"], d["title"], kind="document", meta={"word_count": d.get("word_count", 0), "access_count": d.get("access_count", 1)})
            fid = d.get("folder_id")
            (folder_map[fid] if fid and fid in folder_map else root).children.append(doc_node)
        return root.to_dict()

    @staticmethod
    def extract_heading_outline(doc_title: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
        root = TreeNode("doc-root", doc_title, kind="document")
        stack: list[tuple[int, TreeNode]] = [(0, root)]
        for idx, line in enumerate(lines):
            stripped = line.get("content", "").lstrip()
            if not stripped.startswith("#"):
                continue
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            if not title or level > 6:
                continue
            h_node = TreeNode(line.get("line_id", f"h-{idx}"), title, kind=f"h{level}", meta={"line_index": idx, "level": level})
            while len(stack) > 1 and stack[-1][0] >= level:
                stack.pop()
            stack[-1][1].children.append(h_node)
            stack.append((level, h_node))
        return root.to_dict()


class BSTNode:
    """Binary Search Tree node indexed by numeric key (word count or metric)."""
    def __init__(self, key: int, doc_id: str, title: str) -> None:
        self.key, self.doc_id, self.title = key, doc_id, title
        self.left: Optional[BSTNode] = None
        self.right: Optional[BSTNode] = None


class DocumentBST:
    """Binary Search Tree with insert, search, 3-case delete, and recursive/iterative traversals."""

    def __init__(self) -> None:
        self.root: Optional[BSTNode] = None

    def insert(self, key: int, doc_id: str, title: str) -> None:
        node = BSTNode(key, doc_id, title)
        if self.root is None:
            self.root = node
            return
        curr = self.root
        while curr is not None:
            go_left = key < curr.key or (key == curr.key and doc_id < curr.doc_id)
            child = curr.left if go_left else curr.right
            if child is None:
                if go_left:
                    curr.left = node
                else:
                    curr.right = node
                return
            curr = child

    def search(self, key: int) -> dict[str, Any]:
        curr, path = self.root, []
        while curr is not None:
            path.append({"key": curr.key, "title": curr.title})
            if key == curr.key:
                return {"found": True, "doc_id": curr.doc_id, "title": curr.title, "path": path}
            curr = curr.left if key < curr.key else curr.right
        return {"found": False, "path": path}

    def delete(self, key: int) -> bool:
        deleted = False

        def _del(node: Optional[BSTNode], k: int) -> Optional[BSTNode]:
            nonlocal deleted
            if node is None:
                return None
            if k < node.key:
                node.left = _del(node.left, k)
            elif k > node.key:
                node.right = _del(node.right, k)
            else:
                deleted = True
                if node.left is None or node.right is None:
                    return node.right if node.left is None else node.left
                succ = node.right
                while succ.left is not None:
                    succ = succ.left
                node.key, node.doc_id, node.title = succ.key, succ.doc_id, succ.title
                node.right = _del(node.right, succ.key)
            return node

        self.root = _del(self.root, key)
        return deleted

    def traversals(self) -> dict[str, Any]:
        rec_in, rec_pre, rec_post = [], [], []

        def _dfs(n: Optional[BSTNode]) -> None:
            if n is None:
                return
            item = {"key": n.key, "title": n.title, "doc_id": n.doc_id}
            rec_pre.append(item)
            _dfs(n.left)
            rec_in.append(item)
            _dfs(n.right)
            rec_post.append(item)

        _dfs(self.root)
        iter_in, stack, curr = [], [], self.root
        while curr is not None or stack:
            while curr is not None:
                stack.append(curr)
                curr = curr.left
            curr = stack.pop()
            iter_in.append({"key": curr.key, "title": curr.title})
            curr = curr.right

        iter_pre, p_stack = [], ([self.root] if self.root else [])
        while p_stack:
            n = p_stack.pop()
            iter_pre.append({"key": n.key, "title": n.title})
            if n.right:
                p_stack.append(n.right)
            if n.left:
                p_stack.append(n.left)

        iter_post, s1, s2 = [], ([self.root] if self.root else []), []
        while s1:
            n = s1.pop()
            s2.append(n)
            for child in (n.left, n.right):
                if child:
                    s1.append(child)
        iter_post = [{"key": n.key, "title": n.title} for n in reversed(s2)]

        level, q, head_idx = [], ([self.root] if self.root else []), 0
        while head_idx < len(q):
            n = q[head_idx]
            head_idx += 1
            level.append({"key": n.key, "title": n.title})
            for child in (n.left, n.right):
                if child:
                    q.append(child)

        return {"recursive": {"inorder": rec_in, "preorder": rec_pre, "postorder": rec_post}, "iterative": {"inorder": iter_in, "preorder": iter_pre, "postorder": iter_post, "level_order": level}}

    def svg_snapshot(self) -> dict[str, Any]:
        nodes, edges = [], []

        def _walk(n: Optional[BSTNode], x: float, y: float, spread: float, pid: Optional[str]) -> None:
            if n is None:
                return
            nid = f"bst-{n.key}-{n.doc_id[:4]}"
            nodes.append({"id": nid, "key": n.key, "title": n.title, "x": round(x, 1), "y": round(y, 1)})
            if pid:
                edges.append({"from": pid, "to": nid})
            _walk(n.left, x - spread, y + 66, spread * 0.55, nid)
            _walk(n.right, x + spread, y + 66, spread * 0.55, nid)

        _walk(self.root, 260.0, 36.0, 110.0, None)
        return {"nodes": nodes, "edges": edges}


class _BinaryHeap:
    """Shared explicit binary heap base supporting Min-Heap and Max-Heap."""

    def __init__(self, is_max: bool = False) -> None:
        self._heap: list[tuple[float, Any]] = []
        self._is_max = is_max

    def __len__(self) -> int:
        return len(self._heap)

    def _better(self, a: float, b: float) -> bool:
        return a > b if self._is_max else a < b

    def push(self, priority: float, item: Any) -> None:
        self._heap.append((priority, item))
        idx = len(self._heap) - 1
        while idx > 0:
            parent = (idx - 1) // 2
            if self._better(self._heap[idx][0], self._heap[parent][0]):
                self._heap[idx], self._heap[parent] = self._heap[parent], self._heap[idx]
                idx = parent
            else:
                break

    def pop(self) -> tuple[float, Any]:
        if not self._heap:
            raise IndexError("Pop from empty BinaryHeap")
        top, last = self._heap[0], self._heap.pop()
        if self._heap:
            self._heap[0] = last
            idx, n = 0, len(self._heap)
            while True:
                best, left, right = idx, 2 * idx + 1, 2 * idx + 2
                if left < n and self._better(self._heap[left][0], self._heap[best][0]):
                    best = left
                if right < n and self._better(self._heap[right][0], self._heap[best][0]):
                    best = right
                if best == idx:
                    break
                self._heap[idx], self._heap[best] = self._heap[best], self._heap[idx]
                idx = best
        return top

    def snapshot(self) -> list[dict[str, Any]]:
        return [{"priority": p, "item": it} for p, it in self._heap]


class MinHeap(_BinaryHeap):
    """Explicit binary Min-Heap with O(N log N) Heapsort."""

    def __init__(self) -> None:
        super().__init__(is_max=False)

    @classmethod
    def heapsort(cls, pairs: list[tuple[float, Any]]) -> list[tuple[float, Any]]:
        heap = cls()
        for p, item in pairs:
            heap.push(p, item)
        return [heap.pop() for _ in range(len(heap))]


class MaxHeap(_BinaryHeap):
    """Explicit binary Max-Heap tracking Most Frequently Accessed Documents."""

    def __init__(self) -> None:
        super().__init__(is_max=True)

    def top_k(self, k: int = 5) -> list[dict[str, Any]]:
        clone = MaxHeap()
        clone._heap = list(self._heap)
        return [{"score": res[0], "item": res[1]} for res in (clone.pop() for _ in range(min(k, len(clone))))]


class LeftistNode:
    """Node for a mergeable Min-Leftist Heap preserving Null Path Length (NPL)."""
    def __init__(self, key: float, label: str) -> None:
        self.key, self.label, self.npl = key, label, 0
        self.left: Optional[LeftistNode] = None
        self.right: Optional[LeftistNode] = None


class LeftistHeap:
    """Mergeable Min-Leftist Heap supporting O(log N) meld, insert, and pop_min."""

    def __init__(self) -> None:
        self.root: Optional[LeftistNode] = None

    @classmethod
    def merge_nodes(cls, h1: Optional[LeftistNode], h2: Optional[LeftistNode]) -> Optional[LeftistNode]:
        if h1 is None or h2 is None:
            return h2 if h1 is None else h1
        if h1.key > h2.key:
            h1, h2 = h2, h1
        h1.right = cls.merge_nodes(h1.right, h2)
        left_npl = h1.left.npl if h1.left else -1
        right_npl = h1.right.npl if h1.right else -1
        if left_npl < right_npl:
            h1.left, h1.right = h1.right, h1.left
        h1.npl = (h1.right.npl if h1.right else -1) + 1
        return h1

    def insert(self, key: float, label: str) -> None:
        self.root = self.merge_nodes(self.root, LeftistNode(key, label))

    def pop_min(self) -> Optional[dict[str, Any]]:
        if self.root is None:
            return None
        top = self.root
        self.root = self.merge_nodes(top.left, top.right)
        return {"key": top.key, "label": top.label}

    def snapshot(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        def _walk(n: Optional[LeftistNode], depth: int) -> None:
            if n is None or len(out) >= 24:
                return
            out.append({"key": n.key, "label": n.label, "npl": n.npl, "depth": depth})
            _walk(n.left, depth + 1)
            _walk(n.right, depth + 1)
        _walk(self.root, 0)
        return out


class _BinomialNode:
    def __init__(self, key: float, label: str) -> None:
        self.key, self.label, self.degree = key, label, 0
        self.parent: Optional[_BinomialNode] = None
        self.child: Optional[_BinomialNode] = None
        self.sibling: Optional[_BinomialNode] = None


class BinomialHeap:
    """Min-Binomial Heap supporting O(log N) union of binomial trees B_k."""

    def __init__(self) -> None:
        self.head: Optional[_BinomialNode] = None

    @staticmethod
    def _link(b1: _BinomialNode, b2: _BinomialNode) -> None:
        b1.parent, b1.sibling, b2.child = b2, b2.child, b1
        b2.degree += 1

    @staticmethod
    def _merge_roots(h1: Optional[_BinomialNode], h2: Optional[_BinomialNode]) -> Optional[_BinomialNode]:
        dummy = _BinomialNode(0, "")
        tail = dummy
        while h1 is not None and h2 is not None:
            take_h1 = h1.degree <= h2.degree
            tail.sibling = h1 if take_h1 else h2
            h1, h2 = (h1.sibling if take_h1 else h1), (h2 if take_h1 else h2.sibling)
            tail = tail.sibling
        tail.sibling = h1 if h1 is not None else h2
        return dummy.sibling

    def union(self, other: "BinomialHeap") -> None:
        self.head = self._merge_roots(self.head, other.head)
        if self.head is None:
            return
        prev, curr, nxt = None, self.head, self.head.sibling
        while nxt is not None:
            if curr.degree != nxt.degree or (nxt.sibling is not None and nxt.sibling.degree == curr.degree):
                prev, curr, nxt = curr, nxt, nxt.sibling
            elif curr.key <= nxt.key:
                curr.sibling = nxt.sibling
                self._link(nxt, curr)
                nxt = curr.sibling
            else:
                if prev is None:
                    self.head = nxt
                else:
                    prev.sibling = nxt
                self._link(curr, nxt)
                curr, nxt = nxt, nxt.sibling

    def insert(self, key: float, label: str) -> None:
        temp = BinomialHeap()
        temp.head = _BinomialNode(key, label)
        self.union(temp)

    def snapshot(self) -> list[dict[str, Any]]:
        roots, curr = [], self.head
        while curr is not None:
            roots.append({"order": curr.degree, "min_key": curr.key, "label": curr.label})
            curr = curr.sibling
        return roots


class _FibNode:
    def __init__(self, key: float, label: str) -> None:
        self.key, self.label, self.degree, self.mark = key, label, 0, False
        self.parent = self.child = None
        self.left = self.right = self

class FibonacciHeap:
    """Min-Fibonacci Heap with O(1) amortized insert and decrease_key."""

    def __init__(self) -> None:
        self.min_node: Optional[_FibNode] = None
        self.n: int = 0

    def _add_root(self, node: _FibNode) -> None:
        if self.min_node is None:
            node.left = node.right = node
            self.min_node = node
            return
        node.right, node.left = self.min_node.right, self.min_node
        self.min_node.right.left, self.min_node.right = node, node
        if node.key < self.min_node.key:
            self.min_node = node

    def insert(self, key: float, label: str) -> _FibNode:
        node = _FibNode(key, label)
        self._add_root(node)
        self.n += 1
        return node

    def decrease_key(self, node: _FibNode, new_key: float) -> None:
        if new_key > node.key:
            raise ValueError("New key must be <= current key")
        node.key, parent = new_key, node.parent
        if parent is not None and node.key < parent.key:
            self._cut(node, parent)
            self._cascading_cut(parent)
        if self.min_node and node.key < self.min_node.key:
            self.min_node = node

    def _cut(self, x: _FibNode, y: _FibNode) -> None:
        if x.right is x:
            y.child = None
        else:
            x.left.right, x.right.left = x.right, x.left
            if y.child is x:
                y.child = x.right
        y.degree -= 1
        x.parent, x.mark = None, False
        self._add_root(x)

    def _cascading_cut(self, y: _FibNode) -> None:
        z = y.parent
        if z is not None:
            if not y.mark:
                y.mark = True
            else:
                self._cut(y, z)
                self._cascading_cut(z)

    def snapshot(self) -> dict[str, Any]:
        roots = []
        if self.min_node is not None:
            curr = self.min_node
            while True:
                roots.append({"key": curr.key, "label": curr.label, "degree": curr.degree, "marked": curr.mark})
                curr = curr.right
                if curr is self.min_node:
                    break
        return {"count": self.n, "min": {"key": self.min_node.key, "label": self.min_node.label} if self.min_node else None, "roots": roots}


class DocumentGraph:
    """
    Document Knowledge Graph supporting Adjacency List & Matrix, BFS,
    DFS + Cycle Detection, Prim's MST, Kruskal's MST, and Dijkstra's Shortest Path.
    """

    def __init__(self) -> None:
        self.nodes: list[dict[str, Any]] = []
        self.id_to_idx: dict[str, int] = {}
        self.adj_list: list[list[tuple[int, float]]] = []
        self.adj_matrix: list[list[float]] = []

    def build(self, documents: list[dict[str, Any]], links: list[dict[str, Any]]) -> None:
        self.nodes = [{"id": d["id"], "title": d["title"], "word_count": d.get("word_count", 0)} for d in documents]
        n = len(self.nodes)
        self.id_to_idx = {d["id"]: i for i, d in enumerate(self.nodes)}
        self.adj_list = [[] for _ in range(n)]
        self.adj_matrix = [[0.0] * n for _ in range(n)]
        for link in links:
            u, v, w = self.id_to_idx.get(link["source_doc_id"]), self.id_to_idx.get(link["target_doc_id"]), float(link.get("weight", 1.0))
            if u is not None and v is not None and u != v:
                self.adj_list[u].append((v, w))
                self.adj_matrix[u][v] = w

    def bfs(self, start_id: str, target_id: Optional[str] = None) -> dict[str, Any]:
        if start_id not in self.id_to_idx:
            return {"order": [], "path": [], "hops": -1}
        s, n = self.id_to_idx[start_id], len(self.nodes)
        visited, parent, queue, head, order = [False] * n, [-1] * n, [s], 0, []
        visited[s] = True
        while head < len(queue):
            u = queue[head]
            head += 1
            order.append(self.nodes[u]["id"])
            for v, _ in self.adj_list[u]:
                if not visited[v]:
                    visited[v], parent[v] = True, u
                    queue.append(v)
        path: list[str] = []
        if target_id and target_id in self.id_to_idx and visited[self.id_to_idx[target_id]]:
            curr = self.id_to_idx[target_id]
            while curr != -1:
                path.insert(0, self.nodes[curr]["id"])
                curr = parent[curr]
        return {"order": order, "path": path, "hops": max(0, len(path) - 1) if path else -1}

    def dfs_and_cycles(self) -> dict[str, Any]:
        n = len(self.nodes)
        state, order, cycles, stack_path, components = [0] * n, [], [], [], 0

        def _visit(u: int) -> None:
            state[u] = 1
            stack_path.append(u)
            order.append(self.nodes[u]["id"])
            for v, _ in self.adj_list[u]:
                if state[v] == 0:
                    _visit(v)
                elif state[v] == 1 and v in stack_path:
                    cycles.append([self.nodes[k]["id"] for k in stack_path[stack_path.index(v):]] + [self.nodes[v]["id"]])
            stack_path.pop()
            state[u] = 2

        for i in range(n):
            if state[i] == 0:
                components += 1
                _visit(i)
        return {"order": order, "components": components, "has_cycle": len(cycles) > 0, "cycles": cycles[:6]}

    def _edge(self, u: int, v: int, w: float) -> dict[str, Any]:
        return {"source": self.nodes[u]["id"], "target": self.nodes[v]["id"], "weight": w}

    def prims_mst(self) -> dict[str, Any]:
        n = len(self.nodes)
        if n == 0:
            return {"algorithm": "Prim's MST", "edges": [], "total_weight": 0.0}
        undir: list[list[tuple[int, float]]] = [[] for _ in range(n)]
        for u in range(n):
            for v, w in self.adj_list[u]:
                undir[u].append((v, w))
                undir[v].append((u, w))
        in_mst, heap, mst_edges, total = [False] * n, MinHeap(), [], 0.0
        heap.push(0.0, (-1, 0))
        while len(heap) > 0:
            w, (u, v) = heap.pop()
            if in_mst[v]:
                continue
            in_mst[v] = True
            if u != -1:
                mst_edges.append(self._edge(u, v, w))
                total += w
            for nxt, nw in undir[v]:
                if not in_mst[nxt]:
                    heap.push(nw, (v, nxt))
        return {"algorithm": "Prim's MST", "edges": mst_edges, "total_weight": round(total, 3)}

    def kruskals_mst(self) -> dict[str, Any]:
        n = len(self.nodes)
        sorted_edges = MinHeap.heapsort([(w, (u, v)) for u in range(n) for v, w in self.adj_list[u]])
        parent, rank, mst_edges, total = list(range(n)), [0] * n, [], 0.0

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for w, (u, v) in sorted_edges:
            ru, rv = _find(u), _find(v)
            if ru != rv:
                if rank[ru] < rank[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                if rank[ru] == rank[rv]:
                    rank[ru] += 1
                mst_edges.append(self._edge(u, v, w))
                total += w
        return {"algorithm": "Kruskal's MST", "edges": mst_edges, "total_weight": round(total, 3)}

    def dijkstra(self, start_id: str, target_id: Optional[str] = None) -> dict[str, Any]:
        n = len(self.nodes)
        if start_id not in self.id_to_idx:
            return {"source": start_id, "target": target_id, "cost": None, "path": [], "distances": {}}
        s = self.id_to_idx[start_id]
        dist, prev, heap = [float("inf")] * n, [-1] * n, MinHeap()
        dist[s] = 0.0
        heap.push(0.0, s)
        while len(heap) > 0:
            d, u = heap.pop()
            if d > dist[u]:
                continue
            for v, w in self.adj_list[u]:
                if dist[u] + w < dist[v]:
                    dist[v], prev[v] = dist[u] + w, u
                    heap.push(dist[v], v)
        path, target_cost = [], None
        if target_id and target_id in self.id_to_idx and dist[self.id_to_idx[target_id]] < float("inf"):
            curr = self.id_to_idx[target_id]
            target_cost = round(dist[curr], 3)
            while curr != -1:
                path.insert(0, self.nodes[curr]["id"])
                curr = prev[curr]
        return {"source": start_id, "target": target_id, "cost": target_cost, "path": path, "distances": {self.nodes[i]["id"]: (round(dist[i], 3) if dist[i] < float("inf") else None) for i in range(n)}}

    def snapshot(self) -> dict[str, Any]:
        n = len(self.nodes)
        positioned = [{**node, "x": round(230 + 145 * math.cos((2 * math.pi * i) / max(1, n)), 1), "y": round(170 + 115 * math.sin((2 * math.pi * i) / max(1, n)), 1)} for i, node in enumerate(self.nodes)]
        return {"nodes": positioned, "edges": [self._edge(u, v, w) for u in range(n) for v, w in self.adj_list[u]], "adjacency_matrix": self.adj_matrix}
