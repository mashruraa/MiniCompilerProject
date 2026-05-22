
import sys
import os

from lexer        import Lexer,                     print_tokens,   LexerError
from parser       import Parser,  print_ast,                        ParseError
from semantic     import SemanticAnalyser,           print_semantic_results
from intermediate import IntermediateCodeGenerator,  print_tac
from codegen      import CodeGenerator,              print_assembly



SAMPLE_PROGRAM = """
# RoboLang sample — hospital medicine delivery robot

var steps = 5;
var hasmed = 1;

# Move to patient room
move forward;
move forward;
turn right;
move forward;

# Decide action based on whether medicine is loaded
if (hasmed == 1)
    pick medicine;
    move forward;
    drop medicine;
else
    call nurse;
end;

# Loop: keep stepping while steps > 0
while (steps > 0)
    move forward;
    steps = steps - 1;
end;

# Mission complete — call nurse to confirm
call nurse;
turn left;
move backward;
"""




def banner(title: str):
    width = 55
    print("\n" + "╔" + "═" * (width - 2) + "╗")
    print("║" + title.center(width - 2) + "║")
    print("╚" + "═" * (width - 2) + "╝")

def section(msg: str):
    print(f"\n  ▶  {msg}")




def compile_robolang(source: str, show_ast: bool = True):
    """
    Run all five compiler phases on the given source string.
    Returns True if compilation succeeded without errors.
    """

    banner("  RoboLang Compiler  v1.0  ")
    print("  Compiling your RoboLang program …\n")

  
    section("Phase 1 · Lexical Analysis")
    try:
        lexer  = Lexer(source)
        tokens = lexer.tokenize()
        print_tokens(tokens)
    except LexerError as e:
        print(f"\n  ✗  Lexer error: {e}")
        return False

    
    section("Phase 2 · Syntax Analysis  (AST)")
    try:
        parser = Parser(tokens)
        ast    = parser.parse()
        print("\n" + "=" * 55)
        print("  PHASE 2 — SYNTAX ANALYSIS  (AST)")
        print("=" * 55)
        if show_ast:
            print_ast(ast)
        print("\n  ✓  Syntax is valid.")
        print("=" * 55)
    except ParseError as e:
        print(f"\n  ✗  Parse error: {e}")
        return False

    
    section("Phase 3 · Semantic Analysis")
    analyser = SemanticAnalyser()
    passed   = analyser.analyse(ast)
    print_semantic_results(analyser, passed)
    if not passed:
        print("\n  ✗  Compilation stopped due to semantic errors.")
        return False

    
    section("Phase 4 · Intermediate Code Generation  (TAC)")
    tac_gen      = IntermediateCodeGenerator()
    instructions = tac_gen.generate(ast)
    print_tac(instructions)

    
    section("Phase 5 · Assembly Code Generation  (RoboASM)")
    asm_gen   = CodeGenerator()
    asm_lines = asm_gen.translate(instructions)
    print_assembly(asm_lines)

    
    banner("  Compilation Successful! 🤖  ")
    print(f"  Tokens generated   : {len(tokens) - 1}")
    print(f"  TAC instructions   : {len(instructions)}")
    print(f"  Assembly lines     : {len(asm_lines)}")
    print(f"  Declared variables : {', '.join(analyser.symbols.all_declared()) or '(none)'}")
    print()
    return True




if __name__ == "__main__":
    if len(sys.argv) > 1:
        
        filepath = sys.argv[1]
        if not os.path.exists(filepath):
            print(f"Error: file '{filepath}' not found.")
            sys.exit(1)
        with open(filepath, "r") as f:
            source = f.read()
        print(f"  Source file: {filepath}")
    else:
        
        source = SAMPLE_PROGRAM
        print("  Using built-in sample program.")
        print("  Tip: run  python main.py yourfile.rl  to compile your own code.")

    ok = compile_robolang(source)
    sys.exit(0 if ok else 1)
