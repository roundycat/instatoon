# 인스타툰 스튜디오

`config.yaml`을 폼으로 편집하고 GitHub Actions의 `daily.yml`을 실행하는 개인 관리 화면입니다.

## 연결에 필요한 런타임 변수

| 변수 | 설명 |
|---|---|
| `GITHUB_OWNER` | 저장소 소유자 이름 |
| `GITHUB_REPO` | 저장소 이름 |
| `GITHUB_BRANCH` | 기본값 `main` |
| `GITHUB_TOKEN` | Fine-grained PAT |

토큰에는 선택한 저장소에 대해서만 `Contents: Read and write`, `Actions: Read and write`를 주세요. GitHub Secret 연결 상태까지 표시하려면 `Secrets: Read`도 필요합니다.

환경변수가 없으면 대시보드는 데모 모드로 실행되며, 변경 내용은 해당 브라우저의 `localStorage`에만 저장됩니다.

## 구조

- 관리 화면과 API는 `dist/server/index.js` 한 파일로 동작합니다.
- 연결 모드에서는 GitHub Contents API로 `config.yaml`을 읽고 커밋합니다.
- `지금 생성`은 GitHub Actions `workflow_dispatch`를 호출합니다.
- Anthropic, Gemini, Instagram, Telegram 토큰은 대시보드가 읽지 않으며 GitHub Actions Secrets에 계속 보관합니다.
