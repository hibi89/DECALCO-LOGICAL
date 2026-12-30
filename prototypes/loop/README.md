# 실험 재생실 1

[index.html 내려받기](https://github.com/hibi89/DECALCO-LOGICAL/raw/refs/heads/main/prototypes/loop/index.html) 후 브라우저로 연다. 설치와 인터넷 연결이 필요 없다.

‘손실 사례 찾기’를 누르고 ‘끝까지’로 간 뒤 기록을 저장한다. 다른 문제로 바꿔 문서 보관을 확인하고 저장한 JSON을 다시 연다. 시드는 무작위 배치와 합성 요청 생성에 쓰인다. 87번은 고정 배치다. 재생 기록은 현재 판본에서만 지원한다.

격자 상한은 칸 수의 64배다. 시간 초과 시 점수를 내지 않는다. 비용과 적용 범위는 [설계](../../ULTIMATE.md)를 참고한다. 검산 환경에 Python Playwright와 Edge가 있으면 이 폴더에서 python check_studio.py를 실행한다.
