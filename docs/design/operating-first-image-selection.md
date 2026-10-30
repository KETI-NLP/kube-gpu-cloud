# 첫 실행의 독립 이미지 선택과 실제 입력 연결

[검증](../evidence/operating-first-image-selection-2026-10-31.json) · [현재 상태](status.md) · [직전 실제 준비](operating-first-runtime-inputs-actual.md).

2026-10-31 · 기준 `8d177a37` · v0.829 후속 / schema066 유지.

## 구현한 수정

이전 원래 native frame은 `document["create_config"]["image"]["image"]`에서 application reference를 읽었다.
그러나 기존 독립 CRI 정책은 실제 member binding 전 그 `image` 필드를 의도적으로 금지한다.
따라서 유효한 전체 operating template에서도 첫 image child를 구성할 때 KeyError가 발생할 수 있었다.
실제 GPU 실패로 재현한 것이 아니라, 실제 준비 입력과 기존 코드 계약을 대조해 확인한 구현 결함이다.

이제 trusted operator가 `application_image={archive, reference, architecture}`를 명시한다.
원래 target node UID가 runtime nodes에서 정확히 하나인지, architecture·원래 user archive destination이 일치하는지 검사한다.
sandbox도 기존 source_inputs.pause의 원래 archive/reference만 사용한다. 두 reference는 이름과 소문자64자리 digest로 고정한다.
새 helper는 canonical detached pure 함수이며 IO·자식 생성·승인·저널·회계 효과가 없다.

검사는 full frame의 첫 private write 전에 수행한다. 실제 bound execution의 sandbox archive/ref·GPU archive를 다시 대조하고,
기존 SAME PreparedKubeletChild에 전달한다. 기존 전체 OCI 검증·같은 child/pidfd·reserve 전 준비·실제 member와 중앙 reference 재비교는 유지한다.
CRI image 필드 허용이나 incoming CRI의 정책 채택·cached approval을 추가하지 않는다.
metadata-only 기존 packet codec은 호환을 유지하되 explicit application_image가 있으면 같은 helper로 검사한다.
실제 full frame은 필수 필드 누락을 쓰기 전에 거절한다.

제품 package·SQL·lock·Go 변경은 없고 설치 payload931/6bf가 그대로다. 이 operator 수정 때문에 재빌드/재설치하지 않았다.

## 실제 수행한 범위

기존 승인 workstation1/Spark의 같은 helper·UID/boot·설치manifest를 읽기 전용으로 대조했다.
원래 PID1/kubelet identity·effective config·cgroup2/hugepage/thermal/swap·libsystemd·NVIDIA XML/device map을 수집했다.
각 node의 원래 device-plugin/DCGM Pod→DaemonSet binding과 persistenced systemd incarnation을 대조해 세 participant를 확인했다.
자기 cgroup view는 복원·FD는 종료했다. 이는 native lifetime custody나 allocation/fence 증거가 아니다.
원래 RKE2 bundled runc·Pod root pin·빈 native root·첫 daemon 부재·device-plugin의 선택된 control env 부재도 확인했다.

설치된 Python/package에서 새 pure helper만 실행해 원래 cache archive9field pin과 두 image selection 호환성을 확인했다.
전체 OCI/rootfs scan·image child 생성·daemon/CNI/BPF·GPU 계산/reset·새 install·source/key/epoch/DB/RBAC 변경은 하지 않았다.
공식 user-spec GET으로 같은 TLS Draft/원래8025byte program SHA와 양 architecture image reference가 일치함을 확인했다.
임시 제품 JWT는 메모리/stdin·기존 gateway의 자기 tmpfs에서만 사용하고 자기 파일을 정리했다. 값은 출력/커밋하지 않았다.

## 남은 실제 실행 연결 결함

서버 compiler는 leader에만 GPU_PLATFORM_TLS_CERT/KEY/CA/SERVER_NAME와 read-only serving-tls Secret volume을 만든다.
현재 agent ServingProgram의 runtime env whitelist는 그 네 이름을 아직 허용하지 않는다.
실제 Draft/서버 코드 대조와 별도 합성 local target에서 현재 타입의 거절을 확인했다. 실제 GPU/LWS 실패로 표시하지 않는다.
따라서 이미지 선택 수정만으로 완전 actual operating-v4 template가 준비됐다고 할 수 없다.

다음 필수 P1-O3/R2 구현은 현재 중앙 prepared member/실제 Pod graph를 먼저 검증한 뒤,
실제 LWS address·rank/group env와 leader TLS 고정 경로/서버명·해당 Pod UID의 read-only TLS mount를 연결하는 것이다.
ServingProgram의 환경 허용을 무조건 넓히거나 incoming CRI/Pod를 독립 native policy로 채택하지 않는다.
중앙 ingress/원래 Draft·실제 rank/member·권한/UID/resourceVersion·no secret export를 유지하는 정확한 계약과 실패/경쟁/재시작 시험을 추가한다.
독립 native base mounts·driver libraries·device 정책도 완성해야 한다. 빈 mounts·가짜 future Group/Pod/FD를 완전 template라고 만들지 않는다.

그 뒤 같은 원래 installer/Go daemon/FD와 실제 member로 native active/전체 startup·30초/60초·실패 원복을 검증한다.
완료된 공급·cache·FIRST 파일 준비/전체 scan을 반복하거나 닫힌 probe를 채택하지 않는다.
같은 실제 GPU/LWS/TLS→source raw/archive/headACK/current·유실/재전송/재시작→기존 원자정산/지원 다중노드→동일P2/P3/RC가 남았다.
API404·종료·관측 누락·합성·이번 읽기 검사를 물리 반환/fence/정산으로 해석하지 않는다.
physical_backing_verified=false·첫 배포판 미완료다.

DB 변경0은 수동 SQL/migrate·예약/정산 변경 작업을 요청하지 않았다는 뜻이다. 정상 읽기 API의 감사 기록이나 DB 전체 bytes가 불변이라고 주장하지 않는다.


## 최종 시험·실패·보존 기록

관련79전체파일 **2,904수집/2,904실행/2,904통과**, 별도 기존931/6bf offline 설치 환경도 **2,904수집/2,904실행/2,904통과**다.
환경별4개 disjoint 전체파일 묶음·같은4,630 SHA·최종 실패/오류/skip/잔여TMP PG0이며 합산하지 않는다.
새32시험은 필드 누락/변조·원래 archive/ref/architecture·금지 CRI residue 비채택·쓰기 전 거절·detached/동시 호출·재개방·실제 자기 child/OCI/pidfd·후속 ref 불일치 거절을 포함한다.
기존 준비/바인딩·원래 FD·응답 유실/경쟁/재시작·관측·회계 경계 시험도 전체파일로 재검증했다.
전체33,327은 **수집만/전수0**이다. 기존33,295 ID 유지·새32개이며 예비32/32·이전 부분 통과를 최종 수에 더하지 않는다.
Ruff/format3파일·scoped mypy2파일·diff 통과다. 전체 mypy/이번 standalone Go 회귀는0이다.

초기30개 중28통과/2실패는 metadata-only packet의 TEST 기대와 group-writable 개발 interpreter에 대한 기존 executable gate 거절이었다.
후자는 chmod/권한 완화 없이 기존 root-owned /usr/bin Python offline 환경으로 시험했다. pytest 도구만 제품 선택 뒤 append·제품 src bridge0이다.
추가32개 중31통과/1실패는 같은 canonical JSON의 tuple/list TEST 비교였다. canonical 비교로 고쳤고 제품 gate는 유지했다.
그 결함을 발견해 진행 중8묶음을 의도적으로 중단했다. 시간 초과로 중단한 것이 아니며 부분 로그를 보존했다.
원래 session/PID 종료 확인 후 정확한 자기 /tmp PG4개만 pg_ctl fast stop·데이터 보존·새8묶음 전체를 최종 실행했다.
pytest 부재/잘못된 정적검사 interpreter·mypy import 모드 실패도 별도 이력으로 남겼다. 실패한 실행을 성공으로 세거나 기존 단언/시간을 낮추지 않았다.

private audit178 SHA는 `c14f34b5edcc449b9f138b02e3ddcee9832d1ad835019037dddd997e2ea5f212`다. 직전 audit187/111/188 참조 전부·SQL001..066·uv.lock·원본11/동결45를 검증했다.
보존35DB 접근0·현재 중앙 usage/release/원장/Credit·권한/CAS/멱등성/불변 이력/원자회계 변경0이다.
