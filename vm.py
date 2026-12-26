"""Phase 7 (cont.): VM - a simulator that executes our target code.

This proves the generated target code actually runs.
Stack machine: data stack + variable store + arrays + call stack.
"""


class VMError(Exception):
    pass


def _parse_literal(tok):
    if tok.startswith('"') and tok.endswith('"'):
        return tok[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if tok == "true":
        return True
    if tok == "false":
        return False
    try:
        return int(tok)
    except ValueError:
        pass
    try:
        return float(tok)
    except ValueError:
        pass
    return tok   # variable name


def _truthy(v):
    return bool(v)


def fmt_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
        # keep 3.0 style for floats
        return repr(v)
    return str(v)


class VM:
    def __init__(self, asm, stdin_lines=None):
        self.raw = asm
        self.vars = {}            # global variables
        self.arrays = {}          # global arrays
        self.frames = [{}]        # activation records (locals + temporaries)
        self.stack = []
        self.calls = []           # return pcs
        self.ret_val = 0
        self.labels = {}
        self.prog = []
        self.stdin = list(stdin_lines) if stdin_lines is not None else None
        self.line_buf = []
        self._assemble()

    # a name with '.' (func.local) or '$' (temp) lives in the CURRENT
    # activation frame -> recursion gets a fresh copy automatically
    @staticmethod
    def _local(name):
        return "." in name or "$" in name

    def _store(self, name, value):
        if self._local(name):
            self.frames[-1][name] = value
        else:
            self.vars[name] = value

    def _load(self, name):
        if self._local(name):
            fr = self.frames[-1]
            if name not in fr:
                raise VMError(f"undefined variable '{name}'")
            return fr[name]
        if name not in self.vars:
            raise VMError(f"undefined variable '{name}'")
        return self.vars[name]

    def _arr(self, name):
        if self._local(name):
            fr = self.frames[-1]
            if name not in fr:
                raise VMError(f"undefined array '{name}'")
            return fr[name]
        if name not in self.arrays:
            raise VMError(f"undefined array '{name}'")
        return self.arrays[name]

    def _assemble(self):
        for i, line in enumerate(self.raw):
            s = line.split("//")[0].strip()
            if not s:
                continue
            if s.endswith(":") and " " not in s:
                self.labels[s[:-1]] = len(self.prog)
            else:
                self.prog.append(s)

    def run(self, trace=False, max_steps=1_000_000):
        pc, steps = 0, 0
        out = []
        while pc < len(self.prog):
            steps += 1
            if steps > max_steps:
                raise VMError("step limit exceeded (infinite loop?)")
            line = self.prog[pc]
            parts = line.split(None, 1)
            op = parts[0]
            arg = parts[1] if len(parts) > 1 else None
            if trace:
                out.append(f"    pc={pc:3d}  {line:28s} stack={self.stack}")
            pc += 1

            if op == "PUSH":
                self.stack.append(_parse_literal(arg))
            elif op == "LOAD":
                self.stack.append(self._load(arg))
            elif op == "STORE":
                self._store(arg, self.stack.pop())
            elif op == "POP":
                self.stack.pop()
            elif op == "ALLOC":
                name, n = [x.strip() for x in arg.split(",")]
                arr = [0] * int(_parse_literal(n))
                if self._local(name):
                    self.frames[-1][name] = arr
                else:
                    self.arrays[name] = arr
            elif op == "LOADIDX":
                i = self.stack.pop()
                arr = self._arr(arg)
                if not isinstance(i, int) or i < 0 or i >= len(arr):
                    raise VMError(f"index {i} out of bounds for {arg}[{len(arr)}]")
                self.stack.append(arr[i])
            elif op == "STOREIDX":
                v = self.stack.pop()
                i = self.stack.pop()
                arr = self._arr(arg)
                if not isinstance(i, int) or i < 0 or i >= len(arr):
                    raise VMError(f"index {i} out of bounds for {arg}[{len(arr)}]")
                arr[i] = v
            elif op in ("ADD", "SUB", "MUL", "DIV", "MOD"):
                b, a = self.stack.pop(), self.stack.pop()
                if op == "ADD":
                    if isinstance(a, str) and isinstance(b, str):
                        r = a + b
                    else:
                        try: r = a + b
                        except TypeError: raise VMError(f"type error in ADD: {a} + {b}")
                elif op == "SUB":
                    if isinstance(a, str) or isinstance(b, str):
                        raise VMError("SUB on strings")
                    r = a - b
                elif op == "MUL":
                    if isinstance(a, str) or isinstance(b, str):
                        raise VMError("MUL on strings")
                    r = a * b
                elif op == "DIV":
                    if b == 0:
                        raise VMError("division by zero")
                    r = a / b if isinstance(a, float) or isinstance(b, float) else int(a / b)
                else:
                    if b == 0:
                        raise VMError("modulo by zero")
                    r = a % b
                self.stack.append(r)
            elif op == "NEG":
                self.stack.append(-self.stack.pop())
            elif op == "NOT":
                self.stack.append(not _truthy(self.stack.pop()))
            elif op in ("EQ", "NE", "LT", "GT", "LE", "GE"):
                b, a = self.stack.pop(), self.stack.pop()
                try:
                    r = {"EQ": a == b, "NE": a != b, "LT": a < b,
                         "GT": a > b, "LE": a <= b, "GE": a >= b}[op]
                except TypeError:
                    raise VMError(f"cannot compare {a!r} with {b!r}")
                self.stack.append(r)
            elif op == "AND":
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(_truthy(a) and _truthy(b))
            elif op == "OR":
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(_truthy(a) or _truthy(b))
            elif op == "JMP":
                pc = self.labels[arg]
            elif op == "JZ":
                if not _truthy(self.stack.pop()):
                    pc = self.labels[arg]
            elif op == "JNZ":
                if _truthy(self.stack.pop()):
                    pc = self.labels[arg]
            elif op == "CALL":
                self.calls.append(pc)
                if arg not in self.labels:
                    raise VMError(f"undefined function '{arg}'")
                self.frames.append({})      # fresh activation record
                pc = self.labels[arg]
            elif op == "RET":
                if not self.calls:
                    return out, self.vars, self.arrays
                pc = self.calls.pop()
                if len(self.frames) > 1:
                    self.frames.pop()
            elif op == "GETRET":
                self.stack.append(self.ret_val)
            elif op == "SETRET":
                self.ret_val = self.stack.pop()
            elif op == "PRINT":
                v = self.stack.pop()
                self.line_buf.append(fmt_val(v))
            elif op == "NL":
                out.append("".join(self.line_buf))
                self.line_buf = []
            elif op == "READ":
                if self.stdin is not None:
                    if not self.stdin:
                        raise VMError("no more input")
                    line_in = self.stdin.pop(0)
                else:
                    line_in = input()
                line_in = line_in.strip()
                if line_in in ("true", "false"):
                    val = line_in == "true"
                else:
                    try:
                        val = int(line_in)
                    except ValueError:
                        try:
                            val = float(line_in)
                        except ValueError:
                            val = line_in
                self.stack.append(val)
            elif op == "HALT":
                if self.line_buf:
                    out.append("".join(self.line_buf))
                    self.line_buf = []
                break
            else:
                raise VMError(f"unknown instruction {op}")
        if self.line_buf:          # program ended without NL
            out.append("".join(self.line_buf))
        return out, self.vars, self.arrays


def run_asm(asm, stdin_lines=None, trace=False):
    return VM(asm, stdin_lines).run(trace=trace)
