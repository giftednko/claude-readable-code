---
name: readable-code
description: Write code a person can read (spaced, one idea per line, clear names) and keep projects tidy (no stray files, folders or old copies). Load before writing or editing code in any language or creating files, folders, branches or worktrees, and to tidy code or a repo ("unreadable code", "wall of code", "clean up this repo", "leftover files"). Skip if already loaded, and for one-off shell commands.
license: MIT
compatibility: The rules need nothing. The layout check needs Python 3.9 or later.
# This header is not loaded with the skill, so the list costs no tokens.
metadata:
  checked-languages: >-
    C, C++, C#, Objective-C, Java, Kotlin, Groovy, Scala, Dart, Swift, Go, Rust, Zig,
    JavaScript, TypeScript, JSX, HTML, CSS, SCSS, Less, Vue, Svelte, PHP, Python, GDScript,
    Nim, Ruby, Perl, Lua, SQL, shell, PowerShell, batch, assembly, R, Julia, MATLAB, Elixir,
    Erlang, Haskell, F#, OCaml, Lisp, Clojure, Pascal, Ada, Visual Basic, Fortran, Solidity,
    CUDA, GLSL, HLSL
hooks:
  PostToolUse:
    - matcher: "Write|Edit"
      hooks:
        - type: command
          timeout: 10
          # The skill may be installed for this project or for the user.
          command: >-
            for place in "$CLAUDE_PROJECT_DIR" "$HOME"; do
            script="$place/.claude/skills/readable-code/scripts/check_layout.py";
            if [ -f "$script" ]; then
            python "$script" --hook || python3 "$script" --hook; break; fi; done
---

# Readable code, tidy project

Write for the person who owns the project: they must see the steps of a function at a
glance and find every file where they expect it.

The project's formatter, linter and conventions win over this guide, but density is not a
convention: space out the code you add even in a cramped file, and leave the lines you were
not asked to touch as they are.

## Code

- Blank line between the steps of a function (2 to 8 lines each), after guard clauses and
  around multi-line blocks, never at random. Keep together what belongs together, such as a
  variable and the `if` that tests it.
- One statement per line, `if` and loop bodies on their own line, about 100 characters at
  most. When a call does not fit, give each argument its own line.
- One job per function, about 40 lines at most. A heading like `# labels` inside a function
  is the name of a function to extract.
- Return early. No more than three levels of nesting.
- Name intermediate results, repeated values and unexplained numbers. No nested ternaries.
- Whole words: `visible_points`, not `pts`. Short names only in tiny scopes (`i`, `x`).
- Comments say why. They do not repeat the code or narrate the edit.
- No classes, layers, docstrings or one-line helpers that nobody needs.

```python
# Cramped
def report(rows, d):
    rs = [r for r in rows if r["ok"] and r["ts"] >= d]
    if not rs: return None
    t = sum(r["amt"] for r in rs); return {"total": t, "avg": t / len(rs)}


# Readable
def build_report(sales, since):
    recent = [sale for sale in sales if sale["ok"] and sale["ts"] >= since]

    if not recent:
        return None

    total = sum(sale["amt"] for sale in recent)

    return {"total": total, "average": total / len(recent)}
```

When only tidying, keep behaviour and public names, prove it with the tests or by comparing
output, and report bugs instead of fixing them silently.

## Files

- Change the existing file: no `_v2`, `_new`, `_old`, `_final` or `.bak` beside it.
- Create only what the task needs, next to similar files. No unrequested summaries, notes
  or READMEs, and no folder for a single file.
- Trial scripts, logs, saved output and downloads go in the session's scratch folder, never
  in the repository or the home folder. Overwrite a log instead of numbering it.
- Reuse the existing build folder (ignored by git), branch and worktree.
- When you replace something, remove the old part in the same change, with its imports,
  tests, configuration and docs.
- Delete without asking only what this task created. List the rest and ask: it may be the
  only copy. Before removing a worktree or branch, or cleaning up an old mess, read
  `references/cleanup.md`.

## Before you finish

In Claude Code a hook checks the files you Write or Edit in about 50 languages, and reports
new lines that are too dense. These are hints: fix real code, leave data tables. It misses
files written through the shell. Unless installed as a plugin, it stops when the app restarts
and comes back when this skill is loaded again. Where it does not run, use this, and check
unknown languages by eye:

`python "${CLAUDE_SKILL_DIR}/scripts/check_layout.py" FILES`

At the end run `git status --short --ignored | head -30` with the tests, remove your
leftovers, stop the servers you started, and say which new files remain.
