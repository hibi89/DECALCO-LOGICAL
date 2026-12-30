# 피터의 실험실

## 자율 연구 077·078·079

Python 3.11 이상과 Tk가 설치된 PC에서 ZIP을 모두 풀고 studio.pyw를 연다. 상단의 **자율 연구**를 누른다. 이 프로그램은 인터넷에 연결하지 않는다.

1. **새 연구**에서 새 폴더의 이름을 정한다. 첫 회차는 연산을 만들고 두 번째부터 재사용 효과를 잰다. 한 번에 1~100회를 선택한다. **회차 끝나면 중지**를 누르면 진행 중인 회차를 저장하고 멈춘다.
2. **이어서 연구**에서 번호 폴더가 모여 있는 상위 폴더를 선택한다. 직전 한 회차의 입력과 결과를 재생하고 앞 기록과의 연결을 대조한다. 이 기능은 v3부터 만든 폴더를 지원한다. 같은 시드와 코드로 다시 시작하면 같은 결과를 얻는다. GitHub와 로컬의 장부는 별개다.
3. **내 작업 검산**으로 examples/tasks.json이나 같은 형식의 작업 목록을 연다. 마지막 회차에서 재사용한 연산을 다섯 대조군과 비교한다. 한 번의 검산은 수동 비교이며, 새 입력을 다음 학습에 사용하거나 외부로 보내지 않는다. 처음 실험을 연 경우에는 기존 연구 폴더를 먼저 선택한다.
4. **검산 기록 저장**으로 저장한 파일은 입력을 포함한다. `python -B planner.py 파일명.json --replay`로 순서와 비용을 대조한다. 미지의 입력에서 이득이 난다는 보장은 없다.

## 명령줄

이전에 중지한 연구는 `python -B -X utf8 make_questions.py session --resume --rounds 2`로 재개한다. `python -B -X utf8 try_rule.py session examples/tasks.json --record my-check.json`은 화면의 검산과 같다. operation.json에는 학습과 검증 내역, checkpoint.json에는 회차 전후의 인계 자료가 있다. 연산 검증 기준을 넘으면 learned_priority.py가 생성된다.

1. `python -B -X utf8 make_questions.py session --rounds 3`으로 새 폴더에 실험 세 번을 이어서 생성한다. GitHub와 같은 시작 시드에서 재현한다. 각 번호 폴더의 result.md는 요약, question.json은 후보와 반례, fragments.json은 구간 조합 시험이다. 같은 이름의 기존 폴더는 덮어쓰지 않는다.
2. `python -B planner.py session/1/plan-replay.json --replay`로 첫 회차의 최악 사례를 다시 계산한다. 자료가 부족하면 기록을 만들지 않는다. 두 검증 묶음을 통과한 경우에만 task_planner.py 또는 window_planner.py를 내보낸다.
3. `python -I research_planner.py examples/tasks.json --record plan.json`으로 별도 연구용 예제를 시험한다. `python -I research_planner.py plan.json --replay`로 재생한다. 이 도구는 077에서 탈락한 규칙을 포함해 비교하는 078 실험용이다. 자동 채택된 도구가 아니다.

내 파일 형식은 `{"tasks":[["a","b"],["c"],["b","a"]],"deps":[[0,1]],"window":3,"capacity":2,"fee":1}`이다. tasks는 작업마다 순서대로 읽을 문서 ID다. deps는 선행과 후행 작업 번호 쌍이다. 번호는 0부터 시작하고 기존 순서는 선행 조건을 만족해야 한다. window개씩 묶은 경계를 넘지 않는다. capacity는 보관 가능한 문서 개수다. fee는 재조합 방식에 부과할 읽기 환산 비용이다. costs의 fixed는 단순 규칙 중 최저, simple은 그 규칙들의 구간 조합, combined는 탈락 규칙까지 섞은 조합이다. 동점이면 앞선 방식을 택한다. order는 제안한 순서다. 실제 파일은 옮기지 않는다. 기록 파일에는 입력 내용이 들어간다.

## 화면으로 실험하기

ZIP을 새 폴더에 모두 풀고 Python 3.11 이상과 Tk가 설치된 PC에서 studio.pyw를 연다. Windows에서 파일 연결이 안 되어 있으면 압축을 푼 폴더에서 `python studio.pyw`를 실행한다. 프로그램은 인터넷에 연결하지 않는다. cache.html과 grid.html은 브라우저에서도 바로 열 수 있다.

1. 여섯 분야 중 하나를 선택하고 기본 예제로 실험 실행을 누른다.
2. examples 폴더의 형식을 참고해 학습과 평가에 서로 다른 파일을 넣는다. 구조가 같은 자료를 따로 모으고 시간 순서가 섞이지 않게 한다. 화면의 학습용과 평가용 파일이 같은지 직접 확인한다.
3. 기준과 후보의 비용을 비교한다. 이득이 있으면 독립 도구 저장 버튼으로 파일을 꺼낸다. 저장할 때 새 파일 이름을 쓴다.
4. 문서 보관 분야에서 평가 파일로 loss.json을 넣고 실행한다. 손해가 났으면 기록 저장을 누른다. 평가 파일을 새 입력으로 바꾸고 이전 손실 기록에 저장한 파일을 넣으면 반례도 학습에 사용한다.

## 내가 가진 자료

- 문서 보관의 학습 파일은 사례 하나 또는 최대 16개 사례의 JSON 배열이다. 평가 파일에는 단일 사례만 넣는다. 단일 사례의 예는 `{"domain":"cache","items":["A","B","C","D","C"],"capacity":3,"fee":0}`이다. 같은 문서의 ID를 일관되게 쓴다. 항목 수는 최대 20,000개다.
- 작업 순서는 ID를 작업 유형으로 사용한다. order.json의 deps는 앞 작업과 뒤 작업의 인덱스 쌍이다. capacity개의 묶음 안에서만 순서를 바꾼다. 기존 순서는 유효해야 한다.
- 격자 방문 기록은 좌표별 방문을 문서 요청으로 본다. 지도를 직접 따라가려면 격자 계산기를 연다.
- 정수열 압축에는 정수 JSON 배열 두 개를 쓴다. 학습은 첫 8,192개까지 사용한다. 선택한 차분의 약수, 원본·1차·2차·십진 압축과 비교한다.
- CSV 압축은 동일한 열 이름을 쓰는 CSV 두 개가 필요하다. 최대 3MB까지 읽는다. 단순한 쉼표 표에서 수식을 배운다. 결과는 원본 바이트를 대조하며 원본 zlib, 열 단위 zlib, XZ와 비교한다.
- 표의 관계식은 열 이름을 맞춘 정수 자료를 넣는다. 최대 4,096행을 읽고 학습 파일의 앞 3분의 2에서 찾은 식을 마지막 3분의 1에서 검사한다. 평가 행은 시드로 섞고 절반에서 보류 조건을 맞춘 뒤 나머지 절반에서 검산한다. 검증한 행에서만 관측된 관계다. 여러 식 중 일치한 결과를 고르므로 별도 자료 검사가 필요하다.

## 내보낸 파일

저장한 파이썬 파일을 tool.py라고 할 때 폴더에 아래 명령을 사용한다.

| 도구 | 실행 |
|---|---|
| 문서·작업·격자 | `python tool.py examples/order.json --record check.json` |
| 정수열 압축 | `python tool.py pack examples/sequence-test.json data.dls` |
| 정수열 복원 | `python tool.py unpack data.dls restored.json` |
| CSV 압축 | `python tool.py pack examples/table-test.csv data.dlc` |
| CSV 복원 | `python tool.py unpack data.dlc restored.csv` |
| 표의 관계식 | `python -X utf8 tool.py examples/row.json` |

도구에 넣는 새 입력에도 비용을 다시 설정한다. 문서·작업·격자 도구는 새 사례의 fee를 사용한다. 압축과 수식 도구는 실험실의 추가 비용을 저장하지 않는다. 실험 시간과 메모리는 검사 중 Python 할당량을 포함한 참고값이다. 사용자 비용으로 자동 환산하지 않는다.

기록 저장에는 요청 목록과 반례가 들어갈 수 있다. 외부에 공유하기 전 개인정보를 확인한다. 표에서 내보낸 도구에는 열 이름과 식이 포함된다. 파일을 압축해도 비밀이 보호되지는 않는다. 원본을 남겨 둔다. 실험 자료와 실제 도입 판단은 별개다.

화면 없이 실행하려면 `python -X utf8 run_lab.py cache --record result.json`을 사용한다. 지원 분야는 cache, order, grid, sequence, table, formula다. --train, --test, --fee, --seed, --feedback, --export로 자료와 조건을 지정할 수 있다.
