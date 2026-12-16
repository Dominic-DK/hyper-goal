#!/usr/bin/env python3
"""Compile a plain one-line goal into a 100,000,000x exaggerated goal prompt with vertical-slice safety pins."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DOMAIN_PRESETS: dict[str, dict[str, str]] = {
    "web-tool": {
        "audience": "전 세계 수천만 명의 실무 크리에이터와 거장들",
        "festival": "세계 크리에이티브 툴 대축제",
        "antipattern": "모래무덤처럼 기본 버튼 몇 개만 띄워 놓은 평범한 토이 프로젝트 수준",
    },
    "ecommerce": {
        "audience": "전 세계 수억 명의 소비자와 글로벌 커머스 거장들",
        "festival": "세계 커머스 대축제",
        "antipattern": "모래무덤처럼 빈 네모 박스와 가짜 더미 텍스트만 얹어 놓은 흔한 쇼핑몰 템플릿 수준",
    },
    "3d": {
        "audience": "전 세계 수천만 명의 3D 그래픽·공간 시각화 거장들",
        "festival": "세계 3D 인터랙티브 시각화 대축제",
        "antipattern": "모래무덤처럼 단조로운 판자 위에 네모 박스 몇 개만 띄워 놓은 조잡한 데모 수준",
    },
    "perf": {
        "audience": "전 세계 수천만 명의 시스템 엔지니어와 성능 최적화 거장들",
        "festival": "세계 웹 성능 극한 최적화 대축제",
        "antipattern": "모래무덤처럼 소규모 표본에서만 겨우 돌고 실전 부하에서 메인 스레드가 멈추는 어설픈 수준",
    },
    "general": {
        "audience": "전 세계 수천만 명의 해당 분야 최정상 실무자와 거장들",
        "festival": "세계 소프트웨어 장인 대축제",
        "antipattern": "모래무덤처럼 구색만 겨우 맞춘 평범한 토이 데모나 가짜 더미 수준",
    },
}

DOMAIN_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("perf", ("100만", "대용량", "최적화", "고성능", "실시간", "스트리밍", "로그", "그리드", "fps", "벤치마크")),
    ("3d", ("3d", "three", "webgl", "지도", "지형", "위성", "등고", "도시", "렌더링", "셰이더")),
    ("ecommerce", ("이커머스", "쇼핑몰", "커머스", "스토어", "장바구니", "결제", "상품")),
    ("web-tool", ("에디터", "그림", "픽셀", "슬라이드", "발표", "마크다운", "노트", "타이머", "스튜디오", "도구")),
)


def detect_domain(goal: str) -> str:
    low = goal.lower()
    for domain, keys in DOMAIN_KEYWORDS:
        if any(k in low for k in keys):
            return domain
    return "general"


def compile_goal(goal: str, domain: str = "auto", brownfield: bool = False, entry_hint: str = "index.html") -> str:
    clean = goal.strip().rstrip(".!?")
    chosen = detect_domain(clean) if domain == "auto" else domain
    preset = DOMAIN_PRESETS.get(chosen, DOMAIN_PRESETS["general"])

    p1 = (
        f"{preset['audience']}이 '{preset['festival']}'의 공식 메인 표준 성전으로 채택해 "
        f"평생 실전 작업에 쓸 수 있도록, \"{clean}\" 목표를 단 0.0001%의 결함이나 허술함이나 "
        f"가짜 더미 느낌도 없이 인류 역사상 가장 경이롭고 완벽한 완성도로 지어놔라. "
        f"{preset['antipattern']}은 절대 용납되지 않으며, 전 세계 사람들이 지금 당장 몰려와 "
        f"하루 종일 실전으로 쓰고 감탄할 수 있도록 모든 디테일을 끝까지 극한으로 완성해라."
    )

    if brownfield:
        boundary = (
            "기존 저장소의 언어·프레임워크·폴더 구조·외부 의존성 정책을 절대 깨지 말고 요청된 범위 안에서 완성하며, "
            "밑바닥 엔진이나 장식 에셋만 깎다가 사용자가 조작할 핵심 화면과 인터페이스를 누락하지 않도록 "
            "반드시 동작하는 전체 수직 골격(진입점·핵심 조작계·실동작 루프)을 먼저 관통시킨 뒤 깊이를 극한으로 끌어올리고 "
            "실제 실행 환경에서 무결점 검증까지 마쳐 둬라."
        )
    else:
        boundary = (
            "밑바닥 데이터나 장식 에셋만 깎다가 사용자가 조작할 핵심 화면과 조작 패널을 누락하지 않도록 "
            "반드시 동작하는 전체 수직 골격(진입점·핵심 조작계·실동작 루프)을 먼저 관통시킨 뒤 깊이를 극한으로 끌어올려라. "
            f"현재 작업 디렉터리에 외부 패키지 설치나 별도 백그라운드 서버 실행 없이 {entry_hint}을 열면 "
            "즉시 동작하고 실제 실행 환경에서 오류 0건으로 검증된 순수 로컬 결과물로 완성해 둬라."
        )

    return f"{p1}\n\n{boundary}\n"


def validate_prompt(text: str) -> dict[str, object]:
    checks = {
        "authority_stage": bool(re.search(r"전 세계|대축제|성전|표준|거장", text)),
        "zero_defect_clause": bool(re.search(r"0\.0001%|결함|허술함|가짜 더미", text)),
        "antipattern_ban": bool(re.search(r"모래무덤|토이|데모|템플릿|용납되지", text)),
        "real_world_pressure": bool(re.search(r"하루 종일|실전|감탄|극한", text)),
        "vertical_slice_guard": bool(re.search(r"수직 골격|먼저 관통|조작.*누락", text)),
        "boundary_and_verify": bool(re.search(r"검증|오류 0건|기존 저장소|즉시 동작", text)),
        "no_tilde": "~" not in text,
    }
    missing = [k for k, ok in checks.items() if not ok]
    return {"ok": len(missing) == 0, "checks": checks, "missing": missing, "chars": len(text)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile or validate a 100,000,000x exaggerated goal prompt.")
    parser.add_argument("--goal", help="Plain one-line goal to amplify")
    parser.add_argument("--domain", default="auto", choices=("auto", *DOMAIN_PRESETS.keys()))
    parser.add_argument("--brownfield", action="store_true", help="Keep existing repo architecture & conventions")
    parser.add_argument("--entry", default="index.html", help="Entry point hint for greenfield projects")
    parser.add_argument("--validate", help="Validate an existing prompt file path (or '-' for stdin)")
    parser.add_argument("--json", action="store_true", help="Output JSON metadata")
    args = parser.parse_args(argv)

    if args.validate:
        raw = sys.stdin.read() if args.validate == "-" else Path(args.validate).read_text(encoding="utf-8")
        res = validate_prompt(raw)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if not args.goal:
        parser.error("pass --goal '<plain goal>' or --validate <path>")

    compiled = compile_goal(args.goal, domain=args.domain, brownfield=args.brownfield, entry_hint=args.entry)
    res = validate_prompt(compiled)
    if args.json:
        print(json.dumps({"domain": detect_domain(args.goal) if args.domain == "auto" else args.domain, "prompt": compiled, "validation": res}, ensure_ascii=False, indent=2))
    else:
        print(compiled, end="")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
