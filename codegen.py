# ============================================================
#  RoboLang Compiler — Phase 5: Assembly / Machine Code Gen
#  Purpose: Convert TAC instructions into RoboASM — a simple,
#           human-readable pseudo-assembly for our robot
# ============================================================
#
#  RoboASM instruction set
#  ───────────────────────
#  MOV  dest, src       — copy / load a value into a register
#  ADD  dest, r1, r2    — dest = r1 + r2
#  SUB  dest, r1, r2    — dest = r1 - r2
#  MUL  dest, r1, r2    — dest = r1 * r2
#  DIV  dest, r1, r2    — dest = r1 / r2
#  CMP  r1, op, r2      — compare and set FLAGS register
#  JMP  label           — unconditional jump
#  JF   label           — jump if FLAGS == false
#  JT   label           — jump if FLAGS == true
#  LBL  label:          — label definition
#  ROBO_MOVE dir        — robot moves forward / backward
#  ROBO_TURN dir        — robot turns left / right
#  ROBO_PICK obj        — robot picks up object
#  ROBO_DROP obj        — robot drops object
#  ROBO_CALL who        — robot calls someone
#  HALT                 — end of program
# ============================================================

from intermediate import TACInstruction


class AssemblyLine:
    """One line of RoboASM output."""

    def __init__(self, opcode: str, operands: list = None, comment: str = ""):
        self.opcode   = opcode
        self.operands = operands or []
        self.comment  = comment

    def __str__(self):
        # Labels get no indentation; instructions are indented
        if self.opcode == "LBL":
            base = f"{self.operands[0]}:"
        else:
            ops  = ", ".join(str(o) for o in self.operands)
            base = f"    {self.opcode:<12}{ops}"
        if self.comment:
            return f"{base:<40}; {self.comment}"
        return base


class CodeGenerator:
    """
    Translates a list of TAC instructions into RoboASM lines.

    Register allocation strategy (simplified)
    ------------------------------------------
    We use a dictionary  _reg_map  to track which register
    holds which TAC temporary or variable.

    Registers: R0 … R15  (general purpose)
               FLAGS      (set by CMP, read by JT / JF)
    """

    def __init__(self):
        self.asm_lines  = []
        self._reg_map   = {}   # name/temp → register string
        self._reg_count = 0    # next free register index

    # ---- register helpers -------------------------------------------

    def alloc_reg(self, name: str) -> str:
        """
        Return the register already holding 'name', or allocate
        a new one.
        """
        if name not in self._reg_map:
            reg = f"R{self._reg_count % 16}"
            self._reg_count += 1
            self._reg_map[name] = reg
        return self._reg_map[name]

    def reg_for(self, name: str) -> str:
        """
        Return the register for 'name' if it exists, or treat the
        name as an immediate value (number literal or label).
        """
        if name in self._reg_map:
            return self._reg_map[name]
        # It's a literal (number) or unknown — use as immediate
        return f"#{name}"

    # ---- emit helper ------------------------------------------------

    def emit(self, opcode: str, operands: list = None, comment: str = ""):
        self.asm_lines.append(AssemblyLine(opcode, operands, comment))

    # ---- TAC → RoboASM translation ----------------------------------

    def translate(self, instructions: list) -> list:
        """
        Main loop: iterate over TAC instructions and emit assembly.
        """
        for instr in instructions:
            self._translate_one(instr)

        # End of program
        self.emit("HALT", comment="end of program")
        return self.asm_lines

    def _translate_one(self, instr: TACInstruction):
        op = instr.op

        # ---- labels & jumps ----------------------------------------
        if op == "LABEL":
            self.emit("LBL", [instr.result],
                      comment=f"jump target {instr.result}")
            return

        if op == "GOTO":
            self.emit("JMP", [instr.result], comment="unconditional jump")
            return

        if op == "IF_FALSE":
            src = self.reg_for(instr.arg1)
            self.emit("JF", [src, instr.result],
                      comment=f"jump to {instr.result} if false")
            return

        if op == "IF_TRUE":
            src = self.reg_for(instr.arg1)
            self.emit("JT", [src, instr.result],
                      comment=f"jump to {instr.result} if true")
            return

        # ---- assignment --------------------------------------------
        if op == "ASSIGN":
            dest = self.alloc_reg(instr.result)
            src  = self.reg_for(instr.arg1)
            self.emit("MOV", [dest, src],
                      comment=f"{instr.result} = {instr.arg1}")
            return

        # ---- arithmetic -------------------------------------------
        arith_map = {
            "ADD": "ADD", "SUB": "SUB", "MUL": "MUL", "DIV": "DIV"
        }
        if op in arith_map:
            dest = self.alloc_reg(instr.result)
            r1   = self.reg_for(instr.arg1)
            r2   = self.reg_for(instr.arg2)
            self.emit(arith_map[op], [dest, r1, r2],
                      comment=f"{instr.result} = {instr.arg1} {op} {instr.arg2}")
            return

        # ---- comparison -------------------------------------------
        if op == "CMP":
            # instr.arg2 holds "op rightOperand" e.g. "> t3"
            cmp_parts = instr.arg2.split(" ", 1)
            cmp_op    = cmp_parts[0]           # e.g. ">"
            rhs_name  = cmp_parts[1]           # e.g. "t3"
            r1   = self.reg_for(instr.arg1)
            r2   = self.reg_for(rhs_name)
            dest = self.alloc_reg(instr.result)
            self.emit("CMP", [r1, cmp_op, r2],
                      comment=f"FLAGS = {instr.arg1} {cmp_op} {rhs_name}")
            # Copy FLAGS into the result register so IF_FALSE can read it
            self.emit("MOV", [dest, "FLAGS"],
                      comment=f"capture compare result → {instr.result}")
            return

        # ---- robot commands ----------------------------------------
        if op == "MOVE":
            self.emit("ROBO_MOVE", [instr.arg1],
                      comment=f"robot moves {instr.arg1}")
            return

        if op == "TURN":
            self.emit("ROBO_TURN", [instr.arg1],
                      comment=f"robot turns {instr.arg1}")
            return

        if op == "PICK":
            self.emit("ROBO_PICK", [instr.arg1],
                      comment=f"robot picks {instr.arg1}")
            return

        if op == "DROP":
            self.emit("ROBO_DROP", [instr.arg1],
                      comment=f"robot drops {instr.arg1}")
            return

        if op == "CALL":
            self.emit("ROBO_CALL", [instr.arg1],
                      comment=f"robot calls {instr.arg1}")
            return

        # Unknown TAC op — emit a comment so we don't silently lose it
        self.emit(f"; UNKNOWN_OP:{op}")


# ---- pretty-print helper (used by main.py) ---------------------------

def print_assembly(asm_lines: list):
    print("\n" + "=" * 55)
    print("  PHASE 5 — ASSEMBLY CODE (RoboASM)")
    print("=" * 55)
    print("  ; RoboASM — generated by RoboLang Compiler")
    print("  ; Registers: R0-R15, FLAGS")
    print()
    for line in asm_lines:
        print(f"  {line}")
    print("=" * 55)