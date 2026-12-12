# 랩찌의 연구실 생존기 — 인스타툰 자동화

매일 저녁 소재를 찾아 4컷 인스타툰을 그리고, 텔레그램으로 미리보기를 보낸 뒤 ✅ 를 누르면 인스타에 올립니다.

```
18:00  GitHub Actions 시작
  ├─ 1. 소재 기획   Claude + 웹 검색 (정보툰은 사실 확인, 일상툰은 시기 맞춤 공감 에피소드)
  ├─ 2. 대본        표지 / 4컷 / 정리 장, 글자 수 자동 검사
  ├─ 3. 그림        Gemini 이미지 모델 + 캐릭터 레퍼런스, Claude가 검수 후 불합격이면 다시 그림
  ├─ 4. 슬라이드    한글 대사는 코드로 넣음 (1080×1350 JPEG 6장)
  ├─ 5. 텔레그램    앨범 + 캡션 + [✅ 올리기] [❌ 버리기]
  └─ 6. 인스타 게시  ✅ 누르면 캐러셀 업로드 → 링크를 텔레그램으로
```

요일별 코너 (`config.yaml` 에서 변경):

| 월 | 화 | 수 | 목 | 금 | 토 | 일 |
|---|---|---|---|---|---|---|
| 대학원 생존기 | 개발 꿀팁 | **연구실 일상** | 취업·인턴 ↔ IT 뉴스 (격주) | AI·생산성 툴 | CS 개념 한 입 | **캠퍼스 일상** |

굵은 글씨가 일상 공감툰(마지막 장이 "오늘의 공감" + 댓글 유도 질문), 나머지는 정보툰(마지막 장이 "오늘의 정리")이에요.

---

## 세팅 (처음 한 번)

> 키와 토큰은 **절대 채팅이나 코드에 붙여넣지 말고** GitHub Secrets 와 로컬 `.env` 에만 넣으세요.

### 1. 인스타 계정 → 프로페셔널 계정으로 전환

인스타 앱 → 설정 → 계정 유형 및 도구 → **프로페셔널 계정으로 전환** (크리에이터 추천).
개인 계정은 API로 게시할 수 없어요. 새 계정이면 프로필 사진·소개를 채우고 처음 몇 개는 직접 올려두는 게 스팸 판정을 피하는 데 좋아요.

### 2. Meta 앱 만들고 인스타 토큰 받기

1. [developers.facebook.com](https://developers.facebook.com) → 내 앱 → **앱 만들기** → Instagram 관련 사용 사례 선택
2. 앱 대시보드 → Instagram → **API setup with Instagram login**
3. **Generate access tokens** 에서 내 인스타 계정을 추가하고 토큰 생성
   (테스터 초대가 뜨면 인스타 앱 → 설정 → 앱 및 웹사이트 → 테스터 초대에서 수락)
4. 권한은 `instagram_business_basic`, `instagram_business_content_publish` 가 필요해요
5. 내 계정에만 올리는 거라 **앱 심사 없이 개발 모드 그대로** 쓰면 돼요

> Meta 대시보드는 화면 이름이 자주 바뀌어요. 위 이름과 조금 달라도 "Instagram 로그인 방식 API → 액세스 토큰 생성"을 찾으면 됩니다.

토큰 확인 (로컬):
```bash
python -m toon whoami
```
`user_id` 와 `username` 이 나오면 성공. 이 토큰은 60일짜리인데, `refresh-token` 워크플로가 한 달에 두 번 자동 연장해요.

### 3. 텔레그램 봇 만들기

1. 텔레그램에서 **@BotFather** → `/newbot` → 이름 정하기 → **봇 토큰** 받기
2. 방금 만든 봇과 대화방을 열고 아무 말이나 보내기
3. `.env` 에 `TELEGRAM_BOT_TOKEN` 을 넣고:
   ```bash
   python -m toon telegram-setup
   ```
   `TELEGRAM_CHAT_ID=...` 가 출력되고 봇이 "연결 완료" 메시지를 보내요.

### 4. API 키

| 이름 | 어디서 | 비고 |
|---|---|---|
| `ANTHROPIC_API_KEY` | [Claude Console](https://platform.claude.com) → API Keys | 소재 조사·대본·그림 검수 |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com) → Get API key | 이미지 생성은 결제 등록이 필요할 수 있어요 |

로컬에서 Claude 쪽은 API 키 대신 `ant auth login` 으로 로그인해도 돼요.

### 5. GitHub 저장소 + Secrets

1. GitHub에 **public** 저장소를 만들고 이 폴더를 push
   (인스타가 이미지를 `raw.githubusercontent.com` 에서 가져가기 때문에 public 이어야 해요. 키는 Secrets 에 있어서 공개되지 않아요)
2. 저장소 → Settings → Secrets and variables → Actions → **New repository secret**

| Secret | 값 |
|---|---|
| `ANTHROPIC_API_KEY` | 4번 |
| `GEMINI_API_KEY` | 4번 |
| `IG_ACCESS_TOKEN` | 2번 |
| `IG_USER_ID` | `whoami` 의 user_id (비워도 자동 조회) |
| `TELEGRAM_BOT_TOKEN` | 3번 |
| `TELEGRAM_CHAT_ID` | 3번 |
| `GH_PAT` | GitHub → Settings → Developer settings → Fine-grained token. 이 저장소만, 권한 **Secrets: Read and write** (토큰 자동 연장용) |

### 6. 캐릭터 시트 고르기 (권장)

```bash
cp .env.example .env    # 키 채우기
pip install -r requirements.txt
python -m toon character -n 4
```
`assets/character_candidates/` 에서 제일 마음에 드는 걸 `assets/character.png` 로 복사해 커밋하세요. 이후 모든 컷이 이 그림을 기준으로 그려져요. (건너뛰면 첫 실행 때 자동으로 하나 만들어요)

### 7. 계정명 넣고 첫 실행

1. `config.yaml` 의 `series.handle` 을 내 인스타 계정명으로 바꾸기
2. GitHub → Actions → **daily-toon** → Run workflow
3. 몇 분 뒤 텔레그램으로 미리보기가 오면 ✅

---

## 매일 돌아가는 방식

- **18:00 KST** 에 자동 시작 (`daily.yml` 의 cron. GitHub은 UTC 기준이라 `0 9 * * *` = 18시)
- 텔레그램에 슬라이드 앨범 + 캡션 + 버튼이 와요
  - ✅ 올리기 → 인스타 업로드 후 게시물 링크 전송
  - ❌ 버리기 → 안 올림
  - 3시간 동안 안 누르면 → 안 올림 (`telegram.on_timeout: publish` 로 바꾸면 그냥 올림)
- 시간 초과된 걸 나중에 올리고 싶으면: Actions 에서 그날 실행 → **publish** 잡만 Re-run → 다시 물어봐요
- 실패하면 텔레그램으로 실패 알림과 로그 링크가 와요
- 생성물은 `posts/<날짜>/` 에 남아요: `brief.md`(조사 메모), `script.json`(대본), `raw/`(원본 그림), `slides/`(최종), `caption.txt`, `meta.json`(상태·게시 링크)

## 자주 바꿀 설정 (`config.yaml`)

| 항목 | 설명 |
|---|---|
| `series.handle` | 슬라이드 하단 계정명 |
| `characters` | 등장인물 이름·성격·외모(영어 묘사) |
| `categories` | 요일별 코너. `kind: daily` 면 일상툰, 리스트로 적으면 격주 번갈아 |
| `style` | 그림체 프롬프트 ("글자 금지" 부분은 유지) |
| `layout` | 색상, 폰트 |
| `telegram` | 승인 사용 여부, 대기 시간, 시간 초과 시 동작 |
| `models.image` | 이미지 모델 (기본 `gemini-3.1-flash-image`) |

## 로컬 명령어

```bash
python -m toon demo                     # API 없이 샘플 슬라이드 → posts/demo/slides
python -m toon generate                 # 오늘 것 생성 (키 필요)
python -m toon generate --date 2026-12-13
python -m toon publish posts/2026-12-13 --base-url https://raw.githubusercontent.com/<user>/<repo>/main
python -m pytest -q                     # 테스트 (API 호출 없음)
```

## 비용 (대략)

- 이미지: 하루 5장 + 재생성분 → 모델·해상도에 따라 한 달 1~3만 원 선
- Claude: 하루 조사 1회 + 대본 1~2회 + 검수 5~10회 → 한 달 몇천~1만 원대
- GitHub Actions: public 저장소는 무료 (승인 대기 시간도 무료)

## 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 텔레그램이 안 옴 | `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` Secret, 봇에게 먼저 말을 걸었는지 |
| 인스타 업로드 실패 `code=190` | 토큰 만료 → 2번에서 새로 발급해 `IG_ACCESS_TOKEN` 교체 |
| "공개 URL에 접근할 수 없어요" | 저장소가 public 인지 |
| 캐릭터가 매번 달라짐 | `assets/character.png` 를 더 단순한 디자인으로, `characters.look` 을 구체적으로 |
| 그림에 글자가 생김 | `style` 의 NO text 문구 유지, 검수(`quality.check_images`)가 켜져 있는지 |
| 60일 넘게 커밋이 없으면 | GitHub이 예약 실행을 멈춰요. 매일 커밋이 생기니 보통은 문제없어요 |
