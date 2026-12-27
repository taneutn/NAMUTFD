# TFD 빌드 만들기 (빌드 메이커)

TFD Hub 계승자 빌드 링크를 namu tfd 형식의 빌드(ko/ja)로 만든다. AI를 쓰지 않는다. Edge나 Chrome이 필요하다.

- `app.py` 창·읽기·작업기록 / `extract.js` 페이지에서 읽기 / `terms.py` 용어집 대조와 번역 / `render.py` 그림과 자료 / `store.py` build 폴더 읽고 쓰기 / `upload.py` 앱에 올리기 / `ui.html` 화면
- `assets/glossary.json` 내장 용어집. exe 옆 폴더의 `..\용어집\용어집.csv`가 있으면 그것을 먼저 쓴다.
- 빌드 보관함: `namu tfd\build\<계승자>\<번호. 빌드 이름>\` (`store.py`). Claude 가 만든 빌드와 같은 폴더를 쓰고, TFD Hub 링크의 8자리 번호로 같은 빌드를 알아본다. 이미 있으면 알려 주고, "이미 있는 빌드도 새로 만들기"를 켜면 채운 글을 남긴 채 고친다. 설정과 기록은 exe 옆 `설정/`.
- 읽기는 보이지 않는 브라우저로 하고, 막히면 메시지를 띄우고 창을 연다. 브라우저 정보는 속이지 않는다.
- 올리기: `build/` 의 계승자를 앱 원본에 반영하고 `deploy/build.py`로 암호화한 뒤 `deploy/site`의 다섯 파일만 올린다. 실패하면 원본을 되돌린다. 토큰은 Windows 계정으로 잠가 `%LOCALAPPDATA%\TFDBuildMaker\github.bin`에 둔다. 저장소에 올리지 않는다.
- **업데이트**: exe 는 껍데기(`launcher.py`, `updater.py`)이고 기능은 `update.json` 에 적힌 파일이다. 켤 때 Pages 의 `builder/update.json` 을 보고 바뀐 파일만 받아 sha256 을 확인한 뒤 `%LOCALAPPDATA%\TFDBuildMaker\code\v버전` 에서 켠다. 묻지 않는다. 인터넷이 없으면 있던 버전으로, 새 버전이 켜지지 않으면 전 버전으로 켠다.
- **새 버전 내기**: 파일을 고치고 `app.py` 의 `VERSION` 을 올린 뒤 `python3 publish.py`, 커밋, 푸시. exe 는 다시 만들지 않아도 된다. 껍데기를 고쳤을 때만 `updater.SHELL` 과 `publish.py` 의 `needs` 를 함께 올리고 exe 를 다시 만든다.
- exe 만들기: Windows, Python 3.12, `pip install playwright cryptography pyinstaller` 후 `python make_exe.py`
- 중복 실행은 `single.py`가 막는다(켜져 있는 창을 앞으로 가져온다). 창 설정 폴더는 켤 때마다 새로 만든다.
- 켜져 있는 동안 exe를 바꾸면 안 된다.
- 글꼴: Pretendard, Orbitron (SIL Open Font License)

## 자동으로 채우는 칸 (AI 없음)
모듈, 태그, 선각자 옵션 순위·수치·페널티(`ancestorStatSelection`), 리액터 옵션(`selectedStatOptions`), 외장 부품 옵션·코어(`selectedSubStats`, `selectedCoreOptions`), 세트 효과(`setOptions`), 무기 능력, 아르케, 역배열과 그림, 스킬 순서(가이드의 Skill Rotation 을 패턴 데이터베이스로 읽음. `orderAuto`).

## 남은 것과 고칠 방법
1. 특징 설명(`after`): 작성자 자유 글이라 뜻을 옮기는 일은 규칙으로 안 된다. 원문은 작업기록에 있다. 대신할 수 있는 것: 페이지 자료 `totalStats`(최종 능력치)로 치명타 확률, 재사용 대기시간(-75% 상한 여부) 같은 사실을 자동 문장으로 만들기.
2. 모듈 구성이 2개 이상인 빌드(밸비: MOBBING, ONSLAUGHT): 지금은 첫 번째만 읽는다. 자료는 `moduleBuilds[].slots`.
3. 작성자 메모(`note`, 모듈·무기·장비 칸 아래): 자유 글. 원문 그대로 작업기록에만 있다.
4. 그래플링 훅 유닛 4개: `grapplingHook.setups[activeSetupIndex].unitIds`. 이름은 사이트 코드(한·영)에 있고 일본어는 없다.
5. 조력자 능력: `fellow` 뒤의 능력 이름·설명·수치(한국어).
6. 추천 콘텐츠: `activities`(격돌 5단계, 카렐의 함선 등).
7. 영어·프랑스어가 아닌 형식의 가이드는 스킬 순서를 못 읽을 수 있다(그때는 비워 두고 "글이 없는 칸"에 표시).

## 패턴 데이터베이스 (`patterns.py`)
작성자 글을 읽는 규칙은 코드가 아니라 표에 있다. 기본은 `assets/patterns.csv`(업데이트로 배포), 내 규칙은 `namu tfd\용어집\패턴.csv`(먼저 쓰임).
- 종류: 순서 제목, 순서 끝, 쓰임, 동작, 곁들임, 제목 앞말, 제목 용도. 방식: 포함 또는 정규식. 위에 있는 규칙이 먼저다.
- 뜻을 모르는 문장은 빌드를 만들 때 `패턴.csv`에 ko, ja 가 빈 줄로 스스로 등록된다. 채우면 다음부터 읽는다. 두루 쓸 만하면 기본 표에도 옮긴다.
- 제작자 18종의 실제 글로 시험했다. 규칙을 바꾸면 뜻이 뒤바뀐 곳이 없는지 확인한다.
