# 동일933 설치본의 두 노드 파일 준비 완료

2026-10-31 · 기준 `2b0b027d` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-final-pair-install-actual-2026-10-31.json) · [현재 상태](status.md).

## 실제로 완료한 범위

직전 Spark의933/ceaac 설치와 FIRST 파일 증거를 보존하고, 이번에는 workstation1에 같은 공급물을 최초 설치·준비했다.
제품 package/operator/TEST 소스·SQL·lock 변경과 재빌드는 없다. 두 노드의 파일 준비가 맞춰졌다는 뜻이며 실제 native/GPU/LWS/TLS/정산 수용은 아니다.
기존 cluster/node/helper UID·boot·pilot API/worker/gateway·quota를 전후 확인했다. 보존35DB 시작/migrate·RBAC/서비스/driver/reset·source/key epoch·Unknown/Credit/slot 변경0이다.

## 필요한 공간만 정리

workstation1의 첫 새 측정은 available29,655,646,208B, active+새 설치+5% floor+512MiB+operator128MiB 계획30,199,079,245B로543,433,037B 부족했다.
기준을 낮추지 않고 정확한 자기 코드 사본 두 개와 재생성 가능한 uv 다운로드 캐시 한 곳만 정리했다.

| 정리 대상 | 허용한 범위 | 보존/현재성 확인 |
| --- | --- | --- |
| runtime-pilot-41b8353f65ed000dc1aaf2169417b9e3 | 미사용 host 코드 사본 | 원본 capsule/동일 manifest·빈 state/keys·현재 process/설정 소비자 참조0 |
| runtime-pilot-bd4e70b77a63112cbad41de97dcda2ec | 미사용 host 코드 사본 | 위와 같은 검사를 각 효과 직전에 재확인 |
| runtime-pilot/uv-cache | 재생성 다운로드 캐시 하나 | 원래 pin·내부 symlink 폐쇄·nlink1·설치 파일 비중첩·원래 artifact SHA |

두 사본의 원본 capsule/delivery는 개발 호스트 backup의 `.local/release-operating-offline-41b8353f65ed/`, `.local/release-pre-reserve-images-bd4e70b77a63/`에 그대로 보존했다.
복구 가능한 원본 bytes를 대조했지만 이번 old-prefix 복원 실행시험은0이다. 첫 배포판의 P3 복구 수용으로 표시하지 않는다.
41b의 중앙 container image나 그 API/worker를 삭제한 것이 아니다. K8s Pod/Deployment/DaemonSet/StatefulSet/Job/CronJob/ReplicaSet/PV의 정확한 대상/하위 hostPath 참조0과 현재 host 프로세스 참조0을 확인했다.
parent mount의 존재를 구체적인 파일 소비자로 동일시하지 않되, root-private 후보의 원래 manifest·전체 artifact/payload·device/owner/type/nlink·빈 tmp를 효과 시 재검사했다.

원래 inode를 FD로 보유하고 flock·mount 하위 경로 부재를 확인한 뒤 `renameat2(NOREPLACE)`와 fd-relative symlink-safe 정리를 사용했다.
정리한 regular 파일은6,972개, symlink는8개다. 두 사본과 캐시의 계획 regular 할당 크기는574,771,200B이며 실제 free 변화와 구분한다.
uv는 같은 원래 manifest의 SHA 고정 binary를 sealed FD로 실행한 `--offline --cache-dir <exact> cache clean`이다. 전체 이미지/레이어 GC나 prefix 일괄 삭제가 아니다.
원래 이미지/완료 cache/OCI archive·wheelhouse·키/journal·관측 원문·DB는 정리하지 않았다.

정리 후 재검사 available30,233,739,264B가 같은 계획30,199,079,245B에 들어갔다. 이는 그 시점의 계획 검사이며 예약이나 미래 GPU admission 보장은 아니다.
설치 후에는 실제 작성한 FIRST8파일/디렉터리 비용만 기존 operator allowance에서 차감했다. 5% floor와512MiB·나머지 allowance는 유지한다.

## 새 설치와 첫 파일 준비

새 경로는 보존 delivery의 manifest-derived32자리 prefix를 사용했다. 원래 exclusive installer를 한 번 실행해 exit0·stderr0·CLI27·933payload를 받았다. 직전 Spark의33자리 wrapper 오류나 불명확 응답을 재실행하지 않았다.
별도 검증에서 새 root pin/manifest SHA와45입력의 SHA/bytes/mode/owner/nlink,933 제품 파일, 남은 기존34 manifest를 확인했다.
파일 inode는 정리 후 재사용될 수 있다. 이번 새 prefix도 옛 bd4 inode 숫자가 재사용됐으므로 path+새 manifest/bytes를 함께 확인했다. 숫자 pin만으로 옛 owner/FD/권한을 이어받지 않는다.

같은 새 prefix에 공식 layout29·빈 native root1·journal seed2·CNI6을 최초 준비했다.
별도 helper에서45입력·새8파일·원래 source 이력83파일·CNI credential 미복사/불변·현재 caller/PID1/kubelet/RuntimeClass metadata를 확인했다.
설치/유지보수 Pod는 host root RO/platform-parent RW, FIRST Pod는 정확한 새 prefix만 RW였다. 둘 다 SYS_CHROOT1cap·hostPID=false·SA token 없음/deny-all·기존 namespace/quota를 사용했다. 자기 임시4UID를 조건부 정리했다.
단발 설치의 kubectl 관측 request timeout만0으로 두고 원래 installer500초/외부540초는 유지했다. 실제 GPU/원래 startup의30초/60초를 완화하지 않았다.
첫 Go daemon/native/GPU 실행 시도는 아직 소비하지 않았으며, 읽고 닫은 조회 FD는 native lifetime custody가 아니다.

## 시험과 보존

이번 제품 pytest/전체 수집·전수/standalone Go 시험은0이다. 같은 코드의 직전 소스913/별도 설치913·전체33,497 collect-only는 이력이며 이번 수에 합산하지 않는다.
이번 local 파일동작 fixture5개를 실행해5개 통과했다. 원래 inode rename 보존·기존 목적지 거절·nested symlink 대상 보존·top symlink 거절·sibling 보존을 검증했으며 실제 GPU/권위 양성이 아니다.
처음 fixture runner는 stage import 경로 누락으로 fixture/클러스터 효과 전에 실패했고, 경로만 명시해 보정했다. 실패를 최종 통과에 숨기지 않는다.
SQL001..066·uv.lock·원본11·동결45·제품933 SHA `ceaac8780d3a9c93520617076f2ebb5e4a2fad3537e750c4b8313c7ed869d7a9`·직전615 전체참조를 유지했다.
원래 기록은 `.local/regression-evidence/operating-final-pair-install-20261031/`에 보존한다. 민감 원문/자격은 출력·커밋하지 않았다.
audit781참조 SHA는 `178110a960b0efce5419e9114987b7f967ffb3a8168bb5a46be020327d17facf`다. 직전615 전체참조도 같은 hash로 유지했다.

## 다음 필수 작업

이제 같은933의 설치와 FIRST 파일 준비를 무조건 반복하지 않는다. P1-O3/R2의 완전 actual template에 독립 compute·actual member LWS/TLS·Pod recipe·같은 image_store 설정을 연결한다.
현재 제한 실행 자격/source/pin/공간을 재검사한 뒤 같은 원래 installer/Go child/live FD를 유지해 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/지원 다중노드를 수용한다.
그 뒤 같은 P2 설치/공식 사용자 여정 → P3 배포/장애/복구/RC·최종 고정 전수다. 새 회계기·가짜 Group/FD·Unknown SQL 해제·지원 범위 확대로 우회하지 않는다.
정리한 파일의 부재·빈 root·fixture·CLI 성공·ACK는 물리 반환/fence/재실행 차단 권위가 아니다. `physical_backing_verified=false`, 첫 배포판 미완료다.
