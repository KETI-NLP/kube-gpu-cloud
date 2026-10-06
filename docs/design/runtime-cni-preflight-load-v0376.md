# v0.376 진단 — 실제 CNI 진입 확인·독립 병렬 재현

2026-10-06 KST, 제품 기준 `114d643`/v0.375, DB schema062.
이 증분은 제품/TEST/native/SQL/lock 변경 없이 실제 환경의 읽기 전용 확인과 기존 로컬
회귀의 동시 실행을 수행한다. [검증 자료](../evidence/runtime-cni-preflight-load-v0376-2026-10-06.json).
중앙 usage/release·원장·Credit·현재 권한/CAS/멱등·불변 이력은 변경하지 않는다.

## 실제 환경 확인과 미실행 경계

같은 subject/cluster/두 node UID·boot/namespace·기존 RO host-root helper를 전후 확인했다.
기존 설치 manifest44/root pin·새 probe 경로 부재를 확인하고 고정 임시 Pod의 server dry-run은
통과했다. 실제 설치 Python3.12.3은 `os.pidfd_open`과 libc `pidfd_open`을 모두 제공한다.
존재하지 않는 호환성 문제를 가정해 기동기나 held-child 계약을 변경하지 않는다.
이 조회는 host 파일 쓰기·namespace 전환·네트워크 설정·native task·GPU·DB DML이 아니다.

요청 Pod는 같은 system namespace/workstation1의 `runtime-cni-access-v0376` 한 개다.
hostPID/Pod-only AppArmor Unconfined/RO host root/기존 RW platform-parent와 Pod-private
emptyDir256Mi, root/NNP1/drop ALL/RuntimeDefault seccomp/token off/600초 기한이다.
capability는 SYS_CHROOT/SYS_PTRACE/SYS_ADMIN/SETPCAP/NET_ADMIN/NET_RAW6개만이다.
parent E/P/B는0x2c3100, daemon은 제품의 rootful-cni-v1 E/P/B0x203000/I/A0/NNP1을 사용한다.
SETPCAP은 bounding 축소에만 쓰고 daemon에 남기지 않는다. hostNetwork는 사용하지 않는다.

계획된 효과는 private emptyDir의 승인 Go/config/log와 같은 creator의 Version/own stop,
별도 새 자식 net namespace에서 설치된 loopback CNI 실행뿐이다. host route/firewall/veth/
지속 설치 교체·GPU·RBAC·Secret·DB·Unknown 변경은 계획하지 않았다. 일반 Pod 생성에 따른
Kubernetes 자체 CNI 효과까지 없다고 주장하지 않는다. 이는 actual RunPodSandbox·native/OS/
사용자 LWS/물리 반환/fence·회계 수용이 아니다. 현재 exact-wheel 메모리 모듈 전달 계획이며
지속 설치를 검증한 것으로 기록하지 않는다. 실행 후 own 로그/원문은 정리 전에 수집해야 한다.

그러나 자동 권한 검토는 추가 NET_ADMIN/NET_RAW와 실제 Pod 생성 범위의 명시 승인이 부족하다고
판단하여 **CreateProcess 전에 거절**했다. 기존 host 조합 승인을 철회된 것으로 보지 않되,
거절을 우회하거나 기존 privileged helper로 CNI를 실행하지 않는다. 추가 범위를 설명하는
질문을 보냈으며 응답 없는 preselected 선택을 승인으로 해석하지 않는다.
실제 Pod create0/Go·CNI trial0이다. 이후 읽기 전용 API에서 요청 이름 부재를 확인했다.
부재/404는 물리 반환/fence·Unknown/예산 해제 근거가 아니다. 생성 UID가 없으므로 삭제도0이다.

중앙 집계의 마지막 별도 실제 조회는 v0.375의11:35:49 UTC 적격 LWS0/Unknown 예약·Credit1/
usage·ledger0다. 이번 Python/Pod 조회로 중앙 집계 시각을 갱신하지 않는다.

## 독립 로컬 병렬 재현

고정 source1,209에서 sandbox launch29·daemon supply31·control diagnostic14, 합계74를
각 독립 새 /tmp fixture/별도 Popen으로 동시 실행했다. 기존 세 TEST 파일을 수정하지 않았다.
원래 세 Popen 모두 terminal이며196.034초/전체 exit1이다. **74 수집/실행·73 통과·1 실패**,
오류/skip0다. launch29/29·diagnostic14/14·supply30/31이다. 지연5.2초 supply 사례는
Publish 성공 뒤 `supply-finish`가 rejected true여서177행에서 실패했다. 이 실패를 최초 전수의
Publish 거절과 동일한 원인으로 단정하지 않는다. 진행 로그·통과
부분집합·이전 v0.375의346/346을 이번 전체 성공으로 합산하지 않는다.
실제 Go/kernel/원래 held handle/journal과 합성 중앙/Pod/OS 입력이 결합된 로컬 시험이며
actual CNI/CPU/GPU/LWS/정산·P2/P3·RC 수용이 아니다. 같은 실패 사례의 새 단독 trace 진단은
**1 수집/실행/통과**·38.12초/exit0이었다. exception 값/locals/payload 없이 static source 위치/
클래스명/operation 시간만 기록했다. 첫 Begin1.943초/Publish3.664초/Finish0.252초이며,
단독 통과로 병렬 실패를 덮지 않는다. trace 계측은 TEST뿐이며 제품에 적용하지 않았다.
최초 전수 Publish 실패 원인이 확정되기
전에는 이번 결과만으로 해결을 선언하거나 제품 권한·current/timeout을 완화하지 않는다.

SQL001..062/uv.lock63·baseline SQL53·원본11·동결45·native62·역사 receipt/SQLite를
재확인했다. 보존35DB start/migrate0이며 새 offline 설치·전체 수집/전수 RC는 이번 실행하지 않는다.
이전 동일 제품의 전체396파일9,780 수집과 offline 검증은 v0.375 이력이다.

## 다음 필수 작업

**P1-O3**: 병렬 실패의 원래 terminal/stack/held process를 보존해 원인을 확정하고 관련 실패/
경쟁/재시작 시험으로 최소 보정한다. 추가 NET/임시 Pod 범위 승인 뒤 현재 UID/boot/입력/계획을
재확인해 실제 제한 CNI 기술 시험을 수행한다. source/Owned/현재 중앙 복구와 실제 admission은
별도 조건이며 Version·권한·CNI 성공으로 대체하지 않는다. 원래 적격 source 아래 same LWS의
actual full CPU/실패·복구·GPU 독립 allocation/fence·비영 중앙 정산/멀티노드 → 동일 offline
P2 공식 사용자 여정 → actual P3 복구/RPO/RTO·고정 RC 순서다.
Unknown 강제 해제/새 tenant·namespace·DB로 우회·선택 기능 추가 없음·첫 배포판 미완료다.
