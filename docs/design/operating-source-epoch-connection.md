# 같은 source ID의 새 설치용 epoch 연결

2026-10-30 · 기준 `a00b49e5` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-source-epoch-connection-2026-10-30.json) ·
[실제 설치](operating-member-host-supply.md) · [운영 계약](first-release-operating-contract.md).

## 실제 완료한 연결

같은 v0829 중앙과 두 host의 실제927/`18c45577` 설치를 유지했다.
workstation1·spark-6bd6의 allocation/operational-release source 두 개씩, **기존 ID4개를 그대로**
사용해 원래 material v2 CLI의 expected revision1 CAS로 revision2·새 epoch/키를 연결했다.
새 build digest와 실제 설치 prefix/manifest/node/boot/device를 각 노드의 사전 binding에 결속했다.
source ID·principal·project·profile/capability·scope/device는 유지했고 새 프로젝트/회계기를 만들지 않았다.
다른 source ID로 과거 Unknown을 우회하거나 물리 source를 운영 source로 바꾸지 않았다.

각 source의 공식 prepare→register→정확 동일 register replay→FIRST 초기화,
총 **16개 CLI exit0**이다. 실제 중앙 source 등록/인증·감사 쓰기는 정상 API 경로로 발생했다.
임의 SQL·Credit/예약/호출 slot 해제·GPU/native 효과는 없다.

등록 직전에 원래 파일 SHA와 실제 현재 등록·session0·local retained/ACK0을 대조했다.
새 material과 canonical outbox leaf는 별도 root 소유0700 parent 아래 배타 생성했다.
같은 epoch/키를 재생성하거나 원래 파일을 덮어쓰지 않았다. 이전 token4개는 실제401로 거절됐다.
이 token의 거절은 자격 세대 전환 결과이며, GPU 반환·fence나 예약 해제의 근거가 아니다.

## 원래 자료·자격·현재성 보존

기존 승인과 같은 system namespace·CAP/host mount·API8443 전용 egress·SA token 비장착 범위에서
quota2CPU/2Gi 안에 순차 실행했다. Pod own emptyDir64Mi만 같은 inode1777로 준비·host `/tmp`는 유지했다.
새 source 키/token은 host에서만 생성·보존했으며 원격 출력/개발 호스트/커밋으로 내보내지 않았다.
기존 시험 issuer/key/kid/subject/audience/client의1시간 임시 운영자 자격만 보호 stdin으로 사용했다.
Pod의 자기 임시 leaf와 개발 호스트의 자기 임시 token을 정리·원래 issuer/key/token 파일은 보존했다.
Kubernetes 관리자 token은 Pod에 전달하지 않았다.

자기 Pod/정책4객체를 원래 UID 조건으로 정리한 뒤 별도 기존 read-only helper로 다시 확인했다.

| 노드 | 새 현재 등록 | 원래 source 파일 | 새 material/outbox 파일 |
| --- | --- | --- | --- |
| workstation1 | 2개·revision2 | 42파일 SHA 보존 | 41파일 SHA 동일 |
| spark-6bd6 | 2개·revision2 | 43파일 SHA 보존 | 41파일 SHA 동일 |

두 새 설치의927 payload·원래 prefix pin/manifest, 새 material의 원래 previous_registration,
현재 등록 digest·옛 token401을 대조했다. local loader로 열기 전후 옛/새 파일 SHA도 동일하다.
원래 키/epoch/등록 자료를 보존했지만 옛 자격을 현재 자격으로 복구했다고 표시하지 않는다.
실제 중앙 전체 역사 행의 직접 SQL readback이나 전체 DB 불변 증명은 이번 범위가 아니다.

네 새 source는 모두 central session0·local retained/ACK0·FIRST pending이다.
**현재 등록 확인은 양성 head·allocation/fence·사전 운영 policy/pin·S1 원문·정산 권위가 아니다.**
등록 replay를 실제 raw 재전송/재시작 수용으로 합산하지 않는다. 과거 Gap/누락을 새 epoch로 소급 증명하지 않는다.
기존 중앙4 metadata·node/helper UID/boot는 동일·quota 사용량0이다. driver/노드/RBAC/daemon 변경은 없다.

## 운영 source 회전 시험의 누락 보충

기존 회전 fixture는 물리용 `PROFILES`만 순회해 운영 반환 capability가 빠져 있었다.
TEST import 한 줄만 `REGISTRATION_PROFILES as PROFILES`로 바꿔 같은 매개변수 시험에 운영 반환을 추가했다.
기존 fixture/시험 함수·단언의 AST는 그대로이며 제품의 물리용 PROFILES·심사·8-source 경로를 바꾸지 않았다.
신규15사례는 기존 material 보존/reopen, 잘못된 이전 등록·revision/key/capability9종,
단일 생성 경쟁·이전 body 변조, 기록 중 process loss2종, 실제 새PG의 응답 유실/정확 replay/
stale CAS/철회·세 번째 epoch/두 이전 키 보존·원장/예약/authority session0을 포함한다.
scope/native 양성은 TEST이며 실제 GPU 수용이 아니다.

같은4550 source SHA·관련5전체파일 **333수집/333실행/333통과(신규15)**·실패/오류/skip0·경고2·
최종 pytest/runner exit0·새TMP PG pidfile0이다. 이전 통과·실제16CLI를 더하지 않는다.
전체 **32,512은 수집만**·기존32,497 ID 유지+운영 반환15개·전수 실행/통과0이다.
Ruff check/format TEST1파일·diff 통과·제품 타입 변경0으로 추가 mypy0이다.
제품/script/SQL·927/`18c45577`은 불변·이번 재빌드/재설치/중앙 rollout0이다.
SQL001..066/uv.lock·원본11/동결45를 대조했고 보존35DB는 접근/기동/migrate하지 않았다.

비공개 `.local/regression-evidence/operating-source-epoch-20261030/audit.json`의69참조 SHA는
`e1aeac8ea6c8b2be27529ae5ec13cd5d0178f97914f888b7e42761120573d206`이다.
원래 CAS/CLI·UID·현재 등록/401·보존 hash·고정 TEST/AST/JUnit/ID·보호 자료를 결속한다.

## 다음 필수 P1-O3/R2

**같은 v0829·18c45577 host·이번 revision2 source/epoch/키와 outbox를 사용한다.**
완료한 공급·source 회전을 다시 하지 않는다. 원래 host bootstrap과 grant 전 운영 policy/pin,
NRI/live custody를 실제 사용자 LWS 실행과 연결한다.
같은 실제 비영GPU/LWS의 두 원래 S1/raw/archive/headACK·유실/재전송/재시작/current·
기존 독립 심사/원자 정산/정산 뒤 claim·지원 다중노드→동일P2/P3/RC·고정 최종 전수다.
실제 GPU/NRI·원문/비영 정산·첫 배포판은 미완료이며 내부 backing 연구/반복 승인/선택 기능을 새 gate로 늘리지 않는다.
