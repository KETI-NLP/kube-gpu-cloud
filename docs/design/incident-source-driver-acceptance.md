# 양 GPU의 source 서명 driver 기록과 중앙 보존

2026-11-04 · 제품 `a5fa1cee` · v0.829 후속 / schema067 유지.
[입력 읽기 계약](incident-driver-source-read.md) · [검증](../evidence/incident-source-driver-acceptance-2026-11-04.json).

TITAN RTX와 GB10에서 공식 설치본의 실제 source-only driver 검증을 수행하고, 두 서명 journal을
기존 중앙 경로로 보존했다. 이는 별도 CUDA 진단만 했던 직전 단계와 다르다.
다만 독립 최종 심사·native fence·사고 회계와 정상 사용자 GPU 실행·비영 정산은 아직 미완료다.

## 공급과 설치본 시험

7개 wheel·고정 의존성31개를 offline 빌드하고 968개 설치 파일을 소스와 대조했다.
설치본 관련12전체파일은 **375수집/실행/통과**, 실패/오류/skip/중복0이며 개발 제품 source bridge가 없다.
직전 소스375와 정확히 같은 ID다. 이를 신규750통과로 합산하지 않는다. 공급 단계 신규ID는0이다.
전체35,495는 직전 수집만이며 이번 전수 수집/실행/통과0이다.

같은 캐시 기반·network=none 이미지의 원래14 layer prefix와 이전142 tag를 보존했다.
승인된 TLS18766로 workstation1에 공개 이미지124,962,633바이트를 전달하고 ref/content·CPU smoke를 검증했다.
기존 Secret의 release 설정과 Deployment4개만 UID/RV CAS로 갱신했다.
Secret의 나머지 자격/TLS/DB 설정은 그대로이며, 3개 Deployment Ready·사용자 실행 worker0을 유지했다.
schema migration·DB/PVC·guard/RBAC·source 변경은 없다.

양 아키텍처의 whole-payload-bound native 실행기를 offline 재빌드하고 V6 각45자료를 대조했다.
승인된 동일 hostPID/caps/read-only host root·RW platform-parent 설치기로 다음 새 비활성 경로에 설치했다.

`/var/lib/gpu-platform/runtime-pilot-e23adc1b375508e28d76387095e1f2928`

기존967 설치·이전 source9와 현재 source10의 파일201개를 독립 hash 대조했다.
source/key를 회전하거나 producer/daemon을 시작하지 않았고, 새 native runtime을 사용자 실행 권한으로 삼지 않았다.

예비 오류는 최종 결과와 분리했다. wheel 명령 완료 뒤 부모 import 경로 오류는 기존 설치 파일을 독립 대조해
재빌드 없이 복구했다. 이전 pair는 전체 제품 hash가 달라 패키징에서 거절돼, 조건을 완화하지 않고 새 pair로 빌드했다.
중앙 읽기 wrapper의 변수명 오류는 CLI 실행 전 발생했고, 수정 뒤 읽기만 다시 확인했다.
이 오류들을 제품 시험 실패나 실제 GPU 성공으로 바꿔 세지 않는다.

## 실제 원래 노드에서의 수집

새 설치본의 공식 `plan/run --source-read/status`를 기존 GPU operator helper에서 실행했다.
관리자 자격은 원래 API 안에서 위임/보존에만 썼다. 노드는 기존 영속 source10 자격/키를 제자리에서 읽었고
현재 TLS/CA·원래 node/device·같은 After/boot·현재 계획과 source 세대를 효과 전후 재검사했다.
자격/키·개인 DB 내용을 전달하거나 TEST transport/host/CUDA를 주입하지 않았다.

| 실제 노드 | GPU / libcuda | 서명 journal |
| --- | --- | --- |
| workstation1 | TITAN RTX / 610.43.02 | sequence2, Dispatch→Completed |
| spark-6bd6 | GB10 / 580.178.04 | sequence2, Dispatch→Completed |

각 노드의 자기 context에서 4KiB 할당·패턴 쓰기·동기화·복사 대조·해제·context 정리를 수행했다.
`cuCtxCreate_v2`, `cuMemAlloc_v2`, `cuMemsetD8_v2`, `cuCtxSynchronize`, `cuMemcpyDtoH_v2`,
`cuMemFree_v2`, `cuCtxDestroy_v2`의 status가 모두0이다. GPU reset·reboot·driver 변경은 하지 않았다.
원래967 경로의 실패 Dispatch1은 read-only SQLite로 그대로 대조했고, 삭제/초기화/재실행하지 않았다.

두 journal을 기존 `incident-driver-retain`으로 보존했다. 원래 요청의 같은 멱등키 재생은 같은 영수증을 반환했다.
영수증 `26331342-32ce-4411-a6b5-ca6501a0db7d`의 상태는 `DriverProbeRetained`이고,
현재 조회의 `probe_current`, `source_handover_ready`, `source_and_driver_cut_ready`는 true다.
`current_native_fence_verified`와 모든 실행/물리 반환/회계 해제 권한 flag는 계속 false다.

## 보존과 다음 필수 작업

이번 임시 import/CPU smoke/설치 오브젝트9개를 원래 UID/RV 조건으로 정리했고 자기 quota·system Pod는0이다.
DB5 Ready·Longhorn10 healthy/3복제를 확인했다. `gp_api` verify-full TLS의 READ ONLY 대조에서
원래 Unknown·예약2GPU·보류180·slot0·원장/Credit·진행 명령0은 같고 위임2건/driver 보존만 사고 이력에 추가됐다.
SQL001..067·uv.lock·원본11/동결45·원래92와 보존35DB 비기동을 대조했다.
전후4,966 소스 SHA쌍·현재 감사219참조와 직전 실제/로컬 감사도 보존했다.

다음은 **정식 신원 등록과 기여자 분리된 최종 심사·기존 중앙 원자 사고 종결**이다.
현재 관리자1개를 자기 승인이나 임의 SQL로 우회하지 않는다. 최종 사고 처리는 운영 부담을 기존 원장/Credit에
명시하고 hold/quota/slot을 원자 처리해야 하며, 과거 Unknown/Gap을 정상 측정 사용량으로 바꾸면 안 된다.
현재 권한 철회·증거/boot/source 변경·정상 정산과 경쟁·CAS/중복·응답 유실·감사 실패/재시작을 시험해야 한다.

완료 source 회전·Before/reboot·백업·공급/driver 검증은 반복하지 않는다.
그 뒤 실제P1 정상 GPU 비영 정산/다중노드 학습·LWS → 같은 설치P2 API/CLI 사용자 여정 → P3 복원/고정RC를 수용한다.
이 문서의 두 driver probe나 CPU smoke를 그 사용자 실행·정산의 증거로 대신하지 않는다.
