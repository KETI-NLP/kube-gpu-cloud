# 실제 native 선행 검사: Spark BPF 태그 호환성 보정

2026-11-02 · 기반 `32acbccd` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-program-tags-2026-11-02.json) ·
[직전 실행 권한 철회](operating-maintenance-revocation.md).

## 실제 발견과 수정

같은 개발 전용 두 GPU 노드의 현재 사용자·UID/boot·helper·가드2·catalog 권한10 부재와
gateway replica0/Pod0을 확인했다. 기존 고정 cgroup 정책을 **장착하지 않고** LOAD/원래 FD 조회한 결과,
workstation1은 SHA-1 앞8바이트, Spark는 SHA-256 앞8바이트의 `ProgramPin.tag`를 반환했다.
기존 native 코드의 SHA-1 단독 비교는 Spark의 정상 프로그램도 거절한다.
이것은 현재 커널의 실제 재현이며 원래 R2 deadline/Unknown의 원인을 새로 확정한 것이 아니다.
그 실행은 native 활성화 전 중단됐고 이번 수정으로 과거 이력을 복원하거나 정산하지 않는다.

Linux의 [변경603b44162325](https://github.com/torvalds/linux/commit/603b44162325)와
[v7.0 구현](https://raw.githubusercontent.com/torvalds/linux/v7.0/kernel/bpf/core.c)의 digest 변경도 대조했다.
커널 버전 문자열로 동작을 추정하거나 driver/reset으로 해결하지 않았다.

`cgroup_devices.matches_policy_tag` 공통 검사를 추가해 **닫힌 map-free compiler 세 종류**의
실제 instruction bytes로 계산한 SHA-1/SHA-256 태그만 허용했다. raw 코드·임의 compiler/provider·
subclass·알 수 없는 태그는 받지 않는다. 신규 kernel effect나 알고리즘 probe/fallback은 이 함수에 없다.
root 설치/기존 readback·원래 custody·device-deny 종료 검사·Owned 복구의6개 비교를 같은 함수로 연결했다.

8바이트 태그는 충돌 가능한 짧은 식별자이지 암호학적 소유권 증명이 아니다.
**원래 program ID·load time·owner·크기·원래 FD/link·scope/boot·불변 journal·현재 권한 검사**는 그대로다.
tag만 맞는 다른 ID/시각/owner/translation을 채택하지 않는다. 정책 instruction/정책 SHA·ProgramPin
shape·signed 이력·기존 accounting/중앙 심사는 변경하지 않았다. 새 권위·원장·회계기는 없다.

## 실제 검증 수준과 현재 상태

기존 설치본을 덮어쓰지 않고 공통 검사 함수906바이트(SHA `347cdb1d...`)만 검사 프로세스 메모리로
전달했다. 양 노드의 설치933파일을 원래 node payload `ceaac878...`와 대조했다.
성공 증거는 W1의 원래 FD3개와 Spark의 새 명시 검사 FD3개다.
DevicePolicy/DeviceBoundaryPolicy/InfrastructureDeviceBoundaryPolicy 각각을 대조해 **6/6 일치**,
W1의 SHA-1 일치3·Spark의 SHA-256 일치3/옛 SHA-1 불일치3을 확인했다.
원래 namespace guard 유지·프로그램 FD 종료·자기 cgroup namespace 복원까지 확인했다.

첫 directory-FD wrapper 오류는 query/LOAD 전 실패였다. Spark의 초기 두 검사는 other namespace
비교에서 종료 거절됐고 성공으로 소급하지 않는다. BPF/GPU 호출0인 분리 namespace 읽기는 변동이
없었으며, 단계별 namespace inode/readlink를 추가한 **새 명시 검사**는 원래 guard 그대로 종료됐다.
앞선 거절의 원인은 미확정이다. 실패 원문을 보존하며 namespace 검사를 빼거나 옛 FD를 재구성하지 않았다.
진단 코호트의 임시 LOAD는 실제 kernel 효과다. 최종6개와 예비/실패 시도를 합산해 수용 수를 늘리지 않는다.

root 직접/유효 cgroup 프로그램 목록은0, 전용 parent cgroup 디렉터리는 없고 systemd 조회는
loaded/inactive/dead·빈 ControlGroup이었다. 이 조회나 비장착 LOAD를 물리 fence/반환 권위로 쓰지 않는다.
**장착·핀·새 unit/daemon·GPU 호출/계산/reset·driver·서비스·업무 DB 변경0**이다.
공식 CLI GET4/4·원래92파일 SHA·제품 API/scope-worker/DB/PVC/정책·가드2와 중지된 gateway를 유지했다.
R2 ExecutionUnknown6/예약 활성·Credit 보류180/청구0·각 quota GPU2는 그대로다.

## offline 공급과 실제 설치의 구분

| 대상 | 현재 검증 수준 |
| --- | --- |
| 개발 소스/새 설치물 | 933파일, payload `45e866c02fae97e62b37179c5f3256afc19eade1539b2cbae57b670467c21f4d` |
| 현재 node 설치본 | 기존933/`ceaac878...` 보존, 새 전체 설치0 |
| 현재 중앙 image | 기존933/`3ab4e174...` 보존, 새 image 배포0 |

고정161개 도구로 product wheel7개·기존 dependency31개를 offline 조립하고 새 격리 환경에서933파일
bytes를 검증했다. 직전 중앙 소스 대비 package 변경은 위 agent4파일뿐이다.
새 payload에 결속된 amd64/arm64의 native binary3개씩을 정상 빌드했다.
V6 capsule 두 개는 각45아티팩트의 독립 입력·SHA/모드와 전체933파일을 검증했다.
설치물은 `.local/release-native-tags-45e866c02fae`의 공개9자료로 `/backup`에 보존했다.
자격/키/DB/관측 원문은 포함하지 않으며 새 prefix는 `/var/lib/gpu-platform/runtime-pilot-45e866c02fae97e62b37179c5f3256af`다.
이는 **로컬 공급 완료**이며 두 노드 설치/실행·커널 차단·P1/P2 수용이 아니다.

이전 binary pair는 전체 Python 결속이 달라 정상 거절됐다. manifest만 바꾸거나 설치 검사를 낮추지 않았다.
옛 `/tmp` upstream 사본 부재는 보존 cache 원본1409파일의 전체 SHA 일치로 복구했다.
Go의 module cache 내부 overlay 금지와 잘못된 사본 basename 거절을 보존하고, 정확한 새 `/tmp`
사본/새 출력으로 정상 재빌드했다. 실패/예비 출력은 덮어쓰거나 성공으로 합산하지 않았다.
최종 GET wrapper의 O_EXCL/상대 경로 충돌도 CLI 전 실패로 남기고 별도 보호된 출력에서 완료했다.

## 시험·보존·다음

고정4756파일 SHA의 관련12전체파일 **516수집/516실행/516통과·신규37**다.
실패/오류/skip/중복/잔여 임시PG0·경고2·Ruff check/format7·mypy4(import 추적 제외) 통과다.
별도 collect-only는516수집/실행0이다. 새27개 tag/type/pin 부정 사례와 SHA-256의 설치32경쟁·
journal 유실 전후/재시작/no reattach·Owned 종료/경쟁/재시작10증분을 포함한다.
로컬 pidfd/SQLite/TLS/새 `/tmp` PG와 합성 privileged/kernel 양성을 실제 GPU 권위로 표시하지 않는다.
audit93참조·직전76참조·SQL001..066·uv.lock·원본11·동결45·보존35DB·`pilot_gateway_cpu.py`를 보존했다.
현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

다음 **P1-O3/R2**는 새 정식 capsule의 같은 두 노드 설치/독립 현재 검증과 원래 native 제어 인계다.
기존 prefix/키/source/Unknown을 보존하고, 실제 prospective root/인프라/driver·FD-VMA 경계를 검증한 뒤
정상 분리 수용 세대의 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·독립 심사와
기존 비영 usage/release·원장/Credit·claim·다중노드를 수용한다. 새 payload에 중앙 image도 일치시킨다.
이어 **같은 설치**의 P2 공식 API/CLI/worker 여정→P3 장애/복구/RPO·RTO/runbook/고정RC전수다.
권한 철회/비장착 태그 일치로 새 실행을 허용하거나 옛 Unknown을 환불하지 않는다.
