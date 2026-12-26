"""Phase 4: Abstract Syntax Tree (AST) node definitions.

Every node has: kind, children, value, line + optional attributes
(size, name, attr, rawtype).
"""


class Node:
    def __init__(self, kind, children=None, value=None, line=0, **attrs):
        self.kind = kind          # e.g. 'BinOp', 'Assign', 'If'
        self.children = children or []
        self.value = value        # operator / identifier / literal / (type,name)
        self.line = line
        # optional attributes used by later phases
        self.size = None          # array size
        self.name = None          # variable name (Assign, Read, Index, Var...)
        self.attr = None          # inferred type (semantic analysis)
        self.rawtype = None       # literal's token type
        self.slot = None          # unique storage slot (semantic analysis)
        for k, v in attrs.items():
            setattr(self, k, v)

    def __repr__(self):
        v = f"  value={self.value!r}" if self.value is not None else ""
        return f"<{self.kind}{v}>"


def dump(node, indent=0):
    """Pretty-print the AST as a tree (Phase 4 deliverable)."""
    pad = "  " * indent
    v = f"  value={node.value!r}" if node.value is not None else ""
    t = f"  type={node.attr}" if node.attr else ""
    lines = [f"{pad}{node.kind}{v}{t}"]
    for c in node.children:
        if isinstance(c, Node):
            lines.append(dump(c, indent + 1))
        else:
            lines.append(f"{pad}  {c!r}")
    return "\n".join(lines)
