# resolver CFG 보정본의 실제 Spark ARM 비활성 설치 수용

2026-10-24 · 개발v0.829/schema064 · 검증 기준 `9de40ab3ffe8dc102c4f1949eebb70a6b1cffdf6`.
[검증](../evidence/context-cfg-arm-inactive-install-2026-10-24.json) · [현재 상태](status.md).

후속 [중앙image 실제반입·CPU 수용](context-cfg-central-node-import.md)은 완료했다.
이후 [제품4개 CAS·DB149 보존](context-cfg-central-runtime-rollout.md)도 완료했다.
아래 반입/전환 계획은 이 설치 시점의 이력이다.

## 완료 범위와 실제 영향

[준비한 정확 ARM 캡슐](context-cfg-offline-supply.md)을 Spark의 새 content prefix에 공식
설치기로 단회 비활성 설치했다. 기존0fabe6c6를 재설치/채택하지 않았다. 이번 제품/TEST/
SQL/lock 변경·native 재빌드는0이다. 기존 승인과 같은 hostPID·AppArmor Unconfined·
SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·ROhost root·정확 platform-parent RW 조합의 임시
installer Pod1개와 deny-all 정책1개만 사용했다. SA token0/imagePullNever/read-only rootFS·
privileged false·자기 emptyDir이며 RBAC/노드/서비스/driver/reset·장착 권한 확대는0이다.

실제 대상은 spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`,
boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`/driver580.178.04다.
현재 subject/namespace·UID/boot·완료parent eb9bc8be·reader/공용Secret 메모리 비교와
core5/기존 설치·새 경로 부재를 확인했다. 공개 캡슐과 기존 공식 installer만 TLS exec로
O_EXCL/NOFOLLOW0600·크기/SHA/fsync 수집했다. Secret/키/관측 원문은 출력·저장·전송하지 않았다.

## 입력과 실제 설치 검증

새 prefix `/var/lib/gpu-platform/runtime-pilot-209b6e2e78c767b983c755770918c93e`를 보존한다.
payload SHA `209b6e2e78c767b983c755770918c93e602b49292012b2a48b42899b9b9b9bdb`,
ARM V6 138588160byte SHA `8f22444109688e14c7993a7be274eead35d9ba1d55e2d0ac97ed27e04ba5bbbf`,
manifest SHA `b8807dc1371ae5f0cfc6ae5dfdb8f867fc576b3948b1d5ddfc274db73f33566d`다.
공식 installer는 승인 때와 같은 SHA
`e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`다.

실제 ARM wheel-only Python3.12.3에서 CLI27·artifact45+manifest1·전체897 설치 SHA·
소유/모드·핵심15 import/경로·39frame358992byte/이전35·37·false 권위를 수용했다.
설치 모듈이 생성하는 보정 resolver RETURN/ENTRY의299/217명령과 정확 SHA6f239223/
68fd8b42·모든 CFG 명령 도달성을 확인했다. raw bytecode 생성뿐이며 map/load/장착은0이다.
native 버전3개·containerd config dump exit0, 권위FD 없는 frontend는 예상 exit2였다.
daemon/layout/native keys/CNI/source·새 BPF/hook/GPU/DB는 시작하거나 만들지 않았다.

## 소유 UID 정리와 사후 보존

임시 Pod UID `6a19791a-2a87-4b3a-a368-341371d9fcbf`와 정책 UID
`cacc0537-9cd3-4f3a-8a4d-681d17c53989`를 원래UID/nonce·현재 권한과 UID precondition으로
정리했다. Pod 부재 뒤 정책을 삭제했고 두 API 부재를 확인했다. ephemeral 업로드 복사본만
제거됐으며 원본 캡슐/installer는 개발호스트에, 새 영구 prefix·빈 stage는 Spark에 보존했다.
cleanup은 성공한 source/parent 활성화를 요구하지 않고 자기UID 조건으로 분리했다.

기존 RO helper로 재개방한 prefix는 정리 전후 device66306/inode11822858/root0700과
manifest·artifact/전체897 SHA·보정 CFG가 같다. 기존34 manifest와146 parent 항목의
metadata/manifest digest를 전후 보존했다. 이를 옛 모든 payload 바이트의 재해시나 GPU
물리 반환으로 부르지 않는다. core5 UID/spec/generation/Ready·원래 중앙4Pod/실행컨테이너
영수증·parent/Secret 비교도 동일했다. 운영 DB fingerprint·잔액은 조회하지 않았다.
DB/Unknown/Credit/slot 쓰기0이며 workstation2 uncordon/RW3는 완료 이력으로 반복하지 않았다.

## 관련 시험·감사와 다음 개발/시험

같은4206파일 SHA의 **7전체파일296수집/296실행/296통과**·888phase·원래pytest/driver
exit0·JUnit13.683초/경고2다. 공식 입력/설치/content install/startup/release smoke/과거
import와 CFG 회귀이며 실패·변조·부분/재시작 채택 거절을 포함한다. 전체프로젝트전수/
새PG/SQLite·신규TEST/새Ruff/mypy0·이전348/323/260 합산0이다.
실제 외부 명령422개 모두exit0·preflight와12단계 원래driver exit0이며 예상 native exit2를
성공 exit0으로 바꾸지 않는다. 설치/삭제 재시작과 검증 완화0이다.

감사 `/tmp/gp-cfg-arm.nIlDIxQr/audit-result.json` SHA
`76f7c0d63f5fbfe75c3723b28aeb8f616eb8f8b9d48608ed6d13b6082ee4b5d0`/529참조는
원래 source/phase/JUnit/terminal·현재성·정확 캡슐·설치/보정 CFG/정리/사후 증거를 결속한다.
이9de40ab3 일회 guard는 문서 커밋 뒤 재생하지 않는다. SQL001..064/uv.lock/원본11/
동결45·보존35DB·역사Raw/Gap·source365/Unknown/Credit/slot을 보존한다.

**다음 P1-O3/R2 공급:** 새 중앙image9b591ea4의 현재 권한/UID/parent/Secret/역할·영향
대조→공식 노드 반입/CPU→데이터 보존/CAS/Ready/API·worker 수용이다. 기존 중앙4개는
아직3912a4e0이며 이번에 전환하지 않았다. 완료 ARM 설치/비장착 검증/옛 공급은 반복하지 않는다.

같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립
allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU 중앙정산·다중노드→동일P2→
P3 무결성/공동복구/RPO-RTO/최종전수/RC는 계속 필수다. 이 설치/CPU 검증은 source-S1·
물리 권위·GPU 정산 수용이나 후속 장착 승인으로 승격하지 않으며 첫 배포판은 미완료다.
