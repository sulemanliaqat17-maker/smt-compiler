"""Phase 7: Target Code Generation.

Target: a small STACK MACHINE (like a mini JVM). One instruction at a time
operates on an operand stack.

Instruction set (our own design - 30 instructions):
  LOAD x        push value of x (or a literal)
  STORE x       pop -> x
  PUSH v        push literal v
  POP           discard top
  ALLOC a, n    create array a with n zeros
  LOADIDX a     pop index, push a[index]
  STOREIDX a    pop value, pop index -> a[index]
  ADD SUB MUL DIV MOD      arithmetic
  NEG NOT                 unary
  EQ NE LT GT LE GE       comparisons (push 1/0)
  AND OR                  logic
  JMP L       JZ L        JNZ L        jumps
  CALL f       RET                     functions
  GETRET SETRET                        return value register
  PRINT READ                           I/O
  HALT                                 stop

Simple "register allocation": the machine has one implicit accumulator
(the top of stack), so no register allocation is needed - we explain this
in the report as a stack-machine design decision.
"""

from tac import TAC


def fmt(v):
    """Format a TAC operand as an assembly operand."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        if len(v) >= 2 and v.startswith('"') and v.endswith('"'):
            return v                      # already quoted in TAC
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return str(v)


def is_string_literal(opnd):
    return (isinstance(opnd, str) and len(opnd) >= 2
            and opnd.startswith('"') and opnd.endswith('"'))


class CodeGen:
    def __init__(self):
        self.out = []
        self.cost = []   # (tac_string, n_instructions)

    def emit(self, s):
        self.out.append(s)

    def load(self, v):
        """Push operand: variable name -> LOAD, literal -> PUSH."""
        if isinstance(v, str) and not is_string_literal(v) and v not in ("true", "false"):
            self.emit(f"LOAD {v}")
        else:
            self.emit(f"PUSH {fmt(v)}")
    def generate(self, code):
        for ins in code:
            before = len(self.out)
            self.instr(ins)
            self.cost.append((str(ins), len(self.out) - before))
        self.emit("HALT")
        return self.out, self.cost

    def instr(self, ins):
        op = ins.op
        if op == "label":
            self.emit(f"{ins.dst}:")
        elif op == "goto":
            self.emit(f"JMP {ins.a1}")
        elif op == "if":
            self.load(ins.a1)
            self.emit(f"JZ {ins.dst}" if ins.a2 == "false" else f"JNZ {ins.dst}")
        elif op == "=":
            if isinstance(ins.a1, str) and ins.a1.startswith("array["):
                n = ins.a1[6:-1]
                self.emit(f"ALLOC {ins.dst}, {n}")
            else:
                self.load(ins.a1)
                self.emit(f"STORE {ins.dst}")
        elif op in ("+", "-", "*", "/", "%", "==", "!=", "<", ">", "<=", ">=",
                    "AND", "OR"):
            self.load(ins.a1)
            self.load(ins.a2)
            self.emit({"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD",
                       "==": "EQ", "!=": "NE", "<": "LT", ">": "GT",
                       "<=": "LE", ">=": "GE", "AND": "AND", "OR": "OR"}[op])
            self.emit(f"STORE {ins.dst}")
        elif op == "neg":
            self.load(ins.a1)
            self.emit("NEG")
            self.emit(f"STORE {ins.dst}")
        elif op == "not":
            self.load(ins.a1)
            self.emit("NOT")
            self.emit(f"STORE {ins.dst}")
        elif op == "=[]":
            self.load(ins.a2)          # index
            self.emit(f"LOADIDX {ins.a1}")
            self.emit(f"STORE {ins.dst}")
        elif op == "[]=":
            self.load(ins.dst)         # index (dst holds index for []=)
            self.load(ins.a2)          # value
            self.emit(f"STOREIDX {ins.a1}")
        elif op == "param":
            self.load(ins.a1)
        elif op == "call":
            self.emit(f"CALL {ins.a1}")
            self.emit("GETRET")
            self.emit(f"STORE {ins.dst}")
        elif op == "func":
            self.emit(f"{ins.a1}:")
            params = [p for p in ins.a2.split(",") if p]
            for p in reversed(params):     # params were pushed in order
                self.emit(f"STORE {p}")
            self.emit("PUSH 0")            # default return value
            self.emit("SETRET")
        elif op == "endfunc":
            self.emit("PUSH 0")     # fell off the end without RETURN
            self.emit("SETRET")
            self.emit("RET")
        elif op == "nl":
            self.emit("NL")
        elif op == "halt":
            self.emit("HALT")
        elif op == "ret":
            if ins.a1 is not None:
                self.load(ins.a1)
                self.emit("SETRET")
            self.emit("RET")
        elif op == "print":
            self.load(ins.a1)
            self.emit("PRINT")
        elif op == "read":
            self.emit("READ")
            self.emit(f"STORE {ins.dst}")
        else:
            raise RuntimeError(f"codegen: unknown op {op}")


def generate_asm(code):
    cg = CodeGen()
    asm, cost = cg.generate(code)
    return asm, cost
