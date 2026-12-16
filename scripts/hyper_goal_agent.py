#!/usr/bin/env python3
"""Lightweight bounded loop agent for hyper-goal (/과장된골).

Compiles a plain one-line goal into a 100,000,000x exaggerated goal with
Vertical-Slice-First safety pins, spawns an isolated worker (via llm-assemble
or `claude -p`), verifies the vertical slice, and runs bounded repair steps
with structured JSONL audit telemetry.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import logging
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from compile_prompt import DOMAIN_PRESETS, compile_goal, detect_domain, validate_prompt  # noqa: E402

logger = logging.getLogger("hyper_goal.agent")
DEFAULT_ASSEMBLE_SCRIPT = Path.home() / ".agents" / "skills" / "llm-assemble" / "scripts" / "assemble.py"


@dataclasses.dataclass(frozen=True)
class HyperGoalConfig:
    """Typed input schema contract for the lightweight hyper-goal loop agent."""

    goal: str
    workspace: Path
    domain: str = "auto"
    brownfield: bool = False
    entry: str = "index.html"
    backend: str = "claude"
    model: str = "opus"
    effort: str = "high"
    timeout_sec: int = 3600
    max_steps: int = 2
    max_budget_usd: float | None = None
    dry_run: bool = False
    verify_cmd: str | None = None
    audit_log: Path | None = None

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.goal or len(self.goal.strip()) < 4:
            errors.append("goal must be at least 4 non-whitespace characters")
        if self.domain not in ("auto", *DOMAIN_PRESETS.keys()):
            errors.append(f"invalid domain: {self.domain}")
        if self.timeout_sec < 30 or self.timeout_sec > 7200:
            errors.append("timeout_sec must be between 30 and 7200")
        if self.max_steps < 1 or self.max_steps > 5:
            errors.append("max_steps must be between 1 and 5")
        if self.max_budget_usd is not None and self.max_budget_usd <= 0:
            errors.append("max_budget_usd must be positive")
        return errors


@dataclasses.dataclass
class HyperGoalRunResult:
    """Typed output schema contract emitted by the lightweight loop agent."""

    trace_id: str
    status: str
    domain: str
    dry_run: bool
    steps_executed: int
    max_steps: int
    compiled_prompt: str
    validation: dict[str, Any]
    spawn_command: list[str]
    verification_passed: bool
    audit_log_path: str | None
    duration_ms: int
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _emit_audit_event(audit_log: Path | None, trace_id: str, event: str, payload: dict[str, Any]) -> None:
    record = {
        "ts": dt.datetime.now(tz=dt.timezone.utc).isoformat(),
        "trace_id": trace_id,
        "event": event,
        **payload,
    }
    logger.info("%s %s", event, json.dumps(record, ensure_ascii=False))
    if audit_log is None:
        return
    try:
        audit_log.parent.mkdir(parents=True, exist_ok=True)
        with audit_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as exc:
        logger.warning("failed to write audit.log (%s): %s", audit_log, exc)


def build_spawn_command(
    cfg: HyperGoalConfig,
    prompt_file: Path,
    output_dir: Path,
    assemble_script: Path | None = None,
) -> list[str]:
    """Build an isolated spawn command preferring llm-assemble, falling back to `claude -p`."""
    asm = assemble_script if assemble_script is not None else DEFAULT_ASSEMBLE_SCRIPT
    if asm.is_file():
        cmd = [
            sys.executable,
            str(asm),
            "run",
            "--backend",
            cfg.backend,
            "--model",
            cfg.model,
            "--billing",
            "subscription-only",
            "--effort",
            cfg.effort,
            "--mode",
            "write",
            "--allow-full-workspace",
            "--allow-loose-packet",
            "--workspace",
            str(cfg.workspace),
            "--prompt-file",
            str(prompt_file),
            "--output-dir",
            str(output_dir),
            "--timeout",
            str(cfg.timeout_sec),
        ]
        if cfg.max_budget_usd is not None and cfg.backend == "claude":
            cmd += ["--max-budget-usd", str(cfg.max_budget_usd)]
        return cmd

    claude_bin = shutil.which("claude") or "claude"
    cmd = [
        claude_bin,
        "-p",
        "--model",
        cfg.model,
        "--effort",
        cfg.effort,
        "--no-session-persistence",
        "--permission-mode",
        "dontAsk",
    ]
    if cfg.max_budget_usd is not None:
        cmd += ["--max-budget-usd", str(cfg.max_budget_usd)]
    return cmd


def _run_verification(cfg: HyperGoalConfig, trace_id: str) -> tuple[bool, str]:
    """Verify vertical-slice entry point and optional user verification command."""
    if not cfg.brownfield:
        entry_path = cfg.workspace / cfg.entry
        if not entry_path.is_file() or entry_path.stat().st_size == 0:
            return False, f"vertical-slice entry point missing or empty: {cfg.entry}"
    if not cfg.verify_cmd:
        return True, "entry_point_ok"
    try:
        proc = subprocess.run(
            cfg.verify_cmd,
            shell=True,
            cwd=str(cfg.workspace),
            capture_output=True,
            text=True,
            timeout=min(120, cfg.timeout_sec),
        )
        if proc.returncode == 0:
            return True, (proc.stdout or "verify_cmd passed").strip()[:400]
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()[:400]
        return False, f"verify_cmd failed: {err}"
    except (OSError, subprocess.TimeoutExpired) as exc:
        _emit_audit_event(cfg.audit_log, trace_id, "verify_error", {"error": str(exc)})
        return False, f"verify_cmd exception: {exc}"


def run_hyper_goal_loop(
    cfg: HyperGoalConfig,
    *,
    assemble_script: Path | None = None,
) -> HyperGoalRunResult:
    """Execute bounded compile -> spawn -> verify -> repair loop with full audit telemetry."""
    t0 = time.monotonic()
    trace_id = f"hg-{uuid.uuid4().hex[:12]}"
    errors = cfg.validate()
    if errors:
        msg = "; ".join(errors)
        _emit_audit_event(cfg.audit_log, trace_id, "invalid_config", {"errors": errors})
        return HyperGoalRunResult(
            trace_id=trace_id,
            status="invalid_config",
            domain=cfg.domain,
            dry_run=cfg.dry_run,
            steps_executed=0,
            max_steps=cfg.max_steps,
            compiled_prompt="",
            validation={"ok": False, "missing": errors},
            spawn_command=[],
            verification_passed=False,
            audit_log_path=str(cfg.audit_log) if cfg.audit_log else None,
            duration_ms=round((time.monotonic() - t0) * 1000),
            error=msg,
        )

    resolved_domain = detect_domain(cfg.goal) if cfg.domain == "auto" else cfg.domain
    compiled = compile_goal(cfg.goal, domain=resolved_domain, brownfield=cfg.brownfield, entry_hint=cfg.entry)
    val = validate_prompt(compiled)
    run_root = cfg.workspace / ".hyper-goal" / trace_id
    prompt_file = run_root / "step1_prompt.md"
    out_dir = run_root / "step1_out"
    sample_cmd = build_spawn_command(cfg, prompt_file, out_dir, assemble_script=assemble_script)

    _emit_audit_event(
        cfg.audit_log,
        trace_id,
        "compiled",
        {"domain": resolved_domain, "dry_run": cfg.dry_run, "validation_ok": val["ok"], "max_steps": cfg.max_steps},
    )

    if cfg.dry_run:
        return HyperGoalRunResult(
            trace_id=trace_id,
            status="dry_run_ready",
            domain=resolved_domain,
            dry_run=True,
            steps_executed=0,
            max_steps=cfg.max_steps,
            compiled_prompt=compiled,
            validation=val,
            spawn_command=sample_cmd,
            verification_passed=bool(val["ok"]),
            audit_log_path=str(cfg.audit_log) if cfg.audit_log else None,
            duration_ms=round((time.monotonic() - t0) * 1000),
        )

    if not cfg.workspace.is_dir():
        msg = f"workspace directory does not exist: {cfg.workspace}"
        _emit_audit_event(cfg.audit_log, trace_id, "workspace_error", {"error": msg})
        return HyperGoalRunResult(
            trace_id=trace_id,
            status="failed",
            domain=resolved_domain,
            dry_run=False,
            steps_executed=0,
            max_steps=cfg.max_steps,
            compiled_prompt=compiled,
            validation=val,
            spawn_command=sample_cmd,
            verification_passed=False,
            audit_log_path=str(cfg.audit_log) if cfg.audit_log else None,
            duration_ms=round((time.monotonic() - t0) * 1000),
            error=msg,
        )

    run_root.mkdir(parents=True, exist_ok=True)
    current_prompt = compiled
    last_cmd = sample_cmd
    last_error: str | None = None
    step = 0
    verified = False

    while step < cfg.max_steps:
        step += 1
        step_prompt = run_root / f"step{step}_prompt.md"
        step_out = run_root / f"step{step}_out"
        step_prompt.write_text(current_prompt, encoding="utf-8")
        last_cmd = build_spawn_command(cfg, step_prompt, step_out, assemble_script=assemble_script)
        _emit_audit_event(cfg.audit_log, trace_id, "step_start", {"step": step, "cmd": last_cmd[:4]})

        try:
            use_stdin = (len(last_cmd) >= 2 and last_cmd[1] == "-p")
            proc = subprocess.run(
                last_cmd,
                cwd=str(cfg.workspace),
                input=current_prompt if use_stdin else None,
                capture_output=True,
                text=True,
                timeout=cfg.timeout_sec + 30,
            )
            if proc.returncode != 0:
                last_error = (proc.stderr or proc.stdout or f"worker exit {proc.returncode}").strip()[-400:]
                _emit_audit_event(cfg.audit_log, trace_id, "step_failed", {"step": step, "rc": proc.returncode, "error": last_error})
            else:
                verified, v_detail = _run_verification(cfg, trace_id)
                _emit_audit_event(cfg.audit_log, trace_id, "step_verified", {"step": step, "ok": verified, "detail": v_detail})
                if verified:
                    last_error = None
                    break
                last_error = v_detail
        except (OSError, subprocess.TimeoutExpired) as exc:
            last_error = str(exc)
            _emit_audit_event(cfg.audit_log, trace_id, "step_exception", {"step": step, "error": last_error})

        if step < cfg.max_steps and last_error:
            current_prompt = (
                f"{compiled}\n\n[보완 지시 — Step {step} 검증 실패 복구]\n"
                f"직전 단계에서 다음 결함이 발견되었다: {last_error}\n"
                "기존 작업물을 이어받아 위 결함(특히 수직 골격 진입점과 핵심 조작계)을 우선 해결하고 재검증해라.\n"
            )

    status = "completed" if verified else "failed"
    _emit_audit_event(cfg.audit_log, trace_id, "finished", {"status": status, "steps_executed": step})
    return HyperGoalRunResult(
        trace_id=trace_id,
        status=status,
        domain=resolved_domain,
        dry_run=False,
        steps_executed=step,
        max_steps=cfg.max_steps,
        compiled_prompt=compiled,
        validation=val,
        spawn_command=last_cmd,
        verification_passed=verified,
        audit_log_path=str(cfg.audit_log) if cfg.audit_log else None,
        duration_ms=round((time.monotonic() - t0) * 1000),
        error=last_error,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lightweight bounded loop agent for hyper-goal (/과장된골).")
    parser.add_argument("--goal", required=True, help="Plain one-line goal to amplify and execute")
    parser.add_argument("--workspace", default=".", help="Target workspace directory")
    parser.add_argument("--domain", default="auto", choices=("auto", *DOMAIN_PRESETS.keys()))
    parser.add_argument("--brownfield", action="store_true", help="Respect existing repository conventions")
    parser.add_argument("--entry", default="index.html", help="Vertical-slice entry point path")
    parser.add_argument("--backend", default=os.environ.get("HYPER_GOAL_BACKEND", "claude"))
    parser.add_argument("--model", default=os.environ.get("HYPER_GOAL_MODEL", "opus"))
    parser.add_argument("--effort", default="high", choices=("low", "medium", "high", "xhigh"))
    parser.add_argument("--timeout", type=int, default=int(os.environ.get("HYPER_GOAL_TIMEOUT_SEC", "3600")))
    parser.add_argument("--max-steps", type=int, default=int(os.environ.get("HYPER_GOAL_MAX_STEPS", "2")))
    parser.add_argument("--budget", type=float, default=None, help="Hard spend cap in USD (claude backend)")
    parser.add_argument("--verify-cmd", default=None, help="Optional verification shell command run after each step")
    parser.add_argument("--audit-log", default=None, help="JSONL audit.log path for structured telemetry")
    parser.add_argument("--dry-run", action="store_true", help="Compile, validate, and print spawn plan without spawning")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    ws = Path(args.workspace).expanduser().resolve()
    audit_path = Path(args.audit_log).expanduser().resolve() if args.audit_log else (ws / ".hyper-goal" / "audit.log")

    cfg = HyperGoalConfig(
        goal=args.goal,
        workspace=ws,
        domain=args.domain,
        brownfield=args.brownfield,
        entry=args.entry,
        backend=args.backend,
        model=args.model,
        effort=args.effort,
        timeout_sec=args.timeout,
        max_steps=args.max_steps,
        max_budget_usd=args.budget,
        dry_run=args.dry_run,
        verify_cmd=args.verify_cmd,
        audit_log=audit_path,
    )
    res = run_hyper_goal_loop(cfg)
    print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
    return 0 if res.status in ("completed", "dry_run_ready") else 1


if __name__ == "__main__":
    raise SystemExit(main())
