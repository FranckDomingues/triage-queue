# Triage Queue — Gestor de Cola de Prioridad
- **Qué pedía el reto:** una cola de triaje en CLI (solo stdlib): nivel 1 antes que 2 antes que 3, FIFO dentro
  de cada nivel, cinco operaciones (`enqueue`, `dequeue`, `peek`, `list_queue`, `stats`), casos límite y
  una nota de diseño que cubra la estructura de datos y la concurrencia.
- **Qué se hizo y decisiones clave:**
  - `triage/queue.py`: tres `deque` (una por nivel) y un `threading.Lock`; todas las operaciones son O(1)
    salvo `list_queue` (O(n)).
  - `triage/models.py`: `Patient` es una dataclass `frozen` que valida el nombre y el nivel (rechaza `True`,
    `"1"`, 0, 4…).
  - `triage/cli.py`: `TriageCLI` recibe `input_fn`/`output_fn` por inyección, así se prueba sin terminal.
  - `DESIGN.md`: por qué no una `deque` única, ni una lista ordenada, ni `heapq`, y el orden de mutación
    bajo concurrencia.
- **Conceptos clave:**
  - *Cola de prioridad con prioridades discretas:* con pocas prioridades fijas, una cola por prioridad gana a un
    heap (`TriageQueue._first_non_empty`).
  - *Estabilidad FIFO:* `heapq` necesitaría `(nivel, secuencia)`; con las `deque` el orden se conserva solo.
  - *Check-then-act:* `dequeue` comprueba y extrae dentro del mismo lock; un "peek y luego pop" en dos pasos
    permitiría el doble procesamiento.
  - *`bool` es subclase de `int`:* `Patient(..., triage_level=True)` se colaría como nivel 1 si no se rechaza
    expresamente.
- **Comandos que conviene recordar:** `python3 -m unittest discover -s tests -t . -v` ·
  `printf '1\nAna\n1\n5\n' | python3 triage_queue.py` (sesión guionizada)
- **Errores que aparecieron y cómo se resolvieron:**
  - La hora de llegada salía en UTC → `astimezone()` al mostrarla.
  - La validación comprobaba `bool` después de convertir → se rechaza antes de convertir.
- **Dónde aplicarlo en el futuro:** colas de tickets de soporte por severidad, jobs por prioridad, webhooks con
  reintentos; en un sistema distribuido, lo mismo con `SELECT … FOR UPDATE SKIP LOCKED` o Redis.
- **Criterios oficiales y evidencia:**

| Criterio | Evidencia |
|---|---|
| Prioridad 1 > 2 > 3 | `test_level_1_before_2_before_3_regardless_of_arrival`, `test_critical_arriving_later_goes_ahead_of_waiting_2_and_3`; sesión: Lucía (1) → Pedro (2) → Marta (3) |
| FIFO dentro del mismo nivel | `test_fifo_within_same_level`, `test_mixed_sequence_keeps_fifo_inside_each_level` |
| Cinco operaciones | `OperationTests` (peek no extrae, list_queue es una foto, stats por nivel) |
| Casos límite (vacía, duplicados) | `test_empty_queue_errors_are_descriptive_and_recoverable`, `test_empty_queue_actions_are_graceful` |
| Clases con responsabilidades claras | `models.py` / `queue.py` / `cli.py`; `main()` solo crea `TriageCLI` |
| Nota de diseño: estructura | `DESIGN.md` § Estructura interna |
| Nota de diseño: concurrencia | `DESIGN.md` § Concurrencia + `ConcurrencyTests` |
| CLI robusta ante entradas inválidas | `test_invalid_inputs_do_not_crash`, `test_end_of_input_exits_cleanly`; `docs/evidence/cli-session.txt` |
