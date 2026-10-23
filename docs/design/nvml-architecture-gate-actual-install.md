# NVML 적격성 보정의 양 노드 설치·실제 사전 거절

2026-10-23 · 기준 `e7ab2939cc0fd2c8573dd7f1f9d0ba431207e408` · v0.829 후속 · schema064.
[구현 계약/직전406 회귀](nvml-physical-architecture-eligibility.md) ·
[이번 검증](../evidence/nvml-architecture-gate-actual-install-2026-10-23.json) · [현재 상태](status.md).

## 완료한 범위

개발 소스에만 있던 필수 architecture 검사를 정확한 공식 offline 산출물로 양 노드에 공급했다.
기존 [양 노드 V6 설치 승인](runtime-whole-node-install-v0485.md)과 현재 권한·subject/cluster/namespace·
node/helper UID/boot/Ready·완료 parent/Secret/core4를 대조했다. 추가 권한은 만들지 않았다.
새 prefix는 양 노드 각각 `/var/lib/gpu-platform/runtime-pilot-75d7d8144aed3e99268d4a3d0592be25`다.
**비활성 별도 설치**이며 기존 source 바인딩/중앙 image/primary runtime의 자동 전환은 아니다.

| 노드 | capsule SHA256 | manifest SHA256 | 정리 후 prefix device/inode |
| --- | --- | --- | --- |
| workstation1/amd64 | `d672d289cf6b5c149d8efda41aef5298c84924882f5a9704f6a0aff829e0f598` | `d9d4a2a31f266a8be534135111bf3eed527210732ceb7074a97534e8ec359121` | 64512/2401297 |
| spark-6bd6/arm64 | `4032cc5c96e57da383440a56beb4b5572e8f151e2a159d6c89b6f735dd67b8df` | `6372f80b4228c296667f86a028126f2f71f8e677ab84a8155c5f2aa24c8df43a` | 66306/11796482 |

각 원래 설치기는 단회 exit0·제품 wheel7/dependency31·CLI27/payload891을 확인했다.
artifact45/전체 payload SHA·root0700/owner/mode·설치 critical import16을 대조하고,
native3 버전/config dump exit0·authority FD 없는 frontend의 예상 exit2/출력0을 확인했다.
새 candidate의 payload는 직전891과 같은 파일 집합이며 agent/evidence의 runtime_gpu_driver 두 원문만 다르다.
현재 first-driver 스크립트는 package overlay로 넣지 않고 committed source/SHA를 stdin 공개 packet으로 전달했다.
whole frontend/pair를 offline 빌드했고 upstream1409/도구161·lock을 보존했다.
fresh AMD offline venv의 CLI27/import42/help3·pip check도 통과했다. 이 로컬 결과를 ARM 실행으로 가산하지 않았다.

## 실제 실패와 성공을 분리한 검사

양 설치본에서 agent가 참조하는 원래 evidence 함수·설치 모듈 SHA를 확인했다.
순수 guard는 각 노드에서 int9/10 두 입력만 허용하고 6/8/0/11/UINT_MAX/True/None 일곱 입력을 거절했다.
이는 실제 설치 Python에서 수행한 계약 검사이지 GPU 양성 수용은 아니다.

TITAN은 원래 privileged/RO helper의 fresh exec에서 현재610.43.02·고정 library SHA를 확인하고,
committed FIRST `probe`의 실제 architecture6 거절을 수용했다. 자기 예외 traceback의 원래 함수/architecture와
ALL용 array/body/after_architecture 미생성을 대조했고 원래 metadata session shutdown도 exit0이다.
ALL·compute·reset은 호출하지 않았으며 이를 physical/allocation/fence/정산 권위로 사용하지 않는다.
Spark는 알려진 exact R580 ALL3 실패를 반복하지 않았다. 이번 Spark NVML 호출0이다.

최초 추가 검증은 agent가 함수를 직접 export한다고 잘못 가정해 양 노드에서 실패했다.
실제 참조는 `agent.contract.physical_architecture`다. 원래 코드/exit1을 보존하고 검사 경로만 바로잡았다.
이후 Spark 순수 검사는 exit0, AMD의 비privileged 설치 Pod 검사는 architecture 변수를 얻기 전에
ValueError가 났고 검증기의 KeyError가 이를 가렸다. 닫힌 진단이 해당 자기 코드39행을 확인했다.
**그 실패의 원래 NVML operation/status는 수집되지 않아 확정하지 않는다.** 설치 Pod와 privileged helper의
device 접근 문맥 차이는 가능한 설명이지 확정 원인/새 권한 필요의 증거가 아니다.
원래 승인 helper에서 성공한 검사와 초기 실패를 합치거나 실패를 ALL 거절 성공으로 표시하지 않았다.
어느 경우에도 설치 효과나 ALL 질의를 재실행하지 않았다.
저장소 첫 읽기 검증의 잘못된 JSON 필드명도 exit1/GET-only 이력으로 보존하고 `engines` 필드만 바로잡았다.

## 정리·원래 환경 보존

설치 Pod는 기존 hostPID/root/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN·RO host root/RW 정확 parent,
privileged=false/allowPrivilegeEscalation=false/RuntimeDefault·GPU request0·SA token0·cached image Never 범위다.
bounded256Mi emptyDir에 공개 capsule/installer 두 파일만 O_EXCL/length/SHA/fsync로 전달했다.
임시 Pod/deny-network policy 총4개를 원래 UID precondition으로 삭제하고 이름 부재를 확인했다.
이 삭제로 emptyDir 전송 복사본은 제거됐으며 로컬 capsule/installer는 보존되어 재생성 가능하다.
새 영구 prefix와 빈 stage leaf, workstation 기존29개/Spark 기존30개 설치·parent metadata/manifest를 보존했다.
정리 후 같은 inode에서 전체 readback을 다시 수용했다. 기존 제품5개 UID/spec/image/Ready1도 전후 같다.

workstation2는 같은 UID·Ready/unschedulable=false다. 원래 DB/archive 두 volume UID/spec·engine·
replica UID를 대조해 각각 healthy/ScheduledTrue/RW3·서로 다른3노드를 확인했다. uncordon은 직전 완료했으므로
이번 cordon/replica/전역 정책 변경0이다. metadata 건강은 데이터/archive 무결성·복구/RPO-RTO 수용이 아니다.
이번 중앙 Credit 잔액/Unknown 상태의 새 API 조회는0이다. 직전 held180µC/quota2/2는 마지막 확인 이력이며,
새 발행/SQL/Unknown·Credit·slot 변경0이다. 보존35DB 접근/시작/migrate·source365 key/raw 반출0이다.

## 집계와 다음 필수 개발·시험

현재성/설치/읽기/정리의 기록된 cluster 명령은 **875 exit0/3 exit1**이며 하위 작업 terminal은
**30 exit0/3 exit1**이다. 초기 두 pipeline exit1과 최종 두 finish exit0을 구분한다.
원래 양 설치 exit0·닫힌 진단 exit0(보고 내용은 검증 실패)·저장소 최초driver exit1도 보존했다.
감사1163참조/SHA 재검토·도구161/문서 전 source4130 동일이다.
**이번 pytest 수집0/실행0/통과0·전체 프로젝트0·DB fixture0**이다.
직전406의 제품/scripts/TEST SHA 동일성만 확인했고 재실행/합산하지 않았다.
SQL001..064/uv.lock/원본11/동결45·과거 서명 Raw/Gap·현재 권한/CAS/불변 이력/기존 중앙 회계를 보존했다.

다음 **P1-O3/R2**는 완료 설치/순수 guard/단독 VMA 검사를 반복하는 것이 아니라 현재 driver/device의
**적격 독립 반환 backend 확정·구현·실패/경쟁/재시작 시험**이다. 공급자 보장 또는 allocation/end/fence·
공유/위임·FD/VMA·지연 완료까지 닫는 생산자가 필요하다. 기존 RM census는 실제 import 참조 보유 중0 이력이
있어 단순 대체할 수 없다. partial 목록·quiet/ACK/Pod 종료·추가 reset으로 권위를 만들지 않는다.
현재 두 GPU/실제 다중노드 목표를 축소하지 않으며 H200 한 기종을 필수로 새 지정하지 않는다.
그 뒤 정상 admission/원래 source FD 실행창에서 같은 source/epoch/holder의 S1/Raw/archive/headACK·
유실/재전송/재시작/current·적격 물리 증거/비영 GPU 중앙 정산·다중노드→동일 설치P2→P3 실제 무결성/
공동 복구/RPO-RTO/최종 전체 회귀/RC를 수용해야 한다. **첫 배포판 미완료**다.
