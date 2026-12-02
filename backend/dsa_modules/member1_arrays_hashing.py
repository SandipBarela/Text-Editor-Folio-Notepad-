"""
Member 1 Module: Arrays, Complexity, Sparse Matrix, Sorting, String Matching,
Two-Pointer Analyzers & Custom Hashing (Units 1 & 2).

All core structures are implemented explicitly without Python built-in sorting
(`list.sort`, `sorted`), `collections`, or `dict`-backed hash maps for core logic.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass
class SparseTriplet:
    """Represents a non-zero entry (row, col, val) in a Sparse Matrix."""
    row: int
    col: int
    val: int

    def to_dict(self) -> dict[str, int]:
        return {"row": self.row, "col": self.col, "val": self.val}


class CustomVector:
    """Manual dynamic array with geometric capacity doubling and memory address simulation."""

    BASE_ADDRESS = 0x1000
    WORD_BYTES = 8

    def __init__(self, initial_capacity: int = 4) -> None:
        self._capacity: int = max(1, initial_capacity)
        self._size: int = 0
        self._data: list[Any] = [None] * self._capacity
        self._resize_events: list[dict[str, int]] = []

    def __len__(self) -> int:
        return self._size

    @property
    def capacity(self) -> int:
        return self._capacity

    def _resize(self, new_capacity: int) -> None:
        old_cap = self._capacity
        new_buffer = [None] * new_capacity
        for idx in range(self._size):
            new_buffer[idx] = self._data[idx]
        self._data, self._capacity = new_buffer, new_capacity
        self._resize_events.append({"old_capacity": old_cap, "new_capacity": new_capacity, "copied": self._size})

    def _check_bounds(self, index: int, allow_end: bool = False) -> None:
        upper = self._size if allow_end else self._size - 1
        if index < 0 or index > upper:
            raise IndexError(f"Index {index} out of bounds for size {self._size}")

    def append(self, value: Any) -> None:
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        self._data[self._size] = value
        self._size += 1

    def insert(self, index: int, value: Any) -> None:
        self._check_bounds(index, allow_end=True)
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        for pos in range(self._size, index, -1):
            self._data[pos] = self._data[pos - 1]
        self._data[index] = value
        self._size += 1

    def delete(self, index: int) -> Any:
        self._check_bounds(index)
        removed = self._data[index]
        for pos in range(index, self._size - 1):
            self._data[pos] = self._data[pos + 1]
        self._data[self._size - 1] = None
        self._size -= 1
        return removed

    def get(self, index: int) -> Any:
        self._check_bounds(index)
        return self._data[index]

    def set(self, index: int, value: Any) -> None:
        self._check_bounds(index)
        self._data[index] = value

    def pop(self) -> Any:
        if self._size == 0:
            raise IndexError("Pop from empty CustomVector")
        value = self._data[self._size - 1]
        self._data[self._size - 1] = None
        self._size -= 1
        return value

    def clear(self) -> None:
        self._capacity, self._size = 4, 0
        self._data = [None] * self._capacity

    def to_list(self) -> list[Any]:
        return [self._data[i] for i in range(self._size)]

    def memory_snapshot(self, limit: int = 32) -> dict[str, Any]:
        slots = [
            {"index": i, "address": hex(self.BASE_ADDRESS + i * self.WORD_BYTES), "occupied": i < self._size, "value": self._data[i] if i < self._size else None}
            for i in range(min(self._capacity, limit))
        ]
        return {"size": self._size, "capacity": self._capacity, "load_ratio": round(self._size / self._capacity, 3), "resize_events": self._resize_events[-6:], "slots": slots}


class KMPSearcher:
    """Knuth-Morris-Pratt O(N + M) string matcher with LPS construction and document replace."""

    @staticmethod
    def build_lps(pattern: str) -> tuple[list[int], list[dict[str, Any]], int]:
        m = len(pattern)
        lps, steps = [0] * m, []
        if m == 0:
            return lps, steps, 0
        length, i, comparisons = 0, 1, 0
        while i < m:
            comparisons += 1
            if pattern[i] == pattern[length]:
                length += 1
                lps[i] = length
                steps.append({"i": i, "len": length, "match": True, "lps_snapshot": list(lps)})
                i += 1
            elif length != 0:
                steps.append({"i": i, "len": length, "match": False, "fallback_to": lps[length - 1], "lps_snapshot": list(lps)})
                length = lps[length - 1]
            else:
                lps[i] = 0
                steps.append({"i": i, "len": 0, "match": False, "fallback_to": 0, "lps_snapshot": list(lps)})
                i += 1
        return lps, steps, comparisons

    @classmethod
    def search_text(cls, text: str, pattern: str) -> dict[str, Any]:
        start = time.perf_counter()
        if not pattern:
            return {"matches": [], "lps": [], "lps_steps": [], "trace": [], "comparisons": 0, "naive_worst_case": 0, "elapsed_ms": 0.0}
        lps, lps_steps, comparisons = cls.build_lps(pattern)
        n, m = len(text), len(pattern)
        matches, trace = [], []
        i = j = 0
        while i < n:
            comparisons += 1
            matched = text[i] == pattern[j]
            if len(trace) < 60:
                trace.append({"text_idx": i, "pat_idx": j, "text_char": text[i], "pat_char": pattern[j], "matched": matched})
            if matched:
                i += 1
                j += 1
                if j == m:
                    matches.append(i - j)
                    j = lps[j - 1]
            elif j != 0:
                j = lps[j - 1]
            else:
                i += 1
        return {"matches": matches, "lps": lps, "lps_steps": lps_steps[:40], "trace": trace, "comparisons": comparisons, "naive_worst_case": n * m, "elapsed_ms": round((time.perf_counter() - start) * 1000, 4)}

    @staticmethod
    def _replace_positions(text: str, pat_len: int, replacement: str, targets: list[int]) -> str:
        vec = CustomVector(len(text) + len(replacement) * len(targets) + 4)
        cursor = 0
        for pos in targets:
            while cursor < pos:
                vec.append(text[cursor])
                cursor += 1
            for ch in replacement:
                vec.append(ch)
            cursor = pos + pat_len
        while cursor < len(text):
            vec.append(text[cursor])
            cursor += 1
        return "".join(vec.to_list())

    @classmethod
    def find_and_replace_lines(cls, lines: list[dict[str, Any]], pattern: str, replacement: Optional[str] = None, replace_all: bool = True) -> dict[str, Any]:
        start = time.perf_counter()
        lps, lps_steps, total_comps = cls.build_lps(pattern)
        results, updated_lines, total_matches, replaced_count = [], [], 0, 0
        for idx, line in enumerate(lines):
            text = line.get("content", "")
            search_res = cls.search_text(text, pattern)
            positions = search_res["matches"]
            total_comps += search_res["comparisons"]
            total_matches += len(positions)
            new_text = text
            if replacement is not None and positions:
                targets = positions if replace_all else [positions[0]]
                new_text = cls._replace_positions(text, len(pattern), replacement, targets)
                replaced_count += len(targets)
            if positions:
                results.append({"line_index": idx, "line_id": line.get("line_id"), "columns": positions})
            updated_lines.append({**line, "content": new_text})
        return {"pattern": pattern, "lps": lps, "lps_steps": lps_steps[:30], "match_count": total_matches, "replaced_count": replaced_count, "comparisons": total_comps, "elapsed_ms": round((time.perf_counter() - start) * 1000, 4), "occurrences": results, "updated_lines": updated_lines}


class TwoPointerAnalyzers:
    """Two-pointer and fast/slow pointer text analysis utilities for Unit 1 & 2."""

    @staticmethod
    def check_palindrome(text: str) -> dict[str, Any]:
        filtered = CustomVector()
        for ch in text:
            if ch.isalnum():
                filtered.append(ch.lower())
        chars = filtered.to_list()
        left, right, steps, is_palindrome = 0, len(chars) - 1, [], True
        while left < right:
            match = chars[left] == chars[right]
            if len(steps) < 40:
                steps.append({"left": left, "right": right, "left_char": chars[left], "right_char": chars[right], "match": match})
            if not match:
                return {"is_palindrome": False, "normalized_length": len(chars), "steps": steps}
            left, right = left + 1, right - 1
        return {"is_palindrome": is_palindrome, "normalized_length": len(chars), "steps": steps}

    @staticmethod
    def deduplicate_sorted_tokens(tokens: list[str]) -> dict[str, Any]:
        if not tokens:
            return {"unique_tokens": [], "removed_count": 0, "steps": []}
        sorted_tokens, _ = DocumentSorter().merge_sort(tokens, key_fn=lambda x: x.lower())
        slow, steps = 0, []
        for fast in range(1, len(sorted_tokens)):
            if sorted_tokens[fast] != sorted_tokens[slow]:
                slow += 1
                sorted_tokens[slow] = sorted_tokens[fast]
                if len(steps) < 40:
                    steps.append({"slow": slow, "fast": fast, "kept": sorted_tokens[slow]})
        unique = [sorted_tokens[i] for i in range(slow + 1)]
        return {"unique_tokens": unique, "removed_count": len(sorted_tokens) - len(unique), "steps": steps}

    @staticmethod
    def analyze_line_jumps(jump_indices: list[int]) -> dict[str, Any]:
        """Floyd fast & slow pointer cycle + midpoint check on jump array."""
        n = len(jump_indices)
        if n == 0:
            return {"has_cycle": False, "midpoint_index": None, "steps_executed": 0, "trace": []}
        slow = fast = steps = 0
        trace, has_cycle = [], False
        while steps < n * 2 + 2:
            if not (0 <= slow < n and 0 <= fast < n):
                break
            next_fast = jump_indices[fast]
            if not (0 <= next_fast < n):
                break
            slow, fast = jump_indices[slow], jump_indices[next_fast]
            steps += 1
            if len(trace) < 30:
                trace.append({"step": steps, "slow": slow, "fast": fast})
            if slow == fast:
                has_cycle = True
                break
        return {"has_cycle": has_cycle, "midpoint_index": n // 2, "steps_executed": steps, "trace": trace}


class SparseMatrixEngine:
    """Document-Term Frequency Sparse Matrix with Simple and Fast Transpose."""

    def __init__(self, rows: int, cols: int, row_labels: list[str], col_labels: list[str]) -> None:
        self.rows, self.cols = rows, cols
        self.row_labels, self.col_labels = row_labels, col_labels
        self.terms = CustomVector()

    @classmethod
    def from_documents(cls, documents: list[dict[str, Any]], max_terms: int = 18) -> "SparseMatrixEngine":
        term_index = SymbolHashTable(capacity=64, mode="chaining")
        term_list = CustomVector()
        doc_term_counts: list[CustomVector] = []
        row_labels: list[str] = []
        for doc in documents:
            row_labels.append(doc.get("title", "Untitled"))
            local_counts = SymbolHashTable(capacity=64, mode="chaining")
            for raw_word in doc.get("text", "").split():
                word = "".join(ch.lower() for ch in raw_word if ch.isalnum())
                if len(word) >= 2:
                    prev = local_counts.get(word)
                    local_counts.insert(word, (prev if prev is not None else 0) + 1)
                    if term_index.get(word) is None and len(term_list) < max_terms:
                        term_index.insert(word, len(term_list))
                        term_list.append(word)
            vec = CustomVector()
            for k, v in local_counts.entries():
                col_idx = term_index.get(k)
                if col_idx is not None:
                    vec.append((col_idx, v))
            doc_term_counts.append(vec)
        engine = cls(len(documents), len(term_list), row_labels, term_list.to_list())
        sorter = DocumentSorter()
        for r_idx, row_vec in enumerate(doc_term_counts):
            pairs = row_vec.to_list()
            sorter.quick_sort_inplace(pairs, key_fn=lambda item: item[0])
            for c_idx, freq in pairs:
                engine.terms.append(SparseTriplet(row=r_idx, col=c_idx, val=freq))
        return engine

    def simple_transpose(self) -> dict[str, Any]:
        start = time.perf_counter()
        n_terms, result, operations = len(self.terms), CustomVector(len(self.terms) + 1), 0
        for c in range(self.cols):
            for t in range(n_terms):
                operations += 1
                triplet: SparseTriplet = self.terms.get(t)
                if triplet.col == c:
                    result.append(SparseTriplet(row=triplet.col, col=triplet.row, val=triplet.val))
        return {"algorithm": "Simple Transpose O(cols * terms)", "operations": operations, "elapsed_ms": round((time.perf_counter() - start) * 1000, 4), "triplets": [t.to_dict() for t in result.to_list()]}

    def fast_transpose(self) -> dict[str, Any]:
        start = time.perf_counter()
        n_terms = len(self.terms)
        if self.cols == 0 or n_terms == 0:
            return {"algorithm": "Fast Transpose O(cols + terms)", "operations": 0, "elapsed_ms": 0.0, "row_terms": [], "starting_pos": [], "triplets": []}
        row_terms, starting_pos = [0] * self.cols, [0] * self.cols
        transposed: list[Optional[SparseTriplet]] = [None] * n_terms
        operations = 0
        for idx in range(n_terms):
            operations += 1
            row_terms[self.terms.get(idx).col] += 1
        for col_idx in range(1, self.cols):
            operations += 1
            starting_pos[col_idx] = starting_pos[col_idx - 1] + row_terms[col_idx - 1]
        pos_cursor = list(starting_pos)
        for idx in range(n_terms):
            operations += 1
            triplet: SparseTriplet = self.terms.get(idx)
            dest = pos_cursor[triplet.col]
            pos_cursor[triplet.col] += 1
            transposed[dest] = SparseTriplet(row=triplet.col, col=triplet.row, val=triplet.val)
        return {"algorithm": "Fast Transpose O(cols + terms)", "operations": operations, "elapsed_ms": round((time.perf_counter() - start) * 1000, 4), "row_terms": row_terms, "starting_pos": starting_pos, "triplets": [t.to_dict() for t in transposed if t is not None]}

    def summary(self) -> dict[str, Any]:
        total_cells, non_zero = self.rows * self.cols, len(self.terms)
        return {"rows": self.rows, "cols": self.cols, "non_zero_terms": non_zero, "sparsity_ratio": round(1.0 - (non_zero / total_cells), 4) if total_cells else 1.0, "row_labels": self.row_labels, "col_labels": self.col_labels, "triplets": [t.to_dict() for t in self.terms.to_list()], "simple_transpose": self.simple_transpose(), "fast_transpose": self.fast_transpose()}


class DocumentSorter:
    """Explicit recursive Merge Sort and Quick Sort engine with pass snapshots."""

    def merge_sort(self, items: list[Any], key_fn: Callable[[Any], Any] = lambda x: x, reverse: bool = False) -> tuple[list[Any], dict[str, Any]]:
        start = time.perf_counter()
        stats = {"comparisons": 0, "merges": 0, "max_depth": 0}
        passes: list[dict[str, Any]] = []

        def _merge(left: list[Any], right: list[Any], depth: int) -> list[Any]:
            merged, i, j = [], 0, 0
            while i < len(left) and j < len(right):
                stats["comparisons"] += 1
                l_val, r_val = key_fn(left[i]), key_fn(right[j])
                take_left = (l_val >= r_val) if reverse else (l_val <= r_val)
                merged.append(left[i] if take_left else right[j])
                i += 1 if take_left else 0
                j += 0 if take_left else 1
            for k in range(i, len(left)):
                merged.append(left[k])
            for k in range(j, len(right)):
                merged.append(right[k])
            stats["merges"] += 1
            if len(passes) < 32:
                passes.append({"depth": depth, "merged_sample": [key_fn(x) for x in merged[:10]]})
            return merged

        def _sort(arr: list[Any], depth: int) -> list[Any]:
            stats["max_depth"] = max(stats["max_depth"], depth)
            if len(arr) <= 1:
                return list(arr)
            mid = len(arr) // 2
            return _merge(_sort(arr[:mid], depth + 1), _sort(arr[mid:], depth + 1), depth)

        sorted_items = _sort(items, 1)
        return sorted_items, {"algorithm": "Merge Sort", "complexity": "O(N log N)", "elapsed_ms": round((time.perf_counter() - start) * 1000, 4), "comparisons": stats["comparisons"], "merges": stats["merges"], "max_recursion_depth": stats["max_depth"], "passes": passes}

    def quick_sort_inplace(self, items: list[Any], key_fn: Callable[[Any], Any] = lambda x: x, reverse: bool = False) -> dict[str, Any]:
        start = time.perf_counter()
        stats = {"comparisons": 0, "swaps": 0, "max_depth": 0}
        passes: list[dict[str, Any]] = []

        def _partition(low: int, high: int, depth: int) -> int:
            mid = (low + high) // 2
            items[mid], items[high] = items[high], items[mid]
            stats["swaps"] += 1
            pivot_key, i = key_fn(items[high]), low - 1
            for j in range(low, high):
                stats["comparisons"] += 1
                cur_key = key_fn(items[j])
                if (cur_key >= pivot_key) if reverse else (cur_key <= pivot_key):
                    i += 1
                    items[i], items[j] = items[j], items[i]
                    stats["swaps"] += 1
            items[i + 1], items[high] = items[high], items[i + 1]
            stats["swaps"] += 1
            if len(passes) < 32:
                passes.append({"depth": depth, "pivot": pivot_key, "pivot_index": i + 1, "range": [low, high]})
            return i + 1

        def _qsort(low: int, high: int, depth: int) -> None:
            stats["max_depth"] = max(stats["max_depth"], depth)
            if low < high:
                p = _partition(low, high, depth)
                _qsort(low, p - 1, depth + 1)
                _qsort(p + 1, high, depth + 1)

        if len(items) > 1:
            _qsort(0, len(items) - 1, 1)
        return {"algorithm": "Quick Sort", "complexity": "O(N log N) avg", "elapsed_ms": round((time.perf_counter() - start) * 1000, 4), "comparisons": stats["comparisons"], "swaps": stats["swaps"], "max_recursion_depth": stats["max_depth"], "passes": passes}


class _HashNode:
    """Linked node for Separate Chaining buckets in SymbolHashTable."""
    def __init__(self, key: str, value: Any, raw_hash: int) -> None:
        self.key, self.value, self.raw_hash = key, value, raw_hash
        self.next: Optional[_HashNode] = None


_DELETED = object()


class SymbolHashTable:
    """
    Custom polynomial rolling Hash Table supporting Separate Chaining, Linear
    Probing, and Quadratic Probing. Powers Auth lookups and spell-checking.
    """

    PRIME_BASE = 31

    def __init__(self, capacity: int = 32, mode: str = "chaining") -> None:
        if mode not in ("chaining", "linear_probing", "quadratic_probing"):
            raise ValueError(f"Unsupported hash mode: {mode}")
        self.capacity = max(8, capacity)
        self.mode = mode
        self.size = 0
        self.buckets: list[Any] = [None] * self.capacity
        self.collision_count = 0
        self.collision_log: list[dict[str, Any]] = []
        self.rehash_count = 0

    def polynomial_hash(self, key: str) -> tuple[int, int]:
        h, mod = 0, 1_000_000_007
        for ch in key:
            h = (h * self.PRIME_BASE + ord(ch)) % mod
        return h, h % self.capacity

    def load_factor(self) -> float:
        return round(self.size / self.capacity, 4)

    def _record_collision(self, key: str, primary_idx: int, resolved_idx: int, probes: int) -> None:
        self.collision_count += 1
        if len(self.collision_log) >= 50:
            self.collision_log.pop(0)
        self.collision_log.append({"key": key, "mode": self.mode, "primary_bucket": primary_idx, "resolved_bucket": resolved_idx, "probes": probes})

    def _rehash(self) -> None:
        existing = self.entries()
        self.capacity, self.size, self.rehash_count = self.capacity * 2, 0, self.rehash_count + 1
        self.buckets = [None] * self.capacity
        for k, v in existing:
            self.insert(k, v)

    def insert(self, key: str, value: Any) -> dict[str, Any]:
        if self.load_factor() >= 0.72:
            self._rehash()
        raw_hash, idx = self.polynomial_hash(key)
        if self.mode == "chaining":
            head: Optional[_HashNode] = self.buckets[idx]
            curr, probes = head, 1
            while curr is not None:
                if curr.key == key:
                    curr.value = value
                    return {"bucket": idx, "probes": probes, "collision": False}
                curr, probes = curr.next, probes + 1
            new_node = _HashNode(key, value, raw_hash)
            if head is not None:
                self._record_collision(key, idx, idx, probes)
                new_node.next = head
            self.buckets[idx] = new_node
            self.size += 1
            return {"bucket": idx, "probes": probes, "collision": head is not None}

        first_tombstone = -1
        for step in range(self.capacity):
            probe_idx = self._probe_index(idx, step)
            slot = self.buckets[probe_idx]
            if slot is None:
                target = first_tombstone if first_tombstone != -1 else probe_idx
                self.buckets[target] = (key, value, raw_hash)
                self.size += 1
                if step > 0:
                    self._record_collision(key, idx, target, step + 1)
                return {"bucket": target, "probes": step + 1, "collision": step > 0}
            if slot is _DELETED:
                first_tombstone = probe_idx if first_tombstone == -1 else first_tombstone
            elif slot[0] == key:
                self.buckets[probe_idx] = (key, value, raw_hash)
                return {"bucket": probe_idx, "probes": step + 1, "collision": step > 0}
        self._rehash()
        return self.insert(key, value)

    def _probe_index(self, base_idx: int, step: int) -> int:
        offset = step if self.mode == "linear_probing" else step * step
        return (base_idx + offset) % self.capacity

    def get(self, key: str) -> Any:
        _, idx = self.polynomial_hash(key)
        if self.mode == "chaining":
            curr: Optional[_HashNode] = self.buckets[idx]
            while curr is not None:
                if curr.key == key:
                    return curr.value
                curr = curr.next
            return None
        for step in range(self.capacity):
            slot = self.buckets[self._probe_index(idx, step)]
            if slot is None:
                return None
            if slot is not _DELETED and slot[0] == key:
                return slot[1]
        return None

    def delete(self, key: str) -> bool:
        _, idx = self.polynomial_hash(key)
        if self.mode == "chaining":
            curr, prev = self.buckets[idx], None
            while curr is not None:
                if curr.key == key:
                    if prev is None:
                        self.buckets[idx] = curr.next
                    else:
                        prev.next = curr.next
                    self.size -= 1
                    return True
                prev, curr = curr, curr.next
            return False
        for step in range(self.capacity):
            probe_idx = self._probe_index(idx, step)
            slot = self.buckets[probe_idx]
            if slot is None:
                return False
            if slot is not _DELETED and slot[0] == key:
                self.buckets[probe_idx] = _DELETED
                self.size -= 1
                return True
        return False

    def entries(self) -> list[tuple[str, Any]]:
        collected: list[tuple[str, Any]] = []
        for bucket in self.buckets:
            if self.mode == "chaining":
                curr = bucket
                while curr is not None:
                    collected.append((curr.key, curr.value))
                    curr = curr.next
            elif bucket is not None and bucket is not _DELETED:
                collected.append((bucket[0], bucket[1]))
        return collected

    def inspector_snapshot(self, max_buckets: int = 24) -> dict[str, Any]:
        bucket_views: list[dict[str, Any]] = []
        for idx in range(min(self.capacity, max_buckets)):
            if self.mode == "chaining":
                chain_items, curr = [], self.buckets[idx]
                while curr is not None:
                    chain_items.append({"key": curr.key, "raw_hash": curr.raw_hash})
                    curr = curr.next
                bucket_views.append({"bucket": idx, "count": len(chain_items), "items": chain_items})
            else:
                slot = self.buckets[idx]
                state = "empty" if slot is None else ("tombstone" if slot is _DELETED else "occupied")
                items = [{"key": slot[0], "raw_hash": slot[2]}] if state == "occupied" else []
                bucket_views.append({"bucket": idx, "state": state, "items": items})
        return {"mode": self.mode, "size": self.size, "capacity": self.capacity, "load_factor": self.load_factor(), "collision_count": self.collision_count, "rehash_count": self.rehash_count, "recent_collisions": self.collision_log[-10:], "buckets": bucket_views}

    def suggest_spelling(self, word: str, max_suggestions: int = 4) -> list[str]:
        lower = word.lower()
        if self.get(lower) is not None:
            return []
        candidates, seen = [], SymbolHashTable(capacity=32, mode="chaining")

        def _try_add(cand: str) -> None:
            if cand and self.get(cand) is not None and seen.get(cand) is None:
                seen.insert(cand, True)
                candidates.append(cand)

        for i in range(len(lower)):
            _try_add(lower[:i] + lower[i + 1:])
            for ch in "abcdefghijklmnopqrstuvwxyz":
                _try_add(lower[:i] + ch + lower[i + 1:])
                if len(candidates) >= max_suggestions:
                    return candidates
        return candidates[:max_suggestions]
