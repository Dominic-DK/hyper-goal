#!/usr/bin/env python3
"""Install hyper-goal skill across agent CLI skill directories and add /과장된골 Claude Code slash alias."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_NAME = "hyper-goal"
KOREAN_COMMAND_NAME = "과장된골.md"

KOREAN_COMMAND_BODY = """---
description: 평범한 한 줄 목표를 1억 배 과장 목표(4단 증폭 문법 + 수직 관통 안전핀)로 재컴파일해 즉시 실행하거나 프롬프트로 출력
argument-hint: "[--only-prompt | --spawn] <평범한 한 줄 목표>"
---

`~/.agents/skills/hyper-goal/SKILL.md` 를 반드시 먼저 읽고 그 절차에 따라 `$ARGUMENTS` 를 처리한다.
"""


def default_targets(home: Path) -> tuple[tuple[str, Path], ...]:
    return (
        ("agents", home / ".agents" / "skills"),
        ("claude", home / ".claude" / "skills"),
        ("codex", home / ".codex" / "skills"),
        ("gemini", home / ".gemini" / "skills"),
    )


def install_link(source: Path, dest_parent: Path, copy_mode: bool, force: bool = False) -> str:
    dest_parent.mkdir(parents=True, exist_ok=True)
    dest = dest_parent / SKILL_NAME
    if dest.exists() and dest.resolve() == source.resolve():
        return f"already-source: {dest}"
    if dest.is_symlink():
        dest.unlink()
    elif dest.exists():
        if not force:
            return f"skipped-existing (pass --force to replace): {dest}"
        if dest.is_dir():
            shutil.rmtree(dest)
        else:
            dest.unlink()
    if copy_mode:
        shutil.copytree(source, dest, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"))
        return f"copied: {dest}"
    os.symlink(source, dest)
    return f"linked: {dest} -> {source}"


def install_claude_korean_command(home: Path) -> str:
    cmd_dir = home / ".claude" / "commands"
    cmd_dir.mkdir(parents=True, exist_ok=True)
    cmd_path = cmd_dir / KOREAN_COMMAND_NAME
    cmd_path.write_text(KOREAN_COMMAND_BODY, encoding="utf-8")
    return f"written: {cmd_path}"


def install_claude_agents(source: Path, home: Path, copy_mode: bool, force: bool = False) -> list[str]:
    src_agents = source / ".claude" / "agents"
    if not src_agents.is_dir():
        return []
    dst_dir = home / ".claude" / "agents"
    dst_dir.mkdir(parents=True, exist_ok=True)
    statuses: list[str] = []
    for agent_file in sorted(src_agents.glob("*.md")):
        dest = dst_dir / agent_file.name
        if dest.exists() and dest.resolve() == agent_file.resolve():
            statuses.append(f"already-linked: {dest}")
            continue
        if dest.is_symlink():
            dest.unlink()
        elif dest.exists():
            if not force:
                statuses.append(f"skipped-existing: {dest}")
                continue
            dest.unlink()
        if copy_mode:
            shutil.copy2(agent_file, dest)
            statuses.append(f"copied: {dest}")
        else:
            os.symlink(agent_file, dest)
            statuses.append(f"linked: {dest} -> {agent_file}")
    return statuses


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install hyper-goal skill, lightweight agents, and /과장된골 command")
    parser.add_argument("--copy", action="store_true", help="Copy files instead of creating symlinks")
    parser.add_argument("--force", action="store_true", help="Replace existing non-symlink target")
    parser.add_argument("--home", default=None, help="Override home directory (mainly for testing)")
    parser.add_argument(
        "--only",
        action="append",
        choices=("agents", "claude", "codex", "gemini"),
        default=[],
        help="Install only into selected target(s)",
    )
    args = parser.parse_args(argv)

    source = Path(__file__).resolve().parent.parent
    if not (source / "SKILL.md").is_file():
        print(f"error: SKILL.md not found next to installer ({source})", file=sys.stderr)
        return 2

    home = Path(args.home).expanduser().resolve() if args.home else Path.home()
    targets = default_targets(home)
    selected = set(args.only) if args.only else {name for name, _ in targets}
    for name, parent in targets:
        if name not in selected:
            continue
        status = install_link(source, parent, copy_mode=args.copy, force=args.force)
        print(f"[{name}] {status}")

    if "claude" in selected:
        print(f"[claude-cmd] {install_claude_korean_command(home)}")
        for ag_status in install_claude_agents(source, home, copy_mode=args.copy, force=args.force):
            print(f"[claude-agent] {ag_status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
