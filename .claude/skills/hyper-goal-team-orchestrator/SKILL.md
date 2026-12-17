---
name: hyper-goal-team-orchestrator
description: "hyper-goal-team 멀티에이전트 오케스트레이터. 장부에서 열린 조각을 빌더에게 하나씩 맡기고 확인은 직접 돌리며, 끝나면 타 모델 패밀리 크리틱에게 원문 대조를 맡긴다. 재실행·부분 보완 요청에도 사용한다."
---

# hyper-goal-team-orchestrator

- 목표: 큰 목표를 판정과 조각으로 나눈 장부(goal.py)에서 조각 하나씩을 격리 워크트리에서 만들고, 확인 명령을 통과한 조각만 끝난 것으로 적으며, 타 모델 패밀리 읽기 전용 크리틱이 계획을 보지 않고 사용자 원문과 결과물을 대조해 빠진 것을 새 조각으로 돌려보낸다.
- 패턴: `generator-critic` / 모드: `hybrid`

## 스테이지 구성
### Stage 1: hyper-goal-build (조각마다 되풀이)
- `goal.py next` 로 조각을 받아 `hyper-goal-builder` [claude/anthropic/write] 에 맡긴다.
- 확인은 오케스트레이터가 `goal.py check` 로 돌린다. 세 번 떨어지면 `split` 이나 `retry`.

### Stage 2: cross-family-vertical-critique (조각이 다 끝난 뒤)
- `hyper-goal-critic` [codex-exec/openai/read-only] -> critic_of `hyper-goal-builder`
- must 지적은 조각으로 더해 Stage 1 로 돌아간다(세 번까지).

### Stage 3: finish
- `goal.py finish` 가 모든 확인을 처음부터 다시 돌려 전부 통과해야 끝난다.
