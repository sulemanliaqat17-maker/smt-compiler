# SMT Compiler

<img src="assets/banner.svg" alt="SMT Compiler" width="100%">

[![checks](https://github.com/sulemanliaqat17-maker/smt-compiler/actions/workflows/checks.yml/badge.svg)](https://github.com/sulemanliaqat17-maker/smt-compiler/actions/workflows/checks.yml)

A complete compiler for a language we designed ourselves. It is about 2,000 lines of Python and uses no external libraries.

Every program starts with `SULEMAN`, prints with `SUMAIR` and ends with `TAHA`: the names of the three people who built it.

```
SULEMAN demo
    FUNCTION INT factorial(INT n) {
        IF (n <= 1) { RETURN 1; }
        RETURN n * factorial(n - 1);
    }
    SUMAIR("factorial(5) = ", factorial(5));
    TAHA
```

```
factorial(5) = 120
```

## Run it

You need Python 3 and nothing else.

```bash
python3 main.py examples/factorial.smt
printf "7\n3\n" | python3 main.py examples/input.smt
```

Add a flag to see what any phase produced:

| Flag | Shows |
|---|---|
| `--tokens` | Tokens from the lexer |
| `--ast` | The syntax tree |
| `--symbols` | The symbol table |
| `--tac` / `--opt` | Three-address code before and after optimisation |
| `--blocks` | Basic blocks |
| `--asm` | Stack machine instructions |
| `--trace` | Every step the virtual machine takes |

## How it works

```mermaid
flowchart LR
  A[Source] --> B[Lexer] --> C[Parser] --> D[Type checker] --> E[Three-address code] --> F[Optimiser] --> G[Code generator] --> H[Stack machine]
```

| File | Job |
|---|---|
| [`lexer.py`](lexer.py) | Scans characters into tokens and reports the line of any illegal symbol |
| [`parser.py`](parser.py) | Recursive descent parser that builds the tree in [`ast_nodes.py`](ast_nodes.py) |
| [`semantic.py`](semantic.py) | Scopes, types and function checks |
| [`tac.py`](tac.py) | Intermediate code |
| [`optimizer.py`](optimizer.py) | Constant folding, propagation and dead code removal |
| [`codegen.py`](codegen.py), [`vm.py`](vm.py) | Target code and the machine that runs it |

**Language features:** five types (`INT`, `FLOAT`, `CHAR`, `STR`, `BOOL`), functions with recursion, arrays, `IF`/`OTHERWISE`, `SWITCH`, and `FOR`, `WHILE` and `DO` loops.

The optimiser takes [`optimize.smt`](examples/optimize.smt) from 38 instructions to 12 without changing its output. The full design is in [REPORT.md](REPORT.md).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

They compile and run real programs, and check that lexical, syntax, type, array bounds and divide-by-zero errors are all caught.

## Team

| Name | Part |
|---|---|
| Muhammad Suleman | Language design and lexer |
| Muhammad Sumair | Parser and semantic analysis |
| Hafiz Taha | Intermediate code, optimisation and code generation |

---

Built by [Muhammad Suleman](https://github.com/sulemanliaqat17-maker). [Read the case study](https://muhammad-suleman-ai.vercel.app/projects/smt-compiler).
