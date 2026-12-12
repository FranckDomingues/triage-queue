# Notas de diseño — triage-queue

## Estructura interna: tres `deque`, una por nivel de triaje

`TriageQueue` guarda un `collections.deque` por nivel (`{1: deque, 2: deque, 3: deque}`).

- **Por qué:** los niveles son un conjunto pequeño y fijo (3), así que la prioridad se resuelve eligiendo la
  primera `deque` no vacía (como mucho 3 comprobaciones). `enqueue` es un `append` y `dequeue` un `popleft`:
  **O(1)** los dos, sin reordenar nada al insertar. El FIFO dentro de un nivel lo garantiza la propia `deque`,
  y `stats()` es `len()` de cada cola, también O(1).
- **Alternativas descartadas:**
  - *Una sola `deque`:* insertar un crítico delante de los de nivel 2 y 3 exige recorrerla: O(n) por inserción.
  - *Lista ordenada (`bisect.insort`):* la búsqueda es O(log n), pero insertar en medio de una lista desplaza
    elementos: O(n).
  - *`heapq` con `(nivel, secuencia, paciente)`:* O(log n) por operación y además necesita un contador de
    secuencia para desempatar el FIFO. `list_queue()` obligaría a ordenar una copia (O(n log n)). Sería la
    opción correcta con niveles abiertos o prioridades continuas; con 3 niveles fijos, las tres colas son más
    simples y más rápidas.
- El orden de llegada es el orden de `enqueue`. El mostrador registra (`arrived_at`) y encola en el mismo
  momento, así que coinciden.

## Concurrencia: un worker desencola mientras otro encola un crítico

Riesgos: que dos workers llamen al mismo paciente (doble procesamiento) o que un paciente se pierda.

1. **Una sola sección crítica por operación.** Todas las operaciones públicas toman el mismo
   `threading.Lock`. `dequeue()` **comprueba y extrae dentro del mismo bloqueo**: busca la primera cola no
   vacía y hace `popleft()` sin soltar el lock. Nunca se hace "peek y luego pop" en dos pasos, porque entre
   ambos otro worker podría llevarse el mismo paciente.
2. **Orden de mutación:** primero se **saca** al paciente de la cola (estado compartido) y solo después,
   fuera del lock, el worker lo atiende. Si la extracción no ocurre, nadie lo atiende. Si ocurre, solo la ve
   un worker, porque el `popleft` es atómico bajo el lock.
3. **El crítico concurrente:** `enqueue` y `dequeue` se serializan. O el `append` del crítico ocurre antes
   (y ese mismo `dequeue` lo devuelve, porque mira el nivel 1 primero), o después (y queda en cabeza del
   nivel 1 para el siguiente `dequeue`). En ningún caso adelanta a otro crítico que llegó antes ni se pierde.
4. `peek()` y `list_queue()` devuelven una foto del momento. Con varios workers, `peek()` es informativo y
   nunca debe usarse para decidir a quién atender: para eso está `dequeue()`.
5. **En producción, con varios procesos o máquinas,** el lock en memoria no basta. Haría falta la misma
   idea en el almacén compartido: `SELECT … FOR UPDATE SKIP LOCKED` en PostgreSQL, o un `BLPOP`/`LMOVE`
   atómico por nivel en Redis.

El test `ConcurrencyTests` lo comprueba: 8 workers desencolan 2.000 pacientes mientras un productor encola
200 críticos. Cada paciente sale exactamente una vez.
