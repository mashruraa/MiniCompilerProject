# ============================================================
#  RoboLang Compiler — Phase 4: Intermediate Code Generation
#  Purpose: Convert the AST into Three-Address Code (TAC)
# ============================================================
#
#  Three-Address Code (TAC) is a simple, linear instruction set
#  where each instruction has at most three operands:
#
#      t1 = a + b          (arithmetic)
#      t2 = t1 > 0         (comparison)
#      IF t2 GOTO L1       (conditional jump)
#      MOVE forward        (robot command)
#      LABEL L1:           (jump target)
#
#  TAC is easy to optimise and easy to translate into real
#  assembly or bytecode — that's done in the next phase.
# ============================================================

from parser import (
    ProgramNode, MoveNode, TurnNode, PickNode, DropNode, CallNode,
    VarDeclNode, AssignNode, IfNode, WhileNode,
    BinOpNode, NumberNode, IdentifierNode, BoolNode, ConditionNode
)


class TACInstruction:
    """
    One three-address-code instruction.

    Fields
    ------
    op      : operation string, e.g. "ADD", "MOVE", "IF_FALSE"
    arg1    : first operand  (may be None)
    arg2    : second operand (may be None)
    result  : destination / label (may be None)
    """

    def __init__(self, op, arg1=None, arg2=None, result=None):
        self.op     = op
        self.arg1   = arg1
        self.arg2   = arg2
        self.result = result

    def __str__(self):
        # Format instructions for display
        if self.op == "LABEL":
            return f"{self.result}:"
        if self.op == "GOTO":
            return f"    GOTO {self.result}"
        if self.op in ("IF_TRUE", "IF_FALSE"):
            return f"    {self.op} {self.arg1} GOTO {self.result}"
        if self.op == "ASSIGN":
            return f"    {self.result} = {self.arg1}"
        if self.op in ("ADD", "SUB", "MUL", "DIV"):
            return f"    {self.result} = {self.arg1} {self.op} {self.arg2}"
        if self.op == "CMP":
            return f"    {self.result} = {self.arg1} {self.arg2} (cmp)"
        if self.op in ("MOVE", "TURN", "PICK", "DROP", "CALL"):
            parts = [self.op]
            if self.arg1: parts.append(self.arg1)
            if self.arg2: parts.append(self.arg2)
            return "    " + " ".join(parts)
        # Generic fallback
        parts = [self.op]
        for x in (self.arg1, self.arg2, self.result):
            if x is not None:
                parts.append(str(x))
        return "    " + " ".join(parts)


class IntermediateCodeGenerator:
    """
    Visitor-based TAC generator.

    Counters
    --------
    _temp_count  : generates unique temp variable names (t1, t2, ...)
    _label_count : generates unique label names (L1, L2, ...)
    """

    def __init__(self):
        self.instructions = []   # flat list of TACInstruction
        self._temp_count  = 0
        self._label_count = 0

    # ---- helper factories --------------------------------------------

    def new_temp(self) -> str:
        """Return a fresh temporary variable name: t1, t2, ..."""
        self._temp_count += 1
        return f"t{self._temp_count}"

    def new_label(self) -> str:
        """Return a fresh label name: L1, L2, ..."""
        self._label_count += 1
        return f"L{self._label_count}"

    def emit(self, op, arg1=None, arg2=None, result=None):
        """Append one TAC instruction to the list."""
        self.instructions.append(TACInstruction(op, arg1, arg2, result))

    # ---- visitor dispatch -------------------------------------------

    def visit(self, node):
        method = "visit_" + type(node).__name__
        return getattr(self, method, self.generic_visit)(node)

    def generic_visit(self, node):
        pass

    # ---- program ----------------------------------------------------

    def visit_ProgramNode(self, node: ProgramNode):
        for stmt in node.statements:
            self.visit(stmt)

    # ---- robot commands ---------------------------------------------

    def visit_MoveNode(self, node: MoveNode):
        self.emit("MOVE", arg1=node.direction)

    def visit_TurnNode(self, node: TurnNode):
        self.emit("TURN", arg1=node.direction)

    def visit_PickNode(self, node: PickNode):
        self.emit("PICK", arg1="medicine")

    def visit_DropNode(self, node: DropNode):
        self.emit("DROP", arg1="medicine")

    def visit_CallNode(self, node: CallNode):
        self.emit("CALL", arg1="nurse")

    # ---- variables --------------------------------------------------

    def visit_VarDeclNode(self, node: VarDeclNode):
        # Evaluate the right-hand side into a temp, then assign to name
        src = self.visit(node.expr)
        self.emit("ASSIGN", arg1=src, result=node.name)

    def visit_AssignNode(self, node: AssignNode):
        src = self.visit(node.expr)
        self.emit("ASSIGN", arg1=src, result=node.name)

    # ---- control flow -----------------------------------------------

    def visit_IfNode(self, node: IfNode):
        """
        TAC layout for  if (cond) body [else alt_body] end;
        ──────────────────────────────────────────────────
            <evaluate condition into t_cond>
            IF_FALSE t_cond GOTO L_else
            <then body>
            GOTO L_end
        L_else:
            <else body>          ← optional
        L_end:
        """
        t_cond  = self.visit(node.condition)
        l_else  = self.new_label()
        l_end   = self.new_label()

        self.emit("IF_FALSE", arg1=t_cond, result=l_else)

        for stmt in node.then_body:
            self.visit(stmt)

        self.emit("GOTO", result=l_end)
        self.emit("LABEL", result=l_else)

        for stmt in node.else_body:
            self.visit(stmt)

        self.emit("LABEL", result=l_end)

    def visit_WhileNode(self, node: WhileNode):
        """
        TAC layout for  while (cond) body end;
        ───────────────────────────────────────
        L_start:
            <evaluate condition into t_cond>
            IF_FALSE t_cond GOTO L_end
            <body>
            GOTO L_start
        L_end:
        """
        l_start = self.new_label()
        l_end   = self.new_label()

        self.emit("LABEL", result=l_start)
        t_cond = self.visit(node.condition)
        self.emit("IF_FALSE", arg1=t_cond, result=l_end)

        for stmt in node.body:
            self.visit(stmt)

        self.emit("GOTO", result=l_start)
        self.emit("LABEL", result=l_end)

    # ---- expressions (return the temp holding the result) -----------

    def visit_ConditionNode(self, node: ConditionNode) -> str:
        l = self.visit(node.left)
        r = self.visit(node.right)
        t = self.new_temp()
        self.emit("CMP", arg1=l, arg2=f"{node.op} {r}", result=t)
        return t

    def visit_BinOpNode(self, node: BinOpNode) -> str:
        l  = self.visit(node.left)
        r  = self.visit(node.right)
        t  = self.new_temp()
        op_map = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV"}
        self.emit(op_map[node.op], arg1=l, arg2=r, result=t)
        return t

    def visit_NumberNode(self, node: NumberNode) -> str:
        t = self.new_temp()
        self.emit("ASSIGN", arg1=node.value, result=t)
        return t

    def visit_IdentifierNode(self, node: IdentifierNode) -> str:
        # Return the variable name directly — no extra temp needed
        return node.name

    def visit_BoolNode(self, node: BoolNode) -> str:
        t = self.new_temp()
        val = "1" if node.value == "true" else "0"
        self.emit("ASSIGN", arg1=val, result=t)
        return t

    # ---- public API -------------------------------------------------

    def generate(self, ast) -> list:
        self.visit(ast)
        return self.instructions


# ---- pretty-print helper (used by main.py) ---------------------------

def print_tac(instructions: list):
    print("\n" + "=" * 55)
    print("  PHASE 4 — INTERMEDIATE CODE (Three-Address Code)")
    print("=" * 55)
    for i, instr in enumerate(instructions, start=1):
        print(f"  {i:>3}  {instr}")
    print("=" * 55)