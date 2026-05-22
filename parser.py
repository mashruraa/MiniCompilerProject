# ============================================================
#  RoboLang Compiler — Phase 2: Syntax Analysis (Parser)
#  Purpose: Check that tokens follow RoboLang grammar rules
#           and build an Abstract Syntax Tree (AST)
# ============================================================
#
#  Grammar (simplified BNF)
#  ─────────────────────────
#  program      → statement*
#  statement    → command_stmt
#               | var_decl
#               | assign_stmt
#               | if_stmt
#               | while_stmt
#  command_stmt → "move" ("forward"|"backward") ";"
#               | "turn" ("left"|"right") ";"
#               | "pick" "medicine" ";"
#               | "drop" "medicine" ";"
#               | "call" "nurse" ";"
#  var_decl     → "var" IDENTIFIER "=" expression ";"
#  assign_stmt  → IDENTIFIER "=" expression ";"
#  if_stmt      → "if" "(" condition ")" statement* "end" ";"
#               | "if" "(" condition ")" statement*
#                 "else" statement* "end" ";"
#  while_stmt   → "while" "(" condition ")" statement* "end" ";"
#  condition    → expression comparison_op expression
#  expression   → term (("+"|"-") term)*
#  term         → factor (("*"|"/") factor)*
#  factor       → NUMBER | IDENTIFIER | BOOL | "(" expression ")"
# ============================================================

# ---- AST node classes -----------------------------------------------
# Each class is one node type in the Abstract Syntax Tree.
# The tree is just nested Python objects — simple and readable.

class ProgramNode:
    """Root node: holds a list of all statements."""
    def __init__(self, statements):
        self.statements = statements
    def __repr__(self):
        return f"Program({self.statements})"

class MoveNode:
    """move forward; / move backward;"""
    def __init__(self, direction, line):
        self.direction = direction   # "forward" or "backward"
        self.line = line
    def __repr__(self):
        return f"Move({self.direction})"

class TurnNode:
    """turn left; / turn right;"""
    def __init__(self, direction, line):
        self.direction = direction
        self.line = line
    def __repr__(self):
        return f"Turn({self.direction})"

class PickNode:
    """pick medicine;"""
    def __init__(self, line):
        self.line = line
    def __repr__(self):
        return "Pick(medicine)"

class DropNode:
    """drop medicine;"""
    def __init__(self, line):
        self.line = line
    def __repr__(self):
        return "Drop(medicine)"

class CallNode:
    """call nurse;"""
    def __init__(self, line):
        self.line = line
    def __repr__(self):
        return "Call(nurse)"

class VarDeclNode:
    """var x = expression;"""
    def __init__(self, name, expr, line):
        self.name = name
        self.expr = expr
        self.line = line
    def __repr__(self):
        return f"VarDecl({self.name}, {self.expr})"

class AssignNode:
    """x = expression;"""
    def __init__(self, name, expr, line):
        self.name = name
        self.expr = expr
        self.line = line
    def __repr__(self):
        return f"Assign({self.name}, {self.expr})"

class IfNode:
    """if (condition) ... [else ...] end;"""
    def __init__(self, condition, then_body, else_body, line):
        self.condition = condition
        self.then_body = then_body   # list of statements
        self.else_body = else_body   # list of statements (may be empty)
        self.line = line
    def __repr__(self):
        return f"If({self.condition}, then={self.then_body}, else={self.else_body})"

class WhileNode:
    """while (condition) ... end;"""
    def __init__(self, condition, body, line):
        self.condition = condition
        self.body = body             # list of statements
        self.line = line
    def __repr__(self):
        return f"While({self.condition}, body={self.body})"

class BinOpNode:
    """Binary operation: left op right  (e.g. x + 2)"""
    def __init__(self, left, op, right):
        self.left  = left
        self.op    = op
        self.right = right
    def __repr__(self):
        return f"({self.left} {self.op} {self.right})"

class NumberNode:
    """A numeric literal."""
    def __init__(self, value):
        self.value = value           # stored as string; convert later
    def __repr__(self):
        return f"Num({self.value})"

class IdentifierNode:
    """A variable reference."""
    def __init__(self, name):
        self.name = name
    def __repr__(self):
        return f"ID({self.name})"

class BoolNode:
    """A boolean literal: true / false."""
    def __init__(self, value):
        self.value = value           # "true" or "false"
    def __repr__(self):
        return f"Bool({self.value})"

class ConditionNode:
    """A comparison: left op right  (e.g. x > 0)"""
    def __init__(self, left, op, right):
        self.left  = left
        self.op    = op
        self.right = right
    def __repr__(self):
        return f"Cond({self.left} {self.op} {self.right})"


# ---- Parser ---------------------------------------------------------

class ParseError(Exception):
    pass


class Parser:
    """
    Recursive-descent parser.

    It reads tokens one at a time from the list produced by the Lexer
    and builds an AST by calling one method per grammar rule.
    """

    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos    = 0

    # ---- token helpers ------------------------------------------------

    def current(self):
        return self.tokens[self.pos]

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]   # EOF

    def advance(self):
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def expect(self, type_, value=None):
        """
        Consume the current token if it matches the expected type
        (and optionally value).  Raise ParseError otherwise.
        """
        tok = self.current()
        if tok.type != type_:
            raise ParseError(
                f"Line {tok.line}: Expected {type_} "
                f"but got '{tok.value}' ({tok.type})"
            )
        if value and tok.value != value:
            raise ParseError(
                f"Line {tok.line}: Expected '{value}' "
                f"but got '{tok.value}'"
            )
        return self.advance()

    def match(self, *types):
        """Return True (without consuming) if current token type is in types."""
        return self.current().type in types

    def match_value(self, *values):
        """Return True (without consuming) if current token value is in values."""
        return self.current().value in values

    # ---- grammar rules ------------------------------------------------

    def parse(self) -> ProgramNode:
        """Entry point — parse the whole program."""
        statements = []
        while self.current().type != "EOF":
            statements.append(self.parse_statement())
        return ProgramNode(statements)

    def parse_statement(self):
        """Dispatch to the correct statement parser."""
        tok = self.current()

        if tok.type == "KEYWORD":
            if tok.value == "move":
                return self.parse_move()
            elif tok.value == "turn":
                return self.parse_turn()
            elif tok.value == "pick":
                return self.parse_pick()
            elif tok.value == "drop":
                return self.parse_drop()
            elif tok.value == "call":
                return self.parse_call()

        elif tok.type == "VAR":
            return self.parse_var_decl()

        elif tok.type == "IF":
            return self.parse_if()

        elif tok.type == "WHILE":
            return self.parse_while()

        elif tok.type == "IDENTIFIER":
            # Could be an assignment: name = expr;
            if self.peek().type == "ASSIGN":
                return self.parse_assign()

        raise ParseError(
            f"Line {tok.line}: Unexpected token '{tok.value}' ({tok.type})"
        )

    # ---- command statements -------------------------------------------

    def parse_move(self):
        line = self.current().line
        self.expect("KEYWORD", "move")
        direction = self.expect("DIRECTION")
        self.expect("SEMICOLON")
        return MoveNode(direction.value, line)

    def parse_turn(self):
        line = self.current().line
        self.expect("KEYWORD", "turn")
        direction = self.expect("DIRECTION")
        self.expect("SEMICOLON")
        return TurnNode(direction.value, line)

    def parse_pick(self):
        line = self.current().line
        self.expect("KEYWORD", "pick")
        self.expect("OBJECT", "medicine")
        self.expect("SEMICOLON")
        return PickNode(line)

    def parse_drop(self):
        line = self.current().line
        self.expect("KEYWORD", "drop")
        self.expect("OBJECT", "medicine")
        self.expect("SEMICOLON")
        return DropNode(line)

    def parse_call(self):
        line = self.current().line
        self.expect("KEYWORD", "call")
        self.expect("OBJECT", "nurse")
        self.expect("SEMICOLON")
        return CallNode(line)

    # ---- variable / assignment ----------------------------------------

    def parse_var_decl(self):
        line = self.current().line
        self.expect("VAR")
        name = self.expect("IDENTIFIER").value
        self.expect("ASSIGN")
        expr = self.parse_expression()
        self.expect("SEMICOLON")
        return VarDeclNode(name, expr, line)

    def parse_assign(self):
        line = self.current().line
        name = self.expect("IDENTIFIER").value
        self.expect("ASSIGN")
        expr = self.parse_expression()
        self.expect("SEMICOLON")
        return AssignNode(name, expr, line)

    # ---- control flow -------------------------------------------------

    def parse_if(self):
        line = self.current().line
        self.expect("IF")
        self.expect("LPAREN")
        condition = self.parse_condition()
        self.expect("RPAREN")
        then_body = self.parse_block()
        else_body = []
        if self.current().type == "ELSE":
            self.advance()           # consume 'else'
            else_body = self.parse_block()
        self.expect("END")
        self.expect("SEMICOLON")
        return IfNode(condition, then_body, else_body, line)

    def parse_while(self):
        line = self.current().line
        self.expect("WHILE")
        self.expect("LPAREN")
        condition = self.parse_condition()
        self.expect("RPAREN")
        body = self.parse_block()
        self.expect("END")
        self.expect("SEMICOLON")
        return WhileNode(condition, body, line)

    def parse_block(self):
        """
        Parse zero or more statements until we hit 'end', 'else', or EOF.
        """
        stmts = []
        stop_types = {"END", "ELSE", "EOF"}
        while self.current().type not in stop_types:
            stmts.append(self.parse_statement())
        return stmts

    # ---- expressions --------------------------------------------------

    def parse_condition(self) -> ConditionNode:
        """condition → expression comparison_op expression"""
        left = self.parse_expression()
        ops  = {"EQ", "NEQ", "LT", "GT", "LTE", "GTE"}
        if self.current().type not in ops:
            raise ParseError(
                f"Line {self.current().line}: Expected comparison operator, "
                f"got '{self.current().value}'"
            )
        op = self.advance().value
        right = self.parse_expression()
        return ConditionNode(left, op, right)

    def parse_expression(self):
        """expression → term (('+' | '-') term)*"""
        left = self.parse_term()
        while self.current().type in ("PLUS", "MINUS"):
            op    = self.advance().value
            right = self.parse_term()
            left  = BinOpNode(left, op, right)
        return left

    def parse_term(self):
        """term → factor (('*' | '/') factor)*"""
        left = self.parse_factor()
        while self.current().type in ("MULTIPLY", "DIVIDE"):
            op    = self.advance().value
            right = self.parse_factor()
            left  = BinOpNode(left, op, right)
        return left

    def parse_factor(self):
        """factor → NUMBER | IDENTIFIER | BOOL | '(' expression ')'"""
        tok = self.current()

        if tok.type == "NUMBER":
            self.advance()
            return NumberNode(tok.value)

        if tok.type == "IDENTIFIER":
            self.advance()
            return IdentifierNode(tok.name if hasattr(tok, "name") else tok.value)

        if tok.type == "BOOL":
            self.advance()
            return BoolNode(tok.value)

        if tok.type == "LPAREN":
            self.advance()          # consume '('
            expr = self.parse_expression()
            self.expect("RPAREN")
            return expr

        raise ParseError(
            f"Line {tok.line}: Unexpected token in expression: '{tok.value}'"
        )


# ---- pretty-print helper (used by main.py) ---------------------------

def print_ast(node, indent=0):
    prefix = "  " * indent
    if isinstance(node, ProgramNode):
        print(f"{prefix}Program:")
        for s in node.statements:
            print_ast(s, indent + 1)
    elif isinstance(node, IfNode):
        print(f"{prefix}If (line {node.line}):")
        print(f"{prefix}  condition: {node.condition}")
        print(f"{prefix}  then:")
        for s in node.then_body:
            print_ast(s, indent + 2)
        if node.else_body:
            print(f"{prefix}  else:")
            for s in node.else_body:
                print_ast(s, indent + 2)
    elif isinstance(node, WhileNode):
        print(f"{prefix}While (line {node.line}):")
        print(f"{prefix}  condition: {node.condition}")
        print(f"{prefix}  body:")
        for s in node.body:
            print_ast(s, indent + 2)
    else:
        print(f"{prefix}{node}")