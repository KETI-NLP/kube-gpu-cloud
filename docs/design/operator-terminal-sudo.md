# 기존 관리 계정의 터미널 sudo 연결

2026-11-12 · 기반 `3c31ff4c` · [검증](../evidence/operator-terminal-sudo-2026-11-12.json).
범위는 기존 SSH installer의 **로컬 인증 연결 구현**이다. 실제 설치·kubelet 재시작·GPU/정산 수용은 아니다.

## 확인된 원인과 실제 상태

운영자가 기존 계정의 sudo로 양 노드 UID0을 확인했다. 다음은 운영자가 제공한 결과이지 agent가 직접 실행한 결과가 아니다.

| 대상 | boot ID | rke2-agent | rke2-server |
| --- | --- | --- | --- |
| workstation1 / airc | ae9485a9-9073-4a85-97d5-53bdae5f5be2 | active / PID1226 | inactive / PID0 |
| spark-6bd6 / jinwon | 7b06cbeb-57cc-42ae-a81f-ead108aa6ca5 | active / PID2212 | inactive / PID0 |

둘 다 기존 boot와 일치한다. worker에서 agent가 active이고 server가 inactive인 것은 고장 근거가 아니다.
이어 agent가 같은 일반 계정의 `sudo -n -- /usr/bin/id -u`만 각1회 조회했다.
양쪽 exit1/`a password is required`이며 이번 자동화 SSH의 UID0은 확인되지 않았다.
수동 터미널의 sudo 인증이 새 SSH에 공유된다고 가정하지 않는다. 상위 kubeconfig나 root SSH 권한이 필요한 문제로 해석하지 않는다.
이전 root SSH 거절을 반복하지 않았고 새 키/계정·sudoers·NOPASSWD·서비스/노드·GPU/DB 변경은 없다.

## 기존 원래 installer에 붙이는 계약

`OriginalSSHInstallerTransport(..., sudo_password_reader=terminal_password)`를 명시한 경우에만
기존 관리 계정의 `sudo -k -S -p <attempt별 nonce> --`를 사용한다. 기본값은 기존 `sudo -n`이다.
SSH 자체의 password/keyboard 인증·remote TTY·proxy/forward/multiplex는 계속 금지한다.
기존 명시 identity/host key/binary SHA·prefix/manifest·boot pin과 현재 권한 검사를 유지한다.
`sudo -k`는 이 명령에서 인증 캐시를 사용하지 않게 하며 sudo 정책을 수정하지 않는다.
PAM의 별도 OTP/다단계 대화는 이 경로의 지원 범위가 아니다.

1. 내구 launch intent 뒤 같은 원래 SSH Popen 한 개만 생성한다.
2. stderr에서 정확한 nonce challenge가 완성된 경우에만 운영자 터미널에서 비밀번호를 한 번 읽는다.
   challenge 없이 준비 응답이 온 NOPASSWD 경우에는 묻거나 비밀번호를 전송하지 않는다.
3. 터미널 echo를 끄지 못하면 중단한다. stdin/file/env/채팅 입력으로 fallback하지 않는다.
   입력 전후 현재 권한·원래 객체/pipe·callback·계획을 대조한다.
4. 원격 root·boot·host PID namespace/cgroup·Python prefix/manifest 검사가 모두 끝나야 nonce READY를 보낸다.
   검증 실패 때는 READY·private bootstrap 전송이 없다. READY 자체는 native/할당/반환/정산 권한이 아니다.
5. 정확한 READY 한 줄만 소비한 뒤 기존 `OriginalInstallerStartup`으로 같은 pipe를 넘긴다.
   다음 installer byte를 미리 읽거나 비밀번호를 bootstrap으로 덧붙이지 않는다.

비밀번호는 argv/env/launch intent/응답 원문/오류 로그에 저장하지 않는다.
인증 stderr는 bounded 메모리에서 challenge를 처리하고 폐기한다. 준비 후 SSH stderr도 버린다.
따라서 이 모드의 로컬 `stderr.private.log`는 빈 placeholder이며 진단 원문을 담지 않는다.
원격 원래 child stderr의 기존 private custody는 유지한다.
bytearray는 최선 노력으로 지우지만 Python 문자열의 완전한 메모리 삭제를 보장하지 않는다.

## 지연·거절·재시작

관측 timeout은 `SudoAuthenticationPending`이며 같은 transport의 `finish_authentication()`만으로 이어 읽는다.
새 `launch_once()`·다른 child·재접속·비밀번호 재전송은 없다. timeout 동안 같은 원래 handle과 buffer를 유지한다.
비밀번호 오입력에 따른 두 번째 challenge, 입력 취소/reader 오류, EOF/초과 진단/잘못된 READY,
권한 철회·대상/boot/expected 신원·callback/gate 교체는 거절한다. reader의 timeout은 관측 pending으로 바꾸지 않는다.
거절 후 private bootstrap을 보내지 않으며 자동 kill/restart·권한 승격·기존 프로세스 채택도 하지 않는다.
원래 호출자가 소실되면 인증 연결을 새 프로세스에서 채택하지 않는다. 기존 내구 inspector도 권한을 만들지 않는다.

## 로컬 검증

최종13전체파일516수집/실행/통과·신규47부분집합·실패/오류/skip/중복0·경고2다.
pytest63.43초/runner64.39초이며 수집/JUnit 집합·고정 소스·새 `/tmp` PG 종료/제거를 대조했다.
실제 CPU pipe와 controlling TTY를 사용했고 원격 host 신원 검사는 TEST metadata다.
Ruff/format4·mypy3·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동과 이전 감사 참조를 확인했다.
초기 실패/중간124·509·검토 전513은 보존하되 합산하지 않는다. 전체 저장소 회귀와 실제 pilot 수용은 아직이다.

## 다음 실제 수용

현재는 추가 sudo/키 설정을 운영자에게 요구하지 않는다. 비밀번호는 실제 준비된 원래 installer를
운영자 터미널에서 실행할 때만 입력한다. 이 모듈은 Python 통합 경로이며 아직 완결된 사용자 CLI나 실제 pilot 수용이 아니다.
현재 환경/정확 kubelet PID·부모/서비스·DB/Rancher/스토리지 영향·원복을 다시 고정한 뒤,
같은 원래 SSH/retained store로 **GPU 없는 kubelet 한정 재시작**의 생존·응답·원래 종료를 먼저 시험한다.
`systemctl restart rke2-agent`를 kubelet만의 재시작으로 간주하지 않는다. 이번에는 둘 다 실행하지 않았다.
그 뒤 정상 같은-ID GPU/독립 raw·headACK·양성 종료/차단·비영 정산 P1→같은 설치 P2→P3/RC·최종 전체 회귀다.
