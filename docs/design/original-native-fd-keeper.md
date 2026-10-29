# 전체 부모 프로세스 소실과 원래 native FD의 독립 보관

최신 후속: [정산 완료 사본 정리](settled-orphan-metadata-retirement.md)와 [915/8863 offline 공급·설치 검증](settled-recovery-offline-cohort.md)을 완료했다. 기존 completed intent/result와 fresh 중앙 읽기를 재사용하며, 설치된 관련12파일의 고유339개를 수용했다. 진행 중/불확실 claim의 새 권위나 실제 Root/host/GPU 수용은 아니다. 다음 문단과 본문은 이전 증분 이력이며 완료한 보관/metadata 회수를 반복하지 않는다.

현재 후속: [미할당 orphan 사본 회수·보관자 마무리](unissued-orphan-metadata-retirement.md)·[검증](../evidence/unissued-orphan-metadata-retirement-2026-10-29.json)에서 기존 현재 Owned/S1 CAS·양성 원래 kernel end와 내구 metadata를 연결했다. 기본 보존과 옛 live helper의 교체/FD 채택 거절은 유지한다. 할당 사본·실제 Root/host/GPU 수용은 여전히 남는다. 아래 수치/미완료 표현은 이 문서 기준 증분의 이력이다.

기준 `8c9fbc31f7d3a228f1650eb465c8e96bedff75ad` / v0.829 후속 / schema064. [검증](../evidence/original-native-fd-keeper-2026-10-29.json). 이번 증분은 **프로세스 소실에 대한 원래 FD 보관과 읽기 전용 조회**를 구현했다. 독립적인 권한 있는 orphan 정리·전체 컨테이너/호스트 복구·GPU 반환/정산 수용을 완성한 것은 아니다.

## 계약과 공식 경로

기존 부모 `OriginalNativeCustodian`의 사본만으로는 부모 전체가 사라질 때 원래 pidfd/cgroup FD를 유지할 수 없다. 새 `OriginalNativeFDKeeper`는 같은 원래 부모가 시작하는 별도 프로세스이며, 원래 private socketpair 외에 상속 FD를 받지 않는다. 실제 native/Root 권한을 검증하거나 대신 행사하는 실행기가 아니라 **이미 검증한 두 커널 객체의 사본 보관자**다.

공식 manager는 metadata ACK 전에 같은 private attempt 디렉터리의 keeper를 생성한다. frame은 원래 publication 경로에서 결정한 `planned_native_keeper_receipt_path`를 최초 originals 보고에 넣는다. 이 값은 조회를 위한 **계획 경로**일 뿐 생성/Ready/권위 증거가 아니다. 기존 start의 6필드 비권위 JSON 응답은 그대로다.

원래 부모는 기존 S1 membership/creator·Known SELF peer·signed native prefix/head·deadline kernel·pre-grant 조건을 검사한다. 이어 원래 pidfd/cgroup 사본을 부모에 보존하고, 같은 두 FD를 keeper에 SCM_RIGHTS로 보내 정확한 커널 객체를 검사·복제하게 한다. keeper는 사본을 가진 뒤 자신의 ambient/effective/permitted/inheritable capability를 0으로 낮추고 NoNewPrivs=1을 확인한 다음 ACK한다. **그 확인 전에는 producer에 native ACK를 보내지 않는다.** helper는 새 source/관측기/회계기가 아니며 GPU 호출·native journal·중앙 DB에 쓰지 않는다.

이 보관 선행 조건을 나타내기 위해 양쪽 내부 publication profile을 `gpu-platform-original-native-kernel-custody/v2`로 함께 전환했다. v1/false keeper ACK는 거절하며 혼합 버전 fallback은 없다. 후속 `before_effect()`는 원래 mutex 아래 같은 record/native state를 읽고 부모→keeper의 읽기 전용 check를 거친 뒤 record/state와 기존 current를 다시 검사한다. 이는 거절 조건이지 새로운 allocation/fence/deadline 권한이 아니다. check 직후의 소실 경쟁이나 hardware 고장을 제거한다고 주장하지 않는다.

## 부트스트랩 영수증과 읽기 전용 복구

keeper는 private 0700 부모 디렉터리 아래 0600 Unix seqpacket socket과 **exclusive·fsync한 0600 원래 영수증**을 첫 initialize ACK 전에 남긴다. 영수증은 profile/path·원래 directory/socket pin·server의 boot/start/executable/namespace identity만 담는다. 같은 이름의 기존 listener를 지우거나 재바인딩/채택하지 않는다. 사본·mode·directory·socket/영수증 교체는 이후 control과 조회에서 거절한다.

원래 부모가 SIGKILL/EOF로 사라져도 이미 수신한 pair는 보존한다. SIGTERM/INT나 timeout은 사본을 폐기할 권한이 아니다. 새 공식 CLI는 다음 읽기 전용 경로만 제공한다.

```bash
python -m gpu_platform_agent.runtime_native_fd_keeper --inspect-receipt /absolute/original/keeper.sock.json
```

실제 실행에서는 해당 설치의 검증된 interpreter와 원래 private 경로를 사용한다. CLI는 영수증/파일 pin·SO_PEERCRED·SO_PEERPIDFD의 원래 server를 전후 확인하며, 부모 사망에 따른 kernel reparent의 parent_pid 변화만 허용한다. 원래 Root actor나 실행자 FD를 새 프로세스에 채택하는 것은 아니다. 응답은 엄격한 profile/nonce hash/bool·고정 필드만 허용한다. listener는 inspect만 받고 retain/check/retire/close나 FD 전달을 권한으로 해석하지 않는다. 원래 FD를 내보내거나 새 owner를 만들지 않는다.

`retained`, `retired`, `original_owner_exited`, `original_anchor_exited`, 원래 record는 메타데이터다. `physical_release_verified`, `settlement_authorized`, `allocation_authority_verified`, `independent_deadline_verified`, `accounting_eligible`, `native_invoked`는 항상 false다. anchor의 양성 종료조차 cgroup empty/backing 반환/재실행 차단/중앙 정산 증거로 승격하지 않는다.

## 폐기·불확실성·영향 범위

정상 폐기는 **같은 원래 부모의 private control**에서만 가능하다. 기존 확정 claim release result 또는 기존 unissued Owned/원래 end·현재 권한 경로를 통과한 뒤 keeper 사본을 retire하고, RPC 뒤 원래 S1/peer/current·Owned 권한/상태를 다시 확인한 후 부모 사본을 닫는다. known retire ACK만 원래 객체에서 멱등 재사용한다. ACK가 유실되면 읽기 전용 조회에서 retired를 보더라도 제어 ACK로 대체하지 않고 재송신/자동 폐기를 거절한다. 빈/이미 retire된 자기 helper의 정상 close에는 새로운 경로 admission을 요구하지 않는다. fork는 상속 mutex에 진입하기 전에 거절한다.

예상하지 못한 control 오류에도 이미 받은 사본은 unwind하지 않는다. 예외 fail-stop에서 조회가 불가능해질 수 있으며 RTO를 약속하지 않는다. **보관자 자체 SIGKILL·컨테이너 전체/호스트/전원 소실은 이 프로세스 분리의 보호 범위 밖**이다. 부모 소실 후 현재 권한/CAS를 갖춘 독립 정리 제어도 아직 없다. 이 경우 Unknown·예약·Credit·호출 slot을 그대로 두며 PID/path 사본으로 실행 권위를 복구하지 않는다.

실제 공급 시 영향은 attempt당 추가 Python 프로세스1개·원래 owner pidfd와 native FD 사본·private socket/영수증이다. 같은 host/container namespace에 있고 native pair 검사 전에는 기존 설치 부모의 승인된 capability를 상속할 수 있으나 pair ACK 전 자기 capability를 0으로 낮춘다. bounding set/host 설정·RBAC·노드 service·GPU·관측 source를 바꾸지 않는다. 로컬 시험은 이미 비권한/capability0인 자기 CPU 프로세스에서 하향 후 상태를 확인한 것이며 **실제 Root에서의 capability 전환/설치 수용은 아직 아니다**. 실제 공급 전 현재 환경·자격·UID/boot와 이 추가 프로세스/파일 영향을 기존 승인 범위에 대조한다. GPU reset을 다시 시도하지 않는다.

## 시험·공급·다음 티켓

동일4462 SHA의 관련 **15전체파일 437수집/437실행/437통과(신규47)**·중복 없는173+264·실패/오류/skip0·경고17·JUnit 합588.724초다. 새/tmp PG teardown 뒤 pidfile0, 감사92참조·lint/format7·type4·diff/design·SQL64/uv.lock/원본11/동결45를 확인했다. **전체32,125수집은 collect-only이며 전체 실행0**이다.

실제 자기 CPU/pidfd/cgroup2/SCM·capability0/NNP·32경쟁·부모 전체 SIGKILL→새 공식 CLI·anchor SIGKILL 후 사본 보존·TERM 보존·ACK 유실/재시도 거절·store 교체/모드·fork·읽기 전용 변이 거절을 시험했다. 실제 keeper를 부모 ACK 경로에 연결한 시험도 있지만 native GPU grammar/Root/S1 privileged 양성은 명시적 TEST projection이다. helper 소실의 다음 check 거절·보관 확인 전 native ACK0·정상 기존 claim 정리·정리 ACK 직후 권한 철회/원래 known ACK 재개를 포함한다. 기존 공식 frame/installer/stop/Raw·로컬 TLS/API·새PG 회귀는 실제 GPU/비영 정산 수용이 아니다.

예비251실행(250통과/JSON tuple↔list TEST 비교1실패)은 최종437에 가산하지 않았다. 비교를 canonical bytes로 보정했으며 제품 guard를 낮추지 않았다. 기존 TEST 본문은 v2 peer가 추가 check에 ACK하도록 고친1개를 제외하고 보존했고, receiver fixture에 명시적 TEST keeper만 연결했다. 다른 native 권위/Raw/source/중앙 경로는 해시와 AST로 대조했다.

개발 payload **912 / 8e06218830ec3725153193bfc311e11b5272dd4871fdd4d2f18801508b20a0d6**, agent 기존2+신규1/script1 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 실제 cluster/node/service/GPU/DB/source/Unknown/Credit 조회·변경·보존35DB 접근0이다. 삭제된 옛/tmp 원문/자격은 복구·재대조하지 않았다. 새 증거/도구/cache는 backup, 짧은 경로/새PG는 용량 guard를 통과한 자기/tmp fixture만 사용한다. 추가 삭제/자료 이동0이다.

**다음 개발·시험:** 원래 생성 시점의 제어와 현재 권한/정리 CAS를 독립 수명에 연결하는 orphan 제어·불확실 native transaction/실제 in-flight IO·컨테이너/host 복구와 적격 allocation/end/fence를 닫는다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK/현재성·기존 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자 여정→P3 고정 장애/복구/RC·최종 전체 회귀를 수용한다. 완료한 프로세스 보관/JSON/중지/같은 설치나 Rancher 이동을 반복하지 않으며 첫 배포판 미완료다.
