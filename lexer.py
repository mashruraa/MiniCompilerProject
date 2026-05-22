# ============================================================
#  RoboLang Compiler — Phase 1: Lexical Analysis (Lexer)
#  Purpose: Break raw source code into a list of tokens
# ============================================================
#
#  A token is the smallest meaningful unit in the language,
#  e.g.  KEYWORD:"move"  KEYWORD:"forward"  SYMBOL:";"
#
#  The lexer reads the source character by character (or word
#  by word after splitting) and classifies every piece.
# ============================================================

import re

# ---------- Token types ----------
# Each token has a TYPE and a VALUE.
TOKEN_TYPES = {
    # --- Robot commands ---
    "move":       "KEYWORD",
    "turn":       "KEYWORD",
    "pick":       "KEYWORD",
    "drop":       "KEYWORD",
    "call":       "KEYWORD",
    # --- Directions / objects ---
    "forward":    "DIRECTION",
    "backward":   "DIRECTION",
    "left":       "DIRECTION",
    "right":      "DIRECTION",
    "medicine":   "OBJECT",
    "nurse":      "OBJECT",
    # --- Control flow ---
    "if":         "IF",
    "else":       "ELSE",
    "while":      "WHILE",
    "end":        "END",       # marks end of if/while block
    # --- Boolean / comparison ---
    "true":       "BOOL",
    "false":      "BOOL",
    # --- Variable declaration ---
    "var":        "VAR",
    # --- Arithmetic operators ---
    "+":          "PLUS",
    "-":          "MINUS",
    "*":          "MULTIPLY",
    "/":          "DIVIDE",
    # --- Comparison operators ---
    "==":         "EQ",
    "!=":         "NEQ",
    "<":          "LT",
    ">":          "GT",
    "<=":         "LTE",
    ">=":         "GTE",
    # --- Assignment ---
    "=":          "ASSIGN",
    # --- Punctuation ---
    ";":          "SEMICOLON",
    "(":          "LPAREN",
    ")":          "RPAREN",
}

class Token:
    """Represents a single token with a type, value, and line number."""
    def __init__(self, type_, value, line):
        self.type  = type_
        self.value = value
        self.line  = line

    def __repr__(self):
        return f"Token({self.type}, '{self.value}', line={self.line})"


class LexerError(Exception):
    """Raised when an unrecognised character/token is found."""
    pass


class Lexer:
    """
    Converts a RoboLang source string into a flat list of Token objects.

    Strategy
    --------
    1. Walk through the source text character by character.
    2. Skip whitespace and comments (# ... newline).
    3. Match numbers, identifiers/keywords, multi-char operators, then
       single-char symbols.
    """

    def __init__(self, source: str):
        self.source = source
        self.pos    = 0          # current character index
        self.line   = 1          # current line number (for error messages)
        self.tokens = []

    # ---- helpers -------------------------------------------------------

    def current(self):
        """Return the character at the current position, or None if at end."""
        if self.pos < len(self.source):
            return self.source[self.pos]
        return None

    def peek(self, offset=1):
        """Look ahead without consuming."""
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return None

    def advance(self):
        """Consume and return the current character."""
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
        return ch

    # ---- skippers ------------------------------------------------------

    def skip_whitespace(self):
        while self.current() and self.current() in " \t\r\n":
            self.advance()

    def skip_comment(self):
        """Skip from '#' to the end of the line."""
        while self.current() and self.current() != "\n":
            self.advance()

    # ---- scanners ------------------------------------------------------

    def read_number(self):
        """Consume an integer (or float) literal."""
        num = ""
        while self.current() and (self.current().isdigit() or self.current() == "."):
            num += self.advance()
        return Token("NUMBER", num, self.line)

    def read_word(self):
        """Consume an identifier or keyword."""
        word = ""
        while self.current() and (self.current().isalnum() or self.current() == "_"):
            word += self.advance()

        # Check if the word matches a known keyword
        ttype = TOKEN_TYPES.get(word.lower())
        if ttype:
            return Token(ttype, word.lower(), self.line)
        # Otherwise it's a user-defined variable name
        return Token("IDENTIFIER", word, self.line)

    def read_operator(self):
        """
        Try to match a two-character operator first (==, !=, <=, >=),
        then fall back to a single character.
        """
        two_char = self.source[self.pos:self.pos + 2]
        if two_char in TOKEN_TYPES:
            self.pos += 2
            return Token(TOKEN_TYPES[two_char], two_char, self.line)

        one_char = self.current()
        if one_char in TOKEN_TYPES:
            self.advance()
            return Token(TOKEN_TYPES[one_char], one_char, self.line)

        # Unknown character — report error
        bad = self.advance()
        raise LexerError(f"Line {self.line}: Unknown character '{bad}'")

    # ---- main entry point ----------------------------------------------

    def tokenize(self) -> list:
        """
        Walk the entire source and return a list of Token objects.
        An EOF token is appended at the end.
        """
        while self.pos < len(self.source):
            ch = self.current()

            # --- whitespace ---
            if ch in " \t\r\n":
                self.skip_whitespace()

            # --- comment ---
            elif ch == "#":
                self.skip_comment()

            # --- number literal ---
            elif ch.isdigit():
                self.tokens.append(self.read_number())

            # --- identifier or keyword ---
            elif ch.isalpha() or ch == "_":
                self.tokens.append(self.read_word())

            # --- operator / punctuation ---
            else:
                self.tokens.append(self.read_operator())

        # Always end with EOF so the parser knows when to stop
        self.tokens.append(Token("EOF", "EOF", self.line))
        return self.tokens


# ---- pretty-print helper (used by main.py) ---------------------------

def print_tokens(tokens: list):
    print("\n" + "=" * 55)
    print("  PHASE 1 — LEXICAL ANALYSIS  (Tokens)")
    print("=" * 55)
    print(f"  {'TYPE':<14} {'VALUE':<15} {'LINE'}")
    print("-" * 55)
    for tok in tokens:
        if tok.type != "EOF":
            print(f"  {tok.type:<14} {tok.value:<15} {tok.line}")
    print("=" * 55)