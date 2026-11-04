# 사고 복구 제품 공급과 원래 실행의 공식 접수

2026-11-04 · 제품 기반 `2b5a0ebc` · v0.829 후속 / schema067 유지.
[검증](../evidence/incident-recovery-deployment-2026-11-04.json) ·
[영구 재실행 거절](incident-execution-retirement.md) · [중앙 격리](incident-launch-quarantine.md).

원래 R2 설치의 중앙 API와 worker에 사고 복구 구현을 공급하고, 설치된 공식 CLI로 원래
실행의 사고를 접수했다. 최초 요청을 근거로 원래 attempt의 영구 재실행 거절과 두 노드의
중앙 사용자 추론 격리가 적용됐다. 사고 상태는 `AwaitingFencing`이며 실제 장치 재수용과
최종 사고 회계는 아직 남아 있다.

후속 [양 노드 비활성 설치](incident-node-installation.md)에서 같은966을 두 노드의 새 경로에
공급·원래 host 읽기/help6을 확인했다. 아래 host946/source9 보존은 이 중앙 공급 증분 당시 범위이며,
후속도 source9·기존946을 보존하고 실제 native/GPU/회계를 변경하지 않았다.

## 공급한 제품과 실제 설치

기존 offline 도구와 고정 build cache로 제품 wheel 7개를 새로 빌드하고 의존 wheel 31개를
사용했다. 새 wheel-only 환경의 제품 966파일을 현재 소스와 SHA로 대조했다. 설치된 패키지
외에 개발 소스 제품을 import하는 우회 없이 관련 11파일 347시험을 실행했다.

이미지는 기존 base ID와 14개 layer prefix를 보존하고 network=none으로 빌드했다.
공식 검사에서 runtime import 54개, entrypoint 27개, recovery help 3개와 pip check를 확인했다.
workstation1에 기존 TLS 전송·containerd import를 사용하고 실제 ref/content를 대조했다.
hostPath 없는 CPU smoke는 exit0·restart0·정확한 image ID와 marker를 확인했다.
전송용 ConfigMap·Secret·NetworkPolicy·import Pod와 smoke Pod의 원래 5 UID는 조건부 정리했다.
새 image는 후속 실행을 위해 보존했다.

원래 product namespace `gpu-platform-pilot-release-v0829-r2`에서 기존 Secret 1개와
Deployment 4개만 현재 UID/resourceVersion CAS로 갱신했다. 실제 replace는 5회,
동일 계획 재실행의 replace는 0회였다. API와 일반·scope worker는 Ready 3개이며
user-serving worker는 새 image 설정만 반영하고 replicas=0을 유지했다.
Secret의 DB·OIDC·TLS·cursor·catalog·scope 등 release 밖 자료의 SHA는 동일하다.
별도 gateway, RBAC, guard, DB/PVC, source 세대, host 설치·서비스·GPU는 변경하지 않았다.

| 식별 항목 | 값 |
| --- | --- |
| 제품 payload SHA256 | `f3aa51acd72179caa1b4c68a42b3f10f37790c75445f4504e701023b9a031a51` |
| image ref | `gpu-platform-pilot-runtime:local-v0829-incident-f3aa51acd721` |
| image config ID | `sha256:8f6b953aa987b7dbbceefda4eb0d492993e124ac5a21534d162cd2209b068116` |
| import manifest digest | `sha256:23676e5adfdb04ed615361bc46dae697ee24984b8a8cdf81a08cb9b1718a79f6` |
| 새 API Pod UID | `75c9693b-04af-4b10-97ac-3d400a4897ca` |

이는 중앙 966 공급이다. 두 host의 기존 946 설치와 source9는 그대로이며 node agent까지
966으로 설치했다고 해석하지 않는다. wheel 검증·image 검사·CPU smoke는 실제 GPU 수용이 아니다.

## 영수증 경로 실패와 보존 경로 수정

첫 apply는 공식 runtime 갱신 도구가 영수증을 `/tmp` 하위로만 제한해
`PilotReceiptPathInvalid`로 중단됐다. 검사는 첫 Kubernetes 호출보다 앞에 있었고,
독립 재조회에서도 원래 4 Deployment spec과 Secret이 변경되지 않았음을 확인했다.
원래 실패 intent와 종료 기록은 보존하고 별도 재개 intent로 실제 apply를 수행했다.

`scripts/update_release_pilot_runtime.py`는 이제 기존 owner 전용 0700 디렉터리라면
filesystem 종류와 무관하게 영수증을 저장한다. 부모를 자동 생성하지 않고 절대 경로·소유자·
권한·canonical 경로·열린 디렉터리의 inode를 대조한다. `..`, symlink 부모/조상과
디렉터리 교체를 거절한다. 고정 directory FD 기준으로 `O_EXCL|O_NOFOLLOW`와 0600을
사용하고 짧은 write를 처리한 뒤 파일과 부모 디렉터리를 fsync한다. 기존 파일·symlink·
hardlink는 덮어쓰지 않고 쓰기 실패의 부분 파일은 보존한다. 기존 직접 `/tmp` 출력은 호환한다.

실제 apply/replay 영수증은 backup 볼륨의 비공개 경로에 보관했다. 이 수정은 운영 도구와
관련 시험에만 해당하며 새 image의 제품 wheel bytes는 `2b5a0ebc`와 동일하다.
현재 신원·권한·UID/CAS·Secret 보존과 중지 worker 정책은 완화하지 않았다.

## 공식 사고 접수와 독립 조회

같은 새 API Pod에서 설치된 `gpuctl serving incident`로 계획을 조회하고 원래 plan SHA·
revision·멱등 키로 `serving incident-request`를 단회 실행했다. 짧은 유효기간의 기존 pilot
OIDC 자격은 보호된 stdin으로만 전달했고 private key·Kubernetes token은 보내지 않았다.
CLI의 자기 `/dev/shm` 자격 파일은 실행 후 정리했다.

- 원래 deployment: `63059bb3-4799-4db3-a885-647352aa2fb1`.
- 원래 group/attempt: `a910529b-8f6e-45d2-9236-fde6222006e5` / `5d59a906-979d-485c-b6a7-e7c61682f26e`.
- 접수 사고: `a7b0ebf7-b070-4b62-af7a-c896c45b1495`, 상태 `AwaitingFencing`.

후속 공식 조회에서 현재 incident, `execution_retirement.retired=true`, blocking incident 1건을
확인했다. 같은 키 재요청은 동일 receipt를 반환했고 최종 독립 DB 조회의
`LostEvidenceIncidentRequested`는 1건이었다. 기존 API 역할 `gp_api`, verify-full TLS,
READ ONLY transaction과 READ COMMITTED isolation으로 접수 전후를 대조했다.
다른 직접 SQL 쓰기는 없다.

원래 deployment는 ExecutionUnknown/revision6, group은 ApiAbsent, GPU 예약2·6 quota bucket·
Credit 보류180 microcredits를 유지한다. usage interval·report·ledger·settlement·호출 slot은
원래대로 0건이고 active command도 0건이다. 이 조회는 native 종료·분산 fence나 GPU 반환
증거를 만들지 않는다. 사고 접수/감사와 중앙 거절만 실제 적용한 범위다.

## 검증 결과와 다음 필수 작업

설치 wheel의 관련 **347수집/실행/통과**와 현재 운영 도구 4파일의 **368수집/실행/통과**를
별도로 기록한다. 과거 소스의 347이나 예비 경로 시험264를 합산하지 않는다.
신규 시험은15개다. 전체 **35,407수집만/전수 실행·통과0**이며 이전35,392 ID를 보존했다.
새 `/tmp` PostgreSQL fixture만 사용했고 종료 뒤 잔여0이다. SQL001..067·uv.lock·원본11·
동결45·원래92 SHA 쌍·직전 검증 자료와 보존35DB 비기동을 감사했다.

다음은 필요한 node 공급을 묶어 원래 guard·발행/host 경로 차단과 실제 유지보수·source 전환·
driver 장치 재수용을 연결하는 것이다. 현재 DB/스토리지·제어면 영향을 반영한 백업·복구 준비를
유지하고, 이미 실패한 GPU reset을 반복하지 않는다. 이어 독립 최종 심사와 기존 중앙
운영 부담·hold/quota/호출 slot 원자 사고 종결을 완성한다. 그 뒤 실제 P1 비영 정상 정산·
다중 노드 실행, 동일 설치 P2와 P3/고정 RC 회귀가 남아 있다. 완료한 빌드·import·관측을
변경 없이 다시 출시 조건으로 요구하지 않는다.
