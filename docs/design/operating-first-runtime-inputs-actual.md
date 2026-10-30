# 새 설치본의 실제 FIRST 파일·원래 source 입력·실행 계정 검증

2026-10-31 · 기준 `acf2a672` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-first-runtime-inputs-actual-2026-10-31.json) · [현재 상태](status.md) ·
[직전 실제 설치·캐시·공간](operating-viewless-install-actual.md).

## 이번 완료와 남은 경계

기존931/6bf 제품을 다시 만들거나 설치하지 않고 workstation1/Spark의 새 실행 경로에 필요한 FIRST 파일을 최초 준비했다.
같은 공식 설치 CLI와 native-root 작성기를 사용했으며 제품·공개 script·TEST·SQL 수정은0이다.
기존18c의 준비 파일/소실된 FD를 새 실행의 소유권으로 채택하지 않았다.

대상 prefix는 양쪽 모두 `/var/lib/gpu-platform/runtime-pilot-6bf3564ec55daf7713cfc13298860d2d`다.
원래 manifest SHA는 AMD `8fd15f94d21e4e0a107bb5134fc66339be12af89901e8947448c25339813fb85`,
ARM `5a1807bfc022b69aa482e3d8f4a7456a9042219bd6b3d8af05623cc2a5cec60b`로 유지했다.

| 실제 노드별 결과 | workstation1 | Spark |
| --- | ---: | ---: |
| 공식 최초 layout 디렉터리 | 29 | 29 |
| 별도 빈 native-runc root | 1 | 1 |
| 독립 native journal seed | 2 | 2 |
| 원래 CNI config/binary 공급 파일 | 6 | 6 |
| 독립 재검증한 원래 manifest artifact | 45 | 45 |
| 보존한 과거+현재 source 이력 파일 | 83 | 84 |

준비한8파일의 원래 inode/mode/owner/bytes/SHA와 layout pin·빈 native root를 별도 RO helper에서 검증했다.
원래 CNI kubeconfig는 streaming hash만 확인·복사/반출하지 않았다. native seed도 raw32bytes를 출력/전송하지 않았다.
관측 source 키/epoch/등록/원문·중앙 DB·Credit/Unknown을 변경하지 않았다.

현재 동일 RuntimeClass와 원래 PID1/kubelet/caller/primary metadata를 새 prefix의 공식 읽기 수집기로 확인했다.
그 조회 FD는 닫았다. **완전 operating-v4 template·원래 native lifetime FD·daemon/native active/GPU/LWS/정산은 아직 미수용**이다.
layout/키 준비는 완료됐지만 첫 Go daemon 시도는 미소비다. 파일 영수증을 live custody로 승격하지 않는다.
직전931 payload/원래 image cache 전체 검사는 이력이며 이번45artifact/8파일 검사를 같은 full cache 재실행으로 표시하지 않는다.

## 실제 권한 점검: 관리 proxy 결과와 실행 계정을 구분

관리 kubeconfig의 `--as=system:serviceaccount:…:agent-execution` 리뷰는22항목 모두 허용을 반환했다.
이어 같은 transport의 SelfSubjectReview를 확인하니 실제 subject가 여전히 `user-25cp2`였다.
따라서 이 결과는 실행 계정의 과다 권한이나 추가 권한 필요를 증명하지 않는다. 해당 관리 proxy 경로의 결과를 폐기하지 않고 **실행 계정 증거에서 제외**했다.
Rancher 전체 동작이나 원인을 그 한 조회만으로 일반화하지 않는다.

기존 `agent-execution` ServiceAccount의600초 TokenRequest를 사용해 원래 gateway product Pod에서
원래 `kube-root-ca.crt`와 직접 Kubernetes service TLS로 같은 검사를 수행했다.
실제 SelfSubjectReview subject를 먼저 확인하고, 기존 `review_native_access` 함수를 그대로 호출했다.

- 허용8: 지정 kube-system/실행 namespace·두 node·RuntimeClass GET, 실행 namespace의 Pod/StatefulSet/LWS GET.
- 거절14: Secret GET, 두 namespace의 Pod create, 미승인 node/RuntimeClass GET, namespace/RuntimeClass list,
  다른 namespace StatefulSet GET, 실행 namespace StatefulSet list/watch/create/update/patch/delete.
- 지정 namespace2/node2/RuntimeClass1의 실제 GET UID5를 독립 대조했다.

최종22리뷰/5UID가 모두 기대대로였다. RBAC 추가·수정·철회0이다.
관리 계정보다 더 높은 kubeconfig가 필요한 상황이 아니었다. 실제 실행 시에는 같은 원래 native frame의 자격/현재 권한 검사를 다시 해야 한다.

TokenRequest는 총2회다. 첫 직접조회 wrapper의 `canonical` 의존성 누락으로 전체 검증 전에 실패했고,
자기 tmpfs 파일은 finally에서 정리했다. 첫 결과를 보존한 별도 v2에서 원래 의존성만 제공해 최종 통과했다.
토큰 bytes는 개발 호스트 메모리/stdin과 원래 Pod의 자기 `/dev/shm`에만 존재·출력/로컬 디스크 기록/커밋0이다.
자기 tmpfs 파일은 inode 조건으로 정리했고 만료 시각은 private 영수증에 남겼다. 파일 정리를 토큰 철회로 표시하지 않는다.

## 영향·공간·원복

기존 승인 격리 system namespace·같은 node/cached digest image·기존 quota 안에서 순차 실행했다.
노드별 Pod1/deny-all NetworkPolicy1만 사용하고 원래4UID 조건 삭제·부재를 최종 확인했다.
hostPID=false·SAToken=false·GPU 요청0·SYS_CHROOT1cap·RO host root·**새 prefix 하나만 RW**였다.
host 서비스/노드/driver·BPF/CNI 실행·원래 kubelet signal·daemon은 변경/실행하지 않았다.

큰 base/rootfs/원래 image cache는 재작성하지 않았다. 직전 operator128MiB 예산에서 이번 정확한 공급 파일·디렉터리 block 계획을 한 번 차감했다.
남은 operator 예산과 active·실제 kubelet5%floor·512MiB headroom은 유지한다.

| 최종 조회 | available bytes | 남은 active/floor/headroom/operator 계획 bytes |
| --- | ---: | ---: |
| workstation1 | 29,669,576,704 | 29,590,753,690 |
| Spark | 3,624,287,797,248 | 221,961,461,965 |

공간 예약/미래 보장은 아니다. 다음 큰 효과 직전에 다시 읽는다. 실행 시간30초 시작 창/60초 제한을 바꾸지 않았다.
완료 layout/root/키/CNI 작성은 재발행하지 않는다. partial/응답 유실 시 원래 경로/pin/intent를 읽고 보존하며 임의 삭제/재생성/기존 경로 채택은 하지 않는다.
원래 daemon이 아직 없으므로 진단용 기동·종료로 첫 수명을 소비하지 않는다. 다음 실제 frame이 원래 creator/Go child/FD를 유지해야 한다.

## 실제 시험·실패·보존

관련9전체파일 **258수집/258실행/258통과**, 별도 새931/6bf offline 설치 환경도 **258수집/258실행/258통과**다.
같은4,627 파일 SHA·실패/오류/skip0·잔여TMP PostgreSQL pidfile0이다. 소스와 설치 결과를 합산하지 않는다.
layout/native-root/키/CNI의 변조·경쟁·partial·응답 유실·재시작 거절,
원래 installer/bootstrap/driver/serving/TLS 순서를 포함한다. kernel pidfd/SCM 시험은 정상 uid1000 자기 자식/새/tmp만 사용했다.
이번 전체 수집/전수·Go 회귀는0이다. 직전 전체33,295 collect-only·관련/설치 각2,731·Go334/137은 별도 이력이다.

설치 CLI11회도10성공·일반사용자의 운영자 호출1예상 Forbidden이었다.
같은 Draft1/Ready5/정책2/profile generation2·quota/Credit·옛 이력이 유지됐고 자기 제품 JWT2파일만 정리했다.
verifier의 `Path` import 누락과 release FIRST에 session_id가 있다고 잘못 가정한 로컬 wrapper 실패2회는 원격 intent/호출 전에 발생했다.
원래 명시적 operating_session_id로 연결했으며 새 session 생성·성공한 파일 준비 재발행0이다. 직접조회 첫 실패와 관리 proxy의 부적합 결과도 함께 보존한다.

private 원문은 `.local/regression-evidence/operating-first-runtime-inputs-20261031/`에 있다.
audit187 SHA는 `b4660ef451236d71d79d0863534e4c459f981dd71b5c63c6048cb5716775f499`다.
직전 audit111/188의 모든 참조 SHA·SQL001..066·uv.lock·원본11·동결45를 재검증했다. 보존35DB 접근0이다.
기존 중앙 usage/release·원장·Credit·CAS/멱등성/불변 이력/원자 회계 경로를 변경하거나 새 회계기를 만들지 않았다.

## 다음 필수 P1-O3/R2 → P2/P3

1. 새6bf의 실제 독립 환경·원래 source 선언/운영 session·준비 layout/key/CNI/native-root pin을 완전 operating-v4 template에 연결한다.
   실제 executor TLS 자격과 effect-time 자기 권한·현재 source/정책·NRI·공간을 재검사한다. 가짜 Group/Pod/FD를 넣지 않는다.
2. 실제 LWS admission/member와 같은 원래 installer/Go child/FD를 유지해 native active/전체 startup·30초/60초와 실패 원복을 검증한다.
   완료 설치/캐시/파일 준비·닫힌 image-only probe를 반복/채택하지 않는다.
3. 같은 실제 GPU/LWS/TLS·raw/archive/headACK/current·유실/재전송/재시작 → 독립 심사·기존 원자 usage/release/원장/Credit·정산 후 claim·지원 다중노드를 수용한다.
   이어 동일 P2 offline 설치/실제 사용자 여정·P3 운영/복구/RC/최종 고정 전수를 닫는다.

API404/Pod 종료/누락/합성 fixture/이번 파일·리뷰를 physical return/fence/적격 정산으로 해석하지 않는다.
`physical_backing_verified=false`·첫 배포판 미완료다.
