# 재사용 코드 · DL-001

저장소 루트에서 Python 3.11 표준 라이브러리로 사용할 수 있다.

```python
from library.dl001 import visits, trace

assert visits(81, 81) == 6722
assert len(set(trace(4, 5))) == 20
```

[dl001.py](dl001.py)의 visits는 시작점을 포함한 방문 수를 정수로 반환한다. trace는 그 길이만큼 (x, y) 좌표를 차례로 생성한다. 왼쪽 위가 (0, 0)이고 y는 아래로 증가한다. 두 변은 2 이상인 정수여야 한다. trace의 입력 오류는 순회를 시작할 때 발생한다.

식 계산은 격자를 만들지 않는다. 경로 생성은 칸마다 1바이트의 상태 배열이 필요하다. [시제품](../prototypes/)의 첫 방문 기록은 별도 메모리를 쓴다. [검사 방법](../benchmarks/) · [적용 한계](../discoveries/DL-001.md)
