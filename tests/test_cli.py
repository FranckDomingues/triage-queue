import unittest

from triage.cli import TriageCLI


def run_cli(*answers):
    """Run the menu loop with scripted answers; returns everything printed."""
    inputs = iter(answers)
    printed = []

    def fake_input(_prompt):
        try:
            return next(inputs)
        except StopIteration:
            raise EOFError from None

    cli = TriageCLI(input_fn=fake_input, output_fn=printed.append)
    cli.run()
    return cli, "\n".join(printed)


class CliTests(unittest.TestCase):
    def test_full_session(self):
        cli, out = run_cli("1", "Ana", "3", "1", "Luis", "1", "3", "4", "2", "5")
        self.assertIn("Registrado: Ana", out)
        self.assertIn(" 1. Luis", out)
        self.assertIn(" 2. Ana", out)
        self.assertIn("nivel 1 (crítico): 1", out)
        self.assertIn("Siguiente paciente: Luis", out)
        self.assertEqual([p.name for p in cli.queue.list_queue()], ["Ana"])

    def test_invalid_inputs_do_not_crash(self):
        cli, out = run_cli("9", "", "abc", "1", "", "2", "1", "Ana", "7", "1", "Ana", "x", "1", "Ana", "-1", "5")
        self.assertEqual(out.count("Opción no válida"), 3)
        self.assertIn("El nombre del paciente es obligatorio", out)
        self.assertIn("El nivel de triaje debe ser 1", out)
        self.assertEqual(out.count("Nivel no válido"), 2)
        self.assertEqual(len(cli.queue), 0)

    def test_empty_queue_actions_are_graceful(self):
        _, out = run_cli("2", "3", "4", "5")
        self.assertIn("No hay pacientes en espera.", out)
        self.assertIn("La cola está vacía.", out)
        self.assertIn("total: 0", out)

    def test_end_of_input_exits_cleanly(self):
        _, out = run_cli("1", "Ana")  # EOF while asking for the level
        self.assertIn("Saliendo", out)


if __name__ == "__main__":
    unittest.main()
