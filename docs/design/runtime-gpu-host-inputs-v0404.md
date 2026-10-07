# v0.404 — 최초 GPU native의 원래 설치 입력 연결

기준 `71e771377c3046488ec60e81c44ab68c6ffd4f56`/DB schema062.
[현재 상태](status.md)/[잔여 작업](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-gpu-host-inputs-v0404-2026-10-07.json).

## 해결하는 필수 연결 누락

기존 운영 member는 CID가 original store에 결속된 뒤 zero-spec target으로 구성된다.
최종 OCI raw hash와 실제 original shim은 그 뒤 최초 accepted bundle handoff에서만 확보된다.
따라서 final spec이 필수인 `GPUNativeInstallation`을 enrollment 전에 만들거나,
기존 metadata current callback을 native 권한으로 그대로 사용하는 것은 모두 잘못이다.
identity-pinned member factory를 생성 후 바꾸는 우회도 하지 않는다.

trusted 설치자가 `OriginalGPUHostNativeInputs`에 원래 runtime/creation lease,
원래 creator controller, 승인 binary/hash·native root/pin·원래 PID1 manager policy를 선언한다.
이는 설치 입력이며 allocation/fence/current 양성 provider가 아니다. 외부 CRI argv/tenant/API가
controller/manager/native 입력을 선택하지 않는다. 기존 `member_plan`과 builder는 같은 typed
입력을 필수로 전달한다. 누락·교체·다른 lease/runtime·기존 OS callback fallback을 거절한다.

같은 accepted handoff가 원래 bundle의 bytes/hash/rootfs/managed mounts/network/FD policy를
검사하고 final spec을 만든 뒤, **최초 node/claim/journal 전에** 기존 `GPUNativeInstallation`과
`InstalledGPUCurrent`를 조립한다. 기존 구현이 실제 UID0/capability·PID1 boot/namespace,
원래 held controller/shim·승인 binary/root/bundle inode를 검사한다. 별도 양성 default는 없다.
준비용 metadata callback은 pinned member에 그대로 남고, concrete reader는 최초 native factory의
로컬 복사본에만 전달한다. 기존 중앙 mask 하나·기존 installer→root/deadline→issuer·source/outbox,
중앙 usage/release·원장·Credit·원자 회계/감사를 재사용한다.

## 실패·경쟁·재시작 경계

원래 creator metadata lock/lease를 사용하며 구성 참조를 slow I/O 전후 재검사한다.
원래 target/factory/controller/manager/binary/root·central transport/origin/kind/clock을 pin한다.
동일 origin 자격 회전은 허용하되 새 origin/transport/kind나 교체된 reader를 채택하지 않는다.
constructor I/O 중 바뀐 참조는 새 pin으로 기억하지 않고 자체 획득 candidate handle만 닫는다.

native materialization 전에 같은 객체의 attempted를 소비한다. constructor/권한/claim publication
실패 뒤 원래 설치 입력·reader·불확실한 claim/OCI bytes를 보존한다. 새로운 cfg/node/creator로
재조립·adopt·재시도하지 않는다. 성공 뒤에도 이미 bound reader로 새로운 최초 node를 만들지 않는다.
metadata 서비스 재시작은 같은 plan/builder/member/source/typed 입력을 사용한다.
이는 process-local 최초 조립이며 **전체 owner 소실의 내구 shared graph 복구는 아니다**.

API404/Pod 종료/관측 누락/합성 OS·kernel 양성은 물리 반환/fence/정산의 증거가 아니다.
Unknown 예약/Credit/slot을 timeout이나 SQL로 해제하지 않는다. 새 DB/table/key/store/회계기는 없다.
SQL001..062/uv.lock·원본11·동결45·native62·기존 역사 원문과 미확정 실패를 보존한다.

## 검증 수준과 다음 필수 작업

신규 입력 시험은 실제 로컬 OCI/harmless ELF/서명 journal·central nonce wire를 사용한다.
host/controller/shim/PID1/caps/BPF 양성은 명시적 TEST다. 실제 rootful CRI/GPU 수용이 아니다.
고정 source1,261·관련33파일 source1,250/1,250·602.207초, 새 설치본 동일1,250/1,250·596.195초다.
신규33건/host-member 음성 parameter 추가3개가 양쪽 통과·실패/오류/skip0·사례 집합 정확히 일치·원래 Popen 모두 terminal이다.
378 제품 module의 새 prefix는 주 pytest/product-service interpreter에서 확인했다. 일부 TEST peer repo import는 남는다.
전체423파일10,669는 수집만이다. fresh offline7/31/27/615payload·새 /tmp PG 재시작6/dump restore,
Ruff/format1,092/mypy539·보호63/11/45/native62/history 통과다. private79·직전 private106 해시를 대조했다.
예비 단계의 검증 순서 기대값 실패는 원래 JUnit을 보존하며 제품 권한 조건을 완화하지 않았다.
과거 v400 creator/source 재시작·v397 publication·v396 종료의 미확정 실패도 그대로다.

다음은 P1-O3 **기존 내구 이력의 전체 original member/root reference와 shared parent/root graph 복구**다.
현재 중앙 Owned 권한·원래 program ID/time/owner/tag·unit invocation·cgroup inode·PID birth/boot를
대조해 creator 소실/철회/경쟁/중간 재시작을 검증한다. process-local claims나 이름 matching을 inventory로 쓰지 않는다.
이어 실제 PID1/GPU 집행/철회/race/restart/전체 반환·적격 기존 중앙 비영 정산/지원 멀티노드 →
동일 actual P2 offline 공식 사용자 여정 → P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다.
이미 승인된 동일 host 조합은 다시 묻지 않는다. actual 효과 직전 최신 대상/권한/영향을 대조한다.
첫 배포판은 미완료다.
