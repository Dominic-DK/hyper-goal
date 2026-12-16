#!/usr/bin/env python3
"""Unit and fault-injection tests for hyper-goal skill, lightweight agent, blueprint, and installer."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import compile_prompt  # noqa: E402
import hyper_goal_agent  # noqa: E402
import install  # noqa: E402


class TestHyperGoal(unittest.TestCase):
    def test_skill_files_exist_and_valid(self) -> None:
        skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        evidence_md = (SKILL_ROOT / "references" / "evidence.md").read_text(encoding="utf-8")
        self.assertIn("name: hyper-goal", skill_md)
        self.assertIn("과장된골", skill_md)
        self.assertIn("Vertical Slice First", skill_md)
        prose_only = re.sub(r"`[^`]+`", "", skill_md)
        self.assertNotIn("~", prose_only)
        self.assertIn("Opus 5.5", evidence_md)

    def test_compile_and_validate_greenfield_and_brownfield(self) -> None:
        p_green = compile_prompt.compile_goal("로컬 마크다운 슬라이드 발표 웹앱 만들어줘")
        v_green = compile_prompt.validate_prompt(p_green)
        self.assertTrue(v_green["ok"], v_green)
        self.assertEqual(compile_prompt.detect_domain("로컬 마크다운 슬라이드 발표 웹앱 만들어줘"), "web-tool")

        p_brown = compile_prompt.compile_goal("대용량 로그 검색 화면 성능 개선해줘", brownfield=True)
        v_brown = compile_prompt.validate_prompt(p_brown)
        self.assertTrue(v_brown["ok"], v_brown)
        self.assertIn("기존 저장소", p_brown)
        self.assertEqual(compile_prompt.detect_domain("100만 건 대용량 로그 검색 최적화"), "perf")

    def test_validate_catches_weak_prompt(self) -> None:
        weak = compile_prompt.validate_prompt("그냥 웹페이지 만들어줘.")
        self.assertFalse(weak["ok"])
        self.assertIn("vertical_slice_guard", weak["missing"])
        self.assertIn("zero_defect_clause", weak["missing"])

    def test_lightweight_agent_dry_run_and_audit_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            audit_log = ws / ".hyper-goal" / "audit.log"
            cfg = hyper_goal_agent.HyperGoalConfig(
                goal="로컬 SQLite 테이블 탐색기 만들어줘",
                workspace=ws,
                dry_run=True,
                audit_log=audit_log,
            )
            res = hyper_goal_agent.run_hyper_goal_loop(cfg)
            self.assertEqual(res.status, "dry_run_ready")
            self.assertEqual(res.steps_executed, 0)
            self.assertTrue(res.verification_passed)
            self.assertTrue(res.trace_id.startswith("hg-"))
            self.assertTrue(audit_log.is_file())
            events = [json.loads(ln) for ln in audit_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertTrue(any(ev.get("event") == "compiled" and ev.get("trace_id") == res.trace_id for ev in events))

    def test_lightweight_agent_rejects_invalid_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = hyper_goal_agent.HyperGoalConfig(
                goal="a",
                workspace=Path(tmp),
                timeout_sec=10,
                max_steps=99,
                max_budget_usd=-1.0,
                dry_run=True,
            )
            res = hyper_goal_agent.run_hyper_goal_loop(cfg)
            self.assertEqual(res.status, "invalid_config")
            self.assertEqual(res.steps_executed, 0)
            self.assertFalse(res.verification_passed)
            self.assertIsNotNone(res.error)

    def test_blueprint_and_materialized_agents_contracts(self) -> None:
        bp_path = SKILL_ROOT / "blueprints" / "hyper_goal_team.json"
        self.assertTrue(bp_path.is_file())
        bp = json.loads(bp_path.read_text(encoding="utf-8"))
        self.assertEqual(bp["team_pattern"], "generator-critic")
        self.assertEqual(len(bp["agents"]), 2)
        families = {a["id"]: a["family"] for a in bp["agents"]}
        self.assertNotEqual(families["hyper-goal-builder"], families["hyper-goal-critic"])

        for fname in ("hyper-goal-builder.md", "hyper-goal-critic.md"):
            ag_path = SKILL_ROOT / ".claude" / "agents" / fname
            self.assertTrue(ag_path.is_file(), f"missing materialized agent: {ag_path}")
            lines = ag_path.read_text(encoding="utf-8").splitlines()
            self.assertGreaterEqual(len(lines), 45)

    def test_installer_creates_symlinks_agents_and_korean_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = install.main(["--home", tmp])
            self.assertEqual(rc, 0)
            root = Path(tmp)
            for sub in (".agents/skills/hyper-goal", ".claude/skills/hyper-goal", ".codex/skills/hyper-goal", ".gemini/skills/hyper-goal"):
                target = root / sub
                self.assertTrue(target.is_symlink(), f"missing symlink: {target}")
                self.assertEqual(target.resolve(), SKILL_ROOT.resolve())
            ko_cmd = root / ".claude" / "commands" / "과장된골.md"
            self.assertTrue(ko_cmd.is_file())
            self.assertIn("hyper-goal/SKILL.md", ko_cmd.read_text(encoding="utf-8"))
            for ag in ("hyper-goal-builder.md", "hyper-goal-critic.md"):
                ag_link = root / ".claude" / "agents" / ag
                self.assertTrue(ag_link.is_symlink(), f"missing agent symlink: {ag_link}")

    def test_cli_smoke(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SKILL_ROOT / "scripts" / "compile_prompt.py"), "--goal", "로컬 SQLite 테이블 뷰어 만들어줘", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn('"ok": true', proc.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            proc2 = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "scripts" / "hyper_goal_agent.py"), "--goal", "로컬 CSV 뷰어 만들어줘", "--workspace", tmp, "--dry-run"],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(proc2.stdout)
            self.assertEqual(payload["status"], "dry_run_ready")


if __name__ == "__main__":
    unittest.main()
