"""End-to-end tests: compile and run real SMT programs, then check the output."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def smt(path, stdin=""):
    r = subprocess.run([sys.executable, "main.py", path], cwd=ROOT, input=stdin,
                       capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout + r.stderr


class Compiler(unittest.TestCase):
    def test_recursion(self):
        code, out = smt("examples/factorial.smt")
        self.assertEqual(code, 0)
        self.assertIn("factorial(5) = 120", out)

    def test_optimizer_keeps_the_answer(self):
        code, out = smt("examples/optimize.smt")
        self.assertEqual(code, 0)
        self.assertIn("a = 14", out)

    def test_other_examples_run(self):
        for name, stdin in (("hello", ""), ("arrays", ""), ("input", "7\n3\n")):
            self.assertEqual(smt(f"examples/{name}.smt", stdin)[0], 0, name)

    def test_errors_are_reported(self):
        for name, message in (("err_lex", "illegal character"), ("err_syntax", "expected ';'"),
                              ("err_semantic", "cannot assign"), ("bounds", "out of bounds"),
                              ("divzero", "division by zero")):
            code, out = smt(f"tests/{name}.smt")
            self.assertEqual(code, 1, name)
            self.assertIn(message, out)


if __name__ == "__main__":
    unittest.main()
