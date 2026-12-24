"""How each language writes comments and strings, so that the layout check reads only code.

To add a language, describe it with Language(...) and list its file suffixes in SUFFIXES.
The patterns are tried in order, so a longer mark comes before the one it starts with.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    comments: list[str]
    strings: list[str]

    # Ordinary code where a semicolon does not separate two statements.
    harmless_semicolons: str = ""

    # False where a semicolon has another meaning, or none.
    separates_with_semicolons: bool = True

    # A body on the line of its "if", once the brackets are gone: "if ready: start".
    body_on_same_line: str = ""

    # Lines that are entries of a table rather than steps, such as #define.
    table_lines: str = ""

    # What a line ends with when the statement is over. Without it, a statement ends with its
    # line, unless an operator shows that it goes on.
    statement_end: str = ""

    # What a new statement starts with, even when the one above has no ending mark.
    statement_start: str = ""

    # Lines that belong to the step above them, such as the properties of a CSS rule.
    step_rest: str = ""

    # Lines that separate two steps as well as a blank line does.
    step_marks: str = r"\s*(?:case\b.*:|default\s*:)"

    # How many lines count as one: a CSS rule or an HTML element is not a single step.
    step_weight: float = 1



def atomic(name, pattern):
    """Match a pattern without trying it again in other ways, which could take forever.

    Python writes this as (?>...) only since version 3.11.
    """
    return f"(?=(?P<{name}>{pattern}))(?P={name})"


SLASH_LINE = r"//[^\n]*"
SLASH_BLOCK = r"/\*.*?(?:\*/|\Z)"
HASH_LINE = r"#[^\n]*"
DASH_LINE = r"--[^\n]*"
PERCENT_LINE = r"%[^\n]*"
SEMICOLON_LINE = r";[^\n]*"

# In a shell or in Perl, "$#" and "${name#prefix}" are not comments.
HASH_AFTER_SPACE = r"(?<![^\s;(){}])#[^\n]*"

DOUBLE = r'"(?:\\.|[^"\\\n])*"'
SINGLE = r"'(?:\\.|[^'\\\n])*'"
DOUBLE_MULTILINE = r'"(?:\\.|[^"\\])*"'
SINGLE_MULTILINE = r"'(?:\\.|[^'\\])*'"
BACKTICK = r"`(?:\\.|[^`\\])*`"

# A JavaScript template may hold another one: `a ${isOpen ? `b` : ""}`.
TEMPLATE_VALUE = atomic("value", r"[^{}`]|`[^`]*`|\{[^{}]*\}")
TEMPLATE_PART = atomic("part", rf"\\.|\$\{{(?:{TEMPLATE_VALUE})*\}}|[^`\\]")
TEMPLATE = f"`(?:{TEMPLATE_PART})*`"

TRIPLE_DOUBLE = r'"""(?:\\.|[^\\])*?"""'
TRIPLE_SINGLE = r"'''(?:\\.|[^\\])*?'''"

# A command inside a string may hold strings of its own: "$(dirname "$0")".
COMMAND_WORD = atomic("word", r"[^()\"']|\"[^\"]*\"|'[^']*'|\([^()]*\)")
COMMAND_IN_STRING = rf"\$\((?:{COMMAND_WORD})*\)"
SHELL_STRING_PART = atomic("part", rf"\\.|{COMMAND_IN_STRING}|[^\"\\]")
POWERSHELL_STRING_PART = atomic("part", rf"`.|\"\"|{COMMAND_IN_STRING}|[^\"`]")

# Languages that escape a quote by doubling it.
DOUBLE_DOUBLED = r'"(?:""|[^"\n])*"'
SINGLE_DOUBLED = r"'(?:''|[^'\n])*'"
SINGLE_DOUBLED_MULTILINE = r"'(?:''|[^'])*'"

# One character only, because a lone quote also marks a lifetime ('a) or a name (x').
CHARACTER = r"(?<!\w)b?'(?:\\[^\n']+|\\'|[^\\'\n])'"

# C++ also uses the quote inside numbers: 1'000'000.
C_CHARACTER = r"(?<![0-9])'(?:\\.|[^'\\\n])+'"

# A slash opens a regular expression only where a value can start, otherwise it divides.
SLASH_REGEX = (
    r"(?:(?<=[(,=:\[!&|?{;+\n])|(?<=\breturn)|(?<=\bcase)|(?<=\btypeof))[ \t]*"
    r"/(?![*/])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/\w*"
)

# What ends a statement where semicolons are required.
SEMICOLON_OR_BLOCK = r"[;{}:]$"

CASE_BREAK = r"(?<=;)\s*break\s*;?\s*(?=\}|$)"

# An object type goes on one line in "size: { width: number; height: number }", but the body of
# an interface or a class, which follows its name, does not.
OBJECT_TYPE = (
    r"(?:(?<![\w$>)] )(?<![\w$>)])|(?<==> )|(?<=\b(?:as|is) )|(?<=\bextends ))"
    r"\{\s*(?:readonly\s+)?(?:[\w$]+|\[[^\]]*\])\??\s*:[^{}]*\}"
)
HTML_ENTITY = r"&#?\w+;"
PREPROCESSOR = r"\s*#\s*(?:define|undef|if|ifdef|ifndef|elif|else|endif|pragma|error)\b"

# "int size;" or "void run(int count);": a type and a name, with nothing to follow or compute.
DECLARATION = (
    r"\s*(?!(?:return|goto|throw|delete|new|else|await|yield|co_await|co_return|echo|print)\b)"
    r"(?:[\w:$@<\[][^\s;=(){}]*\s+)+[*&]*\$?[\w:~]+(?:\[[^\]]*\])*(?:\([^;{}]*\)[^;{}()]*)?;$"
)

AUTO_PROPERTY = r"[^(){}]*\{\s*(?:\w+\s+)?get;[^{}]*\}"
TYPED_MEMBER = r"\s*(?:[a-z]+\s+)*[\w$]+[?!]?\s*:\s*[^={};]*(?:=>[^={};]*)?;$"
TYPED_VARIABLE = r"\s*(?:[\w@]+\s+)*(?:let|var|val)\s+\w+\s*:\s*[^={]+$"
MATCH_ARM = r"[^{};]*->[^{};]*$"
GO_FIELD = r"\s*(?!(?:return|goto|defer|go|break|continue)\b)\w+\s+[\w.*\[\]]+(?:\s+\"\")?$"
MARKUP_LINE = r"\s*(?:</?[\w.]*[\s>]|/?>)"


C = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[r'R"(?P<tag>[^\s()\\]*)\(.*?\)(?P=tag)"', DOUBLE, C_CHARACTER],
    harmless_semicolons=CASE_BREAK,
    table_lines=f"{PREPROCESSOR}|{DECLARATION}",
    statement_end=SEMICOLON_OR_BLOCK,
)

C_SHARP = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[
        r'\$*(?P<quotes>"{3,})(?!").*?(?P=quotes)',
        r'(?:@\$?|\$@)"(?:""|[^"])*"',
        DOUBLE,
        SINGLE,
    ],
    harmless_semicolons=(
        r"\{\s*(?:(?:public|private|protected|internal)?\s*"
        r"(?:get|set|init)\s*(?:=>[^;{}]*)?;\s*)+\}"
        rf"|{CASE_BREAK}"
    ),
    table_lines=f"{PREPROCESSOR}|{AUTO_PROPERTY}|{DECLARATION}",
    statement_end=SEMICOLON_OR_BLOCK,
)

JAVA = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[TRIPLE_DOUBLE, DOUBLE, SINGLE],
    harmless_semicolons=CASE_BREAK,
    table_lines=DECLARATION,
    statement_end=SEMICOLON_OR_BLOCK,
)

KOTLIN = Language(
    comments=JAVA.comments,
    strings=JAVA.strings,
    harmless_semicolons=CASE_BREAK,
    table_lines=f"{TYPED_VARIABLE}|{MATCH_ARM}",
)

DART = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[TRIPLE_DOUBLE, TRIPLE_SINGLE, DOUBLE, SINGLE],
    harmless_semicolons=CASE_BREAK,
    table_lines=DECLARATION,
    statement_end=SEMICOLON_OR_BLOCK,
)

SCALA = Language(comments=[SLASH_LINE, SLASH_BLOCK], strings=[TRIPLE_DOUBLE, DOUBLE, CHARACTER])

SWIFT = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[r'#+".*?"#+', TRIPLE_DOUBLE, DOUBLE],
    table_lines=TYPED_VARIABLE,
)

GO = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[r"`[^`]*`", DOUBLE, SINGLE],
    harmless_semicolons=r"^[\s}]*(?:else\s+)?(?:if|for|switch)\b[^{}]*|^[^{};]*;[^{}]*\{$",
    table_lines=GO_FIELD,
)

RUST = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[r'\bb?r(?P<hashes>#*)".*?"(?P=hashes)', DOUBLE_MULTILINE, CHARACTER],
    statement_end=SEMICOLON_OR_BLOCK,
)

ZIG = Language(comments=[SLASH_LINE], strings=[r"\\\\[^\n]*", DOUBLE, SINGLE])

JAVASCRIPT = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=[TEMPLATE, DOUBLE, SINGLE, SLASH_REGEX],
    harmless_semicolons=f"{CASE_BREAK}|{HTML_ENTITY}",
    table_lines=MARKUP_LINE,
)

TYPESCRIPT = Language(
    comments=JAVASCRIPT.comments,
    strings=JAVASCRIPT.strings,
    harmless_semicolons=f"{OBJECT_TYPE}|{JAVASCRIPT.harmless_semicolons}",
    table_lines=f"{MARKUP_LINE}|{TYPED_MEMBER}",
)

# Only the start of a rule counts, because its properties belong together.
INSIDE_CSS_RULE = r".*[^{]$"

CSS = Language(
    comments=[SLASH_BLOCK],
    strings=[r"url\([^)\"']*\)", DOUBLE, SINGLE],
    statement_end=SEMICOLON_OR_BLOCK,
    step_rest=INSIDE_CSS_RULE,
    step_weight=3,
)

SCSS = Language(
    comments=[SLASH_LINE, SLASH_BLOCK],
    strings=CSS.strings,
    statement_end=SEMICOLON_OR_BLOCK,
    step_rest=INSIDE_CSS_RULE,
    step_weight=3,
)

PHP = Language(
    comments=[SLASH_LINE, r"#(?!\[)[^\n]*", SLASH_BLOCK],
    strings=[
        r"<<<[ \t]*(?P<label>[\"']?)(?P<tag>\w+)(?P=label)\n.*?^[ \t]*(?P=tag)\b",
        DOUBLE_MULTILINE,
        SINGLE_MULTILINE,
        BACKTICK,
    ],
    harmless_semicolons=CASE_BREAK,
    table_lines=DECLARATION,
    statement_end=SEMICOLON_OR_BLOCK,
)

PYTHON = Language(
    comments=[HASH_LINE],
    strings=[TRIPLE_DOUBLE, TRIPLE_SINGLE, DOUBLE, SINGLE],
    body_on_same_line=(
        r"\s*(?:if|elif|else|for|while|try|except|finally|with|async\s+for|async\s+with)\b"
        r"(?:\blambda\b[^:(\[{]*:|[^:(\[{])*:\s*[^\s:=]"
    ),
)

RUBY = Language(
    comments=[r"^=begin\b.*?^=end\b[^\n]*", HASH_AFTER_SPACE],
    strings=[
        r"<<[~-]?(?P<label>[\"']?)(?P<tag>[A-Z_]\w*)(?P=label)[^\n]*\n.*?^[ \t]*(?P=tag)\b",
        DOUBLE_MULTILINE,
        SINGLE_MULTILINE,
        BACKTICK,
        SLASH_REGEX,
    ],
    harmless_semicolons=r";\s*end\b",
)

PERL = Language(
    comments=[
        r"^=[a-zA-Z]\w*.*?(?:^=cut\b[^\n]*|\Z)",
        r"^__(?:END|DATA)__$.*",
        HASH_AFTER_SPACE,
    ],
    strings=[
        r"<<~?(?P<label>[\"']?)(?P<tag>[A-Za-z_]\w*)(?P=label)[^\n]*\n.*?^[ \t]*(?P=tag)\b",
        r"\b(?:s|tr|y)/(?:\\.|[^/\\])*/(?:\\.|[^/\\])*/\w*",
        r"\b(?:s|tr|y)\{(?:\\.|[^{}\\])*\}\s*\{(?:\\.|[^{}\\])*\}\w*",
        r"\b(?:m|q|qq|qw|qr)(?:/(?:\\.|[^/\\])*/|\{(?:\\.|[^{}\\])*\}|\((?:\\.|[^()\\])*\))\w*",
        r"[$@%&]\W",
        DOUBLE_MULTILINE,
        SINGLE_MULTILINE,
        BACKTICK,
        SLASH_REGEX,
        r"(?<=~)\s*/(?:\\.|[^/\\\n])*/\w*",
    ],
    harmless_semicolons=r";\s*1;?\s*(?=\})",
    statement_end=SEMICOLON_OR_BLOCK,
)

LUA = Language(
    comments=[r"--\[(?P<level>=*)\[.*?\](?P=level)\]", DASH_LINE],
    strings=[r"\[(?P<depth>=*)\[.*?\](?P=depth)\]", DOUBLE, SINGLE],
)

SQL = Language(
    comments=[DASH_LINE, SLASH_BLOCK],
    strings=[SINGLE_DOUBLED_MULTILINE, r'"[^"\n]*"', r"`[^`\n]*`"],
    statement_end=r";$",
    statement_start=(
        r"(?i)(?:insert|update|delete|create|alter|drop|declare|exec|merge|grant|truncate|print)\b"
    ),
    step_weight=2,
)

SHELL = Language(
    comments=[HASH_AFTER_SPACE],
    strings=[
        r"(?<!<)<<-?[ \t]*(?P<label>[\"'\\]?)(?P<tag>\w+)[\"']?[^\n]*\n.*?^\t*(?P=tag)$",
        r"\\.",
        f'"(?:{SHELL_STRING_PART})*"',
        r"'[^']*'",
    ],
    harmless_semicolons=(
        r";\s*(?=(?:then|do|else|elif|fi|done|esac)\b)"
        r"|^[^()]*\).*;;&?$|;;&?"
        r"|\{\s[^{}]*;\s*\}"
    ),
    step_marks=r".*;;&?$",
)

POWERSHELL = Language(
    comments=[r"<#.*?(?:#>|\Z)", r"(?<![^\s;(){}])#[^\n]*"],
    strings=[
        r'@"[ \t]*\n.*?\n"@',
        r"@'[ \t]*\n.*?\n'@",
        r"`.",
        f'"(?:{POWERSHELL_STRING_PART})*"',
        SINGLE_DOUBLED_MULTILINE,
    ],
    harmless_semicolons=rf"@\{{(?:[^{{}}]|\{{[^{{}}]*\}})*\}}|{CASE_BREAK}",
)

BATCH = Language(
    comments=[r"^[ \t]*@?(?:[rR][eE][mM]\b|::)[^\n]*"],
    strings=[r'"[^"\n]*"'],
    separates_with_semicolons=False,
)

ASSEMBLY = Language(
    comments=[SEMICOLON_LINE, SLASH_LINE, SLASH_BLOCK, HASH_AFTER_SPACE],
    strings=[DOUBLE, SINGLE],
    separates_with_semicolons=False,
    table_lines=r"\s*(?:[.%]\w+|\w+\s+(?:d[bwdq]|equ|proc|endp|macro|endm|segment|ends)\b)",
    step_marks=r"\s*(?:;|//|#|/\*|[\w.$@?]+:)",
    step_weight=0.5,
)

R = Language(comments=[HASH_LINE], strings=[DOUBLE_MULTILINE, SINGLE_MULTILINE, r"`[^`\n]*`"])

JULIA = Language(
    comments=[r"#=.*?(?:=#|\Z)", HASH_LINE],
    strings=[TRIPLE_DOUBLE, DOUBLE_MULTILINE, BACKTICK, CHARACTER],
)

ELIXIR = Language(
    comments=[HASH_AFTER_SPACE],
    strings=[TRIPLE_DOUBLE, TRIPLE_SINGLE, DOUBLE_MULTILINE, SINGLE],
)

HASKELL = Language(
    comments=[r"\{-.*?(?:-\}|\Z)", DASH_LINE],
    strings=[DOUBLE, CHARACTER],
    separates_with_semicolons=False,
)

F_SHARP = Language(
    comments=[SLASH_LINE, r"\(\*(?!\)).*?(?:\*\)|\Z)"],
    strings=[TRIPLE_DOUBLE, r'@"(?:""|[^"])*"', DOUBLE_MULTILINE, CHARACTER],
    harmless_semicolons=r"\{[^{}]*\}",
)

PASCAL = Language(
    comments=[SLASH_LINE, r"\{.*?(?:\}|\Z)", r"\(\*.*?(?:\*\)|\Z)"],
    strings=[SINGLE_DOUBLED],
    harmless_semicolons=(
        r";\s*(?:cdecl|stdcall|overload|override|virtual|abstract|inline|forward|external|static)\b"
    ),
    statement_end=SEMICOLON_OR_BLOCK,
)

VISUAL_BASIC = Language(
    comments=[r"'[^\n]*", r"^[ \t]*[rR][eE][mM]\b[^\n]*"],
    strings=[DOUBLE_DOUBLED],
    separates_with_semicolons=False,
    table_lines=(
        r"(?i)\s*(?:(?:(?:dim|public|private|friend|static)\s+)?(?:\w+\s+)*\w+\s+as\b[^=]*$"
        r"|option\b|\w+(?:\s*=\s*[&\w]+)?$)"
    ),
)

FORTRAN = Language(
    comments=[r"![^\n]*"],
    strings=[DOUBLE_DOUBLED, SINGLE_DOUBLED],
    table_lines=r"(?i)\s*(?:[^\";]*::[^;]*$|implicit\s+none|contains$)",
)

# A quote after a name or a bracket transposes a matrix.
MATLAB = Language(
    comments=[r"^[ \t]*%\{[ \t]*$.*?^[ \t]*%\}[ \t]*$", PERCENT_LINE],
    strings=[DOUBLE_DOUBLED, r"(?<![\w)\]}'.])'(?:''|[^'\n])*'"],
    harmless_semicolons=r"\{[^{}]*\}",
)

ADA = Language(
    comments=[DASH_LINE],
    strings=[DOUBLE_DOUBLED, r"(?<!\w)'[^\n]'"],
    statement_end=r"(?i)(?:;|\b(?:is|begin|then|else|loop|declare|private|record))$",
)

OCAML = Language(
    comments=[r"\(\*(?!\)).*?(?:\*\)|\Z)"],
    strings=[DOUBLE_MULTILINE, CHARACTER],
    separates_with_semicolons=False,
)

ERLANG = Language(
    comments=[PERCENT_LINE],
    strings=[DOUBLE_MULTILINE],
    separates_with_semicolons=False,
    statement_end=r"(?:[,;.]|->)$",
)

LISP = Language(
    comments=[SEMICOLON_LINE],
    strings=[r"\\.", DOUBLE_MULTILINE],
    separates_with_semicolons=False,
)


# The tags of a page. A step is a whole element, so a long run of lines is more acceptable.
MARKUP = Language(
    comments=[r"<!--.*?-->"],
    strings=[r"\"[^\"]*\"", r"(?<==)'[^']*'"],
    step_marks=r"\s*<!--",
    separates_with_semicolons=False,
    step_weight=0.375,
)

SUFFIXES = [
    (".c .h .cc .cpp .cxx .hh .hpp .hxx .inl .ino .m .mm .glsl .hlsl .cu", C),
    (".cs", C_SHARP),
    (".java .sol", JAVA),
    (".kt .kts .groovy .gradle", KOTLIN),
    (".dart", DART),
    (".scala .sc", SCALA),
    (".swift", SWIFT),
    (".go", GO),
    (".rs", RUST),
    (".zig", ZIG),
    (".js .mjs .cjs .jsx", JAVASCRIPT),
    (".ts .mts .cts .tsx", TYPESCRIPT),
    (".css", CSS),
    (".scss .less", SCSS),
    (".php", PHP),
    (".py .pyw .gd .nim", PYTHON),
    (".rb", RUBY),
    (".pl .pm", PERL),
    (".lua", LUA),
    (".sql", SQL),
    (".sh .bash .zsh", SHELL),
    (".ps1 .psm1", POWERSHELL),
    (".bat .cmd", BATCH),
    (".asm .s .nasm", ASSEMBLY),
    (".r", R),
    (".jl", JULIA),
    (".ex .exs", ELIXIR),
    (".hs", HASKELL),
    (".fs .fsx", F_SHARP),
    (".pas .dpr .lpr", PASCAL),
    (".adb .ads", ADA),
    (".ml .mli", OCAML),
    (".vb .vbs .bas", VISUAL_BASIC),
    (".f90 .f95", FORTRAN),
    (".erl", ERLANG),
    (".clj .lisp .el", LISP),
]

LANGUAGES = {suffix: language for suffixes, language in SUFFIXES for suffix in suffixes.split()}

# Pages that hold several languages: markup, with scripts, styles or PHP inside.
PAGE_SUFFIXES = {".html", ".htm", ".vue", ".svelte", ".php"}
