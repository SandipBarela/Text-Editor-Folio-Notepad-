"""
Member 2 Module: Singly, Doubly, Circular Linked Lists & Pointer Diagnostics (Unit 2).

Implements the core Doubly Linked List text buffer (DocumentDLL), Singly Linked
List clipboard history with in-place reversal, Circular Linked List tab ring,
and Fast/Slow pointer diagnostics without built-in collections shortcuts.
"""

from __future__ import annotations

import time
from typing import Any, Optional


class LineNode:
    """Doubly linked list node representing a single editable document line."""

    def __init__(self, line_id: str, content: str = "", cursor_col: int = 0) -> None:
        self.line_id: str = line_id
        self.content: str = content
        self.cursor_col: int = max(0, min(cursor_col, len(content)))
        self.prev: Optional[LineNode] = None
        self.next: Optional[LineNode] = None
        self.updated_at: float = time.time()

    @property
    def mem_addr(self) -> str:
        return hex(0x2000 + (id(self) % 0xFFF))

    def to_dict(self, order: int = 0) -> dict[str, Any]:
        return {
            "line_id": self.line_id, "line_order": order, "content": self.content,
            "cursor_col": self.cursor_col, "addr": self.mem_addr,
            "prev_id": self.prev.line_id if self.prev else None,
            "next_id": self.next.line_id if self.next else None,
            "prev_addr": self.prev.mem_addr if self.prev else "NULL",
            "next_addr": self.next.mem_addr if self.next else "NULL",
        }


class DocumentDLL:
    """
    Core editor text buffer implemented as a Doubly Linked List of LineNodes.
    Supports O(1) cursor navigation up/down, O(1) Enter split, O(1) Backspace
    merge, and pointer-window snapshots for live visualizer inspection.
    """

    def __init__(self, doc_id: str = "default") -> None:
        self.doc_id: str = doc_id
        self.head: Optional[LineNode] = None
        self.tail: Optional[LineNode] = None
        self.cursor_node: Optional[LineNode] = None
        self.size: int = 0
        self._seq: int = 1
        self._init_empty()

    def _init_empty(self) -> None:
        node = LineNode(line_id=self._next_id(), content="", cursor_col=0)
        self.head = self.tail = self.cursor_node = node
        self.size = 1

    def _next_id(self) -> str:
        lid = f"ln-{self._seq:04d}"
        self._seq += 1
        return lid

    def load_lines(self, lines: list[dict[str, Any]]) -> None:
        self.head = self.tail = self.cursor_node = None
        self.size = 0
        if not lines:
            self._init_empty()
            return
        max_num = 0
        for entry in lines:
            lid = entry.get("line_id") or self._next_id()
            if lid.startswith("ln-") and lid[3:].isdigit():
                num = int(lid[3:])
                if num > max_num:
                    max_num = num
            node = LineNode(line_id=lid, content=entry.get("content", ""), cursor_col=entry.get("cursor_col", 0))
            self._append_node(node)
        self._seq = max(self._seq, max_num + 1)
        self.cursor_node = self.head

    def _append_node(self, node: LineNode) -> None:
        if self.tail is None:
            self.head = self.tail = node
        else:
            self.tail.next = node
            node.prev = self.tail
            self.tail = node
        self.size += 1

    def find_node(self, line_id: str) -> Optional[LineNode]:
        if self.cursor_node and self.cursor_node.line_id == line_id:
            return self.cursor_node
        curr = self.head
        while curr is not None:
            if curr.line_id == line_id:
                return curr
            curr = curr.next
        return None

    def get_index_of(self, target: LineNode) -> int:
        curr, idx = self.head, 0
        while curr is not None:
            if curr is target:
                return idx
            curr, idx = curr.next, idx + 1
        return -1

    def get_node_at(self, index: int) -> Optional[LineNode]:
        if index < 0 or index >= self.size:
            return None
        if index <= self.size // 2:
            curr = self.head
            for _ in range(index):
                if curr is None:
                    return None
                curr = curr.next
            return curr
        curr = self.tail
        for _ in range(self.size - 1 - index):
            if curr is None:
                return None
            curr = curr.prev
        return curr

    def move_cursor_up(self) -> Optional[LineNode]:
        if self.cursor_node and self.cursor_node.prev:
            col = self.cursor_node.cursor_col
            self.cursor_node = self.cursor_node.prev
            self.cursor_node.cursor_col = min(col, len(self.cursor_node.content))
        return self.cursor_node

    def move_cursor_down(self) -> Optional[LineNode]:
        if self.cursor_node and self.cursor_node.next:
            col = self.cursor_node.cursor_col
            self.cursor_node = self.cursor_node.next
            self.cursor_node.cursor_col = min(col, len(self.cursor_node.content))
        return self.cursor_node

    def move_cursor_to(self, line_id: str, col: int = 0) -> Optional[LineNode]:
        node = self.find_node(line_id)
        if node is None:
            return None
        node.cursor_col = max(0, min(col, len(node.content)))
        self.cursor_node = node
        return node

    def update_line(self, line_id: str, content: str, cursor_col: Optional[int] = None) -> dict[str, Any]:
        node = self.find_node(line_id)
        if node is None:
            raise KeyError(f"Line {line_id} not found")
        prev_content = node.content
        node.content = content
        node.cursor_col = max(0, min(cursor_col if cursor_col is not None else len(content), len(content)))
        node.updated_at = time.time()
        self.cursor_node = node
        return {"line_id": node.line_id, "old_content": prev_content, "new_content": content, "cursor_col": node.cursor_col}

    def insert_char(self, ch: str, line_id: Optional[str] = None, col: Optional[int] = None) -> dict[str, Any]:
        node = self.find_node(line_id) if line_id else self.cursor_node
        if node is None:
            raise ValueError("No active cursor line")
        pos = node.cursor_col if col is None else max(0, min(col, len(node.content)))
        node.content = node.content[:pos] + ch + node.content[pos:]
        node.cursor_col = pos + len(ch)
        node.updated_at = time.time()
        self.cursor_node = node
        return {"line_id": node.line_id, "pos": pos, "inserted": ch, "content": node.content, "cursor_col": node.cursor_col}

    def split_line_enter(self, line_id: Optional[str] = None, col: Optional[int] = None) -> dict[str, Any]:
        """O(1) pointer splice splitting current LineNode at cursor column."""
        node = self.find_node(line_id) if line_id else self.cursor_node
        if node is None:
            raise ValueError("No active line to split")
        pos = node.cursor_col if col is None else max(0, min(col, len(node.content)))
        left_text, right_text = node.content[:pos], node.content[pos:]
        node.content = left_text
        node.cursor_col = len(left_text)
        node.updated_at = time.time()

        new_node = LineNode(line_id=self._next_id(), content=right_text, cursor_col=0)
        new_node.prev = node
        new_node.next = node.next
        if node.next is not None:
            node.next.prev = new_node
        else:
            self.tail = new_node
        node.next = new_node
        self.size += 1
        self.cursor_node = new_node
        return {"parent_line_id": node.line_id, "new_line_id": new_node.line_id, "split_col": pos}

    def merge_line_backspace(self, line_id: Optional[str] = None) -> dict[str, Any]:
        """O(1) pointer unlink merging a line into its predecessor on Backspace at col 0."""
        node = self.find_node(line_id) if line_id else self.cursor_node
        if node is None or node.prev is None:
            return {"merged": False, "reason": "Already at first line"}
        prev_node = node.prev
        join_col = len(prev_node.content)
        removed_content = node.content
        prev_node.content = prev_node.content + removed_content
        prev_node.cursor_col = join_col
        prev_node.updated_at = time.time()
        prev_node.next = node.next
        if node.next is not None:
            node.next.prev = prev_node
        else:
            self.tail = prev_node
        node.prev = node.next = None
        self.size -= 1
        self.cursor_node = prev_node
        return {"merged": True, "target_line_id": prev_node.line_id, "removed_line_id": node.line_id, "join_col": join_col, "removed_content": removed_content}

    def insert_line_after(self, after_line_id: Optional[str], content: str = "", line_id: Optional[str] = None) -> LineNode:
        new_node = LineNode(line_id=line_id or self._next_id(), content=content, cursor_col=len(content))
        anchor = self.find_node(after_line_id) if after_line_id else self.tail
        if anchor is None:
            self._append_node(new_node)
        else:
            new_node.prev = anchor
            new_node.next = anchor.next
            if anchor.next is not None:
                anchor.next.prev = new_node
            else:
                self.tail = new_node
            anchor.next = new_node
            self.size += 1
        self.cursor_node = new_node
        return new_node

    def delete_line(self, line_id: str) -> bool:
        if self.size <= 1:
            if self.head and self.head.line_id == line_id:
                self.head.content = ""
                self.head.cursor_col = 0
                return True
            return False
        node = self.find_node(line_id)
        if node is None:
            return False
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self.tail = node.prev
        if self.cursor_node is node:
            self.cursor_node = node.prev if node.prev else self.head
        node.prev = node.next = None
        self.size -= 1
        return True

    def serialize_lines(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        curr, order = self.head, 0
        while curr is not None:
            result.append(curr.to_dict(order=order))
            curr, order = curr.next, order + 1
        return result

    def get_full_text(self) -> str:
        parts: list[str] = []
        curr = self.head
        while curr is not None:
            parts.append(curr.content)
            curr = curr.next
        return "\n".join(parts)

    def stats(self) -> dict[str, int]:
        words, chars = 0, 0
        curr = self.head
        while curr is not None:
            chars += len(curr.content)
            words += len(curr.content.split())
            curr = curr.next
        return {"line_count": self.size, "word_count": words, "char_count": chars}

    def pointer_window_snapshot(self, radius: int = 3) -> dict[str, Any]:
        center = self.cursor_node or self.head
        if center is None:
            return {"cursor_line_id": None, "total_lines": 0, "nodes": []}
        left_nodes: list[LineNode] = []
        ptr = center.prev
        steps = 0
        while ptr is not None and steps < radius:
            left_nodes.insert(0, ptr)
            ptr = ptr.prev
            steps += 1
        right_nodes: list[LineNode] = []
        ptr = center.next
        steps = 0
        while ptr is not None and steps < radius:
            right_nodes.append(ptr)
            ptr = ptr.next
            steps += 1
        window = left_nodes + [center] + right_nodes
        base_idx = self.get_index_of(window[0])
        return {
            "cursor_line_id": center.line_id,
            "cursor_col": center.cursor_col,
            "total_lines": self.size,
            "head_id": self.head.line_id if self.head else None,
            "tail_id": self.tail.line_id if self.tail else None,
            "nodes": [
                {**n.to_dict(order=base_idx + i), "is_cursor": n is center}
                for i, n in enumerate(window)
            ],
        }


class _ClipNode:
    """Singly linked list node for ClipboardHistorySLL."""

    def __init__(self, clip_id: str, text: str, source_doc: str) -> None:
        self.clip_id = clip_id
        self.text = text
        self.source_doc = source_doc
        self.created_at = time.time()
        self.next: Optional[_ClipNode] = None


class ClipboardHistorySLL:
    """Singly Linked List managing multi-item clipboard snippets with in-place reversal."""

    def __init__(self, max_items: int = 20) -> None:
        self.head: Optional[_ClipNode] = None
        self.size: int = 0
        self.max_items = max_items
        self._seq = 1

    def push_clip(self, text: str, source_doc: str = "Editor") -> dict[str, Any]:
        node = _ClipNode(clip_id=f"clip-{self._seq:03d}", text=text, source_doc=source_doc)
        self._seq += 1
        node.next = self.head
        self.head = node
        self.size += 1
        if self.size > self.max_items:
            self._trim_tail()
        return self.snapshot()

    def _trim_tail(self) -> None:
        if self.head is None:
            return
        curr, count = self.head, 1
        while curr.next is not None and count < self.max_items:
            curr, count = curr.next, count + 1
        if curr.next is not None:
            curr.next = None
            self.size = self.max_items

    def delete_clip(self, clip_id: str) -> bool:
        curr, prev = self.head, None
        while curr is not None:
            if curr.clip_id == clip_id:
                if prev is None:
                    self.head = curr.next
                else:
                    prev.next = curr.next
                self.size -= 1
                return True
            prev, curr = curr, curr.next
        return False

    def reverse_history(self) -> dict[str, Any]:
        """Classic iterative 3-pointer SLL reversal returning pointer step trace."""
        prev: Optional[_ClipNode] = None
        curr: Optional[_ClipNode] = self.head
        trace: list[dict[str, Optional[str]]] = []
        while curr is not None:
            nxt = curr.next
            trace.append({
                "curr": curr.clip_id,
                "old_next": nxt.clip_id if nxt else None,
                "new_next": prev.clip_id if prev else None,
            })
            curr.next = prev
            prev = curr
            curr = nxt
        self.head = prev
        return {"reversed": True, "trace": trace, "snapshot": self.snapshot()}

    def snapshot(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        curr = self.head
        while curr is not None:
            items.append({
                "clip_id": curr.clip_id,
                "text": curr.text,
                "preview": curr.text[:48] + ("..." if len(curr.text) > 48 else ""),
                "source_doc": curr.source_doc,
                "addr": hex(0x4000 + (id(curr) % 0xFFF)),
                "next_id": curr.next.clip_id if curr.next else None,
            })
            curr = curr.next
        return {"size": self.size, "head_id": self.head.clip_id if self.head else None, "items": items}


class _TabNode:
    """Circular linked list node for open editor tabs."""

    def __init__(self, doc_id: str, title: str) -> None:
        self.doc_id = doc_id
        self.title = title
        self.is_dirty = False
        self.next: Optional[_TabNode] = None


class TabRingCLL:
    """
    Circular Singly Linked List managing open editor tabs so Ctrl+Tab cycling
    wraps seamlessly without boundary checks.
    """

    def __init__(self) -> None:
        self.tail: Optional[_TabNode] = None
        self.active: Optional[_TabNode] = None
        self.size: int = 0

    def _find(self, doc_id: str) -> Optional[_TabNode]:
        if self.tail is None:
            return None
        curr = self.tail.next
        for _ in range(self.size):
            if curr and curr.doc_id == doc_id:
                return curr
            curr = curr.next if curr else None
        return None

    def open_tab(self, doc_id: str, title: str) -> dict[str, Any]:
        existing = self._find(doc_id)
        if existing is not None:
            existing.title = title
            self.active = existing
            return self.snapshot()
        node = _TabNode(doc_id=doc_id, title=title)
        if self.tail is None:
            node.next = node
            self.tail = node
        else:
            node.next = self.tail.next
            self.tail.next = node
            self.tail = node
        self.active = node
        self.size += 1
        return self.snapshot()

    def close_tab(self, doc_id: str) -> dict[str, Any]:
        if self.tail is None or self.size == 0:
            return self.snapshot()
        if self.size == 1 and self.tail.doc_id == doc_id:
            self.tail.next = None
            self.tail = self.active = None
            self.size = 0
            return self.snapshot()
        prev = self.tail
        curr = self.tail.next
        for _ in range(self.size):
            if curr and curr.doc_id == doc_id:
                prev.next = curr.next
                if curr is self.tail:
                    self.tail = prev
                if curr is self.active:
                    self.active = curr.next
                curr.next = None
                self.size -= 1
                break
            prev = curr  # type: ignore[assignment]
            curr = curr.next if curr else None
        return self.snapshot()

    def next_tab(self) -> dict[str, Any]:
        if self.active and self.active.next:
            self.active = self.active.next
        return self.snapshot()

    def prev_tab(self) -> dict[str, Any]:
        if self.active and self.size > 1:
            curr = self.active
            while curr.next is not self.active:
                curr = curr.next  # type: ignore[assignment]
            self.active = curr
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        if self.tail is None or self.size == 0:
            return {"size": 0, "active_doc_id": None, "tabs": []}
        tabs: list[dict[str, Any]] = []
        curr = self.tail.next
        for _ in range(self.size):
            if curr is None:
                break
            tabs.append({
                "doc_id": curr.doc_id,
                "title": curr.title,
                "is_active": curr is self.active,
                "next_doc_id": curr.next.doc_id if curr.next else None,
            })
            curr = curr.next
        return {"size": self.size, "active_doc_id": self.active.doc_id if self.active else None, "tabs": tabs}


class PointerDiagnostics:
    """Fast & Slow pointer diagnostics, cycle corruption detector, and LL merge."""

    @staticmethod
    def find_middle_line(dll: DocumentDLL) -> dict[str, Any]:
        slow = fast = dll.head
        steps: list[dict[str, Any]] = []
        idx = 0
        while fast is not None and fast.next is not None:
            slow = slow.next if slow else None
            fast = fast.next.next
            idx += 1
            if len(steps) < 30:
                steps.append({
                    "step": idx,
                    "slow_id": slow.line_id if slow else None,
                    "fast_id": fast.line_id if fast else None,
                })
        return {
            "middle_line_id": slow.line_id if slow else None,
            "middle_content": slow.content if slow else "",
            "total_lines": dll.size, "steps": steps,
        }

    @staticmethod
    def detect_cycle(dll: DocumentDLL, simulate_corrupt_tail_to_idx: Optional[int] = None) -> dict[str, Any]:
        saved_tail_next = dll.tail.next if dll.tail else None
        if simulate_corrupt_tail_to_idx is not None and dll.tail is not None:
            target = dll.get_node_at(simulate_corrupt_tail_to_idx)
            if target is not None:
                dll.tail.next = target
        slow = fast = dll.head
        trace, cycle_found, step, limit = [], False, 0, dll.size * 3 + 5
        while fast is not None and fast.next is not None and step < limit:
            slow, fast, step = slow.next if slow else None, fast.next.next, step + 1
            if len(trace) < 35:
                trace.append({"step": step, "slow_id": slow.line_id if slow else None, "fast_id": fast.line_id if fast else None})
            if slow is fast:
                cycle_found = True
                break
        cycle_entry_id = None
        if cycle_found:
            entry = dll.head
            while entry is not None and slow is not None and entry is not slow:
                entry, slow = entry.next, slow.next
            cycle_entry_id = entry.line_id if entry else None
        if dll.tail is not None:
            dll.tail.next = saved_tail_next
        return {"cycle_detected": cycle_found, "cycle_entry_line_id": cycle_entry_id, "steps": step, "trace": trace}

    @staticmethod
    def merge_sorted_line_lists(lines_a: list[str], lines_b: list[str]) -> dict[str, Any]:
        """Builds two sorted singly linked lists and merges them in O(N + M)."""
        def _sorted_sll(items: list[str]) -> Optional[LineNode]:
            head: Optional[LineNode] = None
            for idx, txt in enumerate(items):
                node = LineNode(f"s-{idx}", txt)
                if head is None or txt.lower() <= head.content.lower():
                    node.next, head = head, node
                else:
                    curr = head
                    while curr.next is not None and curr.next.content.lower() < txt.lower():
                        curr = curr.next
                    node.next, curr.next = curr.next, node
            return head

        p1, p2 = _sorted_sll(lines_a), _sorted_sll(lines_b)
        dummy = LineNode("merged-head", "")
        tail, comparisons = dummy, 0
        while p1 is not None and p2 is not None:
            comparisons += 1
            if p1.content.lower() <= p2.content.lower():
                tail.next, p1 = p1, p1.next
            else:
                tail.next, p2 = p2, p2.next
            tail = tail.next
        tail.next = p1 if p1 is not None else p2
        merged_texts, curr = [], dummy.next
        while curr is not None:
            merged_texts.append(curr.content)
            curr = curr.next
        return {"merged_lines": merged_texts, "comparisons": comparisons, "count": len(merged_texts)}
