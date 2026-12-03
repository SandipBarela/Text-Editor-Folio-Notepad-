"""Member 3: Stacks, Queues, Formula Eval, PQ, DEPQ & Josephus Rotator (Unit 3)."""

from __future__ import annotations

import time
from typing import Any, Optional


class _Node:
    def __init__(self, value: Any, nxt: Optional[_Node] = None) -> None:
        self.value, self.next = value, nxt


class ArrayStack:
    """Array-backed LIFO stack with manual capacity doubling."""

    def __init__(self, initial_capacity: int = 8) -> None:
        self._cap, self._top = max(2, initial_capacity), -1
        self._buf: list[Any] = [None] * self._cap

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
        val, self._buf[self._top] = self._buf[self._top], None
        self._top -= 1
        return val

    def peek(self) -> Any:
        return None if self.is_empty() else self._buf[self._top]

    def clear(self) -> None:
        self._cap, self._top = 8, -1
        self._buf = [None] * self._cap

    def to_list_top_first(self) -> list[Any]:
        return [self._buf[i] for i in range(self._top, -1, -1)]


class LinkedStack:
    """Pointer-backed LIFO stack with O(1) push and pop."""

    def __init__(self) -> None:
        self._head: Optional[_Node] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self._head is None

    def push(self, item: Any) -> None:
        self._head = _Node(item, self._head)
        self._size += 1

    def pop(self) -> Any:
        if self._head is None:
            raise IndexError("Pop from empty LinkedStack")
        val, self._head = self._head.value, self._head.next
        self._size -= 1
        return val

    def peek(self) -> Any:
        return self._head.value if self._head is not None else None

    def clear(self) -> None:
        self._head, self._size = None, 0

    def to_list_top_first(self, limit: int = 25) -> list[Any]:
        out, curr = [], self._head
        while curr is not None and len(out) < limit:
            out.append(curr.value)
            curr = curr.next
        return out


class UndoRedoEngine:
    """Undo/Redo engine powered by LinkedStack (Undo) and ArrayStack (Redo)."""

    def __init__(self) -> None:
        self.undo_stack, self.redo_stack = LinkedStack(), ArrayStack()

    def record(self, action_type: str, payload: dict[str, Any]) -> None:
        self.undo_stack.push({"action_type": action_type, "payload": payload, "timestamp": round(time.time(), 3)})
        self.redo_stack.clear()

    def _apply(self, dll: Any, cmd: dict[str, Any], is_undo: bool) -> dict[str, Any]:
        atype, p = cmd["action_type"], cmd["payload"]
        if atype == "UPDATE_LINE":
            txt = p["old_content"] if is_undo else p["new_content"]
            dll.update_line(p["line_id"], txt, p.get("cursor_col", len(txt)))
        elif atype == "SPLIT_LINE":
            dll.merge_line_backspace(p["new_line_id"]) if is_undo else dll.split_line_enter(p["parent_line_id"], p["split_col"])
        elif atype == "MERGE_LINE":
            dll.split_line_enter(p["target_line_id"], p["join_col"]) if is_undo else dll.merge_line_backspace(p["removed_line_id"])
        elif atype == "REPLACE_ALL":
            dll.load_lines(p["before_lines"] if is_undo else p["after_lines"])
        return cmd

    def undo(self, dll: Any) -> dict[str, Any]:
        if self.undo_stack.is_empty():
            return {"applied": False, "reason": "Undo stack empty", "snapshot": self.snapshot()}
        cmd = self.undo_stack.pop()
        self._apply(dll, cmd, True)
        self.redo_stack.push(cmd)
        return {"applied": True, "action": cmd, "snapshot": self.snapshot()}

    def redo(self, dll: Any) -> dict[str, Any]:
        if self.redo_stack.is_empty():
            return {"applied": False, "reason": "Redo stack empty", "snapshot": self.snapshot()}
        cmd = self.redo_stack.pop()
        self._apply(dll, cmd, False)
        self.undo_stack.push(cmd)
        return {"applied": True, "action": cmd, "snapshot": self.snapshot()}

    def snapshot(self) -> dict[str, Any]:
        return {
            "undo_count": len(self.undo_stack), "redo_count": len(self.redo_stack),
            "undo_plates": self.undo_stack.to_list_top_first(15), "redo_plates": self.redo_stack.to_list_top_first()[:15],
        }


class DelimiterValidator:
    """Stack-based validator for brackets () {} [] and inline Markdown delimiters."""

    PAIRS = {")": "(", "]": "[", "}": "{"}
    OPENERS = {"(", "[", "{"}

    @classmethod
    def validate_lines(cls, lines: list[dict[str, Any]]) -> dict[str, Any]:
        stack, issues, trace, in_fence = ArrayStack(), [], [], False
        for line_idx, line in enumerate(lines):
            text = line.get("content", "")
            if text.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            inline_tick = False
            for col_idx, ch in enumerate(text):
                if ch == "`":
                    inline_tick = not inline_tick
                elif not inline_tick and ch in cls.OPENERS:
                    stack.push({"char": ch, "line": line_idx + 1, "col": col_idx + 1})
                    if len(trace) < 40:
                        trace.append({"op": "PUSH", "char": ch, "line": line_idx + 1, "col": col_idx + 1, "depth": len(stack)})
                elif not inline_tick and ch in cls.PAIRS:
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
        if in_fence:
            issues.append({"line": len(lines), "col": 1, "error": "Unclosed fenced code block '```'"})
        while not stack.is_empty():
            u = stack.pop()
            issues.append({"line": u["line"], "col": u["col"], "error": f"Unclosed '{u['char']}'"})
        return {"valid": not issues, "issue_count": len(issues), "issues": issues, "stack_trace": trace}


class FormulaEvaluator:
    """Infix-to-Postfix, Infix-to-Prefix & Postfix evaluation with Array/Linked stacks."""

    PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}

    @staticmethod
    def tokenize(expr: str) -> list[str]:
        cleaned = expr.strip()
        if cleaned.startswith("="):
            cleaned = cleaned[1:].strip()
        tokens, i, n = [], 0, len(cleaned)
        while i < n:
            ch = cleaned[i]
            if ch.isspace():
                i += 1
            elif ch.isdigit() or ch == "." or (ch == "-" and (not tokens or tokens[-1] in "(+-*/^")):
                j = i + 1
                while j < n and (cleaned[j].isdigit() or cleaned[j] == "."):
                    j += 1
                if ch == "-" and j == i + 1:
                    tokens.append(ch)
                    i += 1
                else:
                    tokens.append(cleaned[i:j])
                    i = j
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
    def _shunt(cls, tokens: list[str], for_prefix: bool = False) -> tuple[list[str], list[dict[str, Any]]]:
        op_stack, output, trace = ArrayStack(), [], []
        for tok in tokens:
            if cls._is_number(tok):
                output.append(tok)
            elif tok == "(":
                op_stack.push(tok)
            elif tok == ")":
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    output.append(op_stack.pop())
                if op_stack.is_empty():
                    if not for_prefix:
                        raise ValueError("Mismatched parentheses in formula")
                else:
                    op_stack.pop()
            else:
                while not op_stack.is_empty() and op_stack.peek() != "(":
                    top = op_stack.peek()
                    pt, po = cls.PRECEDENCE[top], cls.PRECEDENCE[tok]
                    pop_it = pt > po or (pt == po and (tok == "^" if for_prefix else tok != "^"))
                    if pop_it:
                        output.append(op_stack.pop())
                    else:
                        break
                op_stack.push(tok)
            if not for_prefix:
                trace.append({"token": tok, "stack": list(reversed(op_stack.to_list_top_first())), "output": list(output)})
        while not op_stack.is_empty():
            top = op_stack.pop()
            if top == "(" and not for_prefix:
                raise ValueError("Unclosed '(' in formula")
            if top != "(":
                output.append(top)
            if not for_prefix:
                trace.append({"token": "FLUSH", "stack": list(reversed(op_stack.to_list_top_first())), "output": list(output)})
        return output, trace

    @classmethod
    def infix_to_postfix(cls, tokens: list[str]) -> tuple[list[str], list[dict[str, Any]]]:
        return cls._shunt(tokens, for_prefix=False)

    @classmethod
    def infix_to_prefix(cls, tokens: list[str]) -> list[str]:
        rev = [")" if t == "(" else ("(" if t == ")" else t) for t in reversed(tokens)]
        out, _ = cls._shunt(rev, for_prefix=True)
        return list(reversed(out))

    @classmethod
    def evaluate_postfix(cls, postfix: list[str]) -> tuple[float, list[dict[str, Any]]]:
        val_stack, trace = LinkedStack(), []
        for tok in postfix:
            if cls._is_number(tok):
                val_stack.push(float(tok))
                trace.append({"token": tok, "op": "PUSH", "stack": list(reversed(val_stack.to_list_top_first()))})
            else:
                if len(val_stack) < 2:
                    raise ValueError("Insufficient operands for operator")
                b, a = val_stack.pop(), val_stack.pop()
                if tok == "/" and b == 0:
                    raise ZeroDivisionError("Division by zero in formula")
                ops = {"+": a + b, "-": a - b, "*": a * b, "/": (a / b if b != 0 else 0.0), "^": a ** b}
                if tok not in ops:
                    raise ValueError(f"Unknown operator {tok}")
                res = ops[tok]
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
        return {"input": expr, "tokens": tokens, "postfix": postfix, "prefix": prefix, "result": result, "postfix_trace": postfix_trace[:35], "eval_trace": eval_trace[:35]}


class CircularArrayQueue:
    """Fixed-slot circular ring queue using front/rear modulo arithmetic."""

    def __init__(self, capacity: int = 10) -> None:
        self.capacity = max(4, capacity)
        self._buf: list[Any] = [None] * self.capacity
        self.front, self.rear, self.count = 0, -1, 0

    def is_full(self) -> bool:
        return self.count == self.capacity

    def is_empty(self) -> bool:
        return self.count == 0

    def enqueue(self, item: Any) -> bool:
        if self.is_full():
            self.dequeue()
        self.rear = (self.rear + 1) % self.capacity
        self._buf[self.rear] = item
        self.count += 1
        return True

    def dequeue(self) -> Any:
        if self.is_empty():
            return None
        val, self._buf[self.front] = self._buf[self.front], None
        self.front = (self.front + 1) % self.capacity
        self.count -= 1
        return val

    def snapshot(self) -> dict[str, Any]:
        return {
            "capacity": self.capacity, "count": self.count, "front": self.front, "rear": self.rear,
            "slots": [{"index": i, "occupied": self._buf[i] is not None, "value": self._buf[i]} for i in range(self.capacity)],
        }


class LinkedQueue:
    """Unbounded FIFO queue backed by singly linked nodes for Auto-Save pipeline."""

    def __init__(self) -> None:
        self.front: Optional[_Node] = None
        self.rear: Optional[_Node] = None
        self.size = self.processed_count = 0

    def enqueue(self, item: Any) -> None:
        node = _Node(item)
        if self.rear is None:
            self.front = self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self.size += 1

    def dequeue(self) -> Any:
        if self.front is None:
            return None
        val, self.front = self.front.value, self.front.next
        if self.front is None:
            self.rear = None
        self.size -= 1
        self.processed_count += 1
        return val

    def snapshot(self, limit: int = 15) -> dict[str, Any]:
        items, curr = [], self.front
        while curr is not None and len(items) < limit:
            items.append(curr.value)
            curr = curr.next
        return {"pending": self.size, "processed_total": self.processed_count, "items": items}


class _SortedPQBase:
    """Shared sorted-array insertion and front-shift deletion helper."""

    def __init__(self) -> None:
        self._sorted: list[dict[str, Any]] = []

    def _insert_sorted(self, entry: dict[str, Any]) -> None:
        pos = len(self._sorted)
        self._sorted.append(entry)
        while pos > 0 and self._sorted[pos - 1]["priority"] > entry["priority"]:
            self._sorted[pos] = self._sorted[pos - 1]
            pos -= 1
        self._sorted[pos] = entry

    def _pop_front(self) -> Optional[dict[str, Any]]:
        if not self._sorted:
            return None
        val = self._sorted[0]
        for i in range(len(self._sorted) - 1):
            self._sorted[i] = self._sorted[i + 1]
        self._sorted.pop()
        return val


class TaskPriorityQueue(_SortedPQBase):
    """Explicit sorted-array Priority Queue (lower score = higher urgency)."""

    def enqueue(self, priority: int, label: str, payload: Optional[dict[str, Any]] = None) -> None:
        self._insert_sorted({"priority": priority, "label": label, "payload": payload or {}, "enqueued_at": round(time.time(), 3)})

    def dequeue_highest(self) -> Optional[dict[str, Any]]:
        return self._pop_front()

    def snapshot(self) -> dict[str, Any]:
        return {"count": len(self._sorted), "items": list(self._sorted)}


class DoubleEndedPriorityQueue(_SortedPQBase):
    """Double-Ended Priority Queue (DEPQ) supporting min and max pop."""

    def insert(self, priority: int, label: str) -> None:
        self._insert_sorted({"priority": priority, "label": label})

    def pop_min(self) -> Optional[dict[str, Any]]:
        return self._pop_front()

    def pop_max(self) -> Optional[dict[str, Any]]:
        return self._sorted.pop() if self._sorted else None

    def snapshot(self) -> dict[str, Any]:
        return {
            "count": len(self._sorted), "min_item": self._sorted[0] if self._sorted else None,
            "max_item": self._sorted[-1] if self._sorted else None, "items": list(self._sorted),
        }


class JosephusReviewRotator:
    """Solves the Josephus Problem using a Circular Linked List."""

    @staticmethod
    def simulate(participants: list[dict[str, Any]], step_k: int = 2) -> dict[str, Any]:
        if not participants:
            return {"winner": None, "elimination_order": [], "steps": [], "step_k": step_k}
        step_k = max(1, step_k)
        head = prev = _Node(participants[0])
        for user in participants[1:]:
            node = _Node(user)
            prev.next = node
            prev = node
        prev.next = head

        eliminated, steps, curr, before, remaining, rnd = [], [], head, prev, len(participants), 1
        while remaining > 1:
            for _ in range(step_k - 1):
                before, curr = curr, curr.next  # type: ignore[assignment]
            elim_user = curr.value
            eliminated.append(elim_user)
            steps.append({"round": rnd, "eliminated": elim_user.get("name", elim_user.get("email")), "remaining": remaining - 1})
            before.next = curr.next
            curr = curr.next  # type: ignore[assignment]
            remaining, rnd = remaining - 1, rnd + 1
        return {"step_k": step_k, "participant_count": len(participants), "winner": curr.value if curr else None, "elimination_order": eliminated, "steps": steps}
