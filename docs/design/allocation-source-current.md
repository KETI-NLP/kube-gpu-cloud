# P1-O3/R2-A — 기존 allocation source의 현재성·공식 점검 연결

2026-10-22 / 기준 `de191d9` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/allocation-source-current-2026-10-22.json).

## 결함과 기존 경로 재사용

실제 기동 입력에 사용할 source를 확인하면서 allocation/release의 local current 계약 차이를 찾았다.
allocation은 생성자에서 key/registration/token을 읽은 뒤 `current()`에서 메모리 값만 확인했다.
따라서 디스크의 다른 유효한 key·registration·token으로 교체해도 통과했다. 세 실패 기대가 실제로
실패하는 것을 수정 전 재현했다. release가 이미 사용하는 기존 파일/값 재대조 방식을 allocation에도 적용한다.

생산1파일에서 독립 입력의 canonical pin·원래 registration/key/token·transport 목적지를 보존하고,
각 `current()`에서 원래 경로/소유·파일 타입/링크·내용과 메모리 값을 재검사한다. decoder·outbox·
publisher·head·회계·close는 변경하지 않았다. local current는 여전히 local이다. 파일3개의 기존
bounded reader 추가 IO 비용은 있지만, 매 current/close에 새 네트워크 가용성 조건을 넣지 않는다.

명시적 `inspect_current()`와 module CLI는 기존 source loader/_registered/AuthorityRemote를 재사용한다.
원래 local current와 중앙 registration GET→catalog GET→registration GET을 대조한다. used/nonempty
history도 그대로 보고하며 flush/append/ACK/reset·원래 history 수리는 없다. malformed catalog/404/
권한 철회/등록 변경/부정확한 false flags는 거절한다. 출력은 비밀 없는 등록 신원/scope·관측 count와
false execution/release/accounting flags다. count는 원자 head/ACK나 Ready·native/물리 권한이 아니다.
기존 SQLite는 existing-mode 연결만 사용하며 일반적인 연결 관리가 있을 수 있다.

```bash
python -m gpu_platform_agent.runtime_allocation_source \
  --source /absolute/private/source.json --check-registration
```

`--check-registration` 없이 실행하면 local status뿐이다. 출력 scope는 독립적인 현재 cluster/node/boot와
별도로 대조해야 한다. 이 점검 결과를 캐시해 이후 원래 native/current 검사를 대체하지 않는다.

## LOCAL 실패·경쟁·재시작 검증

수정 전 **4수집/4실패**는 credential3개 교체 누락과 공식 inspection 공백이다. 신규TEST33개는
세 파일의 내용 교체/유실/symlink/hardlink/public mode·메모리 token/목적지 변경·읽기 중 교체,
실제 로컬 TLS의 전후 등록 철회/변경·404·malformed catalog·비영 원문 보존·별도 CLI 재시작과
비밀 없는 실패를 확인한다. 이후 코드 변경 없이 최종 관련 **8파일296 수집·실행·통과(신규33/기존263),
888 phase·실패/오류/skip0·경고2·원래 pytest/driver exit0·168.74초**다. 기존 실패/경쟁·raw 응답 유실/
재시작·API/새 /tmp PostgreSQL 현재 권한/원자 회계 회귀를 포함한다. 별도 기존 native-key FIRST
**1파일28 수집·실행·통과/84 phase·exit0·6.48초**는 위296과 ID가 겹치지 않는다. 전체 회귀는0이다.

## 실제 source 재사용·다음 원래 기동 입력

먼저 현재 승인 Spark/helper/boot·host23·제품4+OIDC1/UID/spec/Ready5를 검사했다. 공개 material
metadata56개 중 현재 boot/node에 맞는 기존4개가 있었으므로 source/key/token/epoch를 새로 만들지
않았다. source 관련 설치 모듈7개가 수정 전 소스와 같았고, 이번 수정 모듈1개만 실제 점검 프로세스의
메모리에서 실행했다. 설치 모듈/전체 capsule/image829를 갱신했다는 뜻이 아니다. TEST 정책은 사용하지 않았다.

동일 승인보다 좁은 system namespace 임시 Pod1/정책1을 사용했다. hostPID/Unconfined·capability
SYS_CHROOT1이며 host root는 RO, 정확한 비활성 prefix와 기존 allocation outbox만 RW다. material의
source key/token은 RO다. egress는 같은 API의 현재 Service/Pod IP:8443만 허용하고 ingress/SA token/
privileged/GPU 요청은0이다. 운영자 token을 전달하거나 새 권한/RBAC·source 등록을 만들지 않았다.

기존 allocation source `a1ed5bf0-51fc-49e6-97f9-891a96d26a50`, epoch
`a7dde253-16bf-4469-ba45-012140bbdb90`의 원래 source.json hash/세션·revision3/scope를 그대로 사용했다.
공식 새 CLI의 실제 TLS GET3개가 현재 등록을 확인했고 retained/ACK/central session은0이다. 기존
source/material **196파일/1,039,264bytes의 전후 aggregate pin/hash**가 같았다. 새 source로 옛 Gap을
소급 증명하거나 기존 snapshot/head/ACK를 만들지 않았다. 행정적 source build/binding도 변경하지 않았다.

이어 기존 공식 `prepare_native_keys()`로 비활성 prefix 아래 native journal 키2개만 FIRST 생성했다.
이는 source key 회전이 아니다. 새 `keys` 디렉터리0700·파일2개0600·각32bytes를 보존하고, 임시 UID2개를
조건부 삭제·부재 확인한 뒤 독립 RO 점검에서 원래 key pin/해시2개와 layout30 pin/native-root empty를
대조했다. 원문/비밀 반출0·서명/기동/GPU0이며 원래 controller/postcheck exit0다.

작업 뒤 별도 user/operator GET7 시점 `2026-10-21T20:16:07.361589Z`에도 Unknown6/held180µC·
charged0/차단·quota6범위2/2다. 임시 TLS tunnel도 종료했다. API 경유 정상 DB 읽기는 있었으며
manual SQL/migrate/DB35·Unknown/Credit/slot 변경 요청은0이다.

고정 source2105 중 다른 기존2103·SQL001..062/uv.lock/원본11/동결45·옛 봉인과 새 /tmp PG 정리를
대조했다. source manifest는 `94398722649f869469e4a9a28dde55a9940f7577adc6413edbf54406447a3e70`,
감사74+161+28은 `1440cc8b6685bd2ea0c7975b9570eee04eb4c36bfaead90f2685762ef650de50`다.

## 다음 개발·시험과 미완료 조건

완료한 source 등록/키 회전·빈 layout/native-key 준비·OS/ALL 검사를 반복하지 않는다. 기존 source와
실제 원래 key/layout에 필수 operator/CNI/런타임 입력을 결속해 원래 FIRST startup/서명 Begin/Ready→
실제 member Create cut/Start current→동일 recorder Raw/archive/headACK·유실/재전송/재시작을 수용한다.
기존 Unknown의 적격 원래 복구 또는 구체적 위험 분리는 별도로 필요하며 새 project/source/tenant로
우회하지 않는다. 적격 독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/
지원 다중노드→동일P2→고정P3/RC·최종 안정 source 전수는 남는다. **이번 실제 수용은 source 현재
등록 인증과 기동 입력 준비이지 S1/Begin/Ready·GPU/물리 반환·정산이 아니며 첫 배포판은 미완료**다.
