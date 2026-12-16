# hyper-goal (`/과장된골`)

**Goal-amplification compiler & execution skill for Claude Code, Codex, Gemini CLI, and Antigravity.**

평범한 한 줄 요구사항을 세부 기술·기능 체크리스트 강제 없이 모델의 자발적 스펙 상한선을 해제하는 **1억 배 과장 목표(4단 증폭 문법 + 수직 관통 완결성 안전핀)**로 재컴파일해 즉시 실행하거나 프롬프트로 출력하는 제로 의존성(Python 3.10+ 표준 라이브러리) 스킬입니다.

---

## 왜 만들었는가 (실측 A/B 실험 근거)

"클로드에게 모래성을 만들라고 하면 모래무덤만 지어 두니, 전 세계 사람들이 와서 쓸 무결점 모래대축제 성을 지으라고 1억 배 과장해 시켜야 한다"는 가설을 `Claude Opus 5.5 (effort=high)` 4개 웹 엔지니어링 주제 × A/B 총 8개 격리 빌드로 직접 검증했습니다.

- 공개 비교 아카이브: https://dominic-dk.github.io/opus-goal-ab-test/
- 격리 실행 하네스: https://github.com/Dominic-DK/llm-assemble

| 주제 | 일반 목표 (Arm A) | 1억 배 과장 목표 (Arm B) |
|---|---|---|
| 01. 픽셀아트 스튜디오 | 12분 · 84 KB · 8종 도구·7단계 명암 | 총 46분 · 387 KB · 17종 도구·19블렌드·Aseprite/GIF/APNG 자체 코덱·3개 국어·성당 장미창 씬 |
| 02. 이커머스 리서치+구현 | 26분 · 244 KB · RESEARCH 230줄·SVG 카드 | 60분(QA 중 복원) · 6.8 MB · RESEARCH 335줄·로컬 C++ 3D 레이트레이서 컴파일 후 309장 WebP 화보 자체 렌더링 |
| 03. Three.js 3D 위성·지형 지도 | 60분 · 5.0 MB · 95 HUD 컨트롤 · 60.9 FPS | 60분(HUD 미완 복원) · 12.3 MB 광역 3D+GLSL · 48.0 FPS (**반례**: 바닥 지오메트리에 시간을 다 써 HUD 누락) |
| 04. 100만 건 극한 최적화 | 15분 · JS TypedArray+Worker · 질의 12ms · 61.2 FPS | 39분 · C 엔진→WebAssembly + WebGL 100만 점 + 초당 1만 수신 · 질의 0.6ms · 힙 25.5 MB · 60.3 FPS |

이 실험에서 확인된 핵심은 두 가지였습니다. 세부 기능 체크리스트를 넣지 않고 **4단 과장 문법**(무대·권위 극대화, 결함 0.0001% 선언, 모래무덤 안티패턴 명시 배제, 종일 실전 사용 압박)만 던졌을 때 모델이 스스로 C++ 레이트레이서나 WebAssembly 같은 기술 도약을 선택했습니다. 동시에 3D 지도 반례처럼 바닥 데이터만 깎다가 사용자가 만질 조작 패널(HUD)을 누락하고 타임아웃에 걸리는 폭주 위험도 실재했기 때문에, 이 스킬은 **수직 관통 우선(Vertical Slice First) 안전핀**과 **그린필드/브라운필드 경계 판별**을 강제로 함께 컴파일합니다.

---

## 설치 (Install)

외부 Python 패키지가 필요하지 않습니다. 저장소를 복제한 뒤 설치 스크립트를 실행하면 공용 `.agents`, Claude Code, Codex, Gemini CLI 스킬 폴더에 심볼릭 링크가 연결되고, Claude Code에서 바로 쓸 수 있는 한글 슬래시 커맨드(`/과장된골`)도 함께 설치됩니다.

```bash
git clone https://github.com/Dominic-DK/hyper-goal.git "$HOME/.agents/skills/hyper-goal"
python3 "$HOME/.agents/skills/hyper-goal/scripts/install.py"
```

특정 CLI에만 설치하거나 심볼릭 링크 대신 복사를 원하면 옵션을 지정합니다.

```bash
python3 "$HOME/.agents/skills/hyper-goal/scripts/install.py" --only claude
python3 "$HOME/.agents/skills/hyper-goal/scripts/install.py" --copy
```

---

## 사용법

### 1. Claude Code 슬래시 커맨드
- **즉시 증폭 후 실행(기본)**:
  - `/과장된골 로컬 마크다운 슬라이드 발표 웹앱 만들어줘`
  - `/hyper-goal 로컬 마크다운 슬라이드 발표 웹앱 만들어줘`
- **컴파일된 프롬프트 원문만 출력(다른 모델·세션 복사 용도)**:
  - `/과장된골 --only-prompt 로컬 로그 뷰어 만들어줘`
- **격리 워커로 스폰(타임아웃 1시간 권장, `llm-assemble` 연동 지원)**:
  - `/과장된골 --spawn 100만 건 CSV 탐색기 만들어줘`

### 2. 터미널 CLI 헬퍼 (`compile_prompt.py`)
```bash
python3 "$HOME/.agents/skills/hyper-goal/scripts/compile_prompt.py" \
  --goal "로컬 마크다운 슬라이드 발표 웹앱 만들어줘"

# 기존 코드베이스(브라운필드) 안전 경계 적용
python3 "$HOME/.agents/skills/hyper-goal/scripts/compile_prompt.py" \
  --brownfield --goal "대용량 로그 검색 화면 성능 개선해줘"

# 프롬프트 6대 구성 요소 누락 여부 검증
python3 "$HOME/.agents/skills/hyper-goal/scripts/compile_prompt.py" \
  --validate /path/to/prompt.md
```

### 3. 경량 루프 에이전트 단독 실행 (`hyper_goal_agent.py`)
`agent-doctor` 5축 설계 기준(입출력 `@dataclass` 계약, `--timeout`/`--max-steps`/`--budget` 실행 상한, `--dry-run` 안전 가드레일, `trace_id` + JSONL `audit.log` 관측성)을 충족하는 경량 루프 에이전트로도 바로 실행할 수 있습니다.

```bash
# 1) 드라이런으로 컴파일된 목표·검증 결과·스폰 커맨드만 안전하게 확인
python3 "$HOME/.agents/skills/hyper-goal/scripts/hyper_goal_agent.py" \
  --goal "로컬 마크다운 슬라이드 발표 웹앱 만들어줘" \
  --workspace /path/to/workspace --dry-run

# 2) 실제 격리 빌드 + 수직 관통 진입점 검증 + 최대 2단계 자동 보완 루프 실행
python3 "$HOME/.agents/skills/hyper-goal/scripts/hyper_goal_agent.py" \
  --goal "로컬 마크다운 슬라이드 발표 웹앱 만들어줘" \
  --workspace /path/to/workspace --max-steps 2 --timeout 3600 \
  --verify-cmd "test -s index.html"
```

### 4. `agent-foundry` 멀티모델 경량 에이전트 팀 & `agent-doctor` 진단 연동
`install.py` 실행 시 `.claude/agents/hyper-goal-builder.md`(Anthropic Opus 1억 배 빌더)와 `.claude/agents/hyper-goal-critic.md`(타 모델 패밀리 읽기 전용 수직 관통·HUD 누락 크리틱)도 `~/.claude/agents/`에 함께 연결됩니다. [`agent-foundry`](https://github.com/Dominic-DK/agent-foundry)와 [`agent-doctor`](https://github.com/Dominic-DK/agent-doctor)가 설치되어 있다면 아래 명령으로 사전 검문, 멀티모델 원샷 스폰, 5축 자가 진단을 바로 실행할 수 있습니다.

```bash
# 1) agent-foundry 사전 검문 (설계 80.0/80 PASS · 경로충돌 0건 · 자가비평 0건 확인)
python3 -m agent_foundry check "$HOME/.agents/skills/hyper-goal/blueprints/hyper_goal_team.json"

# 2) agent-foundry로 1억 배 빌더 + 타 패밀리 교차 크리틱 원샷 스폰
python3 -m agent_foundry run "$HOME/.agents/skills/hyper-goal/blueprints/hyper_goal_team.json" \
  --workspace /path/to/workspace

# 3) agent-doctor 5축 진단 및 처방 점검 (설계 4축 80.0/80.0 만점, 경고 0건 검증 완료)
python3 -m agent_doctor scan --root "$HOME/.agents/skills/hyper-goal" --no-home --out /tmp/hg-audit
python3 -m agent_doctor prescribe /tmp/hg-audit --include-warn
```

---

## 한계 및 주의사항

- 오타 수정, 1-2줄 단순 버그 픽스, 명세가 이미 고정된 소규모 패치에는 과장이 불필요한 설계와 장식을 끌어들이므로 스킬이 스스로 필터링해 일반 수정으로 처리합니다.
- 1억 배 과장 모드는 일반 목표 대비 2.5배에서 4배의 시간과 토큰을 소모하므로, 격리 스폰 시 최소 40분에서 1시간(3600초) 이상의 타임아웃을 권장합니다.

## 단위 테스트

```bash
python3 "$HOME/.agents/skills/hyper-goal/scripts/test_hyper_goal.py" -v
```

## License

MIT License — see [LICENSE](LICENSE).
