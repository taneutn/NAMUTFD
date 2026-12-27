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

## 여러 벌 읽기
- 한 페이지에 모듈 구성(`moduleBuilds`)이 여러 개면 구성마다 빌드 폴더를 하나씩 만든다(`app.variants`). `빌드.json`의 `구성`에 id, 이름, 몇 번째인지가 있다.
- 아르케와 역배열이 여러 벌이면 구성 이름이 같은 것을 붙이고, 이름이 다르고 개수가 같으면 순서로, 짝이 없으면 모두 넣는다. 무기는 4개까지 모두 읽어 `weapon`과 `weapon.more`에 넣는다.
- 이미 있는 링크를 "새로 만들기" 없이 넣으면 빠진 구성만 더한다. "버전 확인"도 안 만든 구성을 알려 준다.

## 특징·메모 옮기기 (`guide.py`)
- 가이드의 특징·주의 문단과 칸마다 적힌 메모(`sectionNotes`)를 골라 `빌드.json`의 `guide`에 넣는다. 스킬 순서는 패턴 데이터베이스가 읽는다.
- AI 를 쓰지 않는다. 번역 기억(`용어집/번역.csv`) → 없으면 게임 용어를 용어집 이름으로 고정(`낱말` 패턴과 용어집)하고 MyMemory 공개 API 로 문장만 옮긴다. 가입 없이 하루 5,000자쯤이다.
- 한도가 차면 `번역 대기`에 남은 수를 적고, 다음에 켤 때 이어서 한다. 번역이 어색하면 `번역.csv`를 고친다. 두루 쓸 문장은 `assets/phrases.csv`(en,ko,ja)로 옮겨도 된다.
- 사람이나 AI 가 쓴 특징(`after`)이 있으면 특징·주의는 넣지 않고 메모만 넣는다.

## 그래플링·조력자
- 유닛 40종의 이름과 효과는 `assets/grapple.json`. 일본어는 직접 번역이라 확인이 필요하다. 패치로 바뀌면 이 파일을 고친다.
- 조력자 능력은 페이지 자료(`fellow.passive`)에서 읽고, 일본어는 용어집으로 옮긴다.

## 패턴 데이터베이스 (`patterns.py`)
작성자 글을 읽는 규칙은 코드가 아니라 표에 있다. 기본은 `assets/patterns.csv`(업데이트로 배포), 내 규칙은 `namu tfd\용어집\패턴.csv`(먼저 쓰임).
- 종류: 순서 제목, 순서 끝, 쓰임, 동작, 곁들임, 제목 앞말, 제목 용도. 방식: 포함 또는 정규식. 위에 있는 규칙이 먼저다.
- 뜻을 모르는 문장은 빌드를 만들 때 `패턴.csv`에 ko, ja 가 빈 줄로 스스로 등록된다. 채우면 다음부터 읽는다. 두루 쓸 만하면 기본 표에도 옮긴다.
- 제작자 18종의 실제 글로 시험했다. 규칙을 바꾸면 뜻이 뒤바뀐 곳이 없는지 확인한다.
