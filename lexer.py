"""Phase 2: Lexical Analysis (Tokenizer)
Language: SMT  (named after Suleman, M. Sumair, Taha)
Turns source text into a list of tokens.
"""

# Reserved keywords (our team names are keywords!)
KEYWORDS = {
    "SULEMAN": "BEGIN",      # program starts   (M. Suleman
    "TAHA": "END",           # program ends     (Hafiz Taha
    "SUMAIR": "PRINT",       # output           (M. Sumair
    "READ": "READ",          # input
    "INT": "INT", "FLOAT": "FLOAT", "CHAR": "CHAR", "STR": "STR", "BOOL": "BOOL",
    "IF": "IF", "OTHERWISE": "ELSE", "SWITCH": "SWITCH", "CASE": "CASE", "DEFAULT": "DEFAULT",
    "FOR": "FOR", "WHILE": "WHILE", "DO": "DO",
    "FUNCTION": "FUNCTION", "RETURN": "RETURN",
    "AND": "AND", "OR": "OR", "NOT": "NOT",
    "TRUE": "TRUE", "FALSE": "FALSE",
    "ANDTHEN": "AND", "ORELSE": "OR",   # alternate spellings allowed
}

# Multi-character operators, longest first (maximal munch)
OPERATORS = ["==", "!=", ">=", "<=", "+=", "-=", "*=", "/=", "%=", "&&", "||",
             "+", "-", "*", "/", "%", "=", "<", ">", "!", "(", ")", "{", "}",
             "[", "]", ";", ",", ":"]

DELIMS = set("(){}[];,.:")


class Token:
    def __init__(self, type_, value, line, col):
        self.type = type_      # e.g. 'INT', 'ID', 'NUMBER', 'OP'
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"({self.type}:{self.value})"


class LexError(Exception):
    pass


def tokenize(src):
    tokens = []
    i, line, col = 0, 1, 1
    n = len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            i += 1; line += 1; col = 1
            continue
        if c in " \t\r":
            i += 1; col += 1
            continue
        # comments: // line   and  /* block */
        if src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
            continue
        if src.startswith("/*", i):
            start = line
            i += 2
            while i < n and not src.startswith("*/", i):
                if src[i] == "\n":
                    line += 1; col = 1
                i += 1
            if i >= n:
                raise LexError(f"line {start}: unterminated block comment")
            i += 2
            continue
        # string literal
        if c == '"':
            start_line, j = line, i + 1
            buf = ""
            while j < n and src[j] != '"':
                if src[j] == "\n":
                    raise LexError(f"line {start_line}: unterminated string")
                if src[j] == "\\" and j + 1 < n:
                    esc = src[j + 1]
                    buf += {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(esc, esc)
                    j += 2
                else:
                    buf += src[j]; j += 1
            if j >= n:
                raise LexError(f"line {start_line}: unterminated string")
            tokens.append(Token("STR", buf, line, col))
            col += (j - i) + 2
            i = j + 1
            continue
        # char literal
        if c == "'":
            if i + 2 < n and src[i + 2] == "'":
                tokens.append(Token("CHAR", src[i + 1], line, col))
                i += 3; col += 3
                continue
            raise LexError(f"line {line}: bad char literal")
        # number (int or float)
        if c.isdigit():
            j, isfloat = i, False
            while j < n and (src[j].isdigit() or src[j] == "."):
                if src[j] == ".":
                    if isfloat: break
                    isfloat = True
                j += 1
            text = src[i:j]
            val = float(text) if isfloat else int(text)
            tokens.append(Token("FLOAT" if isfloat else "INT", val, line, col))
            col += j - i; i = j
            continue
        # identifier / keyword
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            if word in KEYWORDS:
                tokens.append(Token(KEYWORDS[word], word, line, col))
            else:
                tokens.append(Token("ID", word, line, col))
            col += j - i; i = j
            continue
        # operators
        matched = None
        for op in OPERATORS:
            if src.startswith(op, i):
                matched = op
                break
        if matched:
            ttype = "OP"
            if matched in "();{}[],:":
                ttype = "DELIM"
            tokens.append(Token(ttype, matched, line, col))
            i += len(matched); col += len(matched)
            continue
        raise LexError(f"line {line}: illegal character {c!r}")
    tokens.append(Token("EOF", "", line, col))
    return tokens


if __name__ == "__main__":
    import sys
    code = open(sys.argv[1]).read()
    for t in tokenize(code):
        print(t)
