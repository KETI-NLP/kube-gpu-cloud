# v0.418 — 원래 private pin의 운영 시작 입력 연결

기준 `b0c1d72e593928c6be5b47c4a798ad401abf408f`/DB schema062.
[현재 상태](status.md)/[필수 티켓](../handoff/sol-development/04-remaining-work.md)/
[직전 실제 ARM 설치](runtime-pilot-arm-install-v0417.md).

## 필수 연결 누락과 구현

기존 `OriginalGPUHostRuntime`의 trusted API는 provisioned private directory/pin을 받지만,
운영 module CLI의 닫힌 journal/manager/daemon 파일에는 이를 전달할 경로가 없었다.
그 결과 운영 시작 파일만으로는 원래 private pin을 이후 member/kernel builder에 선언할 수 없었다.
기존 무-profile v1 wire/metadata-only 동작은 보존한다. v2는 다음 두 필드를 추가한다.

```json
{
  "profile": "gpu-platform-original-gpu-host-startup/v2",
  "link_pin": {
    "directory": "/var/lib/gpu-platform/runtime-link-pins-v0415/original",
    "directory_pin": {
      "device": 83,
      "inode": 163292026,
      "owner": 0,
      "mode": 16832
    }
  }
}
```

이는 **기존 journal/manager/daemon을 포함한 전체 private 파일의 추가 필드 예시**다.
Spark에서 현재 확인한 원래 pin이며 다른 노드에 복사해 사용하지 않는다.
수동 recapture/이름 matching/fixture S1 응답을 넣어 startup 파일을 만드는 절차가 아니다.
공식 설치자가 같은 원래 S1/source/노드/boot와 실제 설치 입력을 독립적으로 공급해야 한다.

입력을 canonical detached 값으로 먼저 검증한다. unknown profile/extra field/null/잘못된 경로,
bool/음수/0 inode/non-root/0700이 아닌 pin을 거절한다. writable S1를 열기 **전에**
nofollow ancestor walk/원래 device·inode·owner·mode를 검사한다. 원래 runtime constructor에서도
다시 검사한 뒤 같은 session에 전달한다. mount/디렉터리/pin/key/journal 생성·새 권위는 없다.

`--inspect` 및 기존 recorded creator cleanup의 read-only decode에는 현재 mount를 요구하지 않는다.
pin 소실이 기존 Unknown/S1 원문을 읽거나 원래 정리 경로를 여는 데 새 admission 조건이 되지 않는다.
실제 새로운 효과는 기존 complete S1/현재 host·creator/held pidfd/중앙 mask/native/kernel gate를 여전히 요구한다.
CLI는 그대로 metadata supervisor이며 v2 입력을 받았다고 GPU 서비스를 자동 기동하지 않는다.

## 실제 환경과 승인 범위

현재 원래 cluster/subject/product·system namespace/node UID·boot/helper/API350 신원을 재검사했다.
두 노드는 Ready이며 product namespace의 LWS0/system Pod0이다. 이 표본은 물리 반환 권위가 아니다.
same pilot/issuer/operator·user/TTL3600의 기존 승인대로 공식 OIDC prepare→server dry-run→
public JWKS CAS→원래 issuer Pod UID 조건부 교체→receipt 검증을 수행했다.
TLS/DB/API/worker·cluster signing private key 변경은 없다. 비밀 원문은 private /tmp에만 둔다.

고정 TLS/CA/SNI·현재 API Pod UID의 원래 port-forward에서 공식 사용자 CLI7조회 exit0이다.
기존 deployment `61e2b08c-61a0-472c-99c1-8e4b96739086`은 ExecutionUnknown/revision6/예약 활성,
group `f97632d5-87c0-469b-a023-6c3edef910ca`는 ApiAbsent다. link0/metering source0/report 없음/
hold Unknown/settlement0/6capability 누락/Ineligible을 확인했다.
여덟 번째 preflight는 ServingNotDraft/exit4다. 이는 예상된 현재 상태 거절이고 Credit reserve
시험 성공/실패가 아니다. 이 첫 조회에서는 draft/reserve/SQL/Unknown 해제를 하지 않았다.

이후 현재 사용자 자신의 기존 허용 CPU intent를 공식 user-spec으로 읽어 동일 tenant/project에
실행 없는 Draft1개 `c266c672-4fcf-4b1f-b67b-e958a262fc3c`를 만들었다. 새 Draft의 preflight는
CreditExposureUncertain/fits=false, reserve는 같은 code/exit4로 거절됐다. 거절 뒤 Draft/revision1이
동일하고 예약 없음·중지/멱등 재생 동일을 확인했다. 기존 deployment/group/metering/settlements/
links의5 GET은 전후 완전히 같다. 총17 CLI 중16 exit0와 예상 reserve 거절1이다.
의도·중지·기존 감사/멱등 이력은 남지만 LWS/host/GPU/새 예약/직접 SQL·새 tenant/project0이다.
이것은 실제 admission 음성 수용이며 GPU 실행/전체 DB 테이블 무변경/반환/정산 수용이 아니다.
현재 tenant의 Unknown guard를 권한 부족으로 설명하거나 축소하지 않는다.

원래 UID helper/boot와 설치 manifest를 전후 대조해 새 source SHA를 메모리에서만 읽어 실행했다.
workstation private device3145844/inode170930924와 Spark device83/inode163292026의 새
pin 검사 exit0·잘못된 inode 거절을 실제 확인했다. 두 검사 모두 기존 node Python/설치 manifest를
사용했고 파일/권한/mount/host/runtime/source/S1/GPU 변경0이다.
이는 **현재 소스의 실제 read-only 입력 검사**다. 새 wheel의 실제 rollout/daemon serve/
complete S1/current source/실제 GPU 수용으로 올리지 않는다. node capsule은416/image는350이다.

## 시험과 다음 필수 조건

신규30건은 닫힌 schema/기존 wire·detached 입력/효과 전 mismatch·symlink/32 concurrent restart,
mount 소실 뒤 원래 Unknown read-only 보존/공식 serve의 같은 session pin 전달·종료를 시험한다.
실제 로컬 S1 SQLite와 자신의 child/ELF/pidfd를 사용한다. root/PID1/cgroup/unit/BPF 양성은 TEST다.
처음28통과+fixture import2오류와 다음28통과+겹친 root projection2오류의 XML을 보존했다.
TEST 조립을 고쳤으며 제품 gate를 완화하지 않았다. 예비30통과를 최종 회귀 수에 합산하지 않는다.

고정 source1,287·관련18파일 source **475 수집/실행/통과**·166.187초,
새 설치본 동일 **475 수집/실행/통과**·164.178초다. 신규30 양쪽 통과·사례 집합 동일·실패/오류/skip0,
원래 네 Popen씩 terminal/exit/JUnit·source 전후 고정이다. source→offline→wheel은 비중복이다.
새 offline7제품/31의존성/27entrypoint/625payload와 새 /tmp PG 공식 migrate/bootstrap/check,
API/CLI/worker 재시작6/custom dump restore 여정이 통과했다. 주 interpreter의 제품 module383는
새 prefix다. TEST peer의 repo import는 남아 all-child wheel-only는 아니다.
전체438파일 **11,087은 수집만**·전체 회귀 묶음 실행/통과0이며 pytest 수에 실제 CLI/probe를 합산하지 않는다.
Ruff/format1,118·비증분 mypy549·보호63/11/45/native62/history가 통과했다.
정적/보호/문서 검증은 [증거](../evidence/runtime-gpu-host-startup-v0418-2026-10-07.json)에 기록한다.
새 /tmp PostgreSQL 공식 offline 여정은 실제 pilot DB/GPU
정산 수용이 아니다. 보존35DB/SQL001..062/uv.lock/원본11/동결45/native62와 이전 실패/Gap을 보존한다.

다음 P1-O3는 same 중앙 사용자 LWS에 대한 **실제 적격 source/admission/S1와 기존 first/restore
custody를 운영 builder에 연결**하는 것이다. 별도 live-session7 journal과 runtime S1의 complete
CREATE 조건을 호환으로 가정하거나 합성 Known으로 채우지 않는다. 새 source로 과거 누락을
소급 증명하지 않는다. 현재 Unknown tenant에 새 실행을 밀어 넣지 않는다.
이후 actual daemon/owner 소실/GPU 집행/전체 반환/적격 기존 중앙 비영 정산·지원 멀티노드,
동일 actual P2 → P3/RC·최종 전체 회귀다. 첫 팀 배포판은 미완료이며 동일 host 승인은 재요청하지 않는다.
