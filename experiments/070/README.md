# 070 · 복잡한 규칙이 단순한 작업 선택을 이기는가

[069](../069/) 후속 · [계산 코드](../../research/queue/adapt.py) · [평가 자료의 원본](https://github.com/hibi89/DECALCO-LOGICAL/blob/97b83d8a84c3964b24766dc61190a2413d6f497c/state.json)

Q4가 고른 네 규칙을 문서에서 작업 순서로 곧바로 옮겼을 때 준비 횟수 순절감은 각각 −56, −2, −2, −49였다. 그래서 선행 작업을 마친 후보 중 직전과 같은 유형을 먼저 선택하는 단순 대조군을 추가했다. 비용 단위는 준비 횟수다. 먼저 온 순서와 비교해 각 방법에 목록당 1회를 더 부과했다.

## 탐색을 끝내고 새 목록으로 시험한 결과

각 열은 입력 12개에서 합산한 순절감이다. 왼쪽부터 **직접 이식 / 변형 / 같은 유형 우선** 순서다. 검증 자료는 규칙 선택에 쓰지 않았다. 기존 네 번의 실패를 보고 설계를 변경한 후속 분석이다.

| Q4 회차 | 새 시드 | 묶음 확대와 선행 제약 변경 |
|---|---|---|
| 1 | −62 / 12 / 31 | −65 / 18 / 65 |
| 2 | 7 / 38 / 38 | 4 / 46 / 46 |
| 3 | 5 / 59 / 59 | 0 / 93 / 93 |
| 4 | −68 / 51 / 61 | −85 / 68 / 84 |

변형은 직접 이식보다 전부 좋아졌지만 단순 대조군에 4무 4패였다. 새 규칙으로 바꿀 근거가 없다. 이식 결과는 원본을 그대로 쓰는 것, 변형해 쓰는 것, 해당 분야에서 흔히 쓸 단순한 대안을 함께 비교해야 한다. 실제 준비 시간, 이동 거리, 납기 비용은 미측정이다.

## 재현

저장소 루트에서 `git fetch origin research-state`로 결과 브랜치를 받은 뒤 아래 파이썬을 실행한다.

```python
import json, subprocess, sys
sys.path.insert(0, 'research/queue')
import adapt
state = json.loads(subprocess.check_output(['git','show','97b83d8:state.json']))
for item in state['transfer']['history']:
    task = item['task']
    report = adapt.assess(item['expr'],12000000+10*task['n'],*task['env'])
    print(task['n'], [[c[k]['net'] for k in ('direct','adapted','pair')]
                      for c in report['checks']])
```
