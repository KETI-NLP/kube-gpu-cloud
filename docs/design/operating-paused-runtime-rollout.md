# 중지한 worker를 재가동하지 않는 중앙 이미지 갱신

2026-11-02 · 기반 `bae50353` · v0.829 후속 / schema066.
[검증](../evidence/operating-paused-runtime-rollout-2026-11-02.json) ·
[직전 실제 설치·source3·정상 수명](operating-native-diagnostics-acceptance.md).

개발 전용 클러스터에서 이미 승인된 작업을 이어간다. Unknown 때문에 개발 전체를
중단하거나 추가 GPU/클러스터·상위 kubeconfig를 요구하지 않는다.
기존 Unknown의 사용량·반환 이력이 없다는 사실과 다음 개발 작업의 가능성을 구분한다.

## 원인과 구현

두 노드 설치는 보정933/5dc8이나 중앙 image는933/3ab다. 기존 중앙 갱신 도구는
replicas=1만 수용하고, 0은 명시 resume 후1로 만드는 기능만 제공했다.
따라서 유지보수로 중지한 user-serving-worker를 그대로 둔 이미지 정렬이 불가능했다.
실제 재가동 실패가 아니라 코드에서 확인한 독립적인 도구 제약이다.

기존 `scripts/update_release_pilot_runtime.py`에 반복 가능한
`--preserve-paused-deployment gpu-platform-user-serving-worker`를 추가했다.
명시한 대상은 현재 정수0이어야 하며 갱신·확정 응답 유실 후 replay 모두0을 유지한다.
같은 대상의 resume/preserve 동시 지정·중복·알 수 없는 이름·비정수 복제 수는 거절한다.
옵션을 생략한 기존 갱신/명시 resume 동작은 유지한다.

기존 네 대상 사전 검증·현재 사용자/cluster/namespace/node/boot 재검사·원래 UID/RV CAS·
Secret의 비-release 자료 보존·분리 DB 역할 projection·원자 감사/회계 경계는 유지한다.
새 worker·권한·회계기·Unknown 해제 경로는 만들지 않는다.

중지 대상은 동일 spec/UID·controller 관측 generation·상태 복제 수0·완전한 Pod 목록0과
조회 전후 같은 Deployment를 대조한다. 종료 중 Pod와 목록 pagination도 수용하지 않는다.
이는 **설정 갱신 확인**이며 CPU 종료·GPU 물리 반환·fence·정산 권위가 아니다.
영수증도 중지 대상의 `running_image_id_verified=false`와 물리/정산 권위 false를 명시하고,
실제 Ready 대상 수와 중지 유지 대상 수를 분리한다. 중지한 이미지가 실행 검증됐다고 하지 않는다.

## 실제 시험과 남은 조건

관련5전체파일 **356수집/356실행/356통과·신규32**다. 실패/오류/skip/중복0,
별도 collect-only356/실행0·경고2다. source3파일(script1/TEST2)과 관련5파일의 시험 전후
SHA가 일치한다. Ruff check/format3파일·mypy1파일 통과·새 임시PG0·현재 전수0이다.
중간 단일 파일245통과는 최종356에 가산하지 않는다. 첫 실행의 pytest 모듈 경로 오류는
수집 전 실패이며 고정 interpreter와 기존 의존 site를 명시해 재실행했다.
Kubernetes 응답/CAS/역할은 합성 시험이며 이번 실제 이미지 rollout 수용은0이다.

직전 실제 수용은 `bae50353`으로 커밋·깨끗한 작업 트리 및 별도 RO helper의 source3/옛401을
커밋 후 확인했다. audit351의 완료 검증과 동일 제품 HEAD를 재사용해 변경 문서만 검토했다.
개발 호스트 I/O 지연 중 중복 제품/과거 archive 재독만 원래 PID/pidfd로 종료했으며
클러스터/native/GPU 프로세스에 signal을 보내지 않았다. 근거 없는 검토 성공으로 바꾸지 않았다.

이번 제품 wheel933/SQL001..066/uv.lock·원본11/동결45/보존35DB·기존 capsule 변경0,
실제 host/cluster/DB/Unknown 변경0이다. 로컬 기존 offline base image ID와 디스크 여유를
조회했고 새 이미지 생성·import·API/worker 교체는 아직 수행하지 않았다.

**다음 필수 P1-O3/R2:** 기존 보정7wheel로 offline 중앙933/5dc8 이미지 빌드·독립 검사·
기존 node import·현재 대상/권한 확인·네 Deployment CAS를 수행한다. user-serving-worker0과
gateway0/가드2·Unknown 보류180/GPU예약2·원래 원문을 유지한다. 이어 같은 두 노드의
원래 native/인프라 제어 인계·실패/경쟁/재시작→실제 GPU/LWS/NRI/raw/headACK·독립
allocation/반환 심사·기존 비영 usage/release/원장/Credit 정산·다중노드→동일P2/P3/RC다.
완료 설치/FIRST/source CAS/metadata 시험 반복·임의 SQL/timeout 해제·새 DB/physical 별칭
우회·GPU reset/드라이버 교체·선택 기능 확대0·첫 배포판 미완료다.
