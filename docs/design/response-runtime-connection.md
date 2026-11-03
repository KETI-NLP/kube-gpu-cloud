# 응답 보정946의 FIRST·source9·중앙 실제 연결

2026-11-03 · 기반 `74567aa7` · v0.829 후속 / schema067.
[직전 비활성 설치](response-runtime-deployment.md) · [검증 기록](../evidence/response-runtime-connection-2026-11-03.json).

## 이번 완료

개발 전용 클러스터의 기존 승인 범위를 적용했다. 새 클러스터나 상향 kubeconfig,
routine 승인 재요청 없이 이전에 설치한 보정946(`180021bb6977`)을 실제 연결했다.
제품·공개 script·TEST 2,407파일은 완료한 전체 회귀의 bytes와 같고 새 제품 변경은 없다.

| 대상 | 실제 수용 | 수용하지 않은 것 |
| --- | --- | --- |
| workstation1·Spark의 새 prefix | FIRST 2개, 각 layout29·seed2·CNI6·tools8·45자료/946파일 독립 대조 | daemon·BPF·GPU 실행·물리 반환 |
| 기존 source 네 ID | 현재 세대 CAS 8→9·공식 material CLI16 exit0·독립 current4·이전 자격401×4 | 과거 원문 복원·누락 사용량/반환 증명 |
| 기존 중앙 설치 | 같은 946 image의 TLS 반입·CPU smoke·원래 Secret1/Deployment4 CAS·Ready3/사용자 worker0 | 실제 GPU/LWS·비영 정산·RC |

새 prefix는 `/var/lib/gpu-platform/runtime-pilot-180021bb6977388e447e73e8c3062320`다.
FIRST/source 준비 Pod는 hostPID 없이 SYS_CHROOT만 사용하고, 정확한 새 prefix만 RW로
마운트했다. 원래 설치 때 허용된 hostPID/SYS_PTRACE/SYS_ADMIN을 추가로 사용하지 않았다.
원래 seed는 노드에만 보관하고 CNI 자격은 복사·반출하지 않았다. CNI 바이너리 실행0이다.
이 두 단계의 임시 Pod/NetworkPolicy 8UID를 조건부 정리했다.

source 개인키·token은 같은 노드의 새 전용 경로에만 생성·보존했다. OIDC 서명키는 개발
호스트에 남고, 단기 운영자 자격만 승인된 격리 job/API에 전달 후 자기 임시 파일을 정리했다.
기존 source821파일과 새82파일을 독립 대조했다. 새 source의 session/retained/ACK는0이며
빈 원문함·등록 성공을 allocation/fence/회계 권위로 해석하지 않는다.

## 중앙 공급·검증

검증된 기존7 wheel/31의존·고정 base를 재사용해 network=none/pull=false로 새 이미지를
만들었다. 기존 image tag140개와 base14 layer prefix는 보존했다. 공식 검증은 runtime54
import·CLI27·복구 help3·pip check·946 payload 일치다. wheel 재빌드/다운로드0이다.
공개 압축 image 124,809,430바이트를 기존 TLS18766 경로로 workstation1에 반입하고
ref/content·정확한 image/exit0/restart0의 no-hostPath CPU smoke를 확인했다.
이 반입/CPU 시험의 임시5UID도 원래 lifecycle journal로 정리했다.

기존 Secret1·Deployment4의 원래 UID와 현재 RV, 권한·기존 image를 검사해 CAS5건만
적용했다. 멱등 replay는 추가 replace0이다. Secret의 비-release 자료와 DB 역할 분리,
사용자 worker replicas0은 유지했다. 새 API는 `gpu-platform-api-764b59bf46-bg2hz`
(UID `18ba4b8a-e487-44be-9378-3afd8c0ea64e`)다.

독립 readback에서 Ready3/중지1·공식 GET4 exit0·source9 current/이전401×4를 확인했다.
같은 API 역할 `gp_api`의 verify-full TLS/READ ONLY로 source 네 body 불변·active command0을
대조했다. 원래 DB UID Ready·PVC2 UID Bound·system Pod/quota0·노드/boot/helper/가드와
gateway 중지 상태를 보존했다. DB migration/역할·RBAC/호스트 서비스·driver/reset/reboot 변경0이다.
허용된 host 쓰기는 새 prefix 준비/자격과 새 containerd image 반입이며, 이를 host 쓰기0이라고
표시하지 않는다. 기존 prefix·원본/동결 자료와 보존35DB/SQL001..067/uv.lock은 보존했다.

## 실패·시험 수치와 한계

이번 새 pytest는 **수집0/실행0/통과0**이다. 같은 제품 bytes의 기존 고정 전체
**35,052수집/35,052실행/35,052통과**를 참조했으며 이전 통과를 새 수치에 더하지 않았다.
FIRST122/material333은 그 전체의 ID 포함 대조일 뿐 별도 재실행이 아니다.
최종 비공개 운영 어댑터23파일 Ruff를 통과했다. 제품/TEST 불변이라 새 mypy 통과를 주장하지 않는다.

운영 어댑터의 읽기 결과 필드 오류, 개발용 검증기의 packaging import, 보관 helper 경로와
재개 helper import 경로 오류를 보존했다. 이미 만든 image는 재빌드하지 않고 같은 ID의 검증만
재개했고, 중앙 CAS/replay/독립 Deployment 확인도 반복하지 않고 미실행 GET 검증만 재개했다.
이 실패를 제품 시험 실패나 통과로 합산하지 않았다. 감사 초안의 넓은 host 효과0 표현은
검토본에서 정확한 host 쓰기 범위로 정정하고 초안도 남겼다.

## 미완료와 다음 티켓

기존 실행은 여전히 ExecutionUnknown/예약 활성·보류180 microcredits/청구0·GPU예약2다.
원래92개 파일 SHA를 보존했다. 개발 전용이라는 사실은 작업 승인 범위에 반영하지만,
노드 재기동 추측·API404·Pod 부재·새 source를 원래 종료/사용량 증명으로 바꾸지는 않는다.

다음은 **P1-O3/R2의 원래 실행 정리·독립 제어/적격 반환과 재부팅·관측 유실 복구 수용**이다.
현재 보정본으로 기존 복구가 실제 원래 실행에 적용되는지 실행 이력과 대조·검증하고,
부적용 조건은 필수 운영 복구의 구현/계약 결손으로 구체화한다. 원래 없는 과거 자료를
합성하거나 SQL/timeout/별칭으로 Unknown을 풀거나 중복 회계기를 만들지 않는다.
완료한 설치/FIRST/source 회전/중앙 공급·DB 이행·전수를 다시 다음 티켓으로 반복하지 않는다.

이어서 정상 권한/quota/예산의 현재 사용자 GPU-LWS·관측 유실/재전송/재시작·기존 중앙
비영 원자 정산·지원 다중노드 → 같은 설치의 P2 API/CLI/worker 여정 → P3 복구/운영/RC다.
이번 CPU/source/배포 성공을 이 실제 수용이나 첫 배포판 완료로 승격하지 않는다.
