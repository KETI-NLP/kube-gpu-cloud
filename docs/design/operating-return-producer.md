# 원래 실행의 운영 반환 생산자와 v4 host 모드

2026-10-30 · 기준 `cab46b4f` · 개발 v0.829 후속 / schema065 유지.
[검증](../evidence/operating-return-producer-2026-10-30.json) · [운영 계약](first-release-operating-contract.md).

## 이번 완료 범위

기동 전 선택에 이어 **원래 member의 긍정적인 종료 확인→운영 Close→세 영수증→기존 release outbox/API 원문 수집·복구**를 구현했다.
별도 allocator·회계기·journal·source key는 만들지 않았다. 중앙의 명시적 운영 정산 심사와 실제 pilot 수용은 아직 미완료다.

별도 host 선언 `gpu-platform-original-gpu-host-execution/v4`는 기존 v2 인프라 선언과 다음 설정을 사용한다.

```json
{
  "operating_release": {
    "profile": "runtime-gpu-original-operating-source/v1",
    "session_id": "기존 운영 source용 UUID",
    "source": "기존 고정 RuntimeReleaseSource 설정 객체"
  }
}
```

위는 필드 설명용이며 실행 가능한 전체 설정은 아니다. source는 `operational_release` 등록·원래 scope/경로/키/transport를 사용한다.
원래 host 준비 코드가 `select`를 **AllocationAttempt·장치 grant·사용자 Create/Start보다 먼저** 수행하고, Open 뒤 같은 source에 생산자를 결합한다.
v4는 ALL driver 선언이나 내부 RM/GSP backing 진단을 요구하거나 자동 fallback으로 채택하지 않는다.
기존 v3의 세 source와 물리 backend 조건은 보존한다. 표준 node/device/NRI 관측을 제거한 것이 아니다.

## 종료와 회수의 계약

이번 운영 경로는 사용자 작업뿐 아니라 원래 anchor의 수명도 종료한 뒤 반환 기록을 만든다.
원래 root/creator/plan/boot/claim 아래 **동일 pidfd의 긍정적인 exit**와 **보유한 원래 cgroup의 긍정적인 Empty/Retired**를 검사한다.
Empty이면 원래 grant와 같은 cgroup·plan 및 현재 deny program/root effective program도 대조한다.
Retired는 원래 열린 kernfs FD의 은퇴 증거이며, API404나 pathname 부재를 대신 사용하는 판정이 아니다.
닫힌/교체된 handle, 살아 있는 anchor, 남아 있는 member나 불확실한 current는 거절한다.

원래 kernel 종료 검사와 전역 GPU FD/VMA census를 분리했다. 기존 물리 종료 메서드는 계속 census를 수행하고,
새 운영 메서드만 해당 member의 긍정적인 수명·grant 종료를 반환한다. 글로벌 GPU 메모리0·NVML ALL·backing 전칭 증명을 새 조건으로 붙이지 않는다.
운영 반환은 정상적인 driver 자원 관리에 의존하며 독립적인 GPU 물리 backing 검증이 아니다.

원래 allocator는 `runtime-gpu-operating-close/v1`을 기존 `GPUAllocationClose`/allocation snapshot 흐름에 기록한다.
기존 snapshot 검증 부분은 공통 함수로 추출했으며 단언 AST는 그대로다. 기록된 Close는 응답 유실·metadata 복구 때 같은 원문/종료 시각만 재전송한다.
운영 기준을 선택한 실행에 legacy Close나 물리 fact를 섞지 않는다.

새 `GPUOperationalReleaseFact`는 동일한 original installation·source·scope/current와 새 kernel readback을 대조한 뒤 다음 내용을 보관한다.

| 참조 | 보관하는 내용 |
| --- | --- |
| allocation Close SHA | 같은 allocation 세대의 불변 Close |
| runtime end SHA | 원래 anchor·pidfd exit·member end 본문 |
| launch fence SHA | 같은 Close·기동 전 policy·원래 intent/creator에 연결된 종료 본문 |
| ownership release SHA | 원래 grant 세대·root boundary·현재 deny 또는 원래 group 은퇴 본문 |

네 SHA만 주장하지 않고 원래 journal fact에 세 영수증 본문을 함께 남긴다.
회수 동작은 기존 device-deny 또는 원래 cgroup 은퇴이며, 새 생산자는 그 원래 세대·현재 kernel 결과를 검증해 기록한다.
creator `gpu_claims` index를 지우는 새 CAS를 수행한 것이 아니다. 예약·Credit·호출 slot은 계속 보존한다.
`physical_backing_verified=False`와 기존 자기 인가 flag=False를 유지한다.

## API/CLI 원문 경로

기존 인증된 내부 제어에 `allocation-close-operational`, `release-operational`, `release-operational-recover`를 연결했다.
caller가 raw·종료 시각·영수증·provider callback을 넣을 수 없다. 새 fact는 현재 권한/registration을 재검사하며,
이미 기록된 원문 복구는 새 종료 관측이나 장치 효과를 실행하지 않는다.

기존 `RuntimeReleaseRawRecovery`와 native-parent 원문 경로도 `operational_release`를 처리한다.
원래 S1의 source 설정 hash를 복구 입력과 대조해 자격·원문 전달 목적지를 재선택하지 못하게 한다.
설치된 새 Python의 별도 `-I` CLI 프로세스에서 native writer key가 없는 상태의 원문 복사·멱등·S1 byte 보존을 시험했다.
이는 source key나 역사적 원문을 재생성하거나 실제 host/kernel custody를 새로 복구했다는 뜻이 아니다.

## 실제 검증과 한계

동일4517파일 SHA·관련23전체파일 **836수집 / 836실행 / 836통과**, 신규39 포함이다.
focus39·allocation237·release298·host262 모두 pytest/runner exit0·실패/오류/skip0·새TMP PG pidfile0이다.
각 경고는2/2/3/2이며 전체32,389은 수집만·최신 전수 회귀는 미완료다.
기존 TEST 파일은 변경하지 않았다. 원래 claim CAS·물리 경로·host 단계·기존 source/키 없는 복구도 포함해 회귀했다.

GPU/root/BPF·관리 runtime/current remote의 양성은 명시적 TEST port다. 로컬 잠금·서명 이력·SQLite·자기 CPU/pidfd,
기존 API/새 `/tmp` PG와 별도 설치 CLI는 실제 실행했다. 실제 GPU/pilot/관리 DB 수용이나 물리 authority로 승격하지 않는다.
원문 유실·8경쟁·권한 철회·살아 있는 anchor/남은 member/handle 교체·위조 영수증/물리 승격 거절을 확인했다.
실제 API가 원문을 Accepted/ACK해도 ledger·usage를 만들거나 claim을 해제하지 않는 것을 대조했다.

예비2통과, 새 TEST의 종료 재관측/신원 재검사 구분 오류8실패, 새 fixture의 API 사용·정규 JSON·token 구성 오류4실패,
수정 후 이전39통과는 최종836에 합산하지 않았다. 실패 이력과 새PG 종료를 함께 보존했다.
설치 신원 재검사를 제거하지 않고 실제 pidfd/cgroup 종료 읽기를 분리해 시험했다.

새923파일/`6879fbe8`의7wheel·고정 의존성31 offline 설치에서 CLI27·runtime import51·recovery help3·전체 설치 bytes를 검증했다.
공식 fresh install은 개발 dependency bridge 없이 수행했다. 별도 TEST 환경의 개발 의존성 연결과 구분한다.
Ruff check/format20파일·mypy4모듈·snapshot 단언 AST·diff check, SQL001..065/lock/원본11/동결45를 대조했다.
감사90참조 SHA는 `41f1f66816f872ee9a422b35ce2ecab7a39cb65d106fce2b0e00617a8f7f7497`다.
보존35DB/실제 cluster·GPU 작업0·새 ARM/V6/image·TLS DB 역할 여정0·실제 ARM915/8863·중앙317 유지다.

## 다음 필수 P1-O3/R2

이번 영수증과 선행 policy/원래 scope·source/head/current를 대조하는 **명시적 중앙 운영 심사**를
기존 usage/release·원장·Credit의 원자 정산에 연결한다. default 물리 심사에 profile만 추가하지 않는다.
정산 확인 뒤 기존 claim CAS 반환의 운영 경로를 연결하며, 서명/ACK만으로 예약을 풀지 않는다.
과거 Unknown을 새 source/basis로 소급 해제하지 않는다.
이어 같은 실제 GPU/LWS 비영 정산·지원 다중노드→동일P2/P3/RC·최종 고정 전수다.
운영 생산자/원문 복구는 로컬에서 완료했지만 중앙 운영 정산·실제 수용·첫 배포판은 아직 미완료다.
