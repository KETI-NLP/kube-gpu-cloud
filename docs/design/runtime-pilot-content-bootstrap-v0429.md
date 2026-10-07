# v0.429 payload-addressed offline 설치와 실제 host 최초 기동/Owned abort

기준 `3846948272fb3ae14633b4cd374f6b54a049f2e5`/schema062.
[검증 원문](../evidence/runtime-pilot-content-bootstrap-v0429-2026-10-08.json)을 따른다.
첫 배포판은 미완료이며 실제 플랫폼 Ready·GPU·사용자 정산 수용은 아니다.

## 설치 계약: 기존 host 설치물을 덮어쓰지 않는다

명시 capsule v4는 현재 631개 제품 payload의 정규 JSON SHA256 전체를 manifest에 묶는다.
목적지는 `/var/lib/gpu-platform/runtime-pilot-` + digest 앞 32자리(128bit)로만 결정한다.
전체 64자리 leaf는 원래 Linux AF_UNIX socket 길이를 넘으므로 host 설치 전에 교정했고 회귀 시험으로 제한을 검사한다.
이 주소는 **제품 module payload** 주소이지 전체 capsule 주소가 아니다. native/config/image/installer/wheel/
의존성은 각각 승인된 hash와 전체 tar hash로 검증한다. 같은 payload·다른 입력이나 digest 충돌로 leaf가 이미 있으면 거절한다.
기존 v1/v2/v3 목적지는 그대로다. 임의 목적지·다른 digest·잘못된 payload·다른 config를 수용하지 않는다.
O_EXCL/nofollow/0700/fsync·원래 regular file hash/layout·Python/arch 검사는 유지한다.
기존/부분 출력의 채택·덮어쓰기·재진입은 하지 않는다. manifest 부재나 설치 성공도 실행 권한이 아니다.

## 실제 환경과 승인 효과

같은 cluster와 workstation1 UID·boot, system/trial/product namespace UID, 운영자 subject,
API350·두 node Ready·원래 helper·bpffs pin·PID1/libsystemd·실행물 hash를 효과 전후 대조했다.
hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact platform-parent의
승인 범위를 사용했다. 임시 Pod는 privileged/hostNetwork/SA token/GPU resources 없이 ALL drop과 세 capability만 사용한다.
ARM node 설치와 API/worker/DB rollout, 보존35DB 접촉은 하지 않았다.

새 Pod의 cgroup namespace는 PID1 초기 namespace와 달랐다. hostPID만으로 host cgroup view가 보장되지 않는다.
첫 CLI는 HostIntent 전에 거절했고 같은 S1 head zero·동일 attempt를 보존했다.
새 diagnostic/supervisor 프로세스가 승인된 SYS_ADMIN으로 **cgroup view만** 원래 PID1 view에 진입했다.
mount/PID/user view는 원래 Pod view이며 host/PID1 namespace 설정을 바꾸지 않았다.
이 조립은 private helper 검증이며 제품의 정식 운영 entrypoint/environment 수용은 다음 티켓이다.

host resolver의 loopback stub는 Pod network에서 쓸 수 없었다. 임시 Pod mount namespace에만 Pod resolver와
원래 Rancher hostname의 exact alias를 RO bind했다. host 원본 resolver/hosts 바이트는 helper RO 조회로 불변을 확인했다.
단일 Pod UID label을 resourceVersion CAS로 묶고 `10.1.92.12/32 TCP443`만 허용하는 임시 egress 정책을 적용했다.
원래 TLS CA·SNI·hostname·Rancher 자격 목적지는 유지한다. 자격은 private Pod emptyDir 0600 파일에만 저장했다.
hostNetwork·NET_ADMIN/NET_RAW·host 파일 수정·RBAC/SA 변경은 없다.
영속 resource 변경은 Pod create1/label CAS1/NetworkPolicy create1/UID 조건부 delete2, 별도 nonpersisted dry-run2다.
host exec 전체 수는 감사하지 않았으므로 추정하지 않는다.

## 원래 최초 효과, 실패와 정리 경계

현재 고정 소스 capsule을 새 leaf에 **한 번** 설치했다. 원래 설치/부분 출력·mount4635·원문은 보존했다.
같은 attempt `ecf641a5-e940-46fb-a164-158931c10c5f`와
`/var/lib/gpu-platform/runtime-node-bootstrap-v0429`의 기존 S1 엔진으로 효과를 기록했다.
실제 HostParentKnown→HostCreatorKnown→HostDaemonKnown을 받았다.
그 후 post-Known/current 단계가 `RuntimeGPUHostStartupUnavailable`로 거절해 원래 CLI exit1로 종료됐다.
원래 daemon은 동일 Popen/pidfd의 기존 Owned TERM 경로에서 stop intent→Exited0을 기록했다.
새 S1 Unknown은 false다. 원래 불변 이력·현재 권한 재검사·CAS·중앙 usage/release·원장/Credit은 그대로다.

Ready는 출력되지 않았다. Go daemon의 booted/GRPC/TTRPC serving 로그는 플랫폼 안정 기동 수용이 아니다.
post-Known 거절의 구체 원인은 아직 미확정이다. metadata-only CNI 누락 warning을 원인으로 단정하지 않는다.
Known 이후 재기동·응답 채택·새 source/tenant/project/SQL 우회는 하지 않았다.
원래 creator StopUnit job은 실제 호출하지 않았다. creator GetUnit 부재는 stop/fence/물리 반환 증거가 아니다.
Known parent는 exact Id/Description/InvocationID readback에서 active로 확인됐고 **보존했다**.
GPU inventory/application이 없는 metadata-only parent를 GPU cleanup 조건에 가짜 참조를 넣어 정리하지 않는다.

알려진 UID의 임시 Pod·NetworkPolicy만 조건부 삭제했다. private 자격과 Pod 전용 RO mount는 그 수명과 함께 제거됐다.
새 host prefix·S1·daemon log·Known parent와 원래 bpffs/history는 유지한다. 디스크 자료는 이번에 삭제하지 않았다.
Pod/정책 부재·daemon exit0·ACK·관측은 allocation/fence/전체 GPU 반환/정산 권위가 아니다.
실제 GPU/NRI/BPF·user LWS·비영 중앙 정산은 이번 0이다. v418 Unknown은 fresh 재조회/변경하지 않았다.

## 로컬 시험과 증거

최종 고정 source1,308, 관련10파일 소스/새7제품31의존성 설치본 각각 **401 수집·실행·통과**다.
주 cohort365(원래4 Popen씩 terminal)와 별도 stop36은 겹치지 않고 양쪽 raw 사례 ID가 같다.
신규26은 manifest/config/경로 위변조, 16 동시 설치 writer의 단일 승자, 부분 fsync와 재시작 거절,
전체 digest binding·Unix socket 길이를 검사한다. 실패/오류/skip0이다.
제품 module373은 새 prefix로 확인했지만 TEST dependency/peer bridge는 남으며 all-child wheel-only 사용자 여정은 아니다.
별도 -I 제품 import와 실제 설치의631 payload/27 entrypoint/원래 image 확인은 bridge 없이 통과했다.
Ruff/format1,144/mypy555·SQL001..062+lock63/원본11/동결45/native62/history·v428 private188 대조가 통과했다.
전체453파일 **11,506은 수집만**, 전체 실행/통과0·공식 offline 사용자 여정 재실행0·DB 접촉0이다.
초기115와 socket 교정 전364 양쪽, Ruff/import/경로·DNS·resolver symlink report·patch CLI·cgroup 진단은 별도 보존한다.
host receipt helper의 scalar truncation은 별도 RO full readback으로 교정했고 잘린 문자열을 신원 증거로 쓰지 않는다.

## 다음 개발과 시험

1. **P1-O3 post-Known/current 원인 확정과 metadata-only Owned 수명:** 원래 S1/head/log/parent를 보존하며
   거절 지점을 구체화한다. 정식 entrypoint의 cgroup/TLS 환경 계약을 구현·실패/경쟁/재시작 시험하고,
   GPU claims와 별개인 metadata-only parent/creator 종료를 같은 S1 불변 engine에 연결한다.
   죽은 owner 재기동·현재 metadata 채택·가짜 GPU 참조·임의 systemd/SQL cleanup은 하지 않는다.
2. 적격 원래 source/session·signed first/restore custody·user LWS → 실제 GPU/whole-owner 소실/
   독립 fence/전체 반환/기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA/중지/drain.
3. same actual P2 offline API/CLI/worker·분리 DB 사용자 여정 → P3 배포/장애/복구/RPO/RTO·RC·최종 전체 회귀.

동일 승인 host 조합은 다시 묻지 않는다. CNI NET_ADMIN/NET_RAW는 이 승인에 포함된 것으로 추정하지 않는다.
v419 최초 pre-builder 원인도 여전히 미확정이다. 설치와 Known/Owned abort 증거를 actual GPU 완료로 표시하지 않는다.
