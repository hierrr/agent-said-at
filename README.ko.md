# agent-said-at

> "그거 몇 시에 말했더라?"

**Claude Code**와 **Codex CLI**를 위한 메시지별 타임스탬프 — 작은 셸 훅 몇 개로 동작하고, 표시 전용이며, 서버도 외부 전송도 없습니다. 모든 스탬프는 기기의 현지 날짜와 시각을 `YYYY-MM-DD HH:MM:SS` 형식으로 표시합니다.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%C2%B7%20Linux%20%C2%B7%20Windows(beta)-lightgrey.svg" alt="Platform">
</p>

<p><a href="README.md">English</a> · 한국어</p>

---

## 무엇이 되나

**Claude Code** — 내가 보낸 프롬프트 바로 아래에 전송 시각이 표시되고, 어시스턴트의 모든 메시지 앞에는 시각이 인라인으로 붙습니다. 한 턴 안에서 여러 번 나눠 출력해도 각각에 찍힙니다:

```
❯ 이대로 배포해줘
  UserPromptSubmit says: 2026-11-26 19:36:29
[2026-11-26 19:36:32] 계획은 다음과 같습니다: ...
[2026-11-26 19:37:10] 완료 — 테스트 통과.
```

- 어시스턴트 스탬프는 `MessageDisplay` 훅을 쓰는 표시 전용 방식이라, 대화 기록과 모델 컨텍스트에는 원본 텍스트가 유지됩니다.
- 헤드리스 실행은 예외입니다: `claude -p`와 Agent SDK에서는 "표시"가 곧 stdout이라, 스탬프를 붙이면 호출한 쪽의 데이터가 오염됩니다. 훅이 이를 감지해(`CLAUDE_CODE_ENTRYPOINT=sdk-*`) 아무것도 하지 않으므로, 파이프로 받는 출력은 Claude가 쓴 그대로입니다 — `--output-format text`와 `--output-format json`의 `.result` 모두 해당합니다.
- `UserPromptSubmit says: `는 Claude Code가 훅 메시지에 붙이는 자체 라벨입니다. 렌더러에 하드코딩되어 있어 훅 쪽에서 없앨 수 없으므로, 그 줄이 길어지지 않도록 스탬프 자체는 아이콘도 화살표도 없이 시각만 담습니다.
- 같은 시각이 모델 컨텍스트에도 주입되어(`Message sent at 2026-11-26 19:36:29 KST`), *"아까 그거 몇 시에 보냈지?"* 같은 질문에 바로 답할 수 있습니다.
- 세션 시작 시 `jq`가 없으면 한 번 안내하고, 있으면 아무것도 표시하지 않습니다.

**Codex CLI** — Codex에는 렌더링을 고쳐 쓰는 훅이 없어서, 인라인 대신 시스템 메시지로 아래에 붙습니다:

```
↑ 2026-11-26 19:49:46   ← 프롬프트를 보낸 시각
✓ 2026-11-26 19:52:03   ← 턴이 끝난 시각
```

- `UserPromptSubmit`은 전송 시각을 표시합니다. Claude Code와 달리 Codex는 훅이 모델에 주는 컨텍스트도 화면에 함께 그리기 때문에, 시각을 거기 넣으면 같은 스탬프가 두 번 찍힙니다 — 그래서 Codex 쪽은 표시 전용으로 둡니다.
- `Stop`은 턴이 완료된 시각을 표시합니다.

## 설치

권장 방식: **에이전트에게 주소를 건네고 시키세요.**

### Claude Code

Claude Code 세션에 붙여 넣으세요:

```
https://github.com/hierrr/agent-said-at 에서 agent-said-at 플러그인 설치해줘
```

Claude가 플러그인 명령을 대신 실행합니다. 직접 하려면:

```
/plugin marketplace add hierrr/agent-said-at
/plugin install agent-said-at@agent-said-at
```

새 세션을 시작하면(또는 `/clear`) 다음 어시스턴트 메시지부터 시각이 표시됩니다.

### Codex

Codex 세션에 붙여 넣으세요:

```
https://github.com/hierrr/agent-said-at 에서 agent-said-at 플러그인 설치해줘
```

직접 하려면:

```sh
codex plugin marketplace add hierrr/agent-said-at
codex plugin add agent-said-at@agent-said-at
```

새 대화를 열고 `/hooks`에서 플러그인에 포함된 두 훅을 신뢰하세요. `~/.codex/hooks/`에 파일을 복사하지 않습니다.

## 업데이트

새 버전이 GitHub에 배포되면 플러그인을 쓰는 각 기기에서 업데이트하세요. 개발 저장소만 갱신해서는 설치된 플러그인 캐시가 바뀌지 않습니다. 먼저 삭제할 필요는 없습니다.

**Claude Code** — 터미널에서 실행하세요:

```sh
claude plugin marketplace update agent-said-at
claude plugin update agent-said-at@agent-said-at
```

열린 세션마다 `/reload-plugins`를 입력하면 대화를 유지하면서 업데이트를 적용할 수 있습니다. 해당 명령을 지원하지 않는 구버전이면 종료한 뒤 `claude --resume`으로 기존 대화를 선택하세요.

**Codex** — 마켓플레이스를 갱신한 뒤 Codex를 재시작해 변경된 플러그인을 불러오세요:

```sh
codex plugin marketplace upgrade agent-said-at
```

진행 중인 작업이 끝난 뒤 재시작하세요. CLI에서는 `codex resume`으로, 데스크톱 앱에서는 앱 재시작 후 기존 대화를 다시 열어 작업을 이어갈 수 있습니다.

Codex에서 훅을 다시 검토하라고 나오면 `/hooks`에서 신뢰하세요. [Claude Code 업데이트 안내](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)와 [Codex 마켓플레이스 안내](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)를 참고하세요.

## 요구 사항

- **Claude Code 표시 훅:** `jq` — macOS 15 이상에는 기본 포함. 그 외에는 `sudo apt-get install jq`(Linux), `winget install jqlang.jq`(Windows). 없으면 세션 시작 시 한 번 안내하고, 아무것도 깨뜨리지 않은 채 꺼져 있습니다.
- **Codex 훅:** POSIX `sh`만 사용 — 의존성 없음.

## Windows (베타)

모든 훅이 셸 스크립트입니다. 네이티브 Windows에서 Claude Code는 Git Bash가 없으면 훅을 PowerShell로 실행하므로, Git Bash가 있으면 동작할 것으로 보이지만 검증하지 않았습니다. 네이티브 Windows는 베타로 취급해 주세요 — WSL이 지원 경로입니다.

## 제거

- **Claude Code:** `/plugin uninstall agent-said-at@agent-said-at`
- **Codex:** `codex plugin remove agent-said-at@agent-said-at`

## 라이선스

[MIT](LICENSE)
