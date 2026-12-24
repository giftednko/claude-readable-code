# Cleaning up safely

Tidiness never justifies losing work. A file can be the only copy, whatever its name looks
like. Notes for resuming work, backups and data kept on purpose are not leftovers.

## An existing mess

Take stock before touching anything. Group what you find, with size, last change, and
whether it is tracked, referenced or holds unsaved work. Propose what to remove, and delete
after the user agrees.

Look for empty folders too, since git does not show them. Outside a git repository, find
recent files with `find . -type f -newermt '2 hours ago'`.

Git cannot bring back untracked or ignored files. Do not use `git clean`, wildcards or
recursive deletion on a folder you did not create.

## Worktrees and branches

Run these inside a worktree before removing it:

```
git status --short --ignored
git for-each-ref --contains HEAD
```

`git worktree remove` stops at modified or untracked files, but it silently deletes ignored
ones. It also drops the commits of a detached HEAD that no branch or tag contains: in that
case the second command prints nothing.

Do not get past a refusal with `--force` or `git branch -D`. It means there is unsaved
work, so report it.
