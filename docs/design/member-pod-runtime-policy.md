# 실제 Pod 자원량과 LWS/Volcano metadata의 runtime 정책 변환

2026-11-08 후속: [실제 사고 종결·양 노드 offline 공급](member-policy-runtime-supply.md)과 설치본947통과를 수용했다.
새03531b09 경로에 제품a9bb9961을 설치했다. 이번 예약/hold는 공식 결정으로 반환됐지만 과거 Unknown/retirement는 보존한다.
정상 사용자 GPU·비영 정산과 새 독립 recipe의 실제 기동은 아직이다. 아래 미공급/미접수 표기는 구현 당시 이력이다.

2026-11-08 · d4928039 후속 로컬 구현 / 실제 중앙·gateway3e2de0ec / 설치a7c501d2·986 / schema068.
첫 배포판·같은 정상 사용자 GPU·비영 정산 P1은 미완료다.
[현재 상태](status.md) · [검증](../evidence/member-pod-runtime-policy-2026-11-08.json).

## 실제 거절과 재현

기존 공식 API/CLI만 사용해 새 Draft/placement·group63adf05f를 준비했다.
기동 창 binding은 사전 CAS2→3으로300→420초 변경했고 사용60초·cleanup30초·가격/version/classes/한도는 그대로다.
이 CAS의 선택35테이블 변화는 binding/admin command/audit뿐이다. 과거 실행/hold/예약/source는 바꾸지 않았다.
새 자격1800초/native 반환 최소1500초와 준비900+기동420+사용60+drain120초를 대조했다.
관측 예산은 기존 group deadline+drain120/최대600 모델이며 실행 기한 연장이나 반환 허가는 아니다.

실제 설치8bce3de6/양 노드/boot/source119·packet/TLS/dry-run 후 원래 frame2와 S1을 준비했다.
전체 Ready는 Pending13.057초→True32.082초였다. 여섯 효과의 전체 기동 시간은 검증하지 못했다.
첫 bind는 frame1575→first-driver162→member-resolution345/260의 순수 sandbox compiler에서 거절됐다.
activation/start·사용자 GPU·비영 정상 정산은0이며 같은 요청을 재생하지 않았다.

원래 manifest는 gp_api/verify-full/READ ONLY로 읽고 이미 보존한 실제 Pod2와 대조했다.
CPU `1000m`/`1`·memory 단위/바이트는 같은 양이지만, resource subtree만 비교해 원래 필드 경로가 사라졌다.
기존 quantity matcher는 의도적으로 그 경로 밖에서는 문자열을 정확 비교한다. 양 rank의 순수 재현도 같은 위치에서 거절됐다.
경로 보완 후 LWS의 size/worker leader-name 및 Volcano group-name 누락이 추가로 드러났다.
이것은 권한 거절/드라이버 장애가 아니며 재현 자료 자체는 현재성/실행 권한이 아니다.

## 좁은 계약·구현

`runtime_member_sandbox_policy`의 resources, `runtime_member_program_fields`의 volumes 비교에 원래 Pod 경로만 전달한다.
수량 parser·범위·QoS·다른 값/형식 거절은 유지한다. 일반 label/env/argv/mount 문자열은 여전히 정확 비교다.
원본 Pod/template/RPC bytes/hash와 이후 정확한 전후 snapshot은 바꾸지 않는다.

다음은 **새 독립 template**에만 명시하는 recipe다. 기존 recipe/실행/packet을 변경하거나 재해석하지 않는다.

```json
{
  "pod_log_root": "/var/log/pods",
  "cgroup_driver": "systemd",
  "controller_metadata": "gpu-platform-lws-volcano-sandbox-metadata/v1"
}
```

현재 지원 ordinal group0/두 rank에 한정한다. 중앙 group UUID로 LWS/leader/worker 이름을 만들고 현재 Pod의
name/group-index/worker-index를 대조한다. revision은1..63자의 유효 label이며 고정10자나 권한 digest라고 가정하지 않는다.
size=2, worker의 leader-name=해당 leader, Volcano group-name=LWS/group-index/revision 조합이어야 한다.
관계는 [LWS 상수·이름 규칙](https://github.com/kubernetes-sigs/lws/blob/main/api/leaderworkerset/v1/leaderworkerset_types.go),
[Volcano metadata 주입](https://github.com/kubernetes-sigs/lws/blob/main/pkg/schedulerprovider/volcano_provider.go),
[PodGroup 이름 구성](https://github.com/kubernetes-sigs/lws/blob/main/pkg/schedulerprovider/interface.go)을 참고하고 현재 보존 Pod에서 대조했다.
모든 LWS 버전/identity 모드의 수용을 주장하지 않는다.

정확히 세 key의 rank별 조합만 파생한다. 독립 초기 opaque에 이 key가 이미 있으면 덮어쓰지 않고 거절한다.
다른 annotation은 독립 정책과 정확히 같아야 한다. 임의 key/누락/다른 값은 계속 거절한다.
revision label은 controller 진단 값일 뿐이며 compiler는 PodGroup·예약·권한을 만들거나 승인하지 않는다.
기존 원래 central preparation/owner chain·UID/node/boot·두 Pod snapshot·native creator lease/현재 권한과 실제 효과 직전 재검사는 그대로다.
기존 allocation/usage/release/원장/Credit/claim 경로를 사용하며 새 회계기·권한 캐시·fallback·재시작은 없다.

## 시험·증거 수준

관련18전체파일947수집/947실행/947통과·신규75, 실패/오류/skip/중복0·경고2·341.89초다.
실제 server compiler→graph→전체 resolution→CRI 검증의 양 rank·수량 정규화·잘못된 자원/metadata·독립 정책 충돌·
recipe 직렬화/동시 실행·전후 label 변화·원본 불변과 기존 실패/재시작 시험을 포함한다.
고정 소스·새 `/tmp` PG 종료·Ruff/format3·mypy2·보존35DB 비기동을 확인했다. 전체 저장소 회귀는 아직이다.

초기 신규 TEST59의55통과/4실패는 TEST가 원래32MiB scratch를64MiB로 바꿨기 때문이다.
동일한32Mi/33554432 비교로 보정한59통과는 최종947에 합산하지 않는다.
기본 sandbox의947수집/827통과/24실패/96 setup오류도 보존했다. 자기 Unix bind EPERM·다른 namespace를 확인하고
같은 고정 코드/전체18파일을 허용된 로컬 kernel/socket 환경에서 다시 검증했다. 클러스터 권한을 높인 시험이 아니다.
직전 metadata467과 예비/중복 실행도 합산하지 않는다.

개인 기록기의 append-only 파일 충돌은 이미 성공한 CAS 뒤에 발생했다. 원래 기록을 보존하고 GET으로 확인했으며 CAS는 재전송하지 않았다.
source 보존 collector는 wrapper에 본문이 있다고 가정해 원격 수집 전에 중단됐다. 정확한 기존 원본을 선택한 읽기 전용 검증으로 보완했다.
첫 bounded observer 종료 조회는 Pending이어서 정리하지 않았고, 이후 같은 journal의 실제 terminal 응답을 확인한 뒤에만 정리했다.

실제 입력의 미래 opt-in candidate 재현2개는 **로컬 순수 compiler 검사**다.
수정 agent2모듈은 아직 실제 노드 미공급이며 기존 설치986이 자동으로 바뀐 것이 아니다. 다음 별도 공급/설치본 검증이 필요하다.

## 실제 안전 종료·남은 조건

원래 frame2 exit0·자격/FD/namespace 정리·같은 S1 24,576바이트 SHA 보존을 확인했다.
NRI557/545초 DurationElapsed/exit0·observer restart0·coordinator restart6씩·raw49/127과 독립 socket stat을 확인했다.
coordinator 보고와 독립 stat을 구분하며 물리 GPU 반환/차단 증명으로 사용하지 않는다.
임시26객체만 UID/RV 정리했고 system Pods/quota0·기존 namespace labels/source119/설치·원본 이력을 보존했다.
선택35테이블18변경/17동일이며 원장·usage/settlement·Credit posting의 새 정산은 없다.
이번 GPU예약2/Credit1,020μC Unknown은 그대로이며 새 사고 접수/공식 종결도 아직 하지 않았다.

다음은 이번 새 group만 기존 공식 사고/원래 봉인·현재 source·별도 계정 원자 결정으로 복구하고,
수정 agent의 offline 배포물/설치본·양 노드 새 경로 공급과 새 명시적 recipe를 수용하는 것이다.
그 뒤 같은 새 원래 실행의 정상 GPU/rawACK·긍정적 종료/차단·비영 중앙 정산 P1을 검증한다.
지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 P2 → P3/고정RC/전체 회귀/runbook의 전체 목표를 유지한다.
과거 종결 사고·source/권한/driver/reset을 반복하거나 선택 기능을 추가하지 않는다.
