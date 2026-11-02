# 진입 전 FD 관측과 물리 반환 검사의 분리

2026-11-02 · 기반 `f1ec2789` · v0.829 후속 / schema066.
[검증](../evidence/admission-fd-observation-2026-11-02.json).

## 실제 개발 클러스터에서 진행한 범위

같은 전용 W1/Spark의 설치933/0e14·source5를 유지했다. 추가 GPU나 높은 kubeconfig를
요구하지 않고, 기존 승인된 Spark gdm/Ollama 정상 중지·원복의 부분집합을 수행했다.
현재 boot/helper/unit·설정 SHA·활성화 상태와 greeter 신원을 대조한 뒤 원래 핸들로
각각 stop1/start1을 실행했다. 두 서비스 모두 active/running으로 복구·원래 helper exit0이다.
RKE2-agent/docker/containerd/persistenced의 원래 unit/PID/InvocationID와 파일·enable 설정은
그대로다. 이전 화면 세션 내용까지 복구됐다는 뜻은 아니다. reset/driver/reboot는 없다.

각 노드의 새 원래 metadata owner/lease·PID1/root/parent·인프라3개를 확보해 설치된
`preflight_host_fds`를 각1회 호출했다. 검사 중 별도 host 진단 프로세스를 만들지 않았다.
기존 만료 계획은 pre-CID metadata 입력일 뿐이며 새 사용자 admission/권한으로 쓰지 않았다.

| 실제 설치본 검사 | 결과 | 거절 단계 | 전체 시간 |
| --- | --- | --- | ---: |
| workstation1 | 거절 | PID1708/TID1794의 FD reader 불완전 관측 | 76,236ms |
| spark-6bd6 | 거절 | PID3438/TID3438의 FD reader 불완전 관측 | 22,420ms |

Spark는 이전 Xorg195:255 점유 검사보다 진행했지만 성공은 아니다. 검사 뒤 별도 읽기는
PID3438/start14887·RKE2-agent 소속 containerd가 원래 호출 전부터 존재했음을 확인했다.
W1도 PID1708/start55708·TID1794/start55804의 같은 RKE2-agent 소속 containerd였다.
이번 거절 위치는 보호 FD 허용 여부 비교가 아니라 FD reader 호출이다. traceback의
이전 루프 major/minor 값을 해당 PID의 GPU 점유로 해석하지 않는다. 설치본의 제한된
진단은 FD 두 cut 불일치와 개별 FD 해석 실패 중 정확한 내부 분기까지 구분하지 못했다.
따라서 아래 보정이 이번 실제 거절을 해결했다고 주장하지 않는다.

두 검사 모두 journal 불변·root slot 없음·GPU claim0·load/attach/사용자 GPU 호출0이다.
원래 infrastructure 닫기/current 거절→daemon exit0→Owned parent JobRemoved(done)→
Memory 자격 제거→원래 Pod/NetworkPolicy UID/RV 정리를 확인했다. 총 새2수명·4UID 정리다.
별도 helper에서 원래 S1·종료·빈 native root·기존 route 및 이전 journal/로그 보존을 대조했다.
공식 GET4/source5/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·DB/PVC를 보존했다.

## 계측 결과의 한계와 불필요한 거절 조건

설치 함수 교체 없이 자기 thread의 호출/return 시간만 계측했다. 두 노드 모두 ELF 해시
호출5,276회이며 inclusive wall은 W1 약62.32초/Spark 약14.37초였다. FD 함수 전체는
각289회 약0.359초/396회 약0.050초였다. 호출은 중첩되고 계측 자체 비용도 있으므로
시간을 합산하거나 순수 벤치마크·GPU 실행 시간·권위로 사용하지 않는다. current·권한
확인을 임의 삭제하거나 ELF 양성 결과를 캐시하지 않았다.

코드 검토에서 진입 전 검사가 GPU와 무관한 일반 파일·소켓의 identity까지 두 번
완전히 같아야 한다는 조건을 확인했다. 현재 RKE2나 정상 daemon은 이런 FD를 바꿀 수 있다.
이를 읽지 못한 FD와 구분하는 좁은 admission 전용 predicate를 구현했다.

## 제품 계약과 구현

`runtime_gpu_mappings.admission_device_descriptors`는 **양쪽의 완전한 유한 cut**에서
모든 FD를 열거·stat 해석한다. 확인된 비보호 항목은 추가/삭제/identity 변경될 수 있다.
보호 char-device의 FD 이름·st_dev·inode·mode·rdev 사전은 정확히 같아야 한다.
어느 쪽이든 읽지 못하거나 도중 사라진 FD는, 비보호처럼 보였어도 계속 거절한다.
한도·중복/형식 검사·전역 budget은 유지하며 반환한 비용은 두 cut 개수의 최댓값이다.

기존 custody의 root 전 preflight와 장착 후 pre-grant가 이 admission reader를 사용한다.
현재 owner/권한·task birth/cgroup·host membership·VMA 두 cut·인프라 허용 신원은 그대로다.
creator/daemon/root 또는 RKE2/containerd/Xorg 허용 목록을 새로 만들지 않았다.

기존 `device_descriptors`, `end_device_descriptors`, allocation-end·observer-idle은
**모든 FD identity가 일치해야 하는 strict reader를 유지**한다. end의 nv_dmabuf 거절도
그대로다. 진입 검사를 반환 판정에 재사용하지 않는다. FD 사이 transient 전달·SCM/queued
reference·드라이버 context·물리 반환/재실행 차단의 완전성을 주장하지 않는다. 독립 커널·
driver/source 증거와 기존 중앙 usage/release·원장/Credit 심사는 여전히 별도로 필요하다.

## 시험 수준과 미완료 조건

최종 관련17전체파일 **1,082수집/1,082실행/1,082통과·신규39**·652.94초다.
별도collect1,082/실행0·JUnit 동일 ID·실패/오류/skip/중복/잔여PG0·경고3·관련26 SHA·
Ruff check/format3·mypy2를 확인했다. 기반 추적4797 SHA/변경 대조·audit120참조 SHA
`c6ae631815136b6a4b72f757606d8fc4e5bbdd4e1ef9289ad648e7ec8c99cac8`이며 이전129참조와
그 해시를 보존했다. 이전 소스922/선택39는 미가산·현재 프로젝트 전체 수집/전수0이다.
private loginctl User 속성 누락은 stop 전, pytest import/잘못된 소스 목록은 수집 전 실패다.
입력 조립만 보정했고 실패를 최종 통과나 실제 효과로 세지 않았다.

새39개 시험은 완전한 합성 cut 및 실제 CPU child의 일반 파일·`/dev/null` FD를 사용한다.
`/dev/null`의 major1은 TEST 보호 장치일 뿐 실제 GPU가 아니다. 일반 파일·소켓 변경 허용,
보호 FD 추가/제거/identity·이름 변경 거절, 어느 cut의 읽기 실패든 거절, 원래 한도 유지,
strict end/legacy 거절과 원래 child 종료를 포함한다. 기존 current·유실·경쟁·재시작·
claim/release/physical-fact 회귀와 함께 검증한다. kernel/관리자 양성 fixture는 실제 권위가 아니다.

이 보정은 **로컬 제품 구현**이며 현재 실제 설치·중앙은 계속0e14/source5다.
새 설치물 공급/실제 수용·원래 native/독립 반환 인계·실제 GPU/LWS/NRI/raw/archive/headACK·
현재성·실패/경쟁/재시작과 기존 중앙 비영 정산/다중노드는 남아 있다. 새 reader로도
불완전 FD를 관측하면 계속 거절해야 하며 반복 실행·서비스 중지로 양성을 만들지 않는다.
정상 복구 근거가 없는 Unknown을 SQL·timeout·quota/물리 별칭으로 우회하지 않는다.

다음 P1-O3/R2는 변경된 제품의 고정 offline 공급·같은 승인 범위 실제 수용과 FD 실패 분기
분리 확인→원래 native/독립 반환 제어 인계다. 완료한 quiesce/비용 진단을 다시 티켓으로
반복하지 않는다. 이어 적격 실제P1→동일 설치P2 공식 API/CLI/worker→P3 복구/배포/RC와
고정 소스 전체 회귀를 수행한다. 첫 배포판은 미완료다.
