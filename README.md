# triage-queue

Gestor de la cola de triaje de urgencias en terminal: **nivel 1 (crítico) antes que 2 (urgente) antes que 3
(estándar)** y, dentro de cada nivel, **orden de llegada (FIFO)**. Solo biblioteca estándar de Python 3.10+.

## Uso

```bash
python3 triage_queue.py
```

Menú: 1 añadir paciente (nombre + nivel) · 2 llamar al siguiente · 3 ver cola · 4 estadísticas · 5 salir.
Las entradas inválidas (opción, nombre vacío, nivel fuera de 1–3) se avisan sin romper el bucle; Ctrl+D o
Ctrl+C salen limpiamente.

## Como librería

```python
from triage.models import Patient
from triage.queue import EmptyQueueError, TriageQueue

queue = TriageQueue()
queue.enqueue(Patient("Marta", 3))
queue.enqueue(Patient("Lucía", 1))
queue.peek().name        # 'Lucía'
queue.list_queue()       # [Lucía, Marta] en orden de atención
queue.stats()            # {1: 1, 2: 0, 3: 1}
queue.dequeue().name     # 'Lucía'
# Con la cola vacía, dequeue()/peek() lanzan EmptyQueueError con un mensaje descriptivo.
```

## Estructura

| Archivo | Responsabilidad |
|---|---|
| `triage/models.py` | `Patient` (dataclass inmutable, validada) y `TriageLevel` |
| `triage/queue.py` | `TriageQueue`: las cinco operaciones, thread-safe; `EmptyQueueError` |
| `triage/cli.py` | `TriageCLI`: menú en bucle, entrada y salida inyectables (testeable) |
| `triage_queue.py` | Punto de entrada |
| `DESIGN.md` | Elección de la estructura de datos y escenario concurrente |

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

16 tests: orden por nivel, FIFO, las cinco operaciones, cola vacía, validación, CLI con entradas inválidas y
concurrencia (8 workers + 1 productor, ningún paciente perdido ni duplicado). Evidencia en `docs/evidence/`.
