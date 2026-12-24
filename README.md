<div align="center">

<img src="assets/icon.png" width="96" alt="">

# Readable Code for Claude

**A Claude skill that makes AI write code people can actually read,<br>and leaves no mess in your project.**

[![Tests](https://github.com/giftednko/claude-readable-code/actions/workflows/tests.yml/badge.svg)](https://github.com/giftednko/claude-readable-code/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/giftednko/claude-readable-code)](https://github.com/giftednko/claude-readable-code/releases/latest)
[![Languages](https://img.shields.io/badge/languages-52-blue)](#supported-languages)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Install](#install) · [What changes](#what-changes) · [The layout check](#the-layout-check) · [Languages](#supported-languages) · [Contribute](#add-a-language)

</div>

![The same function written twice: packed, with several statements on a line, and readable, with one step per paragraph](assets/before-after.svg)

<p align="center"><sub>Both functions return the same result. Only one of them can be reviewed.</sub></p>

AI models write code that works, but often as a solid wall: no blank lines, three statements on
a line, names like `rs` and `t2`. They also leave things behind, such as `utils_v2.py`, stray logs
and folders nobody asked for.

This skill gives Claude a short set of rules for both problems. In Claude Code it also adds a
check that reads every edit and tells Claude when the new lines are too dense, so it can fix them
before you see them.

## Install

### Claude Code

Install it as a plugin. This is the best way, because the check is always on:

```
/plugin marketplace add giftednko/claude-readable-code
/plugin install readable-code@giftednko
```

Or install only the skill, with the [skills](https://github.com/vercel-labs/skills) installer or by
copying [`skills/readable-code`](skills/readable-code) into `~/.claude/skills`:

```
npx skills add giftednko/claude-readable-code -g -a claude-code
```

The check needs Python 3.9 or later. On Windows it also needs
[Git for Windows](https://git-scm.com/downloads/win).

### claude.ai

Download [`readable-code.skill`](https://github.com/giftednko/claude-readable-code/releases/latest/download/readable-code.skill)
and upload it where you manage your skills. The rules work there too. The automatic check is only
in Claude Code.

### Make it permanent

Claude decides by itself when to load a skill. To load it every time, add this line to
`~/.claude/CLAUDE.md`:

```
Before writing code or creating files, load the skill `readable-code`, unless it is already loaded.
```

## What changes

| Code | Files |
|---|---|
| A blank line between the steps of a function | Changes the existing file: no `_v2`, `_new` or `.bak` |
| One statement per line | No summaries, notes or READMEs you did not ask for |
| One job per function, about 40 lines at most | Trial scripts and logs stay out of the project |
| Whole words: `visible_points`, not `pts` | Replaced code goes away with its tests and docs |
| Early returns, no nested ternaries | Asks before deleting anything it did not create |
| Comments that say why | Says which new files remain |

Your project comes first: its formatter, linter and conventions win over these rules. Claude spaces
out the code it adds and leaves the lines you did not ask about as they are.

Loading the skill costs about 1,250 tokens. The check costs nothing while the code is fine.

## The layout check

After each edit, the check looks at the new lines only and reports three things:

- several statements, or several HTML elements, on one line
- long runs of code without a blank line
- lines that are too long

A report is one short line, and only Claude reads it:

```
Layout hints for shop/checkout.py (data tables can stay): several statements at line 4, 6, 8, 10
```

It never changes your files. It knows that `for (;;)`, a match arm, a list of constants or a string
full of semicolons is not packed code, so it stays quiet about them.

You can also run it on any code:

```
python skills/readable-code/scripts/check_layout.py src/*.py
```

### How accurate is it?

| Test on real code | Result |
|---|---|
| Pairs of statements joined on purpose on one line | 7,930 of 7,930 found |
| Blocks squeezed on purpose into one line | 1,060 of 1,062 found; the other two are data tables |
| Python answers compared with Python's own parser, on 940 files | 132 right, 4 missed, no false alarms |

These were measured before the first release, on code from public and private projects, so the
scripts for it are not in this repository. The check judges layout only: good names and small
functions depend on the rules Claude follows.

### Supported languages

| Group | Languages |
|---|---|
| Web | HTML, CSS, SCSS, Less, JavaScript, TypeScript, JSX, Vue, Svelte, PHP |
| Systems | C, C++, Rust, Zig, Go, Swift, Objective-C, assembly |
| Applications | Java, Kotlin, C#, Dart, Scala, Groovy, Visual Basic, Pascal, Ada |
| Scripts | Python, Ruby, Perl, Lua, shell, PowerShell, batch, GDScript, Nim |
| Data and science | SQL, R, Julia, MATLAB, Fortran |
| Functional | Haskell, OCaml, F#, Elixir, Erlang, Lisp, Clojure |
| GPU and blockchain | CUDA, GLSL, HLSL, Solidity |

Every language is tested on written examples, and most of them also on real projects. Ada, Clojure,
Elixir, Erlang, GDScript, Groovy, Julia, MATLAB, Nim, OCaml, Scala, Solidity, Svelte and VB.NET have
seen only the examples so far, so reports about them are especially welcome.

In any other language the rules still apply, without the automatic check.

## Add a language

1. Describe its comments and strings in
   [`languages.py`](skills/readable-code/scripts/languages.py), and list its file suffixes there.
2. Add a few lines that must be reported, and a few that must not, to
   [`test_languages.py`](tests/test_languages.py).
3. Run the tests, which need nothing but Python:

```
python tests/test_languages.py
python tests/test_hooks.py
```

Did it complain about good code, or miss a wall? [Open an issue](https://github.com/giftednko/claude-readable-code/issues/new)
with the lines and the language.

## License

[MIT](LICENSE). This is a community project, not affiliated with Anthropic.
