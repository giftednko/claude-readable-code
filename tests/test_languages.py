"""Try the layout check on every language: python tests/test_languages.py

Each language has three kinds of line. The steps are readable code: they are reported only when
40 of them follow each other without a blank line. The packed lines must be reported. The quiet
lines look packed but are fine, mostly because of a comment, a string or a common idiom.
"""

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

REPOSITORY = Path(__file__).resolve().parent.parent

sys.dont_write_bytecode = True
sys.path.insert(0, str(REPOSITORY / "skills/readable-code/scripts"))

from check_layout import check_file
from languages import LANGUAGES, PAGE_SUFFIXES

OPTIONS = SimpleNamespace(lines=None, width=120, block=15)

# What a file must start with to be read as that language.
FIRST_LINES = {".php": "<?php\n"}


def repeat(line, count):
    return "\n".join(line.replace("N", str(number)) for number in range(1, count + 1))


# "N" becomes the number of the step.
C_STEP = "int totalN = readN(source);"
CALL_STEP = "totalN = readN(source)"

# These are 14 statements, not 42.
C_WRAPPED = repeat("int totalN =\n    readN(source)\n    * 2;", 14)

C_QUIET = [
    C_WRAPPED,
    'log("a; b;"); // a(); b();',
    "for (int i = 0; i < 3; i++) {",
    "case 1: x = 2; break;",
    "run(a, [](int x) { return x; }, b);",
    "/* a(); b(); */ c();",
]
C_BASIC_QUIET = C_QUIET[:4]
C_PACKED = ["int a = 1; int b = 2;", "if (x) { a(); b(); }", "if (x) { a(); } else { b(); }"]

SCRIPT_QUIET = [
    "case 1: x = 2; break;",
    "check(function () { run(); }, 5);",
    "const f = () => { run(); };",
    "const t = `a; ${b ? `c; d;` : 1}`;",
    "x = s.replace(/;a;/g, 1);",
    "items.forEach(x => { add(x); }).then(done);",
    'log("a; b;"); // a(); b();',
]
SCRIPT_PACKED = ["a(); b();", "run(() => { a(); b(); });", "const a = 1; return a", "}); a(); b();"]

CSS_STEP = ".boxN {\n  color: red;\n}"

SAMPLES = [
    (".c .h .mm .ino .glsl .hlsl .cu", C_STEP, C_BASIC_QUIET, C_PACKED),
    (".cpp .cc .cxx .hpp .hh .hxx .inl", C_STEP, C_QUIET, C_PACKED),
    (
        ".cs",
        C_STEP,
        [
            *C_BASIC_QUIET,
            "public int Size { get; private set; }",
            "public int X { get => x; set => x = value; }",
            'var s = $"{a}; {b};";',
            'var p = @"C:\\"; // a; b;',
        ],
        C_PACKED,
    ),
    (".java .sol", C_STEP, C_BASIC_QUIET, C_PACKED),
    (
        ".kt .kts",
        "val totalN = readN(source)",
        [
            "is A -> run(a)",
            'val s = "a; b" // c; d',
            "val x = run { a() }",
            'val t = """a; b; c"""',
        ],
        ["val a = 1; val b = 2", "run { a(); b() }"],
    ),
    (
        ".groovy .gradle",
        "def totalN = readN(source)",
        ['def s = "a; b" // c; d', "case 1: x = 2; break"],
        ["a(); b()"],
    ),
    (
        ".dart",
        "final totalN = readN(source);",
        [
            C_WRAPPED,
            "onTap: () { go(); },",
            "case 1: x = 2; break;",
            "final s = 'a; b;'; // c; d;",
            "for (var i = 0; i < 3; i++) {",
        ],
        ["final a = 1; final b = 2;", "onTap: () { go(); stop(); },"],
    ),
    (
        ".scala .sc",
        "val totalN = readN(source)",
        ['val s = "a; b" // c; d'],
        ["val a = 1; val b = 2"],
    ),
    (
        ".swift",
        "let totalN = readN(source)",
        ["defer { close(); }", 'let s = "a; b" // c; d', "var size: Int { get }"],
        ["let a = 1; let b = 2", "guard ok else { log(); return }"],
    ),
    (
        ".go",
        "totalN := readN(source)",
        [
            "for i := 0; i < 3; i++ {",
            "if v, ok := m[k]; ok {",
            "if v, ok := m[k]; ok { run(v) }",
            "s := `a; b` // c; d",
        ],
        ["a := 1; b := 2", "if x { a(); b() }"],
    ),
    (
        ".rs",
        "let totalN = readN(source);",
        [
            repeat("let totalN =\n    readN(source)\n    * 2;", 14),
            "let x: [u8; 4] = [0; 4];",
            "let x = if a { 1 } else { 2 };",
            "fn f<'a>(x: &'a str) -> [u8; 2] {",
            "let c = ';'; // a; b;",
            'let r = r#"a; "b"; c"#;',
        ],
        ["let a = 1; let b = 2;", "if x { a(); b(); }"],
    ),
    (".zig", "const totalN = readN(source);", ["const s = \"a; b\"; // c; d;"], ["a(); b();"]),
    (".js .mjs .cjs", "const totalN = readN(source);", SCRIPT_QUIET, SCRIPT_PACKED),
    (
        ".jsx",
        "const totalN = readN(source);",
        [*SCRIPT_QUIET, "<p>One&nbsp;two&nbsp;</p>"],
        SCRIPT_PACKED,
    ),
    (
        ".ts .mts .cts .tsx",
        "const totalN = readN(source);",
        [
            *SCRIPT_QUIET,
            "size: { width: number; height: number };",
            "type A = { a: string; b?: number };",
            "type B = Array<{ id: string; n: number }>;",
            "(x): x is { id: string; n: number } =>",
        ],
        [*SCRIPT_PACKED, "a: string; b: string;", "interface A { a: string; b: string; }"],
    ),
    (
        ".css",
        CSS_STEP,
        [
            "a { color: red; }",
            "a { background: url(data:image/png;base64,AA); }",
            "/* a: b; c: d; */",
        ],
        ["a { color: red; margin: 0 }", "color: red; margin: 0;"],
    ),
    (
        ".scss .less",
        CSS_STEP,
        ["a { color: red; }", "color: red; // a: b; c: d;"],
        ["a { color: red; margin: 0 }", "$a: 1; $b: 2;"],
    ),
    (
        ".php",
        "$totalN = readN($source);",
        [
            repeat("$totalN =\n    readN($source)\n    * 2;", 14),
            "for ($i = 0; $i < 3; $i++) {",
            "echo 'a; b;'; // c; d;",
            "#[Pure] function f() { return 1; }",
            "?> <p>a; b; c;</p> <?php run();",
        ],
        ["$a = 1; $b = 2;", "if ($x) { a(); b(); }"],
    ),
    (
        ".py .pyw .gd .nim",
        CALL_STEP,
        [
            'print("a; b")  # c; d',
            "for a in b[1:2]:",
            "key = {1: 2, 3: 4}",
            "elif find(lambda x: x, y):",
            "if data[a:b] == {1: 2}:",
            "text = '''if a: b; c'''",
        ],
        ["a = 1; b = 2", "if not rows: return None", "else: run()", "for a in b[1:2]: run(a)"],
    ),
    (
        ".rb",
        CALL_STEP,
        ["puts 'a; b' # c; d", "class A < B; end", 'puts "#{a}; #{b}"'],
        ["a = 1; b = 2"],
    ),
    (
        ".pl .pm",
        "my $totalN = readN($source);",
        [
            repeat("my $totalN =\n    readN($source)\n    * 2;", 14),
            "print 'a; b;'; # c; d;",
            "s/a;b;/c;/g;",
            "for (my $i = 0; $i < 3; $i++) {",
            "eval { run(); 1 };",
        ],
        ["my $a = 1; my $b = 2;", "if ($x) { a(); b(); }"],
    ),
    (
        ".lua",
        "local totalN = readN(source)",
        ['local s = "a; b" -- c; d', "local s = [[a; b; c]]", "--[[ a; b; c ]]"],
        ["local a = 1; local b = 2"],
    ),
    (
        ".sql",
        "UPDATE tableN\nSET total = N\nWHERE id = N;",
        ["SELECT 'a; b;'; -- c; d;", "/* a; b; */ SELECT 1;"],
        ["DELETE FROM a; DELETE FROM b;"],
    ),
    (
        ".sh .bash .zsh",
        "totalN=$(readN source)",
        [
            "if [ -f a ]; then",
            "for a in b; do",
            "-h) usage; exit 0 ;;",
            'echo "a; b" # c; d',
            "for (( i = 0; i < 3; i++ )); do",
            'x="$(dirname "$0"; pwd)"',
        ],
        ["a=1; b=2", "run a; run b"],
    ),
    (
        ".ps1 .psm1",
        "$totalN = Read-ItemN $source",
        [
            "$a = @{ x = 1; y = 2 }",
            "Passed { $n++; break }",
            'Write-Host "a; b" # c; d',
            "for ($i = 0; $i -lt 3; $i++) {",
        ],
        ["$a = 1; $b = 2", "if ($x) { Run-A; Run-B }"],
    ),
    (".bat .cmd", "set totalN=%sourceN%", ["set PATH=a;b;c", repeat("rem note N", 40)], []),
    (
        ".asm .s .nasm",
        "mov eax, N",
        ["mov eax, 1 ; first; second", "%define pair a; b", repeat("mov eax, N", 25)],
        [],
    ),
    (".r", "totalN <- readN(source)", ['s <- "a; b" # c; d'], ["a <- 1; b <- 2"]),
    (".jl", CALL_STEP, ['s = "a; b" # c; d', "m = [1 2; 3 4]"], ["a = 1; b = 2"]),
    (
        ".m",
        "totalN = readN(source);",
        ["m = [1 2; 3 4];", "disp('a; b;'); % c; d;", "t = a'; % b'; c;", "c = {1; 2};"],
        ["a = 1; b = 2;", "a = b'; c = d';"],
    ),
    (".ex .exs", CALL_STEP, ['s = "a; b" # c; d'], ["a = 1; b = 2"]),
    (".hs", CALL_STEP, ["case x of { 1 -> a; 2 -> b }", repeat("-- note N", 40)], []),
    (
        ".fs .fsx",
        "let totalN = readN source",
        ["let a = { x = 1; y = 2 }", "let a = [1; 2; 3]", repeat("// note N", 40)],
        ["let a = 1; let b = 2"],
    ),
    (
        ".ml .mli",
        "let totalN = readN source in",
        ["let a = { x = 1; y = 2 } in", repeat("(* note N *)", 40)],
        [],
    ),
    (
        ".pas .dpr .lpr",
        "totalN := ReadN(source);",
        [
            repeat("totalN :=\n  ReadN(source)\n  * 2;", 14),
            "procedure Run(a: Integer; b: Integer); cdecl;",
            "s := 'a; b;'; { c; d; }",
        ],
        ["a := 1; b := 2;"],
    ),
    (
        ".adb .ads",
        "Total_N := Read_N (Source);",
        [
            repeat("Total_N :=\n  Read_N (Source)\n  * 2;", 14),
            "procedure Run (A : Integer; B : Integer);",
            'S := "a; b;"; -- c; d;',
        ],
        ["A := 1; B := 2;"],
    ),
    (".vb .vbs .bas", CALL_STEP, ['x = "a; b" \' c; d', repeat("' note N", 40)], []),
    (
        ".f90 .f95",
        CALL_STEP,
        ["print *, 'a; b' ! c; d"],
        ["a = 1; b = 2", "integer :: a; integer :: b"],
    ),
    (".erl", "TotalN = readN(Source),", ["if A -> b; true -> c end", repeat("% note N", 40)], []),
    (
        ".clj .lisp .el",
        "(def totalN (readN source))",
        ['(print "a; b") ; c; d', repeat("; note N", 40)],
        [],
    ),
]

# Files that hold several languages, or whose language depends on the content.
PAGES = [
    (".m", '#import "A.h"\nif (x) { a(); b(); }', {"several statements": ["2"]}),
    (".m", '#import "A.h"\nlog("a; b;"); // a(); b();', {}),
    (".html", "<p>One</p>\n<!-- </div><div> -->\n<td>1</td><td>2</td>", {}),
    (".html", "<ul>\n<li>One</li><li>Two</li>\n</ul>", {"several elements": ["2"]}),
    (".html", "<p>a; b;</p>\n<script>\na(); b();\n</script>", {"several statements": ["3"]}),
    (".htm", "<style>\na { color: red; margin: 0 }\n</style>", {"several statements": ["2"]}),
    (".html", '<script type="application/json">\n{"a": "b; c; d"}\n</script>', {}),
    (".html", "<pre>\n</div><div>\n</pre>\n<svg><path d='M0 0'/></svg>", {}),
    (".html", "<p>\nText\n</p>\n" * 20, {"no blank line": ["1 (60 lines)"]}),
    (".vue", '<script lang="ts">\nlet a = 1; let b = 2;\n</script>', {"several statements": ["2"]}),
    (".svelte", "<script>\na(); b();\n</script>\n<p>Hi</p>", {"several statements": ["2"]}),
    (".php", "<p>a; b;</p>\n<?= $title; ?>\n<?php a(); ?>", {}),
    (".php", "<div>\n<?php a(); b(); ?>\n</div>", {"several statements": ["2"]}),
    (".php", "<div>\n</div><div>\n</div>", {"several elements": ["2"]}),
]


def main():
    failures = []

    with tempfile.TemporaryDirectory() as folder:
        for suffixes, step, quiet_lines, packed_lines in SAMPLES:
            for suffix in suffixes.split():
                path = Path(folder, f"sample{suffix}")
                failures += try_language(path, step, quiet_lines, packed_lines)

        for suffix, text, expected in PAGES:
            found = check(Path(folder, f"page{suffix}"), text)

            if found != expected:
                failures.append(f"{suffix}: {text[:60]!r} gave {found}")

    supported = LANGUAGES.keys() | PAGE_SUFFIXES
    tried = {suffix for suffixes, *_ in [*SAMPLES, *PAGES] for suffix in suffixes.split()}
    failures += [f"{suffix}: no sample" for suffix in sorted(supported - tried)]

    print("\n".join(failures) or f"All {len(supported)} suffixes are fine")
    sys.exit(bool(failures))


def try_language(path, step, quiet_lines, packed_lines):
    first_line = FIRST_LINES.get(path.suffix, "")
    quiet_lines = [first_line + line for line in quiet_lines]
    packed_lines = [first_line + line for line in packed_lines]

    groups = [repeat(step.replace("N", f"N{group}"), 4) for group in range(10)]

    if "no blank line" not in check(path, first_line + "\n".join(groups)):
        yield f"{path.suffix}: 40 steps without a blank line were not reported"

    if found := check(path, first_line + "\n\n".join(groups)):
        yield f"{path.suffix}: spaced steps gave {found}"

    for line in quiet_lines:
        if found := check(path, line):
            yield f"{path.suffix}: {line!r} gave {found}"

    for line in packed_lines:
        if "several statements" not in check(path, line):
            yield f"{path.suffix}: {line!r} was not reported"


def check(path, text):
    path.write_text(text, encoding="utf-8")
    report = check_file(path, OPTIONS)

    return {problem: places for problem, places in report.items() if places}


if __name__ == "__main__":
    main()
