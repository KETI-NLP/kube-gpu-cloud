# 호출자 재시작 후 보존 응답의 읽기 전용 검사

2026-11-08 · 기반 `f589212f` · [현재 상태](status.md) ·
[기존 제어 연결](kubelet-independent-installer-control.md) ·
[검증 기록](../evidence/retained-installer-stream-inspection-2026-11-08.json).

## 목적과 연결

원래 SSH 호출자를 잃어도 디스크에 보존된 응답을 공식 도구로 검사한다.
개인 `.local` 복구 코드에 의존하지 않도록 한 것으로, 새 프로세스에 연결하거나 원래 요청을 재전송하는 기능은 아니다.
기존 startup/port/paired·중앙 usage/release·원장/Credit 경로는 바꾸지 않는다.

`ReplyStore.claim()`은 입력 전달 전에 원래 wrapper/child PID·디렉터리 pin을 `stream-intent.json`에
배타 생성·fsync한다. 성공/실패 모두 소비한 store를 다른 child와 재사용하지 못한다.
원래 응답을 보존한 뒤 해시 목록을 누적하고, 원래 child를 기다린 결과에 intent SHA·응답 목록 SHA·개수/바이트를 묶는다.
응답 검증 실패로 일부 bytes를 소비한 경우에도 store를 재사용 불가로 남긴다. kill/restart/adoption은 없다.

## 공식 검사와 결과 해석

소유자만 접근 가능한 원래 또는 보존 사본 디렉터리에 대해 실행한다. 아래 경로는 실제 대상의 절대 경로로 바꾼다.

```bash
python -B scripts/inspect_retained_installer_stream.py --directory /absolute/private/session
```

신뢰할 수 있는 별도 보존 기록이 있다면 `--expected-intent-sha256`·`--expected-terminal-sha256`으로 대조한다.
선택 hash를 생략한 자체 일관성 검사는 출처 인증이 아니다. 서명이나 별도 authority 영수증을 새로 발행하지 않는다.
원문 내용·bootstrap/키·stderr는 출력하지 않고 hash·개수·기록된 종료 메타데이터만 출력한다.

- `TerminalRecorded`: intent/연속 응답/목록 해시·종료 메타데이터가 일치한다. 실제 현재 종료·GPU 반환 판정은 아니다.
- `Unterminated`: intent가 있지만 종료 기록이 없다. 실행 중/종료/반환 어느 쪽도 추정하지 않는다.
- `Unbound`: stream intent가 없다. 기동 성공이나 재시도 허용으로 해석하지 않는다.
- `Rejected`/exit2: 모양·파일·해시·안정성 검사를 거절했다. 원문을 수리하거나 재생하지 않는다. 정상 메타데이터 검사는 exit0이다.

모든 결과의 실행 허용·원래 프로세스 생존/종료 검증·물리 반환·정산 권한은 **false**다.
사본은 원래 inode와 다르므로 `directory_matches_original_pin=false`로 명시한다.
이 값이 true여도 PID 재사용/현재성·원래 FD를 증명하지 않으며 사본을 live owner로 채택하지 않는다.
이전 무결합 terminal 형식은 자동 변환하거나 새 intent를 소급 생성하지 않고 거절한다.

## 파일·실패·경쟁 경계

절대 경로·소유자0700 디렉터리와 regular0600/nlink1 파일만 읽는다. 허용 이름 이외 파일·symlink/FIFO/hardlink를 거절한다.
O_NOFOLLOW·FD 상대 열기와 읽기 전후 inode/크기/시간·최종 전체 목록/디렉터리 pin을 대조한다.
응답은 기존2MiB/line·4,096개·64MiB 한도, 메타데이터는16KiB 한도다.
중복 JSON key·비정규 JSON·NaN·과도한 중첩도 원문/예외 내용을 노출하지 않고 거절한다.
번호 누락/부분 line·terminal 없는 외부 terminal SHA·목록 hash 불일치는 정상 완료로 바꾸지 않는다.
권한·내용·이름 변경 경쟁은 현재 snapshot을 거절한다. 재검사는 읽기만 하며 정상 실행 요청의 재전송이 아니다.

## 수용 수준과 다음

로컬 CPU child/pipe·파일/fsync·새 CLI 프로세스 재시작·부분/변조/경쟁 시험이다.
최종 관련12전체파일 **469수집/469실행/469통과**, 신규48은 그 부분집합이다.
집중3파일98수집/실행/통과·이전 후보94/465·직전421은 더하지 않는다.
실패/오류/skip/중복0·경고2·pytest49.86초/runner50.74초다.
새 `/tmp` PG는 종료·제거했고 보존35DB는 기동하지 않았다. Ruff/format4·mypy2를 확인했다.
전체 저장소 회귀와 실제 SSH/kubelet/GPU/정산 수용은 아직이다. 이번 네트워크/원격·DB 변경은0이다.
SQL001..068/uv.lock·원본11·동결45·내구92·직전 사고audit173/제어audit57을 보존했다.
이번 비공개 audit는28참조, SHA `77900bc0eec4d6df5735ef2752434d00d5f8b9f07fb6fdcab85d6ebd1b56aa75`다.

다음 필수 시험은 이미 구현한 원래 SSH 제어 연결의 **GPU 없는 실제 kubelet 재시작 수명**이다.
직전 확인한 기존 sudo 비밀번호 필요와 root 조회 안전 검토 미실행 상태를 우회하지 않는다.
명시된 관리 실행 수단·대상/영향/원복을 확정한 뒤 같은 원래 handle·응답 보존과 이 검사 결과를 함께 대조한다.
그 전 새 사용자 GPU는 실행하지 않는다. 이후 정상 같은-ID GPU/독립 raw·headACK/종료·차단/비영 정산 P1,
지원 P1→같은 설치 P2/필수 glue 공식화→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다.
사고 c9fd 결정0f4366dc·과거 Unknown/영구 retirement를 재개하거나 다시 해제하지 않는다.
