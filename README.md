# DECALCO-LOGICAL

[085 · 동등한 단축 식 찾기](experiments/085/) · [086 · 판단 차이를 드러내는 요청 만들기](experiments/086/) · [실험실 v7 · 규칙과 반례](research/queue/LAB.md)

[083 · 실험 방식 배정](experiments/083/) · [084 · 공개 기록에 이식](experiments/084/) · [실험실 v6 · 텍스트 한 파일로 시험](research/queue/LAB.md)

[082 · 같은 판단을 다시 계산하지 않으면](experiments/082/) · [피터의 실험실 v5 · 번호 검산](research/queue/LAB.md)

[081 · 미래를 보지 않고 두 결정을 연결하면](experiments/081/) · [연구 현황](https://github.com/hibi89/DECALCO-LOGICAL/blob/research-state/STATUS.md)

[080 · 하나씩 바꾸면 보이지 않는 이득](experiments/080/) · [피터의 실험실 v4 · 실패 진단과 보관함 재생](research/queue/LAB.md)

[079 · 연산 상속과 같은 예산의 무작위 비교](experiments/079/) · [피터의 실험실 v3 · 자율 연구와 내 작업 검산](research/queue/LAB.md)

[077 · 문제와 해법을 함께 만들기](experiments/077/) · [078 · 실패한 규칙의 구간 재사용](experiments/078/) · [로컬 생성기 사용법](research/queue/LAB.md)

[076 · 예측이 갈리는 격자를 먼저 골라 시험하기](experiments/076/)

[피터의 실험실 · 사용법](research/queue/LAB.md) · [075 · 반례에서 다음 질문 만들기](experiments/075/) · [자동 연구 장부](https://github.com/hibi89/DECALCO-LOGICAL/blob/research-state/STATUS.md)

[074 · 탐색 절차를 만드는 실험](experiments/074/)

[073 · 수식으로 CSV를 압축하고 복원하기](experiments/073/)

[072 · 격자 식 재발견과 보류 조건](experiments/072/)

[071 · 숫자 열 자동 탐색과 정수열 압축](experiments/071/) · [독립 파이썬 도구](research/queue/sequence.py)

[Forge 독립 실험 도구](research/queue/QUICKSTART.md) · [069 규칙 이식과 실제 변경 순서 시험](experiments/069/)

[연구 현황](https://github.com/hibi89/DECALCO-LOGICAL/blob/research-state/STATUS.md) · [실험 대기열](research/queue/) · [예약 실행 기록](https://github.com/hibi89/DECALCO-LOGICAL/actions/workflows/research.yml)

[문서 실험실 MVP 내려받기](https://github.com/hibi89/DECALCO-LOGICAL/raw/refs/heads/main/prototypes/loop/lab.html) · [068 결과와 반례](experiments/068/) · [최종 설계 2.1](ULTIMATE.md) · [실행 방법](prototypes/loop/) · [067 방향 전환 가설](experiments/067/)

[12월 28일 연구 일지 · 066](daily/2026-12-28.md) · [12월 27일 연구 일지 · 001–065와 공동연구 두 건](daily/2026-12-27.md)

> 가까운 미래, AI가 인간의 창의성마저 넘어선다면 그 창의성은 어떤 모습일까?

**데칼코 로지컬**은 이 질문에서 시작한 IL LABS의 실험실이다.

사람은 멀리 떨어진 두 생각 사이에서 공통점을 찾아 새로운 것을 만든다. AI도 그럴 수 있다. 그런데 AI가 한 사람이 평생 시도하기 어려울 만큼 많은 조합을 시험할 수 있다면, 굳이 둘 사이의 연결고리를 먼저 찾아야 할까?

아무 관계도 없어 보이는 것들을 난수로 뽑아 붙여 본다. 말이 되는지 따지기 전에 실제로 돌려 본다. 없던 기능이 생기거나 성능이 좋아졌다면, 그때 이유를 찾고 어디에 쓸 수 있는지 알아본다. AI의 창의성이 이런 우발적인 시도와 발견에서 자랄 수 있다는 것이 우리의 출발 가설이다.

## 왜 데칼코 로지컬인가

데칼코마니(décalcomanie)와 논리(logic)를 합쳐 떠올린 이름이다. 처음 구상한 ‘데칼코 로직’에서 소리의 느낌을 따라 **DECALCO-LOGICAL**로 정했다.

종이를 반으로 접는다. 한쪽에는 이유를 따져 선택한 해법을, 반대쪽에는 아무 이유 없이 만난 조합을 놓는다. 종이를 펼쳤을 때, 서로 다른 방식으로 같은 무늬를 만들 수 있을까? 한쪽에만 찍힌 뜻밖의 무늬는 어디에 쓸 수 있을까?

우리가 논리를 잠시 내려놓는 순간은 **무엇과 무엇을 붙일지 고를 때**다. 두 결과를 같은 종이 위에 놓고 비교할 때는 오히려 조건을 꼼꼼히 따진다.

## 실험에서 쓸모까지

[첫 실험 001–010](experiments/) · [실험 011](experiments/011/) · [첫 기술 카드 DL-001](discoveries/DL-001.md) · [재생 파일 내려받기](https://github.com/hibi89/DECALCO-LOGICAL/raw/refs/heads/main/replay.html)

실험 010에서 아무 목표도 주지 않은 개체 하나가 81×81칸 모두를 방문했다. 실험 011에서는 그 시점을 계산했다. 이 식을 시뮬레이터의 검사 기준으로 쓰면, 칸 하나를 건너뛰거나 너무 일찍 종료한 구현을 찾아낼 수 있다. 한편 이미 지도를 아는 상황에서 단순히 빨리 훑는다면 지그재그 순회가 더 짧다. 두 사실을 함께 기록한다.

| 찾아갈 곳 | 여기에 남기는 것 |
|---|---|
| [experiments](experiments/) | 무작위 조합, 대조군, 실제 관찰과 재현 절차 |
| [discoveries](discoveries/) | 발견한 원리와 공식, 성립 조건, 선행 조사 |
| [applications](applications/) | 어디에 쓰고 어떤 조건에서 포기할지 |
| [prototypes](prototypes/) | 직접 실행할 수 있는 작은 시제품 |
| [benchmarks](benchmarks/) | 같은 문제를 기존 방법과 비교한 수치 |
| [library](library/) | 다른 프로젝트가 가져다 쓸 코드와 사용 조건 |
| [graveyard](graveyard/) | 실패작과 아직 설명하지 못한 현상, 재조합의 단서 |

[연구와 기술 이전 절차](PROCESS.md) · [IL LABS](https://github.com/hibi89/IL-LABS) · 실험 담당 피터 빅셀
- [012 · 표시 하나를 지우자 네 번째 명령이 필요해졌다](experiments/012/) — 첫 열의 표시를 지운 위치로 완주 지연을 예측했다.
- [013 · 기억을 여러 개 지우면 지연도 더해질까?](experiments/013/) — 81×81에서 두 개와 세 개를 지우는 모든 조합을 시험했다.
- [014 · 같은 칸을 지우거나 잘못 기록하면](experiments/014/) — 표시 한 칸이 경로를 바꾸는 과정을 재생할 수 있다.
- [015 · 여러 칸에 잘못된 기억을 심으면](experiments/015/) — 첫 열을 바꾸는 실험과 미방문 칸에 경로를 심는 실험을 비교했다.
- [016 · 표시 세 개가 서로 살려 낸 경로](experiments/016/) — 세 칸을 모두 켜야 네 걸음이 줄어드는 배치를 찾았다.
- [017–036 · 스무 가지 조합 실험](experiments/017-036/) — 기억·진화·검수·배정·실험 설계와 [DL-002](discoveries/DL-002.md)
- [037 · 같은 111개가 이기는 이유](experiments/037/) — 가로와 세로, 출발 방향이 재방문 횟수를 바꾸는 과정
- [038 · 최단 완주에 필요한 표시 수](experiments/038/) — 81×81에서 정확히 159개
- [039 · 0~159개 예산별 최적 기록](experiments/039/) — 표시를 쓸 때 드는 비용까지 계산
- [040 · 출발 방향을 누가 고를 수 있나](experiments/040/) — 직사각형에서 방향과 표시 효과 분리
- [041 · 끝까지 남은 87번](experiments/041/) — 142개 후보를 같은 비용으로 다시 비교
- [042 · 세 칸으로 이기려면 왜 87번이어야 할까?](experiments/042/) — 세 좌표의 유도와 폭 4에서 생기는 예외
- [043–044 · 87번을 기억 검색과 작업 순서에 적용](experiments/043-044/) — 공개 문서 링크 155건에서 초기 단서와 실제 이력의 효과를 분리
- [045 · 작업 선택 폭 155단계](experiments/045/) — 원래 순서에서 130개로 줄이자 역전했고 다른 순서에서는 재현되지 않았다.
- [046 · 한 순간에 문서 하나만 우대한다면](experiments/046/) — 개입 가능한 범위와 실패 비용
- [047–048 · 내보내기 직전의 문서](experiments/047-048/) — 작업을 바꾸는 경우와 보관 순서만 갱신하는 경우
- [049 · 문서 묶음의 경계를 고르기](experiments/049/) — 표준 모듈 723개 연결로 시험한 보관 규칙과 반례
- [050 · 얼마나 앞을 알아야 하는가](experiments/050/) — 확정된 읽기 폭과 잘못된 예측의 손익
- [051 · 맞는 기억도 순서에 따라 손해를 낸다](experiments/051/) — 한 문서 보호의 절약 한도와 반례
- [052 · 표시를 어디까지 줄일 수 있나](experiments/052/) — 필요한 문서의 최소 집합 계산
- [053 · 먼저 내보낼 문서를 한 번 바꾸기](experiments/053/) — 역방향 표시의 한계와 반례
- [054 · 표시 비용까지 낸 뒤의 최선](experiments/054/) — 개입하지 않을 때와 묶음 경계를 함께 계산
- [055 · 첫 열을 마치기 전에도 한 번 쓸 수 있다면](experiments/055/)
- [056 · 자유로운 세 번의 개입과 87번의 유일성](experiments/056/)
- [057 · 출발부터 쓸 때 0~160개 예산별 최적 경로](experiments/057/)
- [058 · 표시 하나의 누락에 가장 잘 버틴 배치](experiments/058/)
- [059 · 맨 끝의 2가 있으면 지연은 가장 오른쪽 누락 번호 + 3](experiments/059/)
- [060 · 끝 표시를 잃었을 때의 위험](experiments/060/)
- [061 · 일부만 남은 표시 82,240조합](experiments/061/)
- [062 · 남은 위치를 모를 때 유일한 한 칸 교정](experiments/062/)
- [063 · 바닥 두 칸의 최악 비용](experiments/063/)
- [064 · 바닥 세 칸의 최악 비용](experiments/064/)
- [065 · 여러 개의 3과 세 번째 횡단](experiments/065/)
- [066 · 내부의 2와 23회 간격](experiments/066/)
