"""Text menu for the triage desk. Input/output are injectable so the loop can be tested."""
from __future__ import annotations

from typing import Callable

from triage.models import InvalidPatientError, Patient
from triage.queue import EmptyQueueError, TriageQueue

MENU = """
=== Triaje de urgencias ===
1. Añadir paciente
2. Llamar al siguiente paciente
3. Ver cola actual
4. Ver estadísticas
5. Salir"""


class TriageCLI:
    def __init__(
        self,
        queue: TriageQueue | None = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.queue = queue if queue is not None else TriageQueue()
        self._input = input_fn
        self._print = output_fn
        self._actions = {
            "1": self.add_patient,
            "2": self.call_next,
            "3": self.show_queue,
            "4": self.show_stats,
        }

    def run(self) -> None:
        """Loop until the user chooses 5, or input ends (Ctrl+D / Ctrl+C)."""
        while True:
            self._print(MENU)
            try:
                choice = self._input("Elige una opción (1-5): ").strip()
            except (EOFError, KeyboardInterrupt):
                self._print("\nSaliendo del gestor de triaje.")
                return
            if choice == "5":
                self._print("Saliendo del gestor de triaje.")
                return
            action = self._actions.get(choice)
            if action is None:
                self._print("Opción no válida. Escribe un número del 1 al 5.")
                continue
            try:
                action()
            except (EOFError, KeyboardInterrupt):
                self._print("\nSaliendo del gestor de triaje.")
                return

    def add_patient(self) -> None:
        name = self._input("Nombre del paciente: ").strip()
        raw_level = self._input("Nivel de triaje (1 = crítico, 2 = urgente, 3 = estándar): ").strip()
        if not raw_level.isdigit():
            self._print("Nivel no válido: escribe 1, 2 o 3.")
            return
        try:
            patient = Patient(name=name, triage_level=int(raw_level))
        except InvalidPatientError as error:
            self._print(f"No se registró al paciente: {error}")
            return
        self.queue.enqueue(patient)
        self._print(f"Registrado: {patient.describe()}. En espera: {len(self.queue)}.")

    def call_next(self) -> None:
        try:
            patient = self.queue.dequeue()
        except EmptyQueueError:
            self._print("No hay pacientes en espera.")
            return
        self._print(f"Siguiente paciente: {patient.describe()}")

    def show_queue(self) -> None:
        patients = self.queue.list_queue()
        if not patients:
            self._print("La cola está vacía.")
            return
        for position, patient in enumerate(patients, start=1):
            self._print(f"{position:>2}. {patient.describe()}")

    def show_stats(self) -> None:
        stats = self.queue.stats()
        self._print(
            f"En espera — nivel 1 (crítico): {stats[1]} · nivel 2 (urgente): {stats[2]} · "
            f"nivel 3 (estándar): {stats[3]} · total: {sum(stats.values())}"
        )
