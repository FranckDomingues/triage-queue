import threading
import unittest
from datetime import datetime, timedelta, timezone

from triage.models import InvalidPatientError, Patient, TriageLevel
from triage.queue import EmptyQueueError, TriageQueue

T0 = datetime(2026, 12, 12, 8, 0, tzinfo=timezone.utc)


def patient(name, level, minute=0):
    return Patient(name=name, triage_level=level, arrived_at=T0 + timedelta(minutes=minute))


class PatientModelTests(unittest.TestCase):
    def test_fields_and_default_arrival_time(self):
        p = Patient(name="  Ana  ", triage_level=2)
        self.assertEqual(p.name, "Ana")
        self.assertIs(p.triage_level, TriageLevel.URGENT)
        self.assertIsNotNone(p.arrived_at.tzinfo)

    def test_rejects_invalid_data(self):
        for bad_level in (0, 4, -1, True, "1", None, 1.5):
            with self.subTest(level=bad_level), self.assertRaises(InvalidPatientError):
                Patient(name="Ana", triage_level=bad_level)
        for bad_name in ("", "   ", None):
            with self.subTest(name=bad_name), self.assertRaises(InvalidPatientError):
                Patient(name=bad_name, triage_level=1)


class PriorityOrderTests(unittest.TestCase):
    def setUp(self):
        self.queue = TriageQueue()

    def test_level_1_before_2_before_3_regardless_of_arrival(self):
        for p in (patient("standard", 3, 0), patient("urgent", 2, 1), patient("critical", 1, 2)):
            self.queue.enqueue(p)
        self.assertEqual([p.name for p in self.queue.list_queue()], ["critical", "urgent", "standard"])
        self.assertEqual([self.queue.dequeue().name for _ in range(3)], ["critical", "urgent", "standard"])

    def test_critical_arriving_later_goes_ahead_of_waiting_2_and_3(self):
        for i in range(3):
            self.queue.enqueue(patient(f"u{i}", 2, i))
            self.queue.enqueue(patient(f"s{i}", 3, i))
        self.queue.dequeue()  # processing already started
        self.queue.enqueue(patient("critical", 1, 10))
        self.assertEqual(self.queue.peek().name, "critical")
        self.assertEqual(self.queue.dequeue().name, "critical")

    def test_fifo_within_same_level(self):
        names = [f"p{i}" for i in range(20)]
        for i, name in enumerate(names):
            self.queue.enqueue(patient(name, 2, i))
        self.assertEqual([self.queue.dequeue().name for _ in names], names)

    def test_mixed_sequence_keeps_fifo_inside_each_level(self):
        arrivals = [("a", 3), ("b", 1), ("c", 2), ("d", 1), ("e", 3), ("f", 2), ("g", 1)]
        for minute, (name, level) in enumerate(arrivals):
            self.queue.enqueue(patient(name, level, minute))
        self.assertEqual([p.name for p in self.queue.list_queue()], ["b", "d", "g", "c", "f", "a", "e"])


class OperationTests(unittest.TestCase):
    def setUp(self):
        self.queue = TriageQueue()

    def test_peek_does_not_remove(self):
        self.queue.enqueue(patient("ana", 3))
        self.assertEqual(self.queue.peek().name, "ana")
        self.assertEqual(self.queue.peek().name, "ana")
        self.assertEqual(len(self.queue), 1)

    def test_list_queue_is_a_snapshot(self):
        self.queue.enqueue(patient("ana", 3))
        snapshot = self.queue.list_queue()
        snapshot.clear()
        self.assertEqual(len(self.queue), 1)

    def test_stats_counts_per_level(self):
        self.assertEqual(self.queue.stats(), {1: 0, 2: 0, 3: 0})
        for name, level in (("a", 1), ("b", 3), ("c", 3), ("d", 2), ("e", 3)):
            self.queue.enqueue(patient(name, level))
        self.assertEqual(self.queue.stats(), {1: 1, 2: 1, 3: 3})
        self.queue.dequeue()
        self.assertEqual(self.queue.stats(), {1: 0, 2: 1, 3: 3})

    def test_empty_queue_errors_are_descriptive_and_recoverable(self):
        with self.assertRaises(EmptyQueueError) as dequeue_error:
            self.queue.dequeue()
        self.assertIn("No hay pacientes", str(dequeue_error.exception))
        with self.assertRaises(EmptyQueueError):
            self.queue.peek()
        self.queue.enqueue(patient("ana", 1))  # still usable afterwards
        self.assertEqual(self.queue.dequeue().name, "ana")
        self.assertTrue(self.queue.is_empty())

    def test_enqueue_rejects_non_patients(self):
        with self.assertRaises(TypeError):
            self.queue.enqueue({"name": "ana", "triage_level": 1})


class ConcurrencyTests(unittest.TestCase):
    def test_concurrent_workers_never_lose_or_duplicate_patients(self):
        queue = TriageQueue()
        total = 2000
        for i in range(total):
            queue.enqueue(patient(f"p{i}", (i % 3) + 1, i))
        seen, seen_lock = [], threading.Lock()

        def worker():
            while True:
                try:
                    p = queue.dequeue()
                except EmptyQueueError:
                    return
                with seen_lock:
                    seen.append(p.name)

        def producer():
            for i in range(200):
                queue.enqueue(patient(f"critical{i}", 1, 5000 + i))

        threads = [threading.Thread(target=worker) for _ in range(8)] + [threading.Thread(target=producer)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        # Producer may finish after workers drained the queue: drain the rest.
        while not queue.is_empty():
            seen.append(queue.dequeue().name)
        self.assertEqual(len(seen), total + 200)
        self.assertEqual(len(set(seen)), total + 200)


if __name__ == "__main__":
    unittest.main()
