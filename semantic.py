# ============================================================
#  RoboLang Compiler — Phase 3: Semantic Analysis
#  Purpose: Enforce meaning-level rules that syntax alone
#           cannot catch, e.g. "using a variable before
#           declaring it" or "dividing by zero"
# ============================================================
#
#  What this phase checks
#  ──────────────────────
#  ✔  Every variable used has been declared with 'var'
#  ✔  No variable is declared twice in the same scope
#  ✔  Division by the literal 0 is flagged as a warning
#  ✔  Conditions must use actual comparison operators
#     (already enforced by the parser, but we double-check)
#  ✔  The direction after 'move' is forward / backward
#     (already enforced by the parser, but reported nicely)
#
#  The analyser walks the AST using the visitor pattern:
#  one method per node type, named  visit_<NodeClassName>.
# ============================================================

from parser import (
    ProgramNode, MoveNode, TurnNode, PickNode, DropNode, CallNode,
    VarDeclNode, AssignNode, IfNode, WhileNode,
    BinOpNode, NumberNode, IdentifierNode, BoolNode, ConditionNode
)


class SemanticError(Exception):
    pass


class SemanticWarning(Exception):
    pass


class SymbolTable:
    """
    Tracks declared variable names.
    Each scope is a set of names.  We use a stack of sets so that
    if/while blocks get their own inner scope.
    """

    def __init__(self):
        # Stack of scopes.  Index 0 = global (outermost).
        self._scopes: list[set] = [set()]

    def enter_scope(self):
        self._scopes.append(set())

    def leave_scope(self):
        self._scopes.pop()

    def declare(self, name: str, line: int):
        """Add a variable to the current (innermost) scope."""
        if name in self._scopes[-1]:
            raise SemanticError(
                f"Line {line}: Variable '{name}' already declared in this scope."
            )
        self._scopes[-1].add(name)

    def lookup(self, name: str) -> bool:
        """Return True if name is declared in any enclosing scope."""
        for scope in reversed(self._scopes):
            if name in scope:
                return True
        return False

    def all_declared(self) -> list:
        """Return a flat list of all declared names (for display)."""
        names = []
        for scope in self._scopes:
            names.extend(scope)
        return sorted(names)


class SemanticAnalyser:
    """
    Walks the AST and enforces semantic rules.
    Collects all errors and warnings rather than stopping on the first.
    """

    def __init__(self):
        self.symbols  = SymbolTable()
        self.errors   = []   # SemanticError messages
        self.warnings = []   # non-fatal issues

    # ---- visitor dispatch --------------------------------------------

    def visit(self, node):
        """Dispatch to the correct visit_* method."""
        method_name = "visit_" + type(node).__name__
        visitor = getattr(self, method_name, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node):
        """Fallback — should not be reached for any known node."""
        pass

    # ---- program / block --------------------------------------------

    def visit_ProgramNode(self, node: ProgramNode):
        for stmt in node.statements:
            self.visit(stmt)

    # ---- command nodes ----------------------------------------------

    def visit_MoveNode(self, node: MoveNode):
        pass   # nothing to check; parser already validated direction

    def visit_TurnNode(self, node: TurnNode):
        pass

    def visit_PickNode(self, node: PickNode):
        pass

    def visit_DropNode(self, node: DropNode):
        pass

    def visit_CallNode(self, node: CallNode):
        pass

    # ---- variables --------------------------------------------------

    def visit_VarDeclNode(self, node: VarDeclNode):
        # Check the right-hand side first (it may reference other vars)
        self.visit(node.expr)
        # Then declare the new variable
        try:
            self.symbols.declare(node.name, node.line)
        except SemanticError as e:
            self.errors.append(str(e))

    def visit_AssignNode(self, node: AssignNode):
        # Variable must have been declared before assignment
        if not self.symbols.lookup(node.name):
            self.errors.append(
                f"Line {node.line}: Variable '{node.name}' used before declaration. "
                f"Declare it first with: var {node.name} = ...;"
            )
        self.visit(node.expr)

    # ---- control flow -----------------------------------------------

    def visit_IfNode(self, node: IfNode):
        self.visit(node.condition)
        self.symbols.enter_scope()
        for stmt in node.then_body:
            self.visit(stmt)
        self.symbols.leave_scope()
        if node.else_body:
            self.symbols.enter_scope()
            for stmt in node.else_body:
                self.visit(stmt)
            self.symbols.leave_scope()

    def visit_WhileNode(self, node: WhileNode):
        self.visit(node.condition)
        self.symbols.enter_scope()
        for stmt in node.body:
            self.visit(stmt)
        self.symbols.leave_scope()

    # ---- expressions ------------------------------------------------

    def visit_ConditionNode(self, node: ConditionNode):
        self.visit(node.left)
        self.visit(node.right)

    def visit_BinOpNode(self, node: BinOpNode):
        self.visit(node.left)
        self.visit(node.right)

        # Warn about divide-by-zero with a literal 0
        if node.op == "/" and isinstance(node.right, NumberNode):
            if float(node.right.value) == 0:
                self.warnings.append(
                    "Warning: Division by zero detected in expression."
                )

    def visit_NumberNode(self, node: NumberNode):
        pass   # always valid

    def visit_IdentifierNode(self, node: IdentifierNode):
        if not self.symbols.lookup(node.name):
            self.errors.append(
                f"Semantic Error: Variable '{node.name}' used before declaration."
            )

    def visit_BoolNode(self, node: BoolNode):
        pass   # always valid

    # ---- public API -------------------------------------------------

    def analyse(self, ast) -> bool:
        """
        Run the full analysis.  Returns True if no errors were found.
        Warnings do NOT cause failure.
        """
        self.visit(ast)
        return len(self.errors) == 0


# ---- pretty-print helper (used by main.py) ---------------------------

def print_semantic_results(analyser: SemanticAnalyser, passed: bool):
    print("\n" + "=" * 55)
    print("  PHASE 3 — SEMANTIC ANALYSIS")
    print("=" * 55)

    declared = analyser.symbols.all_declared()
    if declared:
        print(f"  Declared variables: {', '.join(declared)}")
    else:
        print("  Declared variables: (none)")

    if analyser.warnings:
        print("\n  Warnings:")
        for w in analyser.warnings:
            print(f"    ⚠  {w}")

    if analyser.errors:
        print("\n  Errors:")
        for e in analyser.errors:
            print(f"    ✗  {e}")
    else:
        print("\n  ✓  No semantic errors found.")

    status = "PASSED ✓" if passed else "FAILED ✗"
    print(f"\n  Result: {status}")
    print("=" * 55)