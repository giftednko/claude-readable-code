"""Run the hooks with the very commands that Claude Code runs: python tests/test_hooks.py

There are two of them. The plugin has its own in hooks/hooks.json. The skill installed by itself
has one in the header of SKILL.md, which must find the skill in the project or in the home folder.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
SKILL = REPOSITORY / "skills/readable-code"

PACKED_CODE = "a = 1; b = 2\nc = 3\n"
READABLE_CODE = "a = 1\nb = 2\n"


def main():
    failures = []

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        home, project, empty = root / "home", root / "project", root / "empty"
        empty.mkdir()

        for place in (home, project):
            shutil.copytree(SKILL, place / ".claude/skills/readable-code")

        skill_command = read_skill_command()
        plugin_command = read_plugin_command()

        installations = {
            "plugin": (plugin_command, {"HOME": empty, "CLAUDE_PLUGIN_ROOT": REPOSITORY}),
            "user": (skill_command, {"HOME": home, "CLAUDE_PROJECT_DIR": empty}),
            "project": (skill_command, {"HOME": empty, "CLAUDE_PROJECT_DIR": project}),
        }

        for name, (command, variables) in installations.items():
            for problem in try_installation(root, command, variables):
                failures.append(f"{name}: {problem}")

        # The plugin already has its hook, so the one of the skill must keep out of the way.
        if run(skill_command, {"HOME": empty, "CLAUDE_PROJECT_DIR": empty}, "{}"):
            failures.append("the hook of the skill spoke although the skill is not there")

        if os.name != "nt":
            only_python3 = root / "bin"
            only_python3.mkdir()
            (only_python3 / "python3").symlink_to(sys.executable)
            command, variables = installations["user"]

            for problem in try_installation(root, command, {**variables, "PATH": only_python3}):
                failures.append(f"without the name python: {problem}")

    print("\n".join(failures) or "The hooks are fine")
    sys.exit(bool(failures))


def read_plugin_command():
    settings = json.loads((REPOSITORY / "hooks/hooks.json").read_text(encoding="utf-8"))

    return settings["hooks"]["PostToolUse"][0]["hooks"][0]["command"]


def read_skill_command():
    """Join the lines of the command, as YAML does after ">-"."""
    header = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
    lines = re.search(r"command: >-\n(.*)", header, re.S)[1].splitlines()

    return " ".join(line.strip() for line in lines)


def try_installation(root, command, variables):
    source = root / "shop.py"

    source.write_text(PACKED_CODE, encoding="utf-8")
    created = {"type": "create", "structuredPatch": []}

    if "several statements at line 1" not in run(command, variables, describe(source, created)):
        yield "a new packed file was not reported"

    patch = [{"newStart": 2, "lines": ["-c = 4", "+c = 3"]}]
    updated = {"type": "update", "structuredPatch": patch}

    if run(command, variables, describe(source, updated)):
        yield "an edit was blamed for a line that was already there"

    source.write_text(READABLE_CODE, encoding="utf-8")

    if run(command, variables, describe(source, created)):
        yield "readable code was reported"


def describe(source, response):
    return json.dumps({"tool_input": {"file_path": str(source)}, "tool_response": response})


def run(command, variables, event):
    environment = {**os.environ, **{name: str(value) for name, value in variables.items()}}

    result = subprocess.run(
        [shutil.which("bash"), "-c", command],
        input=event,
        env=environment,
        capture_output=True,
        text=True,
    )

    if result.returncode:
        raise RuntimeError(f"exit code {result.returncode}: {result.stderr}")

    return result.stdout


if __name__ == "__main__":
    main()
