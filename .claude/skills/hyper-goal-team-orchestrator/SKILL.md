---
name: hyper-goal-team-orchestrator
description: "hyper-goal-team 멀티에이전트 오케스트레이터. 평범한 한 줄 목표를 세부 기능 체크리스트 없이 1억 배 과장 목표(4단 증폭 문법 + 수직 관통 우선 안전핀)로 컴파일해 격리 워크트리에서 빌드하고, 타 모델 패밀리 읽기 전용 크리틱이 진입점·조작 UI(HUD) 누락 및 결함을 교차 검증한다. 및 재실행·부분 보완 요청에 사용한다."
---

# hyper-goal-team Orchestrator

- 목표: 평범한 한 줄 목표를 세부 기능 체크리스트 없이 1억 배 과장 목표(4단 증폭 문법 + 수직 관통 우선 안전핀)로 컴파일해 격리 워크트리에서 빌드하고, 타 모델 패밀리 읽기 전용 크리틱이 진입점·조작 UI(HUD) 누락 및 결함을 교차 검증한다.
- 패턴: `generator-critic` / 모드: `hybrid`

## 스테이지 구성
### Stage 1: hyper-goal-build (순차)
- `hyper-goal-builder` [claude/anthropic/write]

### Stage 2: cross-family-vertical-critique (순차)
- `hyper-goal-critic` [codex-exec/openai/read-only] -> critic_of `hyper-goal-builder`
