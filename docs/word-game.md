# 📝 단어 게임 (서킷픽 v31)

`🧰 도구`의 네 번째 탭. 수업 전에 그림·힌트로 단어를 맞히는 **🔤 단어 맞추기**와,
그림과 단어를 보고 몸으로 표현하는 **🤸 몸으로 말해요** 두 가지가 있습니다.

## 흐름

```
🧰 도구 > 📝 단어 게임
  └ 메인 메뉴 ─ 🤸 몸으로 말해요 / 🔤 단어 맞추기
        └ 주제 선택 ─ 🍎 과일 · 🐾 동물 · 🎒 물건 · 🎲 랜덤      ← 뒤로가기: 메인 메뉴
              └ 설정 ─ 문제 개수(3~30) · 난이도(쉬움·보통·어려움) · 팀 설정(1~8팀)
                        · (몸으로 말해요) 제한시간 분/초 + 없음        ← 뒤로가기: 주제 선택
                    ├ 🔤 단어 맞추기: 3·2·1 카운트다운 → 카드 뒤집기 → 글자수 → 힌트 ①~④
                    │                 → 정답 공개 + 팀 버튼(+1) → 다음 → 최종 점수표 → 🏠 메인메뉴
                    └ 🤸 몸으로 말해요: 팀 선택 → 3·2·1 → 카드 뒤집기(그림+단어)
                                        → ⭕ 정답(+1) / ⏭️ 패스 · 타이머
                                        → ⏰ 시간 종료! / 🎉 라운드 종료! 순위표
                                        → ➡️ 다음 팀 … 마지막 팀 → 🏆 최종 순위 → 🏠 메인메뉴로
```

## 단어 데이터 (`js/core.js`)

- `WORD_ITEMS` — 총 156개 (`과일` 48 · `동물` 54 · `물건` 54). 주제별로 난이도 `easy`·`normal`·`hard`가 각각 16~18개.
- 항목 모양: `{ id, topic, diff, word, emoji, hints:[4] }`
  - `emoji` = 카드 앞면의 큰 그림, `hints` = 구름 말풍선 ①~④ (난이도에 맞는 재치 있는 힌트, 정답 단어를 포함하지 않음).
- `pickWordQuestions(topic, diff, count, rnd)` — `topic: 'random'`이면 세 주제를 섞어요. 같은 문제는 겹치지 않고, 문제 수가 풀보다 많으면 한 바퀴 더 섞어 채웁니다. `count`는 3~30.
- `wordCharCount` / `wordCircles` — 글자수(공백 제외)와 `○` 동그라미.
- `wordNormalizeTeams` / `wordAddTeam` / `wordRemoveTeam` / `wordRenameTeam` / `wordAddScore` — 1~8팀, 이름 12자, 점수 0~999.
- `wordRanking` — 점수 내림차순, 동점은 **공동 등수**(1·1·3…), 1~3등 `gold`/`silver`/`bronze`.
- `wordRankDiff(prevMap, teams)` — 이전 턴 순위와 비교한 등수 변동(양수 ▲, 음수 ▼, 0 −). 첫 턴은 변동 없음.
- `wordNormalizeTime` / `wordParseMinSec` / `wordClockText` — 몸으로 말해요 제한시간(0~600초, 기본 60초). `on:false`(없음) 또는 0초면 타이머 숨김.

## 저장

`localStorage['cp_word_v1']` = `{ v:1, mode, topic, diff, count, teams:[{ name }], time:{ on, sec } }`
— 점수는 게임을 시작할 때마다 0부터 다시 셉니다.

## 화면 동작 메모

- 카드: 서킷픽과 같은 아이보리 3D 뒷면 → 터치하면 `rotateY(180deg)`로 흰 앞면(그림·글자수 `○`·정답 단어).
- 단어 맞추기의 구름 힌트는 카드 좌우 **바깥**에 절대 배치: 오른쪽 위 ① → 오른쪽 아래 ② → 왼쪽 위 ③ → 왼쪽 아래 ④. 누를 때마다 하나씩 `wgCloudIn` + `wgFloat`(둥실) 애니메이션으로 나타납니다. 390 폰에서는 카드 양옆에 살짝 걸치며 화면 밖으로 나가지 않습니다.
- 점수: 정답 공개 뒤 팀 버튼을 누르면 +1. 다른 팀을 누르면 이전 팀 −1·새 팀 +1로 옮겨집니다. `📊 점수 현황` 모달의 `−`/`+` 로 언제든 수정(몸으로 말해요에서는 타이머를 잠시 멈춤).
- 몸으로 말해요 타이머: `요소 id=wgTimerRow`, 5초 이하 `urgent`(붉은 글자 + `wgShake`), 0초에 `Sfx.wordAlarm()`(자명종) → 순위표.
- 순위표: 1·2·3등 메달 색, 동점 `공동 N등` 배지, 현재 턴 팀은 `.current` **테두리만** 강조(다른 팀 흐림·블러 없음), 등수 변동 `▲N`/`▼N`/`−` 뱃지.
- 최종 점수표(단어 맞추기): `✏️ 점수 수정`(점수 모달) · `🏠 메인메뉴`. 마지막 팀 순위: `🏠 메인메뉴로` — 둘 다 앱 전체 홈이 아닌 **단어 게임 메인 메뉴**로 갑니다.

## 효과음 (`js/sfx.js`)

`wordFlip` · `wordHint` · `wordReveal` · `wordCorrect` · `wordUrgent` · `wordAlarm` · `wordEnd` — 모두 Web Audio 합성(외부 음원 없음).

## 검증

- 단위 테스트: `tests/test-core.js` (v31 항목 54개 — 데이터 품질·뽑기·글자수·팀·공동 등수·등수 변동·제한시간·저장값)
- E2E: `python3 tests/verify-v31-word.py` (151가지 · 로컬/라이브 주소 인자 지원)
  스크린샷 `downloads/cp-v31-word-menu-1280.png`, `cp-v31-word-guess-1280.png`, `cp-v31-word-charades-1280.png`, `cp-v31-word-rank-1280.png`, `cp-v31-word-guess-390.png` 외.
