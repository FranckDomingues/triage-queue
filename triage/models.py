"""Domain model: a patient waiting in the emergency triage queue."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum


class TriageLevel(IntEnum):
    """Lower value = higher priority."""

    CRITICAL = 1
    URGENT = 2
    STANDARD = 3

    @property
    def label(self) -> str:
        return {1: "crítico", 2: "urgente", 3: "estándar"}[self.value]


class InvalidPatientError(ValueError):
    """Raised when patient data does not meet the triage specification."""


@dataclass(frozen=True)
class Patient:
    """A patient as registered at the triage desk.

    `arrived_at` is captured when the patient is registered (UTC) unless given explicitly.
    The dataclass is frozen: once triaged, a record is not mutated while it waits in the queue.
    """

    name: str
    triage_level: TriageLevel
    arrived_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        name = self.name.strip() if isinstance(self.name, str) else ""
        if not name:
            raise InvalidPatientError("El nombre del paciente es obligatorio.")
        level_error = "El nivel de triaje debe ser 1 (crítico), 2 (urgente) o 3 (estándar)."
        if isinstance(self.triage_level, bool) or not isinstance(self.triage_level, int):
            raise InvalidPatientError(level_error)
        try:
            level = TriageLevel(self.triage_level)
        except ValueError:
            raise InvalidPatientError(level_error) from None
        if not isinstance(self.arrived_at, datetime):
            raise InvalidPatientError("arrived_at debe ser un datetime.")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "triage_level", level)

    def describe(self) -> str:
        return f"{self.name} (nivel {int(self.triage_level)} · {self.triage_level.label}, llegada {self.arrived_at.astimezone():%H:%M:%S})"
