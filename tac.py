"""Phase 5: Intermediate Code Generation -> Three-Address Code (TAC).

Each instruction has at most 3 "addresses" (operands).

Examples:
    t1 = a + b
    t2 = t1 * 2
    if t2 > 10 goto L1
    goto L2
L1:
    print "big"
L2:
"""

_tmp = 0


def new_tmp():
    global _tmp
    _tmp += 1
    # '$' cannot appear in user identifiers -> temps are unforgeable
    return f"t${_tmp}"


def reset_tmps():
    global _tmp
    _tmp = 0


def q(v):
    """Quote a string/char literal so later phases can tell it from a name."""
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return v


class TAC:
    """One three-address instruction.  op='=' means simple copy."""
    def __init__(self, op, a1=None, a2=None, dst=None, comment=""):
        self.op = op          # '+','-','*','/','%','==','<',...,'goto','if','label',
                              # 'call','ret','print','read','param','func','endfunc','=[]','[]='
        self.a1 = a1
        self.a2 = a2
        self.dst = dst
        self.comment = comment

    def __str__(self):
        o = self.op
        if o == "label":
            s = f"{self.dst}:"
        elif o == "goto":
            s = f"goto {self.a1}"
        elif o == "if":                       # if a1 a2 goto dst  (if a1 relop a2)
            s = f"if {self.a1} {self.a2} goto {self.dst}"
        elif o == "call":
            s = f"{self.dst} = call {self.a1}, {self.a2}"
        elif o == "ret":
            s = f"return {self.a1}" if self.a1 else "return"
        elif o == "print":
            s = f"print {self.a1}"
        elif o == "read":
            s = f"read {self.dst}"
        elif o == "func":
            s = f"function {self.a1}({self.a2})"
        elif o == "endfunc":
            s = f"end function {self.a1}"
        elif o == "=[]":                      # dst = arr[idx]
            s = f"{self.dst} = {self.a1}[{self.a2}]"
        elif o == "[]=":                      # arr[idx] = a1
            s = f"{self.a1}[{self.dst}] = {self.a2}"
        elif o == "nl":
            s = "nl"
        elif o == "halt":
            s = "halt"
        elif o in ("param",):
            s = f"param {self.a1}"
        elif o == "=":
            s = f"{self.dst} = {self.a1}"
        elif o in ("neg", "not"):
            s = f"{self.dst} = {o} {self.a1}"
        else:
            s = f"{self.dst} = {self.a1} {o} {self.a2}"
        return s + (f"    // {self.comment}" if self.comment else "")


class TacGenerator:
    def __init__(self):
        self.code = []
        self.label_n = 0
        self.func_stack = []      # function names for return handling
        self.loop_stack = []      # (break_label,) - simple: unused for now

    def emit(self, *args, **kw):
        ins = TAC(*args, **kw)
        self.code.append(ins)
        return ins

    def new_label(self, kind="L"):
        self.label_n += 1
        return f"{kind}{self.label_n}"

    # ---------------- expressions ----------------
    def expr(self, node):
        k = node.kind
        if k == "Lit":
            t = new_tmp()
            self.emit("=", q(node.value), dst=t)
            return t
        if k == "Var":
            t = new_tmp()
            self.emit("=", node.slot or node.value, dst=t)
            return t
        if k == "Index":
            idx = self.expr(node.children[0])
            t = new_tmp()
            self.emit("=[]", node.slot or node.value, idx, dst=t)
            return t
        if k == "BinOp":
            l = self.expr(node.children[0])
            r = self.expr(node.children[1])
            t = new_tmp()
            self.emit(node.value, l, r, dst=t)
            return t
        if k == "UnOp":
            a = self.expr(node.children[0])
            t = new_tmp()
            self.emit("not" if node.value == "NOT" else "neg", a, dst=t)
            return t
        if k == "Call":
            args = [self.expr(a) for a in node.children]
            for a in args:
                self.emit("param", a)
            t = new_tmp()
            self.emit("call", node.value, len(args), dst=t)
            return t
        raise RuntimeError(f"bad expr node {k}")

    # ---------------- statements ----------------
    def stmt(self, node):
        k = node.kind
        if k == "Decl":
            ty, name = node.value
            slot = node.slot or name
            if node.size is not None:                 # array
                self.emit("=", f"array[{node.size}]", dst=slot,
                          comment=f"{ty} {name}[{node.size}]")
                if node.children:
                    for i, e in enumerate(node.children[0]):
                        v = self.expr(e)
                        self.emit("[]=", slot, v, dst=i)
            elif node.children:                       # initialized
                v = self.expr(node.children[0])
                self.emit("=", v, dst=slot, comment=f"{ty} {name}")
            else:                                     # uninitialized -> default value
                default = {"INT": 0, "FLOAT": 0.0, "BOOL": False,
                           "STR": "", "CHAR": ""}.get(ty, 0)
                self.emit("=", q(default) if isinstance(default, str) else default,
                          dst=slot, comment=f"{ty} {name} (default)")
        elif k == "Assign":
            if node.value == "[]":                    # a[i] op= v
                arr = node.slot or node.name
                idx = self.expr(node.children[0])
                val = self.expr(node.children[1])
                aop = getattr(node, "aop", "=")
                if aop == "=":
                    self.emit("[]=", arr, val, dst=idx, comment=node.name)
                else:                                 # a[i] += v  -> read/modify/write
                    cur = new_tmp()
                    self.emit("=[]", arr, idx, dst=cur)
                    res = new_tmp()
                    self.emit(aop[0], cur, val, dst=res)
                    self.emit("[]=", arr, res, dst=idx, comment=node.name)
            else:
                slot = node.slot or node.name
                v = self.expr(node.children[0])
                if node.value == "=":
                    self.emit("=", v, dst=slot)
                else:
                    op = node.value[0]                # += -> +
                    self.emit(op, slot, v, dst=slot)
        elif k == "If":
            cond = self.expr(node.children[0])
            l_else = self.new_label("ELSE")
            l_end = self.new_label("ENDIF")
            # if cond is false -> jump over then-part
            self.emit("if", cond, "false", dst=l_else)
            self.stmt(node.children[1])
            if len(node.children) > 2:
                self.emit("goto", l_end)
                self.emit("label", dst=l_else)
                self.stmt(node.children[2])
                self.emit("label", dst=l_end)
            else:
                self.emit("label", dst=l_else)
        elif k == "Switch":
            self.switch_impl(node)
        elif k == "For":
            self.stmt(node.children[0])                       # init
            l_top = self.new_label("FOR")
            l_end = self.new_label("ENDFOR")
            self.emit("label", dst=l_top)
            cond = self.expr(node.children[1])
            self.emit("if", cond, "false", dst=l_end)
            self.stmt(node.children[3])                       # body
            self.stmt(node.children[2])                       # update
            self.emit("goto", l_top)
            self.emit("label", dst=l_end)
        elif k == "While":
            l_top = self.new_label("WH")
            l_end = self.new_label("ENDWH")
            self.emit("label", dst=l_top)
            cond = self.expr(node.children[0])
            self.emit("if", cond, "false", dst=l_end)
            self.stmt(node.children[1])
            self.emit("goto", l_top)
            self.emit("label", dst=l_end)
        elif k == "DoWhile":
            l_top = self.new_label("DOWH")
            l_end = self.new_label("ENDDO")
            self.emit("label", dst=l_top)
            self.stmt(node.children[0])
            cond = self.expr(node.children[1])
            self.emit("if", cond, "true", dst=l_top)
            self.emit("label", dst=l_end)
        elif k == "Func":
            rty, fname = node.value
            params = ",".join((p.slot or p.value[1]) for p in node.children[1:])
            self.emit("func", fname, params)
            self.func_stack.append(fname)
            self.stmt(node.children[0])
            self.func_stack.pop()
            self.emit("endfunc", fname)
        elif k == "Return":
            if node.children:
                v = self.expr(node.children[0])
                self.emit("ret", v)
            else:
                self.emit("ret")
        elif k == "Print":
            for a in node.children:
                v = self.expr(a)
                self.emit("print", v)
            self.emit("nl")            # every SUMAIR statement ends its line
        elif k == "Read":
            self.emit("read", dst=node.slot or node.value)
        elif k == "Block":
            for s in node.children:
                self.stmt(s)
        elif k == "ExprStmt":
            self.expr(node.children[0])
        else:
            raise RuntimeError(f"bad stmt {k}")

    # ---- clean switch implementation used by stmt() dispatch ----
    def switch_impl(self, node):
        val = self.expr(node.children[0])
        l_end = self.new_label("SWEND")
        bodies = []                     # (label, case_node)
        default_lbl = None
        for c in node.children[1:]:
            if c.kind == "Case":
                cv = new_tmp()
                self.emit("=", q(c.value), dst=cv)
                cmp = new_tmp()
                self.emit("==", val, cv, dst=cmp)
                l_body = self.new_label("CASE")
                self.emit("if", cmp, "true", dst=l_body)
                bodies.append((l_body, c))
            else:                       # DEFAULT
                default_lbl = self.new_label("DEF")
                bodies.append((default_lbl, c))
        # no case matched -> default (if any), otherwise leave the switch
        self.emit("goto", default_lbl if default_lbl else l_end)
        for lbl, c in bodies:
            self.emit("label", dst=lbl)
            for s in c.children:
                self.stmt(s)
            self.emit("goto", l_end)    # each CASE auto-breaks (no fallthrough)
        self.emit("label", dst=l_end)

    def generate(self, root):
        reset_tmps()
        self.code = []
        # main code first, then all functions at the end (so main never
        # falls into a function body by accident)
        for st in root.children:
            if st.kind != "Func":
                if st.kind == "Switch":
                    self.switch_impl(st)
                else:
                    self.stmt(st)
        self.emit("halt")
        for st in root.children:
            if st.kind == "Func":
                self.stmt(st)
        return self.code


def generate_tac(root):
    return TacGenerator().generate(root)
