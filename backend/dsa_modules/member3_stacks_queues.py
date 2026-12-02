"""
Member 3 Module: Stacks, Queues, Expression Evaluation, Priority Queues,
DEPQ & Josephus Review Rotator (Unit 3).

Explicit ArrayStack, LinkedStack, CircularArrayQueue, LinkedQueue, Priority
Queues, and Circular Josephus simulator without `collections.deque` or `heapq`.
"""

from __future__ import annotations

import time
from typing import Any, Optional


class _StackNode:
    """Singly linked node used by LinkedStack."""
    def __init__(self, value: Any, nxt: Optional[_StackNode] = None) -> None:
        self.value = value
        self.next = nxt


class ArrayStack:
    """Array-backed LIFO stack with manual capacity doubling."""

    def __init__(self, initial_capacity: int = 8) -> None:
        self._cap = max(2, initial_capacity)
        self._buf: list[Any] = [None] * self._cap
        self._top = -1

    def __len__(self) -> int:
        return self._top + 1

    def is_empty(self) -> bool:
        return self._top == -1

    def _grow(self) -> None:
        new_cap = self._cap * 2
        new_buf = [None] * new_cap
        for i in range(self._top + 1):
            new_buf[i] = self._buf[i]
        self._buf, self._cap = new_buf, new_cap

    def push(self, item: Any) -> None:
        if self._top + 1 == self._cap:
            self._grow()
        self._top += 1
        self._buf[self._top] = item

    def pop(self) -> Any:
        if self.is_empty():
            raise IndexError("Pop from empty ArrayStack")
        val = self._buf[self._top]
        self._buf[self._top] = None
        self._top -= 1
        return val

    def peek(self) -> Any:
        if self.is_empty():
            return None
        return self._buf[self._top]

    def clear(self) -> None:
        self._cap, self._top = 8, -1
        self._buf = [None] * self._cap

    def to_list_top_first(self) -> list[Any]:
        return [self._buf[i] for i in range(self._top, -1, -1)]


class LinkedStack:
    """Pointer-backed LIFO stack with O(1) push and pop."""

    def __init__(self) -> None:
        self._head: Optional[_StackNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self._head is None

    def push(self, item: Any) -> None:
        self._head = _StackNode(item, self._head)
        self._size += 1

    def pop(self) -> Any:
        if self._head is None:
            raise IndexError("Pop from empty LinkedStack")
        val = self._head.value
        self._head = self._head.next
        self._size -= 1
        return val

    def peek(self) -> Any:
        return self._head.value if self._head is not None else None

    def clear(self) -> None:
        self._head, self._size = None, 0

    def to_list_top_first(self, limit: int = 25) -> list[Any]:
        out, curr, count = [], self._head, 0
        while curr is not None and count < limit:
            out.append(curr.value)
            curr, count = curr.next, count + 1
        return out


class UndoRedoEngine:
    """
    Command-pattern Undo/Redo engine powered by LinkedStack (Undo) and
    ArrayStack (Redo) supporting line edits, splits, merges, and KMP replaces.
    """

    def __init__(self) -> None:
        self.undo_stack = LinkedStack()
        self.redo_stack = ArrayStack()

    def record(self, action_type: str, payload: dict[str, Any]) -> None:
        self.undo_stack.push({"action_type": action_type, "payload": payload, "timestamp": round(time.time(), 3)})
        self.redo_stack.clear()

    def _apply(self, dll: Any, cmd: dict[str, Any], is_undo: bool) -> dict[str, Any]:
        atype, p = cmd["action_type"], cmd["payload"]
        if atype == "UPDATE_LINE":
            target_text = p["old_content"] if is_undo else p["new_content"]
            dll.update_line(p["line_id"], target_text, p.get("cursor_col", len(target_text)))
        elif atype == "SPLIT_LINE":
            if is_undo:
                dll.merge_line_backspace(p["new_line_id"])
            else:
                dll.split_line_enter(p["parent_line_id"], p["split_col"])
        elif atype == "MERGE_LINE":
            if is_undo:
                dll.split_line_enter(p["target_line_id"], p["join_col"])
            else:
                dll.merge_line_backspace(p["removed_line_id"])
        elif atype == "REPLACE_ALL":
            snapshot_lines = p["before_lines"] if is_undo else p["after_lines"]
            dll.load_lines(snapshot_lines)
        return cmd

    def undo(self, dll: Any) -> dict[str, Any]:
        if self.undo_stack.is_empty():
            return {"applied": False, "reason": "Undo stack empty", "snapshot": self.snapshot()}
        cmd = self.undo_stack.pop()
        self._apply(dll, cmd, is_undo=True)
        self.redo_stack.push(cmd)
        return {"applied": True, "action": cmd, "snapshot": self.snapshot()}

    def redo(self, dll: Any) -> dict[str, Any]:
        if self.redo_stack.is_empty():
            return {"applied": False, "reason": "Redo stack empty", "snapshot": self.snapshot()}
        cmd = self.redo_stack.pop()
        self._apply(dll, cmd, is_undo=False)
        self.undo_stack.push(cmd)
        return {"applied": True, "action": cmd, "snapshot": self.snapshot()}

    def snapshot(self) -> dict[str, Any]:
        return {
            "undo_count": len(self.undo_stack),
            "redo_count": len(self.redo_stack),
            "undo_plates": self.undo_stack.to_list_top_first(15),
            "redo_plates": self.redo_stack.to_list_top_first()[:15],
        }


class DelimiterValidator:
    """Stack-based validator for brackets () {} [] and inline Markdown delimiters."""

    PAIRS = {")": "(", "]": "[", "}": "{"}
    OPENERS = {"(", "[", "{"}

    @classmethod
    def validate_lines(cls, lines: list[dict[str, Any]]) -> dict[str, Any]:
        stack = ArrayStack()
        issues: list[dict[str, Any]] = []
        trace: list[dict[str, Any]] = []
        in_code_fence = False
        for line_idx, line in enumerate(lines):
            text = line.get("content", "")
            if text.strip().startswith("```"):
                in_code_fence = not in_code_fence
                continue
            if in_code_fence:
                continue
            inline_tick = False
            for col_idx, ch in enumerate(text):
                if ch == "`":
                    inline_tick = not inline_tick
                    continue
                if inline_tick:
                    continue
                if ch in cls.OPENERS:
                    stack.push({"char": ch, "line": line_idx + 1, "col": col_idx + 1})
                    if len(trace) < 40:
                        trace.append({"op": "PUSH", "char": ch, "line": line_idx + 1, "col": col_idx + 1, "depth": len(stack)})
                elif ch in cls.PAIRS:
                    expected = cls.PAIRS[ch]
                    if stack.is_empty():
                        issues.append({"line": line_idx + 1, "col": col_idx + 1, "error": f"Unexpected closing '{ch}'"})
                    else:
                        top = stack.pop()
                        if len(trace) < 40:
                            trace.append({"op": "POP", "char": ch, "matched": top["char"] == expected, "line": line_idx + 1, "col": col_idx + 1, "depth": len(stack)})
                        if top["char"] != expected:
                            issues.append({"line": line_idx + 1, "col": col_idx + 1, "error": f"Mismatched '{ch}', expected closing for '{top['char']}' from line {top['line']}"})
            if inline_tick:
                issues.append({"line": line_idx + 1, "col": len(text), "error": "Unclosed inline backtick '`'"})
        if in_code_fence:
            issues.append({"line": len(lines), "col": 1, "error": "Unclosed fenced code block '```'"})
        while not stack.is_empty():
            unclosed = stack.pop()
            issues.append({"line": unclosed["line"], "col": unclosed["col"], "error": f"Unclosed '{unclosed['char']}'"})
        return {"valid": len(issues) == 0, "issue_count": len(issues), "issues": issues, "stack_trace": trace}


class FormulaEvaluator:
    """
    Infix-to-Postfix, Infix-to-Prefix, and Postfix evaluation engine using explicit
    ArrayStack and LinkedStack with full step-by-step stack traces.
    """

    PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}

    @staticmethod
    def tokenize(expr: str) -> list[str]:
        cleaned = expr.strip()
        if cleaned.startswith("="):
            cleaned = cleaned[1:].strip()
        tokens: list[str] = []
        i, n = 0, len(cleaned)
        while i < n:
            ch = cleaned[i]
            if ch.isspace():
                i += 1
                continue
            if ch.isdigit() or ch == ".":
                j = i
                while j < n and (cleaned[j].isdigit() or cleaned[j] == "."):
                    j += 1
                tokens.append(cleaned[i:j])
                i = j
            elif ch == "-" and (not tokens or tokens[-1] in ("(", "+", "-", "*", "/", "^")):
                j = i + 1
                while j < n and (cleaned[j].isdigit() or cleaned[j] == "."):
                    j += 1
                if j > i + 1:
                    tokens.append(cleaned[i:j])
                    i = j
                else:
                    tokens.append(ch)
                    i += 1
            elif ch in "+-*/^()":
                tokens.append(ch)
                i += 1
            else:
                raise ValueError(f"Unsupported character '{ch}' in formula")
        return tokens

    @classmethod
    def _is_number(cls, tok: str) -> bool:
        try:
            float(tok)
            return True
        except ValueError:
            return False

    @classmethod
    def infix_to_postfix(cls, tokens: list[str]) -> tuple[list[str], list[dict[str, Any]]]:
        op_stack = ArrayStack()
        output: list[str] = []
        trace: list[dict[str, Any]] = []
        for tok in tokens:
            if cls._is_number(tok):
                output.append(tok)
            elif tok == "(":
                op_stack.push(tok)
            elif tok == ")":
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    output.append(op_stack.pop())
                if op_stack.is_empty():
                    raise ValueError("Mismatched parentheses in formula")
                op_stack.pop()
            else:
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    top = op_stack.peek()
                    higher = cls.PRECEDENCE[top] > cls.PRECEDENCE[tok]
                    equal_left = cls.PRECEDENCE[top] == cls.PRECEDENCE[tok] and tok != "^"
                    if higher or equal_left:
                        output.append(op_stack.pop())
                    else:
                        break
                op_stack.push(tok)
            trace.append({"token": tok, "stack": list(reversed(op_stack.to_list_top_first())), "output": list(output)})
        while not op_stack.is_empty():
            top = op_stack.pop()
            if top == "(":
                raise ValueError("Unclosed '(' in formula")
            output.append(top)
            trace.append({"token": "FLUSH", "stack": list(reversed(op_stack.to_list_top_first())), "output": list(output)})
        return output, trace

    @classmethod
    def infix_to_prefix(cls, tokens: list[str]) -> list[str]:
        rev: list[str] = []
        for idx in range(len(tokens) - 1, -1, -1):
            t = tokens[idx]
            rev.append(")" if t == "(" else ("(" if t == ")" else t))
        op_stack = ArrayStack()
        out: list[str] = []
        for tok in rev:
            if cls._is_number(tok):
                out.append(tok)
            elif tok == "(":
                op_stack.push(tok)
            elif tok == ")":
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    out.append(op_stack.pop())
                if not op_stack.is_empty():
                    op_stack.pop()
            else:
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    top = op_stack.peek()
                    if cls.PRECEDENCE[top] > cls.PRECEDENCE[tok] or (cls.PRECEDENCE[top] == cls.PRECEDENCE[tok] and tok == "^"):
                        out.append(op_stack.pop())
                    else:
                        break
                op_stack.push(tok)
        while not op_stack.is_empty():
            out.append(op_stack.pop())
        return [out[i] for i in range(len(out) - 1, -1, -1)]

    @classmethod
    def evaluate_postfix(cls, postfix: list[str]) -> tuple[float, list[dict[str, Any]]]:
        val_stack = LinkedStack()
        trace: list[dict[str, Any]] = []
        for tok in postfix:
            if cls._is_number(tok):
                val_stack.push(float(tok))
                trace.append({"token": tok, "op": "PUSH", "stack": list(reversed(val_stack.to_list_top_first()))})
            else:
                if len(val_stack) < 2:
                    raise ValueError("Insufficient operands for operator")
                b = val_stack.pop()
                a = val_stack.pop()
                if tok == "+":
                    res = a + b
                elif tok == "-":
                    res = a - b
                elif tok == "*":
                    res = a * b
                elif tok == "/":
                    if b == 0:
                        raise ZeroDivisionError("Division by zero in formula")
                    res = a / b
                elif tok == "^":
                    res = a ** b
                else:
                    raise ValueError(f"Unknown operator {tok}")
                val_stack.push(res)
                trace.append({"token": tok, "op": f"{a} {tok} {b} = {round(res, 4)}", "stack": list(reversed(val_stack.to_list_top_first()))})
        if len(val_stack) != 1:
            raise ValueError("Malformed expression")
        final_val = val_stack.pop()
        return (int(final_val) if final_val == int(final_val) else round(final_val, 6)), trace

    @classmethod
    def evaluate_expression(cls, expr: str) -> dict[str, Any]:
        tokens = cls.tokenize(expr)
        postfix, postfix_trace = cls.infix_to_postfix(tokens)
        prefix = cls.infix_to_prefix(tokens)
        result, eval_trace = cls.evaluate_postfix(postfix)
        return {
            "input": expr,
            "tokens": tokens,
            "postfix": postfix,
            "prefix": prefix,
            "result": result,
            "postfix_trace": postfix_trace[:35],
            "eval_trace": eval_trace[:35],
        }


class CircularArrayQueue:
    """Fixed-slot circular ring queue using front/rear modulo arithmetic."""

    def __init__(self, capacity: int = 10) -> None:
        self.capacity = max(4, capacity)
        self._buf: list[Any] = [None] * self.capacity
        self.front = 0
        self.rear = -1
        self.count = 0

    def is_full(self) -> bool:
        return self.count == self.capacity

    def is_empty(self) -> bool:
        return self.count == 0

    def enqueue(self, item: Any) -> bool:
        if self.is_full():
            # Overwrite oldest entry cleanly if ring buffer reaches cap
            self.dequeue()
        self.rear = (self.rear + 1) % self.capacity
        self._buf[self.rear] = item
        self.count += 1
        return True

    def dequeue(self) -> Any:
        if self.is_empty():
            return None
        val = self._buf[self.front]
        self._buf[self.front] = None
        self.front = (self.front + 1) % self.capacity
        self.count -= 1
        return val

    def snapshot(self) -> dict[str, Any]:
        return {
            "capacity": self.capacity,
            "count": self.count,
            "front": self.front,
            "rear": self.rear,
            "slots": [{"index": i, "occupied": self._buf[i] is not None, "value": self._buf[i]} for i in range(self.capacity)],
        }


class _QueueNode:
    """Singly linked node used by LinkedQueue."""
    def __init__(self, value: Any) -> None:
        self.value = value
        self.next: Optional[_QueueNode] = None


class LinkedQueue:
    """Unbounded FIFO queue backed by singly linked nodes for Auto-Save pipeline."""

    def __init__(self) -> None:
        self.front: Optional[_QueueNode] = None
        self.rear: Optional[_QueueNode] = None
        self.size = 0
        self.processed_count = 0

    def enqueue(self, item: Any) -> None:
        node = _QueueNode(item)
        if self.rear is None:
            self.front = self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self.size += 1

    def dequeue(self) -> Any:
        if self.front is None:
            return None
        val = self.front.value
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self.size -= 1
        self.processed_count += 1
        return val

    def snapshot(self, limit: int = 15) -> dict[str, Any]:
        items, curr, c = [], self.front, 0
        while curr is not None and c < limit:
            items.append(curr.value)
            curr, c = curr.next, c + 1
        return {"pending": self.size, "processed_total": self.processed_count, "items": items}


class TaskPriorityQueue:
    """Explicit sorted-array Priority Queue (lower score = higher urgency)."""

    def __init__(self) -> None:
        self._items: list[dict[str, Any]] = []

    def enqueue(self, priority: int, label: str, payload: Optional[dict[str, Any]] = None) -> None:
        entry = {"priority": priority, "label": label, "payload": payload or {}, "enqueued_at": round(time.time(), 3)}
        pos = len(self._items)
        self._items.append(entry)
        while pos > 0 and self._items[pos - 1]["priority"] > entry["priority"]:
            self._items[pos] = self._items[pos - 1]
            pos -= 1
        self._items[pos] = entry

    def dequeue_highest(self) -> Optional[dict[str, Any]]:
        if not self._items:
            return None
        top = self._items[0]
        for i in range(len(self._items) - 1):
            self._items[i] = self._items[i + 1]
        self._items.pop()
        return top

    def snapshot(self) -> dict[str, Any]:
        return {"count": len(self._items), "items": list(self._items)}


class DoubleEndedPriorityQueue:
    """
    Double-Ended Priority Queue (DEPQ) supporting O(1) peek/pop for both
    highest-urgency (min priority number) and lowest-urgency (max priority number).
    """

    def __init__(self) -> None:
        self._sorted: list[dict[str, Any]] = []

    def insert(self, priority: int, label: str) -> None:
        entry = {"priority": priority, "label": label}
        pos = len(self._sorted)
        self._sorted.append(entry)
        while pos > 0 and self._sorted[pos - 1]["priority"] > priority:
            self._sorted[pos] = self._sorted[pos - 1]
            pos -= 1
        self._sorted[pos] = entry

    def pop_min(self) -> Optional[dict[str, Any]]:
        if not self._sorted:
            return None
        val = self._sorted[0]
        for i in range(len(self._sorted) - 1):
            self._sorted[i] = self._sorted[i + 1]
        self._sorted.pop()
        return val

    def pop_max(self) -> Optional[dict[str, Any]]:
        return self._sorted.pop() if self._sorted else None

    def snapshot(self) -> dict[str, Any]:
        return {
            "count": len(self._sorted),
            "min_item": self._sorted[0] if self._sorted else None,
            "max_item": self._sorted[-1] if self._sorted else None,
            "items": list(self._sorted),
        }


class _ReviewerNode:
    """Circular node used in JosephusReviewRotator."""
    def __init__(self, user: dict[str, Any]) -> None:
        self.user = user
        self.next: Optional[_ReviewerNode] = None


class JosephusReviewRotator:
    """
    Solves the Josephus Problem using an explicit Circular Linked List to rotate
    collaborative document review / version-pruning responsibility across users.
    """

    @staticmethod
    def simulate(participants: list[dict[str, Any]], step_k: int = 2) -> dict[str, Any]:
        if not participants:
            return {"winner": None, "elimination_order": [], "steps": [], "step_k": step_k}
        if step_k < 1:
            step_k = 1
        head = _ReviewerNode(participants[0])
        prev = head
        for user in participants[1:]:
            node = _ReviewerNode(user)
            prev.next = node
            prev = node
        prev.next = head

        eliminated: list[dict[str, Any]] = []
        steps: list[dict[str, Any]] = []
        curr, before = head, prev
        remaining = len(participants)
        round_num = 1
        while remaining > 1:
            for _ in range(step_k - 1):
                before = curr
                curr = curr.next  # type: ignore[assignment]
            eliminated_user = curr.user
            eliminated.append(eliminated_user)
            steps.append({
                "round": round_num,
                "eliminated": eliminated_user.get("name", eliminated_user.get("email")),
                "remaining": remaining - 1,
            })
            before.next = curr.next
            curr = curr.next  # type: ignore[assignment]
            remaining -= 1
            round_num += 1
        winner = curr.user if curr else None
        return {"step_k": step_k, "participant_count": len(participants), "winner": winner, "elimination_order": eliminated, "steps": steps}
