"""Priority queue for emergency triage: level 1 before 2 before 3, FIFO within a level.

Internal structure: one `collections.deque` per triage level (see DESIGN.md). All public operations
take the same lock, so concurrent workers can enqueue and dequeue without losing or duplicating
patients.
"""
from __future__ import annotations

import threading
from collections import deque

from triage.models import Patient, TriageLevel


class EmptyQueueError(LookupError):
    """Raised by dequeue()/peek() when nobody is waiting."""

    def __init__(self, operation: str) -> None:
        super().__init__(f"No hay pacientes en espera: no se puede ejecutar {operation}().")
        self.operation = operation


class TriageQueue:
    def __init__(self) -> None:
        # Ordered by priority: iterating TriageLevel yields CRITICAL, URGENT, STANDARD.
        self._levels: dict[TriageLevel, deque[Patient]] = {level: deque() for level in TriageLevel}
        self._lock = threading.Lock()

    def enqueue(self, patient: Patient) -> None:
        """Add a patient behind everyone of the same level (O(1))."""
        if not isinstance(patient, Patient):
            raise TypeError("enqueue() espera un Patient.")
        with self._lock:
            self._levels[patient.triage_level].append(patient)

    def dequeue(self) -> Patient:
        """Remove and return the next patient to be seen (O(1)).

        Check and removal happen under one lock acquisition, so two workers can never take the
        same patient, and a critical patient enqueued concurrently is either seen by this call or
        waits at the head of level 1 for the next one.
        """
        with self._lock:
            queue = self._first_non_empty()
            if queue is None:
                raise EmptyQueueError("dequeue")
            return queue.popleft()

    def peek(self) -> Patient:
        """Return the next patient without removing them."""
        with self._lock:
            queue = self._first_non_empty()
            if queue is None:
                raise EmptyQueueError("peek")
            return queue[0]

    def list_queue(self) -> list[Patient]:
        """Everyone waiting, in the order they will be seen (a snapshot copy)."""
        with self._lock:
            return [patient for level in TriageLevel for patient in self._levels[level]]

    def stats(self) -> dict[int, int]:
        """Number of waiting patients per triage level, e.g. {1: 0, 2: 3, 3: 1}."""
        with self._lock:
            return {int(level): len(self._levels[level]) for level in TriageLevel}

    def __len__(self) -> int:
        with self._lock:
            return sum(len(queue) for queue in self._levels.values())

    def is_empty(self) -> bool:
        return len(self) == 0

    def _first_non_empty(self) -> deque[Patient] | None:
        # Caller must hold the lock. At most 3 checks: constant time.
        for level in TriageLevel:
            if self._levels[level]:
                return self._levels[level]
        return None
