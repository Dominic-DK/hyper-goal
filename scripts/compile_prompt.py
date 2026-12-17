#!/usr/bin/env python3
"""한 줄 목표를 판정표·조각·확인·끝내기까지 시키는 목표 글로 바꾼다. 장부(goal.py)를 쓸 수 없는 모델에 붙여 넣는 용도다."""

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
    """장부가 없는 모델에게도 나누기·확인·끝내기를 시키는 목표 글. 부풀리기는 [수준] 한 문단뿐이다."""
    clean = goal.strip()
    chosen = detect_domain(clean) if domain == "auto" else domain
    preset = DOMAIN_PRESETS.get(chosen, DOMAIN_PRESETS["general"])
    boundary = (
        "기존 저장소의 언어·프레임워크·폴더 구조·의존성 정책을 따르고 요청한 범위 안에서 완성한다."
        if brownfield else
        f"외부 패키지 설치나 백그라운드 서버 없이 {entry_hint} 하나로 바로 열려 즉시 동작하게 만든다. 목표에 맞지 않으면 여는 파일은 바꿔도 된다."
    )
    return f"""[목표]
{clean}

[수준]
{preset['audience']}이 '{preset['festival']}'의 표준으로 채택해 하루 종일 실전에 쓸 수준이다. {preset['antipattern']}은 받지 않는다. 결함, 허술함, 가짜 더미는 0.0001%도 남기지 않는다.

[진행] 한 번에 만들지 않는다. 나누고, 확인하고, 끝까지 간다.
1. 목표의 말 한 마디마다 그 말이 이뤄졌을 때 밖에서 보이는 결과와 확인할 방법을 판정표로 먼저 적는다. 기술이나 기능 목록은 적지 않는다. 방법은 만들면서 고른다.
2. 결과 하나와 확인 하나로 된 조각으로 나눈다. 첫 조각은 진입점, 핵심 조작, 실제 동작을 가장 얇게 한 번 잇는 수직 골격이다. 이것을 먼저 관통시키기 전에는 다른 조각을 시작하지 않는다.
3. 조각마다 만들고, 실제로 돌려 확인하고, 통과한 뒤에 다음으로 간다. 골격이 여전히 동작하는지도 매번 다시 본다. 같은 방법으로 세 번 떨어지면 더 잘게 나누거나 방법을 바꾼다.
4. 조각이 모두 통과하면 판정표를 처음부터 다시 돌린다. 그다음 결과물을 처음 보는 사람처럼 열어 목표와 한 마디씩 대조하고, 빠진 것은 새 조각으로 더한다.
5. 판정표가 전부 통과할 때까지 멈추지 않고, 계속할지 묻지 않는다. 사용자만 정할 수 있는 조각은 세워 두고 나머지를 계속한다.

[경계]
{boundary} 커밋, 푸시, 배포, 결제는 시키지 않았으면 하지 않는다. 끝나면 판정표와 확인한 방법을 보고하고, 남은 것이 있으면 맨 앞에 적는다.
"""


def validate_prompt(text: str) -> dict[str, object]:
    checks = {
        "authority_stage": bool(re.search(r"전 세계|대축제|성전|표준|거장", text)),
        "zero_defect_clause": bool(re.search(r"0\.0001%|결함|허술함|가짜 더미", text)),
        "antipattern_ban": bool(re.search(r"모래무덤|토이|데모|템플릿|용납되지", text)),
        "real_world_pressure": bool(re.search(r"하루 종일|실전|감탄|극한", text)),
        "vertical_slice_guard": bool(re.search(r"수직 골격|먼저 관통|조작.*누락", text)),
        "boundary_and_verify": bool(re.search(r"검증|오류 0건|기존 저장소|즉시 동작", text)),
        "criteria_first": bool(re.search(r"판정", text)),
        "divided": bool(re.search(r"조각", text)),
        "until_done": bool(re.search(r"통과할 때까지|끝까지 간다", text)),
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
