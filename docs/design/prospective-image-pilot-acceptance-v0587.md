# v0.587 — 같은 설치의 준비된 image 공급·공식 CAS 수용

기준 `fa370ab` / schema062. [v586 공급물](prospective-host-source-acceptance-v0586.md)을 재빌드하지 않고 같은 `gpu-platform-pilot-release-v0580` / Ready13에 공급했다. [검증](../evidence/prospective-image-pilot-acceptance-v0587-2026-10-12.json)은 LOCAL 시험과 REAL TLS/import/CPU/rollout/current를 분리한다. 첫 배포판·GPU 수용 완료를 선언하지 않는다.

## 구현과 실제 영향

공식 `update_release_pilot_runtime`의 닫힌 검토 버전 집합에 **v0.586만** 추가했다. 기존 current subject/UID/boot/권한 재검사·모든 대상의 사전 검사·CAS·응답 유실 후 재시작·이미 desired인 상태의 멱등 경로·불변 receipt를 재사용한다. 임의 버전 허용이나 새 회계/SQL/권위를 만들지 않았다.

신규10 TEST case는 v586의 응답 유실/재시작1, non-release·archive 보존2, 마지막 대상 drift1, 쓰기 사이 subject/boot/namespace drift3, 인접·변형 버전 거절3이다. 기존 인증서 거절 시험4에는 안정적인 case ID만 부여했다. RSA key/serial 생성, IP/CA/수명 조건과 기존 거절은 변경하지 않았다.

Rancher subject `user-25cp2`·cluster/node/helper/namespace UID·현재 SSAR·scope·제품4/Secret/PVC/DB Pod를 사전 확인했다. 이미 승인된 `10.1.92.1:18766` TLS endpoint·client `10.1.92.11/32`·격리 system/trial namespace·임시 import 객체와 CPU smoke·원래 UID 정리·같은 설치 image-only 변경 범위다. 자격은 private `/tmp` 및 원래 격리 Secret에만 전달하고 비밀 bytes를 출력/커밋하지 않았다. 같은 승인 재질의0이다.

기존 source25ea357의 tag `gpu-platform-pilot-runtime:local-v0586`, config ID `sha256:a850336b0e526adfa06bdc1dc3538a9dafe83644290d60a0cd90f8249f03fe72`를 사용했다. config ID를 registry digest로 표시하지 않는다. gzip130,493,516 bytes·SHA `253c0bbfa4296190d04a785e5d54a0168c6d58f33295ae895fbcfe0085e848cb`의 단일 전송과 durable ACK·원래 server terminal0/18766 listener 부재를 확인했다. 이미지 재빌드·host 재설치·source ID/epoch/key 회전은 없다.

공식 import journal의 ConfigMap/Secret/NetworkPolicy/Pod4개에 server dry-run→actual Create→원래 Pod terminal0→node ref/content verifier를 적용했다. 원래 import Pod UID는 `231b5835-03c8-49ab-a84b-7f9a067d10cd`, imported manifest는 `sha256:3cb24ebc53b4c64eec273a143f431ecf62f735b5793c92458f69a6880cca08f3`다. 이는 이미지 content 증거이며 GPU 반환 권위가 아니다.

실제 no-hostPath·GPU0 CPU smoke의 terminal·고정 출력·image ID를 수용했다. import4 및 smoke Pod1을 원래 UID로 정리하고 실제 API 부재/cleanup receipt를 확정했다. node image ref/content는 보존했다. 첫 cleanup receipt는 아직 모든 부재가 journal에 기록되지 않아 거절됐다. 원래 cursor에서 Secret/ConfigMap 정리를 이어갔고 완료 뒤 추가 DeleteNext는 거절됐다. 재생성/재전송/reimport·Unknown 해제는 없다.

같은 Secret와 Deployment4에 공식 image/release-only dry-run→CAS→Ready4를 수행했다. **실제 제품은 이제 imagev0.586 / package source25ea357**이며 개발 기록 v587과 구분한다. 기존 Deployment/Secret/PVC/DB Pod UID 및 비-release 설정·TLS·DB 역할·archive/catalog·worker 자격은 보존하고 제품 Pod4는 정상 교체했다. 공식 rerun과 그 뒤 독립 조회에서 새 Pod UID4가 그대로이고 restart0/Ready4였다.

installed gpuctl/TLS는 scope Ready13을 재확인했다. native DB TLS READ ONLY는 allocation2/release6 모두 revision2, observation source/session/batch/archive·native session/fact·group/usage/settlement/ledger0을 확인했다. 원래 AMD/ARM helper는 같은 a762 source8 current·옛/새 source 파일 SHA를 정리·rollout 뒤와 멱등 rerun 뒤에 독립 재확인했다. 새 source/권위/observer/GPU 실행0이다. 기존 두 pilot과 Unknown hold180/CreditExposureUncertain은 유지됐다.

## 시험·보존·미완료

최종 고정 source의 관련9파일 **364 수집/실행/통과**·신규10·JUnit31.593초·failure/error/skip0·경고2·collection/JUnit literal ID exact다. 전체584파일 **16,885 수집만/전수 실행0**이다. 설계 링크/OpenAPI/CRI descriptor/ruff/format/diff6 검사도 통과했다. 예비102·기존 무작위 인증서 ID를 포함한 이전364 통과는 합산하지 않는다. 처음 literal 대조 실패는 시험 실패가 아니라 기존 import-time TEST parameter ID 차이였다. 고정 case 이름 뒤 최종 실행과 수집을 다시 대조했다.

시험은 새 `/tmp` fixture를 사용했고 보존35DB 접촉·local PG 잔존0이다. 제품 package/native 변경0·기존 source1541 중 운영 script/TEST3만 변경·SQL001..062/uv.lock(63파일)·원본11/frozen45/native70·서명 이력·직전55증거/private10,937 참조를 보존했다. 실제 설치 DB에는 READ ONLY만 수행했고 migrate/수동 SQL/예산 해제0이다.

다음 P1-O1/O2/O3는 **같은 설치/Ready13/현재 image586/source25ea/a762/native source8 revision2**를 재사용한다. ARM NRI observer image와 현재 stage/runtime의 coherent offline 공급→예약 전 original live custody→같은 설치 공식 Draft/placement/admission·actual Submitted/scheduled member→prospective observer/publisher Ready→first Create/Start/GPU·actual 원문/headACK/응답 유실·재전송·재시작/current→독립 allocation/fence/적격 반환·기존 비영 정산·다중 노드 순서다. 같은 P2 사용자·제한 자격·복구와 P3 장애·backup/restore·RC·고정 source 전수 실행은 그 뒤다.

CPU smoke/Pod 부재/등록/합성 fixture/서명/ACK만으로 native 권위·물리 반환·실제 GPU 수용을 추정하지 않는다. 과거 backfill·불필요한 source 회전·이미 공급한 AMD image/root 재빌드·새 설치/scope 반복·선택 기능 확대 없이 진행한다. **첫 배포판은 미완료다.**
