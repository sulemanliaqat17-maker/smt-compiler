"""Phase 6: Code Optimization on the TAC.

Implemented techniques (all simple and easy to explain):
  1. Constant folding      : t = 3 + 4        -> t = 7
  2. Constant propagation  : t = 5; x = t     -> x = 5
  3. Copy propagation      : t1 = x; y = t1   -> y = x
  4. Dead code elimination : t = a + b (t never used) -> removed

Also splits TAC into basic blocks (leaders) so we can show block structure.
Propagation is done per straight-line region (reset at labels/jumps),
which is exactly the basic-block discipline.
"""

from tac import TAC

ARITH = {"+", "-", "*", "/", "%"}
FOLD_OPS = ARITH | {"==", "!=", "<", ">", "<=", ">=", "AND", "OR"}


def split_blocks(code):
    """Split TAC into basic blocks. Returns list of (leader_index, [instrs])."""
    leaders = {0}
    for i, ins in enumerate(code):
        if ins.op == "label":
            leaders.add(i)
        if ins.op in ("goto", "if") and i + 1 < len(code):
            leaders.add(i + 1)
        if ins.op == "goto":
            for j, x in enumerate(code):
                if x.op == "label" and x.dst == ins.a1:
                    leaders.add(j)
        if ins.op == "if":
            for j, x in enumerate(code):
                if x.op == "label" and x.dst == ins.dst:
                    leaders.add(j)
    leaders = sorted(leaders)
    blocks = []
    for idx, start in enumerate(leaders):
        end = leaders[idx + 1] if idx + 1 < len(leaders) else len(code)
        blocks.append((start, code[start:end]))
    return blocks


def _is_const(v):
    return isinstance(v, (int, float, bool))


def _fold(op, a, b):
    try:
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        if op == "/":
            if b == 0: return None
            if isinstance(a, float) or isinstance(b, float): return a / b
            return int(a / b)          # integer division (truncate), same as VM
        if op == "%":
            if b == 0: return None
            return a % b
        if op == "==": return a == b
        if op == "!=": return a != b
        if op == "<":  return a < b
        if op == ">":  return a > b
        if op == "<=": return a <= b
        if op == ">=": return a >= b
        if op == "AND": return bool(a) and bool(b)
        if op == "OR":  return bool(a) or bool(b)
    except TypeError:
        return None
    return None


def optimize(code):
    """Run all four optimizations to a fixed point. Returns (code, stats)."""
    stats = {"folded": 0, "propagated": 0, "dead": 0}
    code = [TAC(i.op, i.a1, i.a2, i.dst, i.comment) for i in code]  # work on a copy

    changed = True
    while changed:
        changed = False
        const = {}   # name -> constant value
        copy = {}    # name -> other name

        def kill(name):
            """A variable was redefined: drop its facts AND aliases of it."""
            const.pop(name, None)
            for k in [k for k, v in copy.items() if v == name]:
                copy.pop(k)

        new_code = []
        for ins in code:
            if ins.op in ("label", "goto"):
                const.clear(); copy.clear()
                new_code.append(ins)
                continue

            def resolve(v):
                if not isinstance(v, str):
                    return v
                seen = set()
                while v in copy and v not in seen:
                    seen.add(v)
                    v = copy[v]
                if v in const:
                    return const[v]
                return v

            a1, a2 = resolve(ins.a1), resolve(ins.a2)

            # ---- 1. constant folding ----
            if ins.op in FOLD_OPS and _is_const(a1) and _is_const(a2):
                val = _fold(ins.op, a1, a2)
                if val is not None:
                    new_code.append(TAC("=", val, dst=ins.dst, comment="constant folding"))
                    kill(ins.dst)
                    if _is_const(val):
                        const[ins.dst] = val
                    stats["folded"] += 1
                    changed = True
                    continue

            new_ins = TAC(ins.op, a1, a2, ins.dst, ins.comment)
            if (a1, a2) != (ins.a1, ins.a2):
                stats["propagated"] += 1
                changed = True
            new_code.append(new_ins)

            # ---- record definitions (2 & 3: const/copy propagation) ----
            if ins.op == "=" and isinstance(ins.dst, str):
                if isinstance(a1, str) and a1.startswith("array["):
                    kill(ins.dst)                    # allocation: no value fact
                elif isinstance(a1, str):
                    kill(ins.dst)
                    copy[ins.dst] = a1               # copy propagation
                elif _is_const(a1):
                    kill(ins.dst)
                    const[ins.dst] = a1              # constant propagation
                else:
                    kill(ins.dst)
            elif ins.dst is not None and isinstance(ins.dst, str) and ins.op != "[]=":
                kill(ins.dst)
            # calls / reads may change anything -> clear everything
            if ins.op in ("call", "read", "[]=", "func", "halt"):
                const.clear(); copy.clear()

        code = new_code

        # ---- 4. dead code elimination ----
        used = set()
        for ins in code:
            if ins.op in ("label", "goto"):
                continue
            for v in (ins.a1, ins.a2):
                if isinstance(v, str):
                    used.add(v)
            if ins.op == "[]=":          # index lives in dst
                used.add(ins.dst)
            if ins.op in ("goto", "if"):
                used.add(ins.a1 if ins.op == "goto" else ins.dst)

        kept = []
        for ins in code:
            if (ins.op in FOLD_OPS or ins.op in ("=", "neg", "not", "=[]")) \
                    and isinstance(ins.dst, str) and ins.dst not in used:
                stats["dead"] += 1
                changed = True
                continue
            kept.append(ins)
        code = kept

    return code, stats


def block_report(code):
    """Human readable basic-block report for the report/viva."""
    blocks = split_blocks(code)
    lines = []
    for n, (start, instrs) in enumerate(blocks):
        lines.append(f"Block {n} (leader: {start}): {len(instrs)} instr")
        for ins in instrs:
            lines.append(f"    {ins}")
    return "\n".join(lines), len(blocks)
