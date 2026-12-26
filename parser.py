"""Phase 3: Syntax Analysis - Recursive Descent Parser (LL(1) style).

Grammar (BNF, simplified):

program      -> SULEMAN ID stmts TAHA
stmts        -> stmt*
stmt         -> decl | assign | if | switch | for | while | dowhile
              | func | return | print | read | block
block        -> { stmts }
decl         -> type ID [ '[' INT ']' ] [ '=' expr ] ';'   (array: ID '[' INT ']' '=' { ... } optional)
type         -> INT | FLOAT | CHAR | STR | BOOL
assign       -> lvalue ( '=' | '+=' | '-=' | '*=' | '/=' | '%=' ) expr ';'
if           -> IF '(' expr ')' stmt [ OTHERWISE stmt ]
switch       -> SWITCH '(' expr ')' '{' (CASE const ':' stmts)* [DEFAULT ':' stmts] '}'
for          -> FOR '(' (decl_nosemi | assign_nosemi) expr ';' assign_nosemi ')' stmt
while        -> WHILE '(' expr ')' stmt
dowhile      -> DO stmt WHILE '(' expr ')'
func         -> FUNCTION type ID '(' [params] ')' block
return       -> RETURN [expr] ';'
print        -> SUMAIR '(' [expr (',' expr)*] ')' ';'
read         -> READ '(' ID ')' ';'

expr         -> or
or           -> and ( (OR | '||') and )*
and          -> not ( (AND | '&&') not )*
not          -> (NOT | '!') not | rel
rel          -> add ( ('=='|'!='|'<'|'>'|'<='|'>=') add )?
add          -> mul ( ('+'|'-') mul )*
mul          -> unary ( ('*'|'/'|'%') unary )*
unary        -> '-' unary | primary
primary      -> INT | FLOAT | CHAR | STR | TRUE | FALSE | ID
              | ID '(' [expr (',' expr)*] ')'      -- function call
              | ID '[' expr ']'                    -- array access
              | '(' expr ')'
"""

from ast_nodes import Node
from lexer import tokenize, LexError


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0

    # ---- helpers -------------------------------------------------
    def peek(self):
        return self.toks[self.pos]

    def next(self):
        t = self.toks[self.pos]
        if t.type != "EOF":
            self.pos += 1
        return t

    def expect(self, type_, msg=None):
        t = self.peek()
        if t.type != type_:
            raise ParseError(
                f"line {t.line}: expected {msg or type_} but got {t.type} '{t.value}'"
            )
        return self.next()

    def accept(self, type_):
        if self.peek().type == type_:
            return self.next()
        return None

    # ---- program -------------------------------------------------
    def parse(self):
        self.expect("BEGIN", "'SULEMAN' must start the program")
        name = self.expect("ID", "program name")
        stmts = []
        while self.peek().type != "END":
            if self.peek().type == "EOF":
                raise ParseError(f"line {name.line}: program not closed with TAHA")
            stmts.append(self.stmt())
        self.expect("END")
        return Node("Program", stmts, value=name.value, line=name.line)

    # ---- statements ----------------------------------------------
    def stmt(self):
        t = self.peek()
        k = t.type
        if k in ("INT", "FLOAT", "CHAR", "STR", "BOOL"):
            return self.decl()
        if k == "IF":
            return self.if_stmt()
        if k == "SWITCH":
            return self.switch_stmt()
        if k == "FOR":
            return self.for_stmt()
        if k == "WHILE":
            return self.while_stmt()
        if k == "DO":
            return self.dowhile_stmt()
        if k == "FUNCTION":
            return self.func()
        if k == "RETURN":
            self.next()
            expr = None if self.peek().type == "DELIM" and self.peek().value == ";" \
                   else self.expr()
            self.expect("DELIM", "';'")
            return Node("Return", [expr] if expr else [], line=t.line)
        if k == "PRINT":
            self.next()
            self.expect("DELIM", "'('")
            args = []
            if self.peek().value != ")":
                args.append(self.expr())
                while self.peek().type == "DELIM" and self.peek().value == ",":
                    self.next()
                    args.append(self.expr())
            self.expect("DELIM", "')'")
            self.expect("DELIM", "';'")
            return Node("Print", args, line=t.line)
        if k == "READ":
            self.next()
            self.expect("DELIM", "'('")
            var = self.expect("ID", "variable name")
            self.expect("DELIM", "')'")
            self.expect("DELIM", "';'")
            return Node("Read", [], value=var.value, line=t.line)
        if k == "DELIM" and t.value == "{":
            return self.block()
        if k == "ID":
            return self.assign_or_call()
        raise ParseError(f"line {t.line}: unexpected {t.type} '{t.value}'")

    def block(self):
        start = self.expect("DELIM", "'{'")
        stmts = []
        while not (self.peek().type == "DELIM" and self.peek().value == "}"):
            if self.peek().type == "EOF":
                raise ParseError(f"line {start.line}: unclosed block '{{'")
            stmts.append(self.stmt())
        self.expect("DELIM", "'}'")
        return Node("Block", stmts, line=start.line)

    def type_tok(self):
        t = self.peek()
        if t.type not in ("INT", "FLOAT", "CHAR", "STR", "BOOL"):
            raise ParseError(f"line {t.line}: expected type, got '{t.value}'")
        return self.next()

    def decl(self):
        ty = self.type_tok()
        name = self.expect("ID", "variable name")
        # array declaration: INT a[5];
        if self.peek().type == "DELIM" and self.peek().value == "[":
            self.next()
            size = self.expect("INT", "array size")
            self.expect("DELIM", "']'")
            init = None
            if self.peek().type == "OP" and self.peek().value == "=":
                self.next()
                self.expect("DELIM", "'{'")
                elems = [self.expr()]
                while self.peek().type == "DELIM" and self.peek().value == ",":
                    self.next()
                    elems.append(self.expr())
                self.expect("DELIM", "'}'")
                init = elems
            self.expect("DELIM", "';'")
            return Node("Decl", [init] if init else [], value=(ty.value, name.value),
                        line=ty.line, size=size.value)
        node = Node("Decl", [], value=(ty.value, name.value), line=ty.line)
        if self.peek().type == "OP" and self.peek().value == "=":
            self.next()
            node.children.append(self.expr())
        self.expect("DELIM", "';'")
        return node

    def assign_or_call(self):
        name = self.next()
        # function call used as a statement: f(...);
        if self.peek().type == "DELIM" and self.peek().value == "(":
            args = self.call_args()
            self.expect("DELIM", "';'")
            return Node("ExprStmt", [Node("Call", args, value=name.value, line=name.line)],
                        line=name.line)
        # array element assignment: a[i] = expr;
        if self.peek().type == "DELIM" and self.peek().value == "[":
            self.next()
            idx = self.expr()
            self.expect("DELIM", "']'")
            op = self.expect("OP", "assignment operator").value
            if op not in ("=", "+=", "-=", "*=", "/=", "%="):
                raise ParseError(f"line {name.line}: bad assignment operator {op}")
            val = self.expr()
            self.expect("DELIM", "';'")
            return Node("Assign", [idx, val], value="[]", aop=op,
                        name=name.value, line=name.line)
        op = self.expect("OP", "assignment operator").value
        if op not in ("=", "+=", "-=", "*=", "/=", "%="):
            raise ParseError(f"line {name.line}: bad assignment operator {op}")
        val = self.expr()
        self.expect("DELIM", "';'")
        return Node("Assign", [val], value=op, name=name.value, line=name.line)

    def call_args(self):
        self.expect("DELIM", "'('")
        args = []
        if self.peek().value != ")":
            args.append(self.expr())
            while self.peek().type == "DELIM" and self.peek().value == ",":
                self.next()
                args.append(self.expr())
        self.expect("DELIM", "')'")
        return args

    def if_stmt(self):
        t = self.next()
        self.expect("DELIM", "'('")
        cond = self.expr()
        self.expect("DELIM", "')'")
        then = self.stmt()
        els = None
        if self.peek().type == "ELSE":
            self.next()
            els = self.stmt()
        return Node("If", [cond, then] + ([els] if els else []), line=t.line)

    def switch_stmt(self):
        t = self.next()
        self.expect("DELIM", "'('")
        expr = self.expr()
        self.expect("DELIM", "')'")
        self.expect("DELIM", "'{'")
        cases, default = [], None
        while self.peek().type != "DELIM" or self.peek().value != "}":
            if self.peek().type == "CASE":
                self.next()
                ct = self.peek()
                if ct.type not in ("INT", "FLOAT", "CHAR", "STR", "TRUE", "FALSE"):
                    raise ParseError(f"line {ct.line}: CASE needs a constant, got '{ct.value}'")
                const = self.next()
                self.expect("DELIM", "':'")
                body = []
                while self.peek().type not in ("CASE", "DEFAULT") and \
                      not (self.peek().type == "DELIM" and self.peek().value == "}"):
                    body.append(self.stmt())
                cases.append(Node("Case", body, value=const.value, line=const.line))
            elif self.peek().type == "DEFAULT":
                d = self.next()
                self.expect("DELIM", "':'")
                body = []
                while not (self.peek().type == "DELIM" and self.peek().value == "}"):
                    body.append(self.stmt())
                default = Node("Default", body, line=d.line)
            else:
                tt = self.peek()
                raise ParseError(f"line {tt.line}: expected CASE/DEFAULT, got '{tt.value}'")
        self.expect("DELIM", "'}'")
        kids = [expr] + cases + ([default] if default else [])
        return Node("Switch", kids, line=t.line)

    def for_stmt(self):
        t = self.next()
        self.expect("DELIM", "'('")
        # init: either declaration (INT i = 0) or assignment (i = 0)
        if self.peek().type in ("INT", "FLOAT", "CHAR", "STR", "BOOL"):
            ty = self.type_tok()
            var = self.expect("ID", "loop variable")
            self.expect("OP", "'='")
            start = self.expr()
            init = Node("Decl", [start], value=(ty.value, var.value), line=ty.line)
        else:
            var = self.expect("ID", "loop variable")
            self.expect("OP", "'='")
            start = self.expr()
            init = Node("Assign", [start], value="=", name=var.value, line=var.line)
        self.expect("DELIM", "';'")
        cond = self.expr()
        self.expect("DELIM", "';'")
        var2 = self.expect("ID", "loop variable")
        uop = self.expect("OP", "assignment operator").value
        step = self.expr()
        upd = Node("Assign", [step], value=uop, name=var2.value, line=var2.line)
        self.expect("DELIM", "')'")
        body = self.stmt()
        return Node("For", [init, cond, upd, body], line=t.line)

    def while_stmt(self):
        t = self.next()
        self.expect("DELIM", "'('")
        cond = self.expr()
        self.expect("DELIM", "')'")
        body = self.stmt()
        return Node("While", [cond, body], line=t.line)

    def dowhile_stmt(self):
        t = self.next()
        body = self.stmt()
        self.expect("WHILE", "'WHILE'")
        self.expect("DELIM", "'('")
        cond = self.expr()
        self.expect("DELIM", "')'")
        self.expect("DELIM", "';'")
        return Node("DoWhile", [body, cond], line=t.line)

    def func(self):
        t = self.next()
        rty = self.type_tok()
        name = self.expect("ID", "function name")
        self.expect("DELIM", "'('")
        params = []
        if self.peek().value != ")":
            while True:
                pty = self.type_tok()
                pname = self.expect("ID", "parameter name")
                params.append(Node("Param", [], value=(pty.value, pname.value), line=pty.line))
                if not (self.peek().type == "DELIM" and self.peek().value == ","):
                    break
                self.next()
        self.expect("DELIM", "')'")
        body = self.block()
        return Node("Func", [body] + params, value=(rty.value, name.value), line=t.line)

    # ---- expressions ---------------------------------------------
    def expr(self):
        return self.or_expr()

    def or_expr(self):
        left = self.and_expr()
        while self.peek().type == "OR" or (self.peek().type == "OP" and self.peek().value == "||"):
            op = self.next()
            right = self.and_expr()
            left = Node("BinOp", [left, right], value="OR", line=op.line)
        return left

    def and_expr(self):
        left = self.not_expr()
        while self.peek().type == "AND" or (self.peek().type == "OP" and self.peek().value == "&&"):
            op = self.next()
            right = self.not_expr()
            left = Node("BinOp", [left, right], value="AND", line=op.line)
        return left

    def not_expr(self):
        if self.peek().type == "NOT" or (self.peek().type == "OP" and self.peek().value == "!"):
            t = self.next()
            return Node("UnOp", [self.not_expr()], value="NOT", line=t.line)
        return self.rel_expr()

    def rel_expr(self):
        left = self.add_expr()
        t = self.peek()
        if t.type == "OP" and t.value in ("==", "!=", "<", ">", "<=", ">="):
            self.next()
            right = self.add_expr()
            return Node("BinOp", [left, right], value=t.value, line=t.line)
        return left

    def add_expr(self):
        left = self.mul_expr()
        while self.peek().type == "OP" and self.peek().value in ("+", "-"):
            t = self.next()
            right = self.mul_expr()
            left = Node("BinOp", [left, right], value=t.value, line=t.line)
        return left

    def mul_expr(self):
        left = self.unary()
        while self.peek().type == "OP" and self.peek().value in ("*", "/", "%"):
            t = self.next()
            right = self.unary()
            left = Node("BinOp", [left, right], value=t.value, line=t.line)
        return left

    def unary(self):
        if self.peek().type == "OP" and self.peek().value == "-":
            t = self.next()
            return Node("UnOp", [self.unary()], value="-", line=t.line)
        return self.primary()

    def primary(self):
        t = self.peek()
        if t.type in ("INT", "FLOAT", "CHAR", "STR"):
            self.next()
            lit = Node("Lit", [], value=t.value, line=t.line)
            lit.rawtype = t.type
            return lit
        if t.type in ("TRUE", "FALSE"):
            self.next()
            lit = Node("Lit", [], value=(t.type == "TRUE"), line=t.line)
            lit.rawtype = "BOOL"
            return lit
        if t.type == "ID":
            self.next()
            if self.peek().type == "DELIM" and self.peek().value == "(":
                args = self.call_args()
                return Node("Call", args, value=t.value, line=t.line)
            if self.peek().type == "DELIM" and self.peek().value == "[":
                self.next()
                idx = self.expr()
                self.expect("DELIM", "']'")
                return Node("Index", [idx], value=t.value, line=t.line)
            return Node("Var", [], value=t.value, line=t.line)
        if t.type == "DELIM" and t.value == "(":
            self.next()
            e = self.expr()
            self.expect("DELIM", "')'")
            return e
        raise ParseError(f"line {t.line}: unexpected {t.type} '{t.value}' in expression")


def parse(source):
    """Lex + parse a source string, return AST root."""
    return Parser(tokenize(source)).parse()
