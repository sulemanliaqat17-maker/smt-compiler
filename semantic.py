"""Phase 4: Semantic Analysis + Symbol Table + Type Checking.

- Symbol table with nested scopes (functions, blocks)
- Detects: undeclared variables, redeclaration, type mismatches,
  wrong number/type of function arguments, bad return types
- Adds inferred types onto AST nodes (node.attr) for later phases
"""


class SemanticError(Exception):
    pass


class Symbol:
    def __init__(self, name, stype, kind="var", size=None, params=None, ret=None):
        self.name = name
        self.stype = stype      # 'INT','FLOAT',... or 'FUNC'
        self.kind = kind        # 'var' | 'func' | 'param'
        self.size = size        # array size if array
        self.params = params    # list of param types for functions
        self.ret = ret
        self.slot = None        # unique storage name (handles shadowing)

    def __repr__(self):
        return f"{self.name}:{self.stype}"


class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.table = {}

    def define(self, sym):
        if sym.name in self.table:
            raise SemanticError(
                f"variable '{sym.name}' already declared in this scope")
        self.table[sym.name] = sym

    def lookup(self, name):
        s = self
        while s:
            if name in s.table:
                return s.table[name]
            s = s.parent
        return None


ARITH = ("INT", "FLOAT")
NUMERIC = ("INT", "FLOAT", "CHAR")


class Analyzer:
    def __init__(self):
        self.global_scope = Scope()
        self.scope = self.global_scope
        self.func_ret = None      # return type of current function
        self.func_name = None
        self.functions = {}       # name -> Symbol (for calls before definition)
        self.used_slots = set()   # all storage names ever given out

    # ---- storage slots -------------------------------------------
    def define_var(self, sym, node):
        """Give the variable a unique storage slot (handles shadowing).
        globals -> 'x'   function locals -> 'func.x'   shadow -> 'func.x_2'
        """
        base = sym.name if self.func_name is None else f"{self.func_name}.{sym.name}"
        slot, i = base, 2
        while slot in self.used_slots:
            slot = f"{base}_{i}"
            i += 1
        self.used_slots.add(slot)
        sym.slot = slot
        self.scope.define(sym)
        node.slot = slot
        return slot

    # ---- helpers -------------------------------------------------
    def error(self, node, msg):
        raise SemanticError(f"line {node.line}: {msg}")

    def push(self):
        self.scope = Scope(self.scope)

    def pop(self):
        self.scope = self.scope.parent

    def type_of(self, node):
        return getattr(node, "attr", None)

    # ---- entry ---------------------------------------------------
    def analyze(self, root):
        # first pass: register function signatures so they can be called anywhere
        for st in root.children:
            if st.kind == "Func":
                rty, fname = st.value
                params = [p.value[0] for p in st.children[1:]]
                if fname in self.functions:
                    self.error(st, f"function '{fname}' already defined")
                sym = Symbol(fname, "FUNC", kind="func", params=params, ret=rty)
                self.functions[fname] = sym
                self.global_scope.table[fname] = sym
        for st in root.children:
            self.stmt(st)
        return self.global_scope

    # ---- statements ----------------------------------------------
    def stmt(self, node):
        k = node.kind
        if k == "Decl":
            ty, name = node.value
            if node.size is not None:  # array
                if node.size <= 0:
                    self.error(node, "array size must be positive")
                if node.children:      # initializer list
                    init = node.children[0]
                    if len(init) > node.size:
                        self.error(node, f"too many initializers for '{name}'")
                    for e in init:
                        self.expr(e)
                        if not self.assignable(ty, self.type_of(e)):
                            self.error(e, f"array initializer expects {ty}, got {self.type_of(e)}")
                self.define_var(Symbol(name, ty, size=node.size), node)
                node.attr = ty
            else:
                if node.children:
                    t = self.expr(node.children[0])
                    if not self.assignable(ty, t):
                        self.error(node.children[0],
                                   f"cannot initialize {name} ({ty}) with {t}")
                else:
                    # default value declared: mark for codegen
                    node.attr = ty
                self.define_var(Symbol(name, ty), node)
                node.attr = ty
        elif k == "Assign":
            if node.value == "[]":   # a[i] = v  (or a[i] += v)
                sym = self.scope.lookup(node.name)
                if not sym:
                    self.error(node, f"undeclared array '{node.name}'")
                if sym.size is None:
                    self.error(node, f"'{node.name}' is not an array")
                node.slot = sym.slot
                idx_t = self.expr(node.children[0])
                if idx_t != "INT":
                    self.error(node.children[0], "array index must be INT")
                val_t = self.expr(node.children[1])
                aop = getattr(node, "aop", "=")
                if aop == "=":
                    if not self.assignable(sym.stype, val_t):
                        self.error(node.children[1],
                                   f"array '{node.name}' is {sym.stype}, cannot store {val_t}")
                else:
                    if sym.stype not in NUMERIC or val_t not in NUMERIC:
                        self.error(node, f"operator {aop} needs numeric types")
                node.attr = sym.stype
            else:
                sym = self.scope.lookup(node.name)
                if not sym:
                    self.error(node, f"undeclared variable '{node.name}'")
                if sym.kind == "func":
                    self.error(node, f"'{node.name}' is a function, not a variable")
                if sym.size is not None:
                    self.error(node, f"cannot assign whole array '{node.name}'")
                node.slot = sym.slot
                val_t = self.expr(node.children[0])
                if node.value == "=":
                    if not self.assignable(sym.stype, val_t):
                        self.error(node.children[0],
                                   f"'{node.name}' is {sym.stype}, cannot assign {val_t}")
                else:  # +=, -=, ...
                    if sym.stype not in NUMERIC or val_t not in NUMERIC:
                        self.error(node, f"operator {node.value} needs numeric types")
                node.attr = sym.stype
        elif k == "If":
            ct = self.expr(node.children[0])
            if ct != "BOOL":
                self.error(node.children[0], f"IF condition must be BOOL, got {ct}")
            self.stmt(node.children[1])
            if len(node.children) > 2:
                self.stmt(node.children[2])
        elif k == "Switch":
            st = self.expr(node.children[0])
            if st not in NUMERIC and st != "STR":
                self.error(node.children[0], "SWITCH expression must be numeric or STR")
            seen = set()
            for c in node.children[1:]:
                if c.kind == "Case":
                    v = c.value
                    ok = ((st == "STR" and isinstance(v, str)) or
                          (st == "CHAR" and isinstance(v, str) and len(v) == 1) or
                          (st in NUMERIC and isinstance(v, (int, float))
                           and not isinstance(v, bool)))
                    if not ok:
                        self.error(c, f"CASE value type must match {st}")
                    if c.value in seen:
                        self.error(c, f"duplicate CASE value {c.value!r}")
                    seen.add(c.value)
                    for s in c.children:
                        self.stmt(s)
                else:  # Default
                    for s in c.children:
                        self.stmt(s)
        elif k == "For":
            self.push()
            self.stmt(node.children[0])          # init (decl/assign)
            ct = self.expr(node.children[1])
            if ct != "BOOL":
                self.error(node.children[1], f"FOR condition must be BOOL, got {ct}")
            # update is an assign; type check it manually in this scope
            upd = node.children[2]
            sym = self.scope.lookup(upd.name)
            if not sym:
                self.error(upd, f"undeclared variable '{upd.name}'")
            upd.slot = sym.slot
            vt = self.expr(upd.children[0])
            if not self.assignable(sym.stype, vt):
                self.error(upd.children[0], f"cannot assign {vt} to {upd.name} ({sym.stype})")
            self.stmt(node.children[3])
            self.pop()
        elif k == "While":
            ct = self.expr(node.children[0])
            if ct != "BOOL":
                self.error(node.children[0], f"WHILE condition must be BOOL, got {ct}")
            self.stmt(node.children[1])
        elif k == "DoWhile":
            self.stmt(node.children[0])
            ct = self.expr(node.children[1])
            if ct != "BOOL":
                self.error(node.children[1], f"DO-WHILE condition must be BOOL, got {ct}")
        elif k == "Func":
            rty, fname = node.value
            self.func_ret, self.func_name = rty, fname
            self.push()
            for p in node.children[1:]:
                pty, pname = p.value
                self.define_var(Symbol(pname, pty, kind="param"), p)
            self.stmt(node.children[0])
            self.pop()
            self.func_ret = None
            self.func_name = None
        elif k == "Return":
            if self.func_ret is None:
                self.error(node, "RETURN outside of a function")
            if node.children:
                t = self.expr(node.children[0])
                if not self.assignable(self.func_ret, t):
                    self.error(node.children[0],
                               f"function returns {self.func_ret}, got {t}")
            elif self.func_ret != "VOID":
                self.error(node, f"function must return {self.func_ret}")
        elif k == "Print":
            for a in node.children:
                self.expr(a)
        elif k == "Read":
            sym = self.scope.lookup(node.value)
            if not sym:
                self.error(node, f"undeclared variable '{node.value}'")
            if sym.size is not None:
                self.error(node, "cannot READ a whole array")
            node.slot = sym.slot
        elif k == "Block":
            self.push()
            for s in node.children:
                self.stmt(s)
            self.pop()
        elif k == "ExprStmt":
            self.expr(node.children[0])
        else:
            raise SemanticError(f"unknown statement node {k}")

    # ---- expressions ---------------------------------------------
    def expr(self, node):
        k = node.kind
        if k == "Lit":
            v = node.value
            if isinstance(v, bool):      t = "BOOL"
            elif isinstance(v, int):     t = "INT"
            elif isinstance(v, float):   t = "FLOAT"
            elif isinstance(v, str) and len(v) == 1: t = "CHAR"
            else:                        t = "STR"
            # careful: STR literal vs CHAR literal are distinguished in lexer
            if node.rawtype:
                t = node.rawtype
            node.attr = t
            return t
        if k == "Var":
            sym = self.scope.lookup(node.value)
            if not sym:
                self.error(node, f"undeclared variable '{node.value}'")
            if sym.kind == "func":
                self.error(node, f"'{node.value}' is a function; did you mean to call it?")
            if sym.size is not None:
                self.error(node, f"'{node.value}' is an array; use {node.value}[i]")
            node.attr = sym.stype
            node.slot = sym.slot
            return sym.stype
        if k == "Index":
            sym = self.scope.lookup(node.value)
            if not sym:
                self.error(node, f"undeclared array '{node.value}'")
            if sym.size is None:
                self.error(node, f"'{node.value}' is not an array")
            node.slot = sym.slot
            it = self.expr(node.children[0])
            if it != "INT":
                self.error(node.children[0], "array index must be INT")
            node.attr = sym.stype
            return sym.stype
        if k == "BinOp":
            lt = self.expr(node.children[0])
            rt = self.expr(node.children[1])
            op = node.value
            if op in ("AND", "OR"):
                if lt != "BOOL" or rt != "BOOL":
                    self.error(node, f"logical operator needs BOOL, got {lt} and {rt}")
                node.attr = "BOOL"
                return "BOOL"
            if op in ("==", "!="):
                if lt != rt and not (lt in ARITH and rt in ARITH) and \
                   not (lt == "CHAR" and rt == "STR"):
                    self.error(node, f"cannot compare {lt} with {rt}")
                node.attr = "BOOL"
                return "BOOL"
            if op in ("<", ">", "<=", ">="):
                if lt not in NUMERIC or rt not in NUMERIC:
                    self.error(node, f"cannot order {lt} and {rt}")
                node.attr = "BOOL"
                return "BOOL"
            # arithmetic
            if op == "%" and (lt != "INT" or rt != "INT"):
                self.error(node, "% needs INT operands")
            if lt not in NUMERIC or rt not in NUMERIC:
                self.error(node, f"arithmetic on non-numeric types {lt} and {rt}")
            node.attr = "FLOAT" if "FLOAT" in (lt, rt) else "INT"
            return node.attr
        if k == "UnOp":
            t = self.expr(node.children[0])
            if node.value == "NOT":
                if t != "BOOL":
                    self.error(node, f"NOT needs BOOL, got {t}")
                node.attr = "BOOL"
                return "BOOL"
            if node.value == "-":
                if t not in NUMERIC:
                    self.error(node, f"unary minus needs number, got {t}")
                node.attr = t
                return t
        if k == "Call":
            fname = node.value
            sym = self.functions.get(fname)
            if not sym:
                self.error(node, f"undefined function '{fname}'")
            args = node.children
            if len(args) != len(sym.params):
                self.error(node, f"'{fname}' expects {len(sym.params)} arg(s), got {len(args)}")
            for a, pt in zip(args, sym.params):
                at = self.expr(a)
                if not self.assignable(pt, at):
                    self.error(a, f"argument type {at} does not match parameter {pt}")
            node.attr = sym.ret
            return sym.ret
        raise SemanticError(f"unknown expression node {k}")

    # ---- rules ----------------------------------------------------
    @staticmethod
    def assignable(target, source):
        """Type equivalence + implicit conversion rules."""
        if target == source:
            return True
        if target == "FLOAT" and source == "INT":   # int -> float widening
            return True
        if target == "CHAR" and source == "INT":    # char <-> int (ASCII)
            return True
        if target == "INT" and source == "CHAR":
            return True
        return False


def analyze(root):
    return Analyzer().analyze(root)
