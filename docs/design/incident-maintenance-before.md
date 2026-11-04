# 사고 유지보수의 실제 사전 기록과 중앙 고정

2026-11-04 · 기반 `9b5d5d44` · v0.829 후속 / schema067 유지.
[키 수정과 백업](incident-maintenance-readiness.md) · [검증](../evidence/incident-maintenance-before-2026-11-04.json).

수정967을 workstation1과 Spark의 새 비활성 경로에 설치했다. 원래 source9 키를 변환하거나
복제하지 않고 공식 유지보수 CLI로 두 노드의 실제 `Before`를 기록하고 재열었다.
공식 API는 이 원문과 순차 유지보수 영향 계획을 `Prepared`로 고정했다.
`Before`와 `Prepared`는 사전 기록이며 실제 커널 전환·장치 재수용·사고 회계는 아직 남았다.

## 설치본 검증과 실제 공급

새7wheel·967파일의 payload SHA는
`d0456552393ac1182bf93c1fe5d8d7b33c63dfd2e063fba804bfba4c9d0584fe`다.
직전966과 다른 제품 bytes는 agent의 키 decoder와 reader4파일뿐이다.
중앙 server·contracts·client/CLI bytes는 같으므로 중앙 image/Deployment를 다시 공급하지 않았다.
기존 offline builder로 두 아키텍처의 native3개씩과 V6 각45자료를 대조했다.

새 wheel 설치본의 관련5전체파일은 **185수집·185실행·185통과**다. 개발 제품 source bridge 없이
모든 제품 모듈의 설치 경로·SHA와 원래185 ID를 대조했다. 신규 ID는0이며 이전 source185를
더해370통과로 계산하지 않는다. 이번 전수 수집/실행은0이고 직전35,447수집은 이력이다.

첫 샌드박스 실행의106통과·78오류·1실패는 별도 보존했다. 새 PG 시작과 root 소유 FD 검사가
그 환경에서 실패했고, 제품/TEST를 바꾸지 않은 허용 환경의 최종185만 수용했다.
빌드 wrapper는 명령 완료 뒤 parent의 `scripts` import 경로 때문에 exit1이었다.
완성 wheel/설치 payload를 독립 대조해 수용했고 빌드·설치를 반복하지 않았다.

기존 승인된 system namespace·hostPID·AppArmor/caps·read-only host root/RW platform mount로
순차 설치했다. root0700 새 prefix는
`/var/lib/gpu-platform/runtime-pilot-d0456552393ac1182bf93c1fe5d8d7b3`다.
임시 Pod/NetworkPolicy는 같은 세션의 사전 기록까지 마친 뒤 UID/RV 조건으로 정리했다.
총4 UID의 부재·자기 quota0을 확인했다. daemon·hook·서비스·GPU 동작은 없다.

독립 helper 읽기에서 새967/45자료, 기존966과946의 전체 설치물, 이전 manifest44/59개와
source parent11개씩/원문903파일을 대조했다. 새 설치 decoder로 원래 키4개를 직접 읽어
공개 키·원본 SHA·영속 private 파일을 확인했다. 키/token 반출·재생성·source 회전은 없다.

## 원래 사고의 실제 Before

원래 사고 `a7b0ebf7-b070-4b62-af7a-c896c45b1495`와 요청 SHA, cluster/node/device/before-boot를
고정했다. 같은 임시 작업 세션에서 자기 프로세스만 PID1 mount/PID namespace로 진입하고
설치된 공식 CLI의 `before --create`와 새 프로세스의 `status`를 실행했다.
host snapshot이나 서명 원문을 TEST로 주입하지 않았다.

노드마다 새 prefix 아래 private 유지보수 directory에 binding·원래 signed SQLite journal·
Before/status 원문을 보존했다. 실제 machine-id SHA·PID1 executable/namespace·GPU UUID/PCI/
char device를 원래 source9 키로 서명했다. 두 CLI 출력·원문은 같고 독립 읽기에서도 서명·head·
sequence1을 대조했다. Spark PID1 tick0도 실제 값으로 보존했다. Dispatch/After는 없다.

원문은 개발 호스트의 private backup 경로에도 보존했다. 이것은 과거 allocation·사용량을
소급 복원한 자료가 아니라 앞으로 수행할 명시적 유지보수의 시작점이다.

## 공식 Prepared와 영향 범위

공식 `gpuctl serving incident-maintenance-prepare`는 원래 revision/plan·현재 운영자 권한 아래
두 Before와 영향 계획 SHA를 고정했다. maintenance ID는
`2efa8aa2-d32d-4c21-9f9f-8ff50a7b8650`, 영수증 SHA는
`84c4f7ebdcc630174e8a732b043f49f66167634d38cfdf490acc35d05909b044`다.
공식 GET에서 동일 영수증·`maintenance_current=true`·격리 유지와 모든 반환 권한 false를 확인했다.

계획은 Spark→workstation1 순서, 두 GPU 노드 동시 중단 금지, workstation2 제어면 보존을
명시한다. 이미 검증한 DB5·archive5 백업/격리 복원과 노드 키 영속성을 참조하며
Rancher 이전·PDB 강제 우회·GPU reset·driver/firmware 교체·불확실한 재부팅 재전송은 제외한다.
현재 단계에서 `arm`이나 실제 hardware command는 발행하지 않았다.

gp_api READ ONLY/verify-full TLS의 사후 대조에서는 원래 요청1건과 새 Prepared1건을 확인했다.
그 외 원래 재무·source9 등록4행·API/node/boot/helper/guard/gateway는 같다.
GPU예약2·hold180·slot0·active command0을 유지했다. SQL001..067/lock·원본11/동결45·
원래92 SHA쌍·보존35DB 비기동을 확인했다. 감사156참조 SHA는
`a8de63154dd6cf5aceac8048d1e46a9e24255c96000a3b9650c32385e3026951`이다.

## 다음 개발과 시험

새 Before나 maintenance를 다시 만들지 않고 원래 `Prepared` 영수증과 두 journal을 연장한다.
순차 유지보수의 단회 Dispatch·실제 After를 연결하고, 예정된 source 세대 전환과 driver 재수용,
독립 최종 심사·기존 중앙 운영 부담/hold/quota/호출 slot 원자 사고 종결을 완성한다.
실제 커널 전환 전에는 바뀔 boot/API/helper 상태를 원래 서명·발행 기록으로 검증할 재개 경로를
확인하며, 변경된 신원을 임의 채택하거나 기존 차단을 삭제하지 않는다.
그 뒤 새 실제 GPU 비영 정상 정산·다중 노드 학습/LWS→동일 설치P2→P3/고정RC를 수용한다.
