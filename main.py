#!/usr/bin/env python3
"""
SMT Compiler - complete pipeline in 7 phases.

Usage:
    python3 main.py program.smt              compile + run (default)
    python3 main.py program.smt --tokens     show Phase 2 output
    python3 main.py program.smt --ast        show Phase 3/4 AST
    python3 main.py program.smt --symbols    show symbol table
    python3 main.py program.smt --tac        show Phase 5 (before optimization)
    python3 main.py program.smt --opt        show Phase 6 (after + stats)
    python3 main.py program.smt --blocks     show basic blocks / CFG
    python3 main.py program.smt --asm        show Phase 7 target code
    python3 main.py program.smt --trace      trace the VM
    python3 main.py program.smt --no-run     compile only
    python3 main.py program.smt --input 5    supply input lines for READ
"""
import sys

from lexer import tokenize, LexError
from parser import Parser, ParseError
from semantic import Analyzer, SemanticError
from ast_nodes import dump
from tac import generate_tac
from optimizer import optimize, block_report
from codegen import generate_asm
from vm import run_asm, VMError


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    flags = set()
    inputs = []
    path = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--input":
            i += 1
            inputs.append(args[i])
        elif a.startswith("--"):
            flags.add(a)
        else:
            path = a
        i += 1
    if path is None:
        print("error: no source file given")
        sys.exit(1)

    try:
        src = open(path).read()

        # Phase 2: lexical analysis
        tokens = tokenize(src)
        if "--tokens" in flags:
            print("=== PHASE 2: TOKENS ===")
            for t in tokens:
                print(f"  line {t.line:>3}  {t.type:<8} {t.value!r}")
            print()

        # Phase 3: syntax analysis
        ast = Parser(tokens).parse()
        if "--ast" in flags:
            print("=== PHASE 3/4: ABSTRACT SYNTAX TREE ===")
            print(dump(ast))
            print()

        # Phase 4: semantic analysis + symbol table
        scope = Analyzer().analyze(ast)
        if "--symbols" in flags:
            print("=== PHASE 4: SYMBOL TABLE ===")
            for name, sym in scope.table.items():
                extra = ""
                if sym.kind == "func":
                    extra = f"  params={sym.params} returns={sym.ret}"
                elif sym.size:
                    extra = f"  array[{sym.size}]"
                print(f"  {name:<16} {sym.stype:<8} {sym.kind}{extra}")
            print()

        # Phase 5: intermediate code (TAC)
        tac = generate_tac(ast)
        if "--tac" in flags:
            print("=== PHASE 5: THREE-ADDRESS CODE (before optimization) ===")
            for ins in tac:
                print(f"  {ins}")
            print()

        # Phase 6: optimization
        opt, stats = optimize(tac)
        if "--blocks" in flags:
            rep, n = block_report(opt)
            print(f"=== PHASE 6: BASIC BLOCKS ({n} blocks) ===")
            print(rep)
            print()
        if "--opt" in flags:
            print("=== PHASE 6: OPTIMIZED TAC ===")
            for ins in opt:
                print(f"  {ins}")
            print(f"  stats: {stats}")
            print()

        # Phase 7: target code generation
        asm, cost = generate_asm(opt)
        if "--asm" in flags:
            print("=== PHASE 7: TARGET CODE (stack machine) ===")
            for line in asm:
                print(f"  {line}")
            print()

        print(f"[OK] {path}")
        print(f"     tokens={len(tokens)}  TAC: {len(tac)} -> {len(opt)} "
              f"(folded={stats['folded']}, propagated={stats['propagated']}, "
              f"dead={stats['dead']})  target instructions={len(asm)}")

        if "--no-run" in flags:
            return

        # execute the generated target code on our VM
        stdin_lines = inputs if inputs else (
            [l.rstrip("\n") for l in sys.stdin] if not sys.stdin.isatty() else None)
        out, _, _ = run_asm(asm, stdin_lines, trace="--trace" in flags)
        print("--- program output " + "-" * 40)
        for line in out:
            print(line)
        print("-" * 57)

    except (LexError, ParseError, SemanticError, VMError) as e:
        print(f"COMPILER ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
