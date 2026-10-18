# v0.729 — 현재580 inventory 대안의 적격성 대조·고정 전수 착수

2026-10-18 KST. 기준 main/source `f6f698f` / schema062. 제품 image718·설치 package source5bdb283과 [v728 실제 결과](pre-reserve-driver-status-v0728.md)는 보존한다. [새 정적 근거·전수 checkpoint](../evidence/driver-inventory-qualification-v0729-2026-10-18.json). **새 physical backend 구현·실제 GPU 실행·정산 수용은 아니다.**

## 검토한 대안과 판단

공개 NVIDIA580.178.04 archive의 봉인 SHA를 확인하고 관련8개 추출 파일의 bytes를 archive와 대조했다. Spark의 ELF/주소/비밀을 새로 반출하거나 GPU ioctl을 실행하지 않았다.

| 후보 | 확인한 공개 구현/정적 입력 | 판단 |
| --- | --- | --- |
| FB GET_CLIENT_ALLOCATION_INFO `0x20801349` | DEBUG/DEVELOP/NV_VERIF_FEATURES/NV_MODS 조건부 정의. production 전처리에서 함수 없음/네 조건별 있음. 같은 pinned 공개 배포 ELF에서 해당 정의 없음·대조 함수4개 존재. 선택된 Memory 클래스6종 순회 | production/전체 GPU backend로 적격화하지 않음 |
| SYSTEM GET_CLIENT_DATABASE_INFO `0x13d` | active client/resource 합계만 반환. 대상 allocation·세대·완료 신원 없음 | 합계 감소/0으로 반환을 만들지 않음 |
| root/resource free 계수 또는 `nvidia_close` 복귀 | 자원 free는 firmware RPC 상태 검사 뒤에도 객체 destructor로 진행. close는 지연 정리를 예약하고도0을 반환할 수 있으며 cleanup 자체의 실패/지연 분기 존재 | free 균형/복귀0을 전체 정리·firmware 성공으로 채택하지 않음 |

첫 행은 [FB 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/mem_mgr/mem_mgr_ctrl.c)과 [제어 ABI](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/ctrl/ctrl2080/ctrl2080fb.h)를 대조했다. 전처리5회 actual exit0·symbol 확인5개는 **정적 적격성 근거**이지 pytest나 현재 loaded API의 수용이 아니다. 디버그 드라이버 설치·주소/offset 우회·임의 ioctl은 하지 않았다.

집계 [구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/rmapi/client_resource.c)과 active/pending-free 전환, [자원 free](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_client.c), [Linux close](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c), [RM cleanup](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/osapi.c)을 검토했다. 모든 실패가 현재 발생했다는 주장이 아니라, 그 분기를 구분하지 못하는 counter만으로 whole-target proof를 발행할 수 없다는 판정이다. v726 exporter-private/SGT/DMA 복구를 더 넓은 권위로 승격하지 않는다.

RM USER는 여전히 internal/kernel client를 제외한다. unrelated kernel client 부재나 global heap0을 새 조건으로 요구하지도 않는다. 필요한 것은 **해당 실행의 대상·위임/공유·지연/GSP 자원까지 연결되는 완전성과 성공/실패 구분**이다. 이번 후보들을 제외했지만 모든580 대안이 불가능하다고 결론 내린 것은 아니다.

## 이번 변경·보존 범위

새 production/TEST 파일·pytest 사례0이다. ALL3/physical declaration·원래 physical fact·독립 end/fence/전체 host FD-VMA·현재 권한/CAS/S1/raw/archive/headACK·기존 중앙 usage/release/원장/Credit은 불변이다. 부분 목록 fallback·source/key/epoch 회전·bootstrap/예약 재시도0이다.

이번 새 actual cluster/GPU/driver/OS/host 권한/설치/DB 접근0이다. 제품718/Unknown180 보존은 v728의 **역사적 실제 근거**이며 새 current 재검증으로 표시하지 않는다. 보존35DB·SQL001..062/uv.lock·원본11/동결45·과거 raw/native/dump를 보존한다.

## 최신 소스 전체 회귀 — 아직 실행 중

직전 변경 후 수집만 되어 있던 source `f6f698f`/1713개 SHA를 고정하고 **새 전수1회**를 시작했다. 기존681파일8분할/각 파일 순서와 source-proven11개 UUID4 TEST display 대조 규칙을 유지했다. selection/outcome/timeout·생산 fixture 권한은 바꾸지 않았고 원래 setup/call/teardown·JUnit ID를 기록한다. 이전 소스21512/관련442 통과를 가산하지 않는다.

원래 tool session **57080**, private root `/tmp/gp729-qualified-inventory.lKflCfPy/full-actual`이다. collection actual exit0·**681파일21525건**, 추가13건은 v728의 사례다. 이어 원래8worker가 시작됐고 checkpoint에서 coordinator/worker PID·birth·원래 명령의 생존을 확인했다. 봉인 snapshot의 **113 call/113 teardown/113 call passed·관측 실패/오류0**은 부분 진행이며 **전체 최종 통과가 아니다**. 당시 complete-line phase prefix만 별도 봉인했다.

실제 cluster/35DB 자격을 전달하지 않고 로컬 DB 사례는 새 `/tmp` PostgreSQL만 사용한다. TEST GPU/kernel 양성은 실제 pilot authority가 아니다. 원래 source reader가 live인 동안 main HEAD/source/작업 트리를 고정한다. 기록은 같은 source의 별도 `codex/inventory-qualification-v0729` 작업트리에서만 문서 검증·검토·커밋하며 **전수 종료 전 main 통합/후보 승격0**이다. 관측 만료를 종료로 해석하거나 원래 전수를 재시작하지 않는다.

## 다음 개발·시험과 미완료 조건

1. **CI:** 같은57080/8worker 실제 종료·실패 문맥·raw collection/phase/JUnit·source 전후SHA를 감사한다. 최신21525 최종 수용은 대기다. 문서 작업트리는 검토/커밋·clean 확인 후 보존하고 source reader 종료 뒤만 main 통합한다.
2. **P1-O3/R2:** 지원580에서 구체적인 대상/GSP·preexisting/pool/위임/공유/지연 완료 경계를 기존 physical fact/source/journal에 적격화한다. 이번 debug-only·합계·root/close-only를 구현 후보로 재포장하지 않는다. 적격 대안 없이 ALL 검사를 삭제하거나 V6 counter 조합을 새 권위로 만들지 않는다. 지원 경계/외부 확인의 미확정 부분은 남기며 vendor 연락·driver 교체는 이번에 하지 않았다.
3. 같은 실제 사용자GPU/LWS/source/S1/raw/archive/headACK/replay/current·독립 allocation/end/fence/FD-VMA→기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 학습/추론·진척/ETA/중지/drain→동일 설치P2 공식 여정/복구→고정P3 장애/upgrade/민감 backup·restore/외부 source 회수/RPO·RTO/runbook/RC·최종 고정 소스 회귀를 수용한다.

첫 팀 배포판 미완료다. WS1 단독으로 목표를 축소하거나 새 프로젝트/설치로 Unknown180을 우회하지 않는다. 완료한 OS/설치/4hook/owner-loss 반복·선택 기능 추가0이다.
