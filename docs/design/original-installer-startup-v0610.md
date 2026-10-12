# v0.610 — 원래 native 기동 코드와 같은 부모 pipe의 준비 응답 연결

기준 `1f461ec` / schema062. UTC 증거일 2026-10-12, 한국 날짜 2026-10-13이다. [증거](../evidence/original-installer-startup-v0610-2026-10-12.json). 첫 배포판 전체 P1→P2→P3 목표는 유지한다.

## 구현과 원래 권한 경계

기존 v599의 실제 검증된 native 기동 코드가 보호된 임시 자료에만 있고 v603의 `OriginalInstallerPort`는 이미 열린 pipe만 받았다. 그 원문 SHA를 검증해 `scripts/runtime_original_native_frame.py`로 옮겼다. 과거 native owner/FD는 closed이며 채택하지 않는다. import에는 효과가 없고 `main`은 기존 승인 installer 내부에서만 호출한다. 기존 `_Custody`/ExitStack·원래 PID1 manager/cgroup view·kubelet pidfd·primary SO_PEERPIDFD·caps/namespace envelope·native TLS/current SSR/SSAR/GET·원래 설치/root/link/file pin과 `OriginalFirstKubelet`이 실제 효과를 담당한다. 별도 권위·회계기·API·SQL을 만들지 않는다.

고정 Rancher subject/connect IP·두 노드·RuntimeClass·오래된 template stage를 현재 검증한 입력으로 바꾸고 원래 member 없는 template 검증을 유지한다. listener/publication/activation/child leaf는 fresh attempt에서 파생해 이전 실행 이름을 재사용하지 않는다. 부트·UUID·source/current·권한은 기존 native 코드가 검사하며 이름/등록 선언을 실행·물리 권위로 승격하지 않는다. private credential은 원래 승인된 RAM stage0600에서 보유하고 정상 closure에서 원래 pin/SHA의 지정 leaf만 제거한다. 실제 기동/credential staging을 이번 import 검증으로 주장하지 않는다.

startup/operation은 bounded binary JSON·중복 필드/비객체/미종결 입력을 거절한다. assert 기반의 기존 검사를 끄지 못하게 optimized interpreter를 거절한다. actual first-driver source SHA를 검사한다. 잘못된 operation은 원래 frame을 버리거나 reset/retry/refund하지 않는다. native activation 뒤 원복 불확실성과 stdin 손실은 기존 `_retain_uncertain_originals` 경로를 그대로 사용한다.

`scripts/runtime_original_installer_startup.py`의 `packet`은 현재 저장소 native/first-driver 코드를 정확히 포함한다. `OriginalInstallerStartup`은 호출자가 방금 만든 동일 binary `Popen`과 원래 fd/stream을 빌린다. 전송 전에 exact renderer/코드 SHA·실제 예정 cluster/node/boot/namespace UID/executor/attempt를 대조하고 전송 intent를 메모리에 먼저 기록한다. 새로운 process 발견·재기동·종료·자격 발급·예약은 수행하지 않는다. 부분 전송 실패는 uncertain이며 재전송하지 않는다. 완전 전송 뒤 준비 응답 timeout은 같은 pipe/buffer에서 관찰을 이어간다.

준비 응답은 원래 route/template·정확한 해시·identity/attempt·native namespace/executor와 authority false를 확인한다. 이 검사는 **운영 준비/transport**이지 serialized PID를 실제 pidfd/원래 owner로 채택하는 검사가 아니다. 같은 child가 살아 있고 원래 부모 fd/stream 정책이 유지될 때만 기존 `OriginalInstallerPort`를 반환한다. 뒤의 admission·actual member·observer/publisher Ready·native current/effect·명시 원복/closure는 기존 경로를 사용한다. startup 준비 응답 하나로 GPU/물리 권위·정산을 허용하지 않는다.

호출자는 기존 승인 target/holder/UID/current 권한·새 전체 수명/실패 원복을 준비한 뒤 `LAUNCHER`로 **직접** 만든 원래 child를 유지해야 한다. 과거 private wrapper를 중간 Popen으로 재실행하거나 닫힌 owner를 찾지 않는다:

```python
startup = OriginalInstallerStartup(child, read_fresh_kubelet_identity, expected)
startup.send(packet(private_current_inputs))
port = startup.receive_ready()  # timeout이면 SAME startup.receive_ready() 관찰만
# 두 SAME port를 기존 OriginalServingSequence에 연결하고 명시 원복/close까지 보유
```

이 예시 자체는 실제 실행 증거가 아니다. API404/Pod 종료/관측 누락/fixture/ACK·정상 native close를 GPU 반환/fence 권위로 해석하지 않는다. 현재 권한/CAS/멱등·불변 이력·원자 회계/감사·Unknown/hold/slot 보존을 유지한다.

## 검증 수준과 다음 실행

최종 같은 source1574 관련8파일 **298 수집/실행/통과**·신규34·fail/error/skip0·경고2·JUnit437.046초·literal collection/JUnit exact다. 전체601파일 **17,389 수집만/전수 실행0**이다. focused33은 최종에 합산하지 않는다. bootstrap timeout/fragment/partial write·wire/code/driver/identity/hash/authority drift·same-port sequence/preflight/명시 close와 기존 API/CAS/관측/원복을 시험했다. 초기 formatting/lint는 정리했으며 실제 runtime 검사 완화0이다. 새 /tmp PG 제거·35DB 접촉0·기존 source1571/SQL001..062/uv.lock63/원본11/frozen45/native70/서명/직전78증거 보존이다.

새 CPU pipe 시험과 기존 admission/관측/원래 순서 회귀 결과는 연결 증거와 최신 status를 따른다. native identity/host/Kubernetes 양성은 TEST이며 실제 CPU Popen·fd·partial reply/write·정상 종료는 LOCAL이다. 두 실제 기존 RO helper에서 이 새 모듈의 import/compile·원래 boot/manifest만 확인했다. native main·새 owner/frame·키/자격/NRI 원문 읽기·host/RBAC/NP/제품 변경·reserve/user LWS/GPU/비영 정산0이다. 실제 API에서 같은 Ready5/policy3/placement2/Draft1·dependency·예산을 기존 유효 자격으로 GET-only 확인했고 issuer/provider/자격 회전0이다. source8/managed 중앙0은 이전 증거이며 이번 native/DB 재조회로 표시하지 않는다.

다음은 이 공식 기동/부모 경로를 기존 actual observer preparation/publisher·v600 admission 순서에 연결해 **예약 전에 전체 original 수명·실패 원복을 준비**하는 것이다. 같은 current scope/Draft/source8/최소 권한/공급 이미지2에서 actual member/NRI binding/source/paired current Ready→whole/Create/Start/GPU→독립 반환/기존 비영 중앙 정산을 한 fresh 수명에서 수용한다. 실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2 공식 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정소스 전수다. 이미 완료한 권한/공급/standalone 준비 수용을 반복하지 않는다. 첫 배포판은 미완료다.
