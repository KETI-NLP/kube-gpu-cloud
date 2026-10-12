# v0.612 — 동일 부모 실행 통합·실제 현재 입력과 CNI SHA-only 재검증

기준 `de994f5` / schema062. UTC 증거일 2026-10-12, 한국 날짜 2026-10-13이다. [증거](../evidence/same-parent-current-inputs-v0612-2026-10-12.json). 목표는 전체 첫 배포판 P1→P2→P3이며 이번 준비/LOCAL 양성으로 실제 실행 수용을 대신하지 않는다.

## 동일 부모 driver

`scripts/runtime_first_pilot_driver.py`는 기존 `OriginalInstallerStartup` 두 개와 `OriginalServingSequence`·관측 prepare/explicit advance/read-only Ready를 하나의 원래 부모 PID/TID·Popen/pipe에 연결한다. 새 native 권위·회계기·FD/process 발견·credential 발급·자동 재기동/종료/재전송/환불은 없다. 호출자가 승인된 실제 target/holder/current 권한을 확인해 직접 만든 original child를 원복/closure까지 유지해야 한다. 과거 closed owner/메타데이터·private wrapper를 채택하지 않는다.

각 bootstrap 전 private wire SHA만 exclusive/fsync된 transcript에 기록한다. 원문/credential은 기록하지 않는다. 각 node의 준비 응답은 기존 startup adapter에서 같은 pipe로 관찰하고 timeout은 같은 pending handle을 재관찰한다. 둘 모두 확인·현재 original port 재검사 후에만 기존 admission을 호출한다. admission attempt는 효과 전에 기록하며 재호출은 거절한다. 실제 member 관찰→explicit observer advance→각 효과 직전 paired current Ready→native bind/activate/start→명시 rollback/close는 모두 기존 구현을 사용한다. bootstrap 일부가 Unknown이면 추정 close하지 않고 원래 프로세스를 보존한다.

정상 close 요청과 original child terminal/namespace/credential 정리 관찰을 분리한다. native close나 CPU Pod 부재는 GPU 반환/정산 권위가 아니다. 현재 권한/CAS/멱등·불변 이력·원자 회계·감사와 Unknown/hold/slot 보존을 유지한다. source/current/usage/release·원장/Credit의 중앙 경로는 변경하지 않는다.

## 실제 현재 입력 수집

기존 승인된 두 RO host helper·현재 Rancher subject/cluster·node UID/boot·제품4/Secret/PVC/API·DB UID/Ready를 먼저 확인했다. 공식 current collector를 기존 host interpreter에서 memory로 실행했다. 원래 현재 kubelet/PID1·설치 manifest/full file SHA·primary endpoint·빈 native root·caller/프로세스/cgroup/DNS/security/resource 입력을 읽었다. 과거 PID/FD를 실행 owner로 재채택하지 않았고 collector의 `original_native_lifetime_FDs_obtained=false`/authority false를 유지했다.

현재 양쪽 Canal credential은 보호된 기존 입력 대비 외부에서 SHA가 바뀌었다. 기존 config/ELF/파일 신원·원래 CA·current Service/Canal/SA UID와 native TLS SSR를 독립 확인해 **credential SHA 한 필드만** current readonly 입력에 projection했다. token 원문 export/복사·credential/CA 회전·CNI 실행·host 파일 변경0이다.

현재 GPU 장치 매핑과 인프라 참여자3×2·원래 PID1 manager/control stream·kubelet 자원/DNS/security 설정을 읽었다. 기존 source8r2/current·원래 source/key/layout·pause/user image SHA와 빈 원문/ACK 상태를 보존해 현재 입력으로 조합했다. 이 declaration/status는 actual allocation/fence/반환·미래 original FD 권위가 아니다. 원래 kubelet 기본 route의 적용 leaf 부재·기본 파일 신원도 실제 재확인했고 route write/signal0이다.

같은 Ready5/policy3/placement2/Draft1/dependency·예산을 GET-only로 확인했다. 만료된 로컬 시험 token2만 같은 기존 issuer/key/kid/subject/audience로 갱신했고 provider/JWKS/Secret/RBAC 변경0이다. native API Service/Endpoint·현재 API Pod UID·public CA를 읽어 same current scope와 새 직접 부모 입력에 연결했다. 예전 user namespace/expired scope·closed FD를 재사용하지 않는다.

이번 실제 native main/새 frame/credential staging·예약·NRI source/observer/publisher·user LWS·GPU·독립 반환/비영 정산0이다. 새로운 host observer/권한/node 설정·제품 이미지/공급 재설치0·35DB 접촉/시작/migrate0이다. local 입력을 실제 물리 권위나 실행 완료로 표시하지 않는다.

## 검증·다음

최종 같은 source1579 관련8파일 **243 수집/실행/통과**·신규8·fail/error/skip0·경고2·JUnit155.731초·literal collection/JUnit exact다. 전체603파일 **17,414 수집만/전수 실행0**·focused8 합산0이다. 새 /tmp PG 제거·35DB 접촉0·기존 source1577/SQL001..062/uv.lock63/원본11/frozen45/native70/서명/직전80증거 보존이다. package/host/image/RBAC 공급 변경0이다.

동일 부모 bootstrap/준비/예약 순서·partial readiness/신원 변경·명시 close/terminal·비밀 없는 transcript와 기존 startup/admission/관측/CNI/current 입력의 관련 시험을 실행한다. 실제 CPU pipe와 TEST native/host/Kubernetes를 구분한다. 최종 동일 source의 결과와 전체 수집/실행·원본/서명 보존은 연결 증거 및 최신 status를 따른다. 전수 수집을 전수 통과로 표시하지 않는다.

다음은 이번 실제 current 입력/같은 source8·공급 이미지2/유효 scope·공식 동일 부모 driver·observer factory를 한 실제 수명에 적용한다. 예약 전에 승인 holder/transport·전체 수명/실패 원복을 준비하고 fresh original2를 admission→actual member/NRI source/paired Ready→whole/Create/Start/GPU→독립 반환/기존 비영 정산까지 유지한다. 실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정소스 전수다. 완료한 권한/공급/standalone 수용을 반복하지 않는다. 첫 배포판은 미완료다.
