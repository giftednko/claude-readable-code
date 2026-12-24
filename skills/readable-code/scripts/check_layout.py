"""Point out the places where source code is too dense to read comfortably.

Works on the text of any language, so its results are hints, not errors.

With --hook it reads a PostToolUse event of Claude Code from standard input, checks only the
lines that were just written, and stays silent when they are fine.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Python would leave a __pycache__ folder inside the skill.
sys.dont_write_bytecode = True

from languages import (
    CSS,
    JAVASCRIPT,
    LANGUAGES,
    MARKUP,
    MATLAB,
    PAGE_SUFFIXES,
    PHP,
    SCSS,
    TYPESCRIPT,
)


DEFAULT_WIDTH = 100
DEFAULT_BLOCK = 15

# The hook interrupts Claude's work, so it leaves out the lines that are only a little long.
HOOK_WIDTH = 120

# The output is read by a model, so a long list is cut short: the first places are enough.
MAX_PLACES_SHOWN = 8

HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)

PHP_CODE = re.compile(
    r"<\?(?:php\b|=)"
    rf"(?P<code>(?:{'|'.join(PHP.strings)}|/\*.*?\*/|(?://|#)(?:(?!\?>)[^\n])*|.)*?)"
    r";?\s*(?:\?>|\Z)",
    re.S | re.M,
)

EMBEDDED_CODE = re.compile(
    r"<(?P<tag>script|style)\b(?P<attributes>[^>]*)>(?P<code>.*?)</(?P=tag)>",
    re.S | re.I,
)

EMBEDDED_KIND = re.compile(r"\b(?:lang|type)\s*=\s*[\"']?([^\s\"'>]+)", re.I)

# Their content is a drawing or a text whose layout matters.
KEPT_AS_IS = re.compile(r"<(?P<tag>svg|pre|textarea)\b.*?</(?P=tag)>", re.S | re.I)

BLOCK_TAG = (
    r"(?:div|section|article|header|footer|nav|main|aside|p|ul|ol|li|dl|form|fieldset|figure"
    r"|table|thead|tbody|tr|h[1-6])\b"
)

PACKED_ELEMENTS = re.compile(rf"</{BLOCK_TAG}>\s*<{BLOCK_TAG}", re.I)

# Tells Objective-C from MATLAB, which uses the same suffix.
OBJECTIVE_C = re.compile(r"^\s*(?:#\s*(?:import|include|define|if)|@\w+|//|/\*)", re.M)

IMPORT = re.compile(
    r"\s*(?:(?:#\s*include|import|from|using|use|require|package|mod|export \*)\b"
    r"|(?:const|let|var)\s+[^=]+=\s*require\b)"
)

# What a line calls: "check(", "x = check(", or "echo" before a string.
CALLED_NAME = re.compile(
    r"(?!(?:if|elif|for|while|switch|catch|return)\b)"
    r"(?:[^=()]*=\s*)?(?:await\s+|(?i:insert\s+into\s+))?"
    r"([\w.:$@\[\]]*\w\]?)!?(?:\s*\(|\s+\"\")"
)

# A name and a plain value: "MODE_ARM = 16".
CONSTANT = re.compile(r"[^=()]*[^=!<>()]=\s*-?[\w.:\"]+[,;]?$")

# Lines with only brackets, or with a word that opens or closes a block, are not steps.
BLOCK_EDGE = re.compile(
    r"\W*(?:else|fi|done|do|then|begin|try|finally|esac|end\s*\w*(?:\s+\w+)?)?\W*$", re.I
)

CONTINUES_BELOW = re.compile(r"(?:[,\\=(\[?&|]|(?<!\+)\+|=>|(?<=\s)_)$")
CONTINUES_ABOVE = re.compile(r"\s*(?:\.(?=\w)|\?\.|&&|\|\||\+(?!\+)|\?|:(?!:)|\||<<|,|and\b|or\b)")

# Marks the text that follows a closed block, which may go on: "do { ... } while (x);".
AFTER_BLOCK = "}"

# A long link or drawing cannot be split over several lines.
UNBREAKABLE = re.compile(r"://|\bd=\"[Mm]")


def main():
    options = parse_arguments()

    if options.hook:
        run_hook(options)
        return

    print(build_report(options.files, options) or "Layout looks fine")


def run_hook(options):
    event = json.load(sys.stdin.buffer)
    response = event["tool_response"]

    # A failed call carries the text of the error instead of an object.
    if not isinstance(response, dict):
        return

    path = Path(event["tool_input"]["file_path"])

    if path.suffix.lower() not in LANGUAGES.keys() | PAGE_SUFFIXES or not path.is_file():
        return

    if response.get("type") != "create":
        options.lines = find_added_lines(response.get("structuredPatch") or [])

    problems = describe_problems(path, options)

    # Claude pays for every word, and already knows the folder of the file it wrote.
    if problems:
        name = f"{path.parent.name}/{path.name}"
        send_to_claude(f"Layout hints for {name} (data tables can stay): {problems}")


def find_added_lines(patch):
    added = set()

    for hunk in patch:
        number = hunk["newStart"]

        for line in hunk["lines"]:
            if line.startswith("+"):
                added.add(number)

            # Removed lines, and the "\ No newline" note, are not in the new file.
            if not line.startswith(("-", "\\")):
                number += 1

    return added


def send_to_claude(message):
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": message,
        }
    }

    print(json.dumps(output))


def build_report(paths, options):
    problems = {path: describe_problems(path, options) for path in paths}

    return "\n".join(f"{path}: {found}" for path, found in problems.items() if found)


def describe_problems(path, options):
    return "; ".join(
        f"{problem} at line {summarize(places)}"
        for problem, places in check_file(path, options).items()
        if places
    )


def summarize(places):
    shown = ", ".join(places[:MAX_PLACES_SHOWN])
    hidden_count = len(places) - MAX_PLACES_SHOWN

    if hidden_count > 0:
        return f"{shown} and {hidden_count} more"

    return shown


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--hook", action="store_true", help="check the edit described on stdin")
    parser.add_argument("--lines", type=parse_range, help="only check this part, as START-END")
    parser.add_argument("--width", type=int, help="longest line allowed")
    parser.add_argument("--block", type=int, default=DEFAULT_BLOCK, help="most lines with no gap")

    options = parser.parse_args()

    if options.width is None:
        options.width = HOOK_WIDTH if options.hook else DEFAULT_WIDTH

    if not options.files and not options.hook:
        parser.error("no files to check")

    for path in options.files:
        if not path.is_file():
            parser.error(f"not a file: {path}")

    return options


def parse_range(text):
    start, separator, end = text.partition("-")

    if not (separator and start.isdigit() and end.isdigit()):
        raise argparse.ArgumentTypeError("expected START-END, for example 120-180")

    return range(int(start), int(end) + 1)


def check_file(path, options):
    """Return the lines to look at, grouped by problem."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    dense_blocks = []
    packed_lines = []
    packed_elements = []

    for language, part in split_by_language(text, path.suffix.lower()):
        lines = part.split("\n")
        code_lines = keep_only_code(part, language).split("\n")

        dense_blocks += find_dense_blocks(lines, code_lines, language, options)
        packed_lines += find_packed_lines(code_lines, language, options)

        if language is MARKUP:
            packed_elements += find_packed_elements(code_lines, options)

    return {
        "no blank line": [f"{start} ({count} lines)" for start, count in sorted(dense_blocks)],
        f"over {options.width} characters": list(find_long_lines(text.split("\n"), options)),
        "several statements": [str(number) for number in sorted(set(packed_lines))],
        "several elements": [str(number) for number in packed_elements],
    }


def split_by_language(text, suffix):
    """Return each language of a file with its part of the text, on its original lines."""
    if suffix in PAGE_SUFFIXES:
        return split_page(text)

    if suffix == ".m" and not OBJECTIVE_C.search(text):
        return [(MATLAB, text)]

    if suffix in LANGUAGES:
        return [(LANGUAGES[suffix], text)]

    return []


def split_page(text):
    parts = []
    php_spans = [match.span("code") for match in PHP_CODE.finditer(text)]

    if php_spans:
        parts.append((PHP, keep_spans(text, php_spans)))

    markup = HTML_COMMENT.sub(erase, PHP_CODE.sub(erase, text))

    for match in EMBEDDED_CODE.finditer(markup):
        language = find_embedded_language(match["tag"].lower(), match["attributes"])

        if language:
            parts.append((language, keep_spans(markup, [match.span("code")])))

    tags = KEPT_AS_IS.sub(erase, EMBEDDED_CODE.sub(erase, markup))

    return [*parts, (MARKUP, tags)]


def find_embedded_language(tag, attributes):
    match = EMBEDDED_KIND.search(attributes)
    kind = match[1].lower() if match else ""

    if tag == "style":
        return SCSS if kind in {"scss", "less"} else CSS

    if kind in {"ts", "tsx", "text/typescript"}:
        return TYPESCRIPT

    # Other types hold data or templates, such as application/json.
    is_javascript = not kind or re.search("javascript|module|babel|jsx?$", kind)

    return JAVASCRIPT if is_javascript else None


def keep_spans(text, spans):
    kept = []
    position = 0

    for start, end in spans:
        kept += [erase(text[position:start]), text[start:end]]
        position = end

    return "".join(kept) + erase(text[position:])


def erase(source):
    """Remove everything but the line breaks, so that the line numbers stay the same."""
    text = source if isinstance(source, str) else source[0]

    return "\n" * text.count("\n")


def keep_only_code(text, language):
    """Remove the comments and empty the strings, so that text is not taken for code."""
    comment = "|".join(language.comments)
    string = "|".join(language.strings)
    marks = re.compile(f"(?P<comment>{comment})|(?:{string})", re.S | re.M)

    def replace(match):
        return erase(match) if match["comment"] else '""' + erase(match)

    return marks.sub(replace, text)


def find_dense_blocks(lines, code_lines, language, options):
    statements = []
    open_brackets = []
    previous = ""

    # The extra blank line closes a block that reaches the end of the file.
    for number, (line, code) in enumerate(zip([*lines, ""], [*code_lines, ""]), start=1):
        is_gap = not line.strip() or matches(language.step_marks, line)

        if is_gap:
            is_long = len(statements) * language.step_weight > options.block

            if is_long and not is_table([code for _, code in statements]):
                first, last = statements[0][0], statements[-1][0]
                yield first, last - first + 1

            statements = []
            open_brackets = []
            previous = ""

        code = code.strip()

        if not code or matches(language.table_lines, code) or matches(language.step_rest, code):
            continue

        # The lines of a call or of a list are one statement, but not those of a function in it.
        is_inside_list = open_brackets[-1:] in (["("], ["["])
        is_new = not is_inside_list and starts_statement(code, previous, language)

        if is_new and is_selected(number, options.lines):
            statements.append((number, code))

        follow_brackets(code, open_brackets)
        previous = code


def is_table(statements):
    """Tell if nearly all the lines define a constant, or call the same function."""
    names = Counter(match[1] for match in map(CALLED_NAME.match, statements) if match)
    constant_count = sum(1 for statement in statements if CONSTANT.match(statement))

    return max([constant_count, *names.values()]) >= 0.8 * len(statements)


def starts_statement(code, previous, language):
    if BLOCK_EDGE.match(code) or IMPORT.match(code):
        return False

    if not previous:
        return True

    if matches(language.statement_start, code):
        return True

    if language.statement_end:
        return bool(re.search(language.statement_end, previous))

    return not CONTINUES_BELOW.search(previous) and not CONTINUES_ABOVE.match(code)


def follow_brackets(code, open_brackets):
    for character in code:
        if character in "([{":
            open_brackets.append(character)
        elif character in ")]}" and open_brackets:
            open_brackets.pop()


def find_packed_lines(code_lines, language, options):
    for number, code in enumerate(code_lines, start=1):
        if not is_selected(number, options.lines):
            continue

        if has_body_on_same_line(code, language):
            yield number
            continue

        if ";" not in code or not language.separates_with_semicolons:
            continue

        if matches(language.table_lines, code):
            continue

        if language.harmless_semicolons:
            code = remove_all(language.harmless_semicolons, code)

        if has_packed_block(code):
            yield number


def has_body_on_same_line(code, language):
    if ":" not in code or not language.body_on_same_line:
        return False

    # Slices and dictionaries have colons too, so look at what is outside the brackets.
    outside = remove_all(r"[(\[{][^()\[\]{}]*[)\]}]", code)

    return matches(language.body_on_same_line, outside)


def find_packed_elements(lines, options):
    for number, line in enumerate(lines, start=1):
        if PACKED_ELEMENTS.search(line) and is_selected(number, options.lines):
            yield number


def remove_all(pattern, code):
    """Remove also what becomes a match once the text inside it is gone."""
    previous = None

    while code != previous:
        previous = code
        code = re.sub(pattern, " ", code)

    return code


def has_packed_block(code):
    """Tell if a block of this line, or the line itself, holds more than one statement.

    Each block is counted alone: "check(() => { run(); }, 5);" has one inside and one outside.
    """
    open_brackets = []
    counts = [0]
    pending = [""]

    for character in code:
        is_in_list = open_brackets[-1:] in (["("], ["["])

        if character == ";" and not is_in_list:
            counts[-1] += has_new_statement(pending[-1])
            pending[-1] = ""

        elif character == "{":
            open_brackets.append(character)
            counts.append(0)
            pending.append("")

        elif character == "}" and len(counts) > 1:
            block_count = count_statements(counts.pop(), pending.pop())
            close_bracket(open_brackets, "{")

            if block_count > 1:
                return True

            # A block with a statement counts as one, unless it is an argument.
            if block_count and open_brackets[-1:] not in (["("], ["["]):
                counts[-1] += 1
                pending[-1] = AFTER_BLOCK

        elif character in "([":
            open_brackets.append(character)

            if not is_in_list:
                pending[-1] += character

        elif character in ")]":
            # Without a partner, it was opened on a line above, like all that came before it.
            if not close_bracket(open_brackets, "(["):
                counts[-1] = 0
                pending[-1] = ""

        elif not is_in_list:
            pending[-1] += character

    return any(count_statements(count, rest) > 1 for count, rest in zip(counts, pending))


def count_statements(count, rest):
    """Add the last statement of a block, which may have no semicolon: "{ a(); b() }"."""
    return count + 1 if count and has_new_statement(rest) else count


def close_bracket(open_brackets, kinds):
    if open_brackets and open_brackets[-1] in kinds:
        open_brackets.pop()
        return True

    return False


def has_new_statement(text):
    if text.startswith(AFTER_BLOCK):
        return bool(re.match(r"\s*(?!while\b|catch\b|finally\b|as\b|else\b)\w", text[1:]))

    return bool(re.search(r"[\w(]", text))


def find_long_lines(lines, options):
    for number, line in enumerate(lines, start=1):
        is_long = len(line) > options.width and not UNBREAKABLE.search(line)

        if is_long and is_selected(number, options.lines):
            yield str(number)


def matches(pattern, text):
    return bool(pattern and re.match(pattern, text))


def is_selected(number, selected):
    return selected is None or number in selected


if __name__ == "__main__":
    sys.exit(main())
