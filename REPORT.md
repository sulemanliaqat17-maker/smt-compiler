# SMT Compiler — Phase-by-Phase Report

Compiler Construction Project — Team SMT
(M. Suleman · M. Sumair · Hafiz Taha)

---

## Phase 1: Language Specification and Grammar Design

### 1.1 Language overview

**SMT** is a small structured programming language. Its three signature
keywords come from our names:

| Keyword | Meaning |
|---------|---------|
| `SULEMAN` | opens every program (like `BEGIN`) |
| `TAHA` | closes every program (like `END`) |
| `SUMAIR` | output statement (like `print`) |

Supports: 5 data types, variables, all required operators, `IF/OTHERWISE`,
`SWITCH/CASE/DEFAULT`, `FOR/WHILE/DO-WHILE`, functions with parameters and
`RETURN`, arrays (declaration, initialization, indexing), `READ`/`SUMAIR`
I/O, comments, and nested blocks with proper scoping.

### 1.2 Formal grammar (BNF / Backus–Naur Form)

```
<program>       ::= SULEMAN ID <stmt_list> TAHA

<stmt_list>     ::= <stmt> <stmt_list> | ε

<stmt>          ::= <decl> | <assign_or_call> | <if_stmt> | <switch_stmt>
                  | <for_stmt> | <while_stmt> | <do_while_stmt>
                  | <func_def> | <return_stmt> | <print_stmt>
                  | <read_stmt> | <block>

<block>         ::= { <stmt_list> }

<decl>          ::= <type> ID ;
                  | <type> ID = <expr> ;
                  | <type> ID [ INT ] ;
                  | <type> ID [ INT ] = { <expr_list> } ;
<type>          ::= INT | FLOAT | CHAR | STR | BOOL
<expr_list>     ::= <expr> { , <expr> }

<assign_or_call>::= ID = <expr> ;
                  | ID <comp_op> <expr> ;
                  | ID [ <expr> ] = <expr> ;
                  | ID [ <expr> ] <comp_op> <expr> ;
                  | ID ( <args> ) ;
<comp_op>       ::= = | += | -= | *= | /= | %=

<if_stmt>       ::= IF ( <expr> ) <stmt> [ OTHERWISE <stmt> ]
<switch_stmt>   ::= SWITCH ( <expr> ) { <case_list> [ <default_clause> ] }
<case_list>     ::= CASE <const> : <stmt_list> <case_list> | ε
<default_clause>::= DEFAULT : <stmt_list>
<const>         ::= INT | FLOAT | CHAR | STR | TRUE | FALSE

<for_stmt>      ::= FOR ( <for_init> ; <expr> ; <for_update> ) <stmt>
<for_init>      ::= <type> ID = <expr> | ID = <expr>
<for_update>    ::= ID <comp_op> <expr>
<while_stmt>    ::= WHILE ( <expr> ) <stmt>
<do_while_stmt> ::= DO <stmt> WHILE ( <expr> ) ;

<func_def>      ::= FUNCTION <type> ID ( <params> ) <block>
<params>        ::= <type> ID ( , <type> ID )* | ε
<return_stmt>   ::= RETURN [ <expr> ] ;
<print_stmt>    ::= SUMAIR ( [ <expr> ( , <expr> )* ] ) ;
<read_stmt>     ::= READ ( ID ) ;

<expr>          ::= <or_expr>
<or_expr>       ::= <and_expr> ( OR <and_expr> )*
<and_expr>      ::= <not_expr> ( AND <not_expr> )*
<not_expr>      ::= NOT <not_expr> | <rel_expr>
<rel_expr>      ::= <add_expr> [ <relop> <add_expr> ]
<add_expr>      ::= <mul_expr> ( ( + | - ) <mul_expr> )*
<mul_expr>      ::= <unary_expr> ( ( * | / | % ) <unary_expr> )*
<unary_expr>    ::= - <unary_expr> | <primary>
<primary>       ::= ID | INT | FLOAT | CHAR | STR | TRUE | FALSE
                  | ( <expr> ) | ID ( <args> ) | ID [ <expr> ]
<args>          ::= <expr> ( , <expr> )* | ε
<relop>         ::= == | != | < | > | <= | >=
```

### 1.3 Operator precedence and associativity

Precedence **low → high** (encoded directly in the grammar layers):

| Level | Operators | Assoc. | Grammar layer |
|------:|-----------|--------|---------------|
| 1 | `OR` | left | `<or_expr>` |
| 2 | `AND` | left | `<and_expr>` |
| 3 | `NOT` (prefix) | right | `<not_expr>` |
| 4 | `== != < > <= >=` | non-assoc | `<rel_expr>` |
| 5 | `+ -` | left | `<add_expr>` |
| 6 | `* / %` | left | `<mul_expr>` |
| 7 | unary `-` | right | `<unary_expr>` |
| 8 | `( ) [ ]` calls, indexing | — | `<primary>` |

Relational operators are **non-associative**: `a < b < c` parses as
`(a<b)<c`, and the type checker rejects it (BOOL < INT is an error).

### 1.4 Grammar ambiguity and how it is resolved

1. **Dangling-else problem.** The rule
   `IF (e) stmt [ OTHERWISE stmt ]` is classically ambiguous:
   `IF a IF b S1 OTHERWISE S2` could attach `OTHERWISE` to either `IF`.
   **Resolution:** we adopt the conventional deterministic rule —
   `OTHERWISE` binds to the *nearest* `IF` that has no `OTHERWISE` yet.
   The recursive-descent parser gets this for free: it parses the
   inner `IF` (including its `OTHERWISE`) completely *before* looking
   for an outer `OTHERWISE`. Our coding style always uses braces
   `{ ... }`, which makes the binding visually obvious.
2. **Expression ambiguity** is removed by layering the expression rules
   (one layer per precedence level) — there is exactly one parse.
3. **`ID` ambiguity** (`x = 5;` vs `f(2);` vs `a[i] = 1;`): resolved by
   one-token lookahead after the `ID` (factoring, see Phase 3).

### 1.5 Chomsky hierarchy classification

| Part of the language | Type | Justification |
|----------------------|------|---------------|
| Token structure (identifiers, numbers, strings, comments) | **Type 3 — regular** | described by regular expressions, recognized by finite automata in the lexer |
| The grammar above | **Type 2 — context-free** | every production has exactly **one** nonterminal on the left-hand side and needs no context; recognized by a pushdown automaton (our parser = recursive calls = a stack) |
| Semantic rules (“declare before use”, type compatibility) | Type 1 — context-sensitive | *cannot* be expressed by a CF grammar — this is exactly why the compiler needs Phase 4 after parsing |

### 1.6 Compiler architecture

```
source .smt
   │
   ▼
[Phase 2] lexer.py        → tokens
   ▼
[Phase 3] parser.py       → AST (syntax tree)
   ▼
[Phase 4] semantic.py     → typed AST + symbol table (errors reported)
   ▼
[Phase 5] tac.py          → three-address code (TAC)
   ▼
[Phase 6] optimizer.py    → optimized TAC (+ basic blocks)
   ▼
[Phase 7] codegen.py      → target code (stack-machine assembly)
   ▼
[Phase 7] vm.py           → simulated execution / output
```

---

## Phase 2: Lexical Analysis (lexer.py)

### 2.1 Regular expressions for tokens

```
identifier   : [A-Za-z_][A-Za-z0-9_]*
integer      : [0-9]+
float        : [0-9]+ "." [0-9]+          (at most one dot)
string       : '"' ( [^"\n] | '\\' . )* '"'
char         : "'" ( [^'\\] | '\\' . ) "'"
line comment : "//" [^\n]*
block comment: "/*" .* "*/"               (non-nested)
operators    : == != >= <= += -= *= /= %= && || + - * / % = < > ! ( ) { } [ ] ; , :
```

### 2.2 Tokens produced

`BEGIN` (SULEMAN) · `END` (TAHA) · `PRINT` (SUMAIR) · `READ` ·
`INT FLOAT CHAR STR BOOL` · `IF ELSE(SWITCH→…) SWITCH CASE DEFAULT` ·
`FOR WHILE DO` · `FUNCTION RETURN` · `AND OR NOT` · `TRUE FALSE` ·
`ID` · `INT/FLOAT` literals · `STR/CHAR` literals · `OP` · `DELIM` · `EOF`.

### 2.3 Recognition algorithm (FSM + maximal munch)

The scanner walks the buffered source one character at a time and moves
between states:

* state *normal* — skip whitespace/comments; dispatch on first character
  (digit → number state, letter/`_` → identifier state, `"` → string state …)
* **maximal munch** (longest-match rule): operators are tried longest
  first, so `==` is one token (not two `=`), `<=` beats `<`, `+=` beats `+`.
  Example: `a==b` → `ID(a) OP(==) ID(b)`.
* **keyword vs identifier:** after scanning a word we look it up in the
  `KEYWORDS` table — `SUMAIR` becomes the reserved token `PRINT`, never an
  ordinary identifier (the same rule the assignment gives for `DISPLAY`).
* comments are skipped entirely (they produce no tokens).

### 2.4 Lexical errors handled

| Error | Message example |
|-------|-----------------|
| illegal character | `line 3: illegal character '@'` |
| unterminated string | `line 2: unterminated string` |
| bad char literal | `line 4: bad char literal` |
| unterminated block comment | `line 1: unterminated block comment` |

---

## Phase 3: Syntax Analysis (parser.py)

### 3.1 Technique: recursive descent (LL(1))

One Python method per nonterminal (`expr()`, `if_stmt()`, `decl()` …);
the parser looks **one token ahead** to choose a production. This is a
hand-written LL(1) parser — a pushdown automaton whose stack is the call
stack. The grammar in Phase 1 was written specifically to be LL(1).

### 3.2 FIRST and FOLLOW sets (expression sub-grammar)

```
FIRST(primary)   = { ID, INT, FLOAT, CHAR, STR, TRUE, FALSE, '(' }
FIRST(unary)     = { '-' } ∪ FIRST(primary)
FIRST(mul_expr)  = FIRST(unary)
FIRST(add_expr)  = FIRST(mul_expr)
FIRST(rel_expr)  = FIRST(add_expr)
FIRST(not_expr)  = { NOT } ∪ FIRST(rel_expr)
FIRST(and_expr)  = FIRST(not_expr)
FIRST(or_expr)   = FIRST(and_expr)
FIRST(expr)      = FIRST(or_expr)

FOLLOW(expr)     = FOLLOW(or_expr)  = { ')', ']', ';', ',' }
FOLLOW(and_expr) = { OR } ∪ FOLLOW(or_expr)
FOLLOW(not_expr) = { AND, OR, ')', ']', ';', ',' }
FOLLOW(rel_expr) = FOLLOW(not_expr)
FOLLOW(add_expr) = { '==','!=','<','>','<=' } ∪ FOLLOW(rel_expr)
FOLLOW(mul_expr) = { '+', '-' } ∪ FOLLOW(add_expr)
FOLLOW(unary)    = { '*', '/', '%' } ∪ FOLLOW(mul_expr)
FOLLOW(primary)  = FOLLOW(unary)
```

Statement-level: `FIRST(stmt) = { INT, FLOAT, CHAR, STR, BOOL, ID, IF,
SWITCH, FOR, WHILE, DO, FUNCTION, RETURN, SUMAIR, READ, '{' }` — all
mutually disjoint, and `FIRST(decl) ∩ FIRST(assign_or_call) = ∅`
(type keywords vs `ID`), so statement choice is LL(1).

### 3.3 Left-recursion elimination

Our expression grammar contains **no left recursion** — every potentially
recursive rule is written *iteratively* (the standard elimination):
`E → E + T | T` becomes `add_expr → mul_expr ( + mul_expr )*`.
Therefore no left-recursion elimination pass is needed at run time; the
form is already the eliminated form.

### 3.4 Left factoring

Two places where alternatives share a prefix:

1. **Statements starting with `ID`:**
   `stmt → ID = expr ; | ID [ expr ] … | ID ( args ) ;`
   → factored: `ID` is consumed once, then one-token lookahead decides
   (`=` → assignment, `[` → array assignment, `(` → call).
2. **`primary → ID | ID ( args ) | ID [ expr ]`**
   → factored: `primary → ID tail | …`, with
   `tail → ( args ) | [ expr ] | ε`.
   LL(1) holds because `'('` and `'['` are **not** in `FOLLOW(primary)`
   (checked above: `FOLLOW(primary)` = `{ * / % + - relop AND OR ) ] ; , }`),
   so the ε-choice is unambiguous.

### 3.5 Dangling-else resolution

See §1.4: `OTHERWISE` binds to the nearest unmatched `IF`; the parser
implements this naturally (inner statement fully parsed first) and our
style guide requires braces.

### 3.6 Syntax error detection and recovery

Errors raise `ParseError` with line number and the offending token:

```
line 3: expected ';' but got END 'TAHA'
line 5: program not closed with TAHA
line 2: unclosed block '{'
```

Parsing stops at the first syntax error (no cascade of bogus errors).

### 3.7 Relation to LR parsing (study notes)

Bottom-up alternatives construct item sets and parse tables:

* **LR(0)** — item sets with no lookaheads; conflicts cannot be resolved.
* **SLR(1)** — uses `FOLLOW(A)` to decide reduce actions; simple but
  conservative (uses the FOLLOW sets computed in §3.2).
* **CLR(1)** — full LR(1) lookaheads: most powerful, largest tables.
* **LALR(1)** — merges CLR(1) states with the same core; the practical
  default (**YACC/Bison use LALR(1)**).

Our grammar is LR-parsable, but a recursive-descent parser was chosen
because it is (a) simple to write and read, (b) LL(1) matches our
layered grammar, and (c) attaching AST-building actions
(syntax-directed translation) is trivial inside each method.

---

## Phase 4: Syntax-Directed Translation & Semantic Analysis

### 4.1 Abstract Syntax Tree

`parser.py` builds an AST (`ast_nodes.Node`) instead of a parse tree:
punctuation (`;`, `(`, `)`) and single-child chains are dropped.
`--ast` prints the tree:

```
Program  value='small'
  Decl  value=('INT', 'a')
    BinOp  value='+'
      Lit  value=2
      Lit  value=3
  If
    BinOp  value='>'
      Var  value='a'
      Lit  value=4
    Block …
```

### 4.2 SDD / SDD schemes, S- and L-attributed definitions

**Syntax-Directed Definition (SDD)** — grammar rules + semantic rules:

```
(1) primary → INT                { primary.type := INT }              [synthesized]
(2) expr → expr1 + term          { if numeric(expr1.type, term.type)
                                     expr.type := (FLOAT ∈ types) ? FLOAT : INT
                                   else error }                       [synthesized]
(3) decl → type ID = expr        { symtab.insert(ID.lexeme, type);
                                   check(expr.type ≈ type) }          [inherited type from left sibling]
(4) call → ID ( args )           { check arg count/types against ID's signature }
```

* Rules (1)(2)(4) are **synthesized** attributes (`type` of a node depends
  only on its children) ⇒ the definition is **S-attributed**; evaluation is
  a **post-order** walk of the AST — exactly what `semantic.expr()` does
  (it returns `node.attr` after visiting children).
* Rule (3) has an attribute (`type` coming from the left sibling `type`)
  ⇒ **L-attributed**; it can be evaluated in one left-to-right pass while
  descending the tree — which is what `semantic.stmt()` does.
* Because L-attributed ⊇ S-attributed evaluation is possible in a single
  top-down pass, our implementation evaluates **all attributes during one
  traversal of the AST** (the SDT scheme is *actions embedded in the
  recursive-descent parser's semantic pass*).

### 4.3 Symbol table and scope management

* Stack of hash tables: `global scope → function scope (params) → block scopes`.
  Entering `{ … }` pushes a scope, leaving pops it (`Scope.define/lookup`
  walks the chain outward).
* Each declaration receives a **unique storage slot** so shadowing works:
  * global `x` → `x`
  * function-local → `fact.x`
  * shadowed again inside a block → `fact.x_2`
* Functions are registered in a **first pass**, so they may be called
  before their definition (mutual/recursion friendly).
* `--symbols` prints the table:

```
a                INT      var
factorial        FUNC     params=['INT'] returns='INT'
```

### 4.4 Type checking rules

| Construct | Rule | Error example |
|-----------|------|---------------|
| arithmetic `+ - * / %` | both operands numeric (INT/FLOAT/CHAR); result FLOAT if either FLOAT else INT; `%` needs INT | `x = "s" + 1` |
| relational `< > <= >=` | both numeric → BOOL | `if ("a" < "b")` |
| equality `== !=` | same type or numeric mix → BOOL | — |
| `AND OR NOT` | operands must be BOOL | `if (5 AND x)` |
| condition of IF/WHILE/FOR | must be BOOL | `if (x)` → `IF condition must be BOOL, got INT` |
| assignment | exact type, or **widening** INT→FLOAT, CHAR↔INT | `x = "hello"` → `'x' is INT, cannot assign STR` |
| array index | must be INT | `a["i"]` |
| array init | count ≤ size, each element assignable | 6 initializers in `a[5]` |
| SWITCH | expr numeric or STR; each CASE same type; no duplicate CASE | two `CASE 3:` |
| function call | argument count + per-argument type (with widening) | `add(1,2,3)` |
| RETURN | matches function’s declared type; only inside a function | `RETURN "x"` from INT function |
| declarations | no redeclaration in same scope; use requires declaration | `undeclared variable 'y'` |

### 4.5 Type equivalence and conversion

* **Equivalence:** structural-by-name: `INT ≡ INT`, `FLOAT ≡ FLOAT` …
  (no typedefs/aliasing in SMT).
* **Implicit conversion (widening only):** `INT → FLOAT`
  (`FLOAT f = 5;` is legal) and `CHAR ↔ INT` (ASCII arithmetic:
  `'A' + 1` → `66`). Narrowing `FLOAT → INT` is **rejected** —
  a program can never lose precision silently.

---

## Phase 5: Intermediate Code Generation — Three-Address Code (tac.py)

### 5.1 TAC instruction set

```
x = y op z        3-address arithmetic / relational / logical
x = y             copy                x = op y        unary (-, NOT)
x = y[i]          array load          y[i] = x        array store
L:                label               goto L
if t false goto L / if t true goto L  conditional jump
param x           push argument       x = call f, n   call with n args
return x / return                     print x / read x / nl
func f(p1,p2) / endfunc f             halt
```

Every instruction has at most three “addresses”.

### 5.2 Translation of constructs (real output)

**IF–ELSE** for `IF (a > 4) { SUMAIR("big"); } OTHERWISE { SUMAIR("small"); }`:

```
t$4 = a
t$5 = 4
t$6 = t$4 > t$5
if t$6 false goto ELSE1
t$7 = "big"
print t$7
nl
goto ENDIF2
ELSE1:
t$8 = "small"
print t$8
nl
ENDIF2:
```

**WHILE** → `TOP: <cond>; if t false END; <body>; goto TOP; END:`
**FOR** → `<init>; TOP: <cond>; if t false END; <body>; <update>; goto TOP; END:`
**DO-WHILE** → `TOP: <body>; <cond>; if t true TOP;` (test at the bottom)
**SWITCH** → evaluate the selector once into `t`, emit a chain of
`t == cᵢ → CASEᵢ` tests, `goto DEFAULT/END` if nothing matches, then each
case body followed by `goto END` — in SMT **each CASE breaks
automatically (no fallthrough)**, one of our language’s rules.
**Functions** → `func f(params) … endfunc`; calls push `param`s and use
`x = call f, n`. Recursion works because each activation gets a fresh
frame (Phase 7).
**Arrays** → declaration emits `x = array[n]` (allocation), initializer
elements emit `x[i] = v`, reads/writes emit `x = y[i]` / `y[i] = x`.

---

## Phase 6: Code Optimization (optimizer.py)

### 6.1 Basic blocks and control-flow graph

Leaders = first instruction, any instruction after a jump, any jump
target. `--blocks` shows the partition for the small example (4 blocks):

```
Block 0 (leader: 0): 2 instr     Block 1 (leader: 2): 3 instr
    t$6 = 5 > 4                      print "big"
    if t$6 false goto ELSE1          nl
                                     goto ENDIF2
Block 2 (leader: 5): 3 instr     Block 3 (leader: 8): 2 instr
    ELSE1:                           ENDIF2:
    print "small"                    halt
    nl
```

Control-flow edges: B0 → B1 (fall-through when condition true),
B0 → B2 (jump when false), B1 → B3, B2 → B3.
Optimization is applied **inside each straight-line block** (the
propagation environment is cleared at every label/jump), which is what
makes it provably safe.

### 6.2 Techniques implemented

| Technique | Example | Where |
|-----------|---------|-------|
| **Constant folding** | `t = 2 + 3 * 4` → `t = 14` (also folds `==`, `<`, `AND`…) | `_fold()` |
| **Constant propagation** | `t = 15; … t == 15` → `15 == 15` | `const` map |
| **Copy propagation** | `t$4 = a; t$6 = t$4 > 4` → `a > 4` | `copy` map |
| **Dead-code elimination** | `unused = 50` (never read) → deleted; unused temps deleted | global liveness count |

Calls/reads invalidate the maps (they may change any global), so
propagation never crosses a side effect.

### 6.3 Before / after comparison (examples/optimize.smt)

Source: `INT a = 2 + 3*4; INT unused = 10*5; INT b = a + 1;
IF (b == 15 AND a == 14) { SUMAIR(...) }`

| Metric | Before | After |
|--------|-------:|------:|
| TAC instructions | 38 | **12** |
| constant folds | — | 7 |
| propagated values | — | 14 |
| dead instructions removed | — | 26 |
| target instructions | 31 | **19** |

Optimized TAC core:

```
if True false goto ELSE1          ← whole condition computed at compile time
print "optimizer works: a = "
print 14
print " b = "
print 15
nl
…
```

Program output is identical before and after optimization — the
correctness check we always run (`main.py` re-executes the optimized code).

---

## Phase 7: Target Code Generation (codegen.py + vm.py)

### 7.1 Target machine and instruction set

Target = a **stack machine** (a mini-JVM). One operand is always the top
of the stack. 30 instructions:

| Group | Instructions |
|-------|--------------|
| data | `LOAD x` `STORE x` `PUSH v` `POP` |
| arrays | `ALLOC a,n` `LOADIDX a` `STOREIDX a` |
| arithmetic | `ADD SUB MUL DIV MOD NEG` |
| logic/compare | `AND OR NOT` `EQ NE LT GT LE GE` |
| control | `JMP L` `JZ L` `JNZ L` |
| functions | `CALL f` `RET` `GETRET` `SETRET` |
| I/O & end | `PRINT` `NL` `READ` `HALT` |

### 7.2 Instruction selection (TAC → target) and cost

| TAC | Target code | Cost |
|-----|-------------|-----:|
| `t = a + b` | `LOAD a; LOAD b; ADD; STORE t` | 4 |
| `t = 5` | `PUSH 5; STORE t` | 2 |
| `t = a` | `LOAD a; STORE t` | 2 |
| `t = a[i]` | `LOAD i; LOADIDX a; STORE t` | 3 |
| `a[i] = v` | `LOAD i; LOAD v; STOREIDX a` | 3 |
| `if t false L` | `LOAD t; JZ L` | 2 |
| `goto L` / `L:` | `JMP L` / `L:` | 1 / 0 (pseudo) |
| `print t` + `nl` | `LOAD t; PRINT; NL` | 3 |
| `x = call f, n` | `PUSH` each param… `CALL f; GETRET; STORE x` | 3 + 1/param |

“Instruction cost” = number of target instructions generated per TAC
instruction (`main.py` computes it; average ≈ 3).

Real output for the small example (fully optimized):

```
PUSH true          ← condition folded at compile time
JZ ELSE1
PUSH "big"
PRINT
NL
JMP ENDIF2
ELSE1:
PUSH "small"
PRINT
NL
ENDIF2:
HALT
```

### 7.3 Register allocation — design discussion

Our target is a **stack machine**, so the classical register-allocation
problem is intentionally avoided: there is exactly one working register —
the *accumulator* (top of stack) — and every intermediate value lives in
memory instead:

* **user variables** → global memory slots (`x`, `fact.n`)
* **compiler temporaries** → `t$1, t$2 …` in the *current activation frame*

If we had chosen a register machine, the natural extension would be:
assign the first 6 temporaries of each function to `R1…R6` (linear-scan /
first-use order), spill the rest to frame slots, and keep `R0` as the
return register — the frame design already isolates activations, so this
is a local change inside `codegen.py`. We trade a few extra
`LOAD/POP` instructions for a *much* simpler and obviously correct
instruction selector — a classic time-vs-speed engineering trade-off.

### 7.4 Activation records (why recursion works)

`CALL` pushes a **fresh frame**; `RET` pops it:

* temporaries (`t$…`) and function locals/params (`fact.n`) contain
  `.` or `$` → stored in the **current frame**
* plain names (`x`) → shared global memory

So in `factorial(5)` each nested activation has its own `t$34` and its
own `fact.n` — the exact bug that makes naive compilers fail on
recursion is designed out.

### 7.5 Executing the target code (the VM)

`vm.py` is a simulator: program counter, operand stack, call stack,
frames, label table. It also performs **runtime checks**:

```
index 10 out of bounds for a[3]
division by zero
step limit exceeded (infinite loop?)
```

`main.py` compiles, optimizes, generates target code and immediately runs
it on the VM — every example in `examples/` is a full end-to-end test.
