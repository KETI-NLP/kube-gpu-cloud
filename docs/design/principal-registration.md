# 신원 등록과 별도 심사자 연결

## 현재 실제 개발 계정 연결과 원래 사고 처리 완료

2026-11-06 · 사용자가 지정 개발 subject의 기존 issuer 자격 발급·공식 결속·관리자 역할·원래 사고 처리 범위를 명시 승인했다.
[실제 검증](../evidence/development-incident-disposition-2026-11-06.json).
`pilot-incident-reviewer-20261105`는 공식 DB-owner 결속 뒤 실제 OIDC `whoami`로 같은 UUID를 확인했다.
결속 전401·결속 후 비관리자403을 확인한 다음, 원래 관리자의 `principal set`으로 revision1→2 CAS 승격했다.
현재 등록3개/활성 관리자2개다. 기존 키/issuer는 유지했고 새 IdP·자동 역할·membership은 만들지 않았다.
서명키는 개발 호스트에 남았으며 단기 bearer만 원래 API로 전달했다. owner 임시 자격 파일과 API shm은 정리했다.

새 관리자는 원래 사고 기여자와 다른 principal로 공식 사고 결정을 수행했다. 이는 사용자가 승인한 개발 계정 분리이며
다른 사람이 수행한 독립 심사나 외부 신원 실재성 검증이 아니다. 현재 권한·기여자 분리·CAS·멱등·원자 감사 검사는 유지했다.
원래 사고 종결·해당 예약/보류 반환과 정상 GPU 수용의 구분은 [사고 처리 계약](incident-disposition.md)을 따른다.
아래 11월5일의 검토 거절은 역사 기록이며 현재 승인/실행 상태가 아니다.

## 개발 계정 등록과 자격 검토 대기 이력

2026-11-05 · 사용자 승인으로 `pilot-incident-reviewer-20261105`를 공식 API/CLI에서 생성했다.
[실제 증거](../evidence/development-incident-reviewer-2026-11-05.json). principal은 revision1·enabled·비관리자이며
새 외부 결속은0이다. 원래 계정2개와 관리자1개는 그대로다. 등록 감사1건과 기존 GPU 예약2/Unknown hold180 보존을
gp_api READ ONLY TLS로 대조했다. 기존 issuer의 새 subject 로그인 자격 발급·DB-owner 영속 결속을 위한 실행 요청은
자동 보안 검토가 프로세스 생성 전에 거절했다. 이후 새 reviewer JWT 발급·결속·승격·사고 처리를 시도하지 않았다.

새 subject용 짧은 JWT는 거절 전 preflight/등록 wrapper에서 메모리에 생성돼 원래 API의 임시 shm에서 제거됐다.
결속이 없어 이 subject의 인증 신원이나 권한은 성립하지 않는다. 실제 인증 거절 시험이나 관리자 승격 성공으로 계산하지 않는다.
이후 확인은 원래 운영자 자격만 사용했다. 현재 계정 생성 승인을 다른 사람의 신원·독립 심사 증거로 해석하지 않는다.

재개에는 지정 개발 subject에 대한 기존 개발 issuer 서명키 사용·자격 발급·공식 결속·명시적 관리자 부여 범위 승인,
또는 실제 발급된 유효 자격이 필요하다. 이는 더 높은 Kubernetes 권한 요청이 아니다. 결속·승격 후에도 원래 기여자 분리,
현재 권한·CAS·멱등·원자 감사와 사고 증거 대조를 그대로 적용한다. 사고 결정은 정상 측정 정산이나 외부 독립 심사가 아니다.
이번 공식 CLI5개·읽기 전용 DB 검증1개이며 신규 pytest0이다. 아래 이전 로컬 통과는 재가산하지 않는다.

## 신원 등록 구현 이력

2026-11-04 · 기반 `07ba32f3` · v0.829 후속 / schema067 유지.
[검증](../evidence/principal-registration-2026-11-04.json) · [기존 권한 관리](identity-diagnostics-contract.md) ·
[실제 driver 보존 상태](incident-source-driver-acceptance.md).

후속 [schema068 실제 중앙 공급·현재성 조회](incident-disposition-supply.md)를 완료했다.
아래 로컬 구현의 실제 계정 등록·독립 심사 적용은 아직 남아 있다.

관리자가 API/CLI로 같은 tenant의 새 principal을 등록할 수 있다.
등록은 로그인 자격 발급·OIDC 결속·관리자 승격·프로젝트 가입과 다르다.
이 경로와 기존 DB-owner 결속/역할 변경을 연결해, 사고 기여자와 다른 신원의 기존 driver 심사를 로컬에서 검증했다.
실제 pilot 계정 생성이나 독립 최종 사고 결정·예약/Credit 해제를 수행한 것은 아니다.

## 등록 계약

`POST /api/v1/principals`는 현재 tenant 관리자의 bearer, `Idempotency-Key`, `If-None-Match: *`가 필요하다.
입력은 내부 식별명 `subject`와 감사 사유 `reason`뿐이다. 식별명은 공백/제어문자 없는 1~128자이며 Unicode를 허용한다.
OIDC의 opaque subject와 같아야 할 필요는 없다. 사유는 공백뿐인 문자열이나 NUL을 허용하지 않는다.
tenant·UUID·token·issuer·역할·membership을 입력에 추가하면 거절한다.

서버가 UUID를 만들고 `disabled=false`, `policy_admin=false`, `revision=1`로 등록한다.
응답201은 공개 principal6필드와 ETag뿐이며, 성공/오류/조회에 no-store/no-cache를 적용한다.
프로젝트 membership, quota/Credit, 외부 신원과 로그인 자격은 만들지 않는다.

기존 schema의 필수 `token_hash`에는 SHA256 hex와 일치할 수 없는 `unbound:<uuid>` 표식을 사용한다.
이는 비밀이나 bearer가 아니며, 공개 UUID·표식·식별명을 알아도 기존 hash 기반 인증에 사용할 수 없다.
OIDC 모드도 명시적 외부 결속 전에는 인증할 수 없으며 local token으로 fallback하지 않는다.

기존 tenant 배타 잠금과 현재 관리자 재검사를 멱등 조회보다 먼저 수행한다.
같은 키/입력은 원래 결과를 재생하고, 같은 키/다른 입력 또는 다른 키/이미 등록된 식별명은409다.
재생 응답은 등록 당시 영수증이며 현재 상태나 권한 허가가 아니다. 후속 변경 전 `principal show`의 현재 revision을 읽는다.
같은 식별명은 tenant마다 별개이며 다른 tenant의 principal을 채택하거나 노출하지 않는다.
신규 principal·기존 admin_commands·불변 감사는 같은 트랜잭션에서 commit/rollback한다.
감사 실패는 등록 전체를 되돌리고, commit 응답 유실 뒤 재시작은 같은 키로 원래 결과를 조회한다.

## 운영 순서

연결 설정은 기존 TLS/CA pin과 private token 파일 또는 credential context를 사용한다.
토큰·DB 비밀번호·IdP private key를 명령 인자나 출력에 넣지 않는다.

1. 현재 관리자가 `gpuctl principal create --subject engineer-2 --key register-engineer-2 --reason '사용자 등록'`으로 UUID를 받는다.
2. DB 소유자가 기존 `gpu-platform-identity bind --config <private-owner-config> --subject <검증한 외부 subject> --principal <새 UUID> --operator <현재 관리자 UUID> --reason <사유>`를 실행한다.
3. 실제 IdP가 발급한 유효한 access token으로 `gpuctl whoami`에서 같은 principal을 확인한다.
4. 필요한 프로젝트는 기존 `membership set`으로 명시적으로 가입시킨다. 관리자가 필요한 경우만 기존 `principal set`의 현재 revision/CAS로 별도 부여한다.

일반 사용자 실행에는 별도 quota/Credit·프로젝트 구성이 필요하다. 이번 등록은 그 자동 생성 기능이나 완결된 P2 사용자 여정이 아니다.

외부 결속은 현재 DB의 실제 소유자와 session user가 모두 일치해야 한다.
테이블 INSERT 권한이 있는 분리 API 역할이라도 결속 명령은 거절한다.
그 뒤 기존의 활성 동일 tenant 관리자/대상 검사·전역 issuer/subject 유일성·재배정 금지·원자 감사를 유지한다.
이미 결속된 신원을 덮어쓰거나 HTTP bootstrap/새 IdP/claim 기반 자동 승격을 추가하지 않는다.

별도 계정 등록만으로 독립 심사가 성립하지 않는다. 기존 사고 기여자 분리와 현재 역할 재검사가 그대로 적용된다.
로컬 연결 시험에서는 결속 전401, 결속 후 역할 부여 전403, 명시적 관리자 부여 뒤 기존 driver 심사,
같은 키 재생과 관리자 역할 철회 뒤403, 원래 기여자의 자기 심사409를 확인했다.
host/CUDA는 명시적 TEST이며 실제 pilot의 driver 보존 기록을 새 로컬 결과로 대체하지 않았다.
OIDC 제공자·서명키/JWKS도 TEST이며, 실제 서명 JWT 검증과 로컬 HTTP/새 PostgreSQL을 연결한 시험이다.

## 검증 결과

관련7전체파일 **186수집/실행/통과**, 신규34·실패/오류/skip/중복0이다.
네 묶음34/24/39/89의 정확 수집/JUnit ID·전후2,444 SHA쌍과 Ruff/format10·mypy9를 대조했다.
전체 **35,529수집만/전수 실행·통과0**이며 이전35,495 ID를 모두 보존했다.
첫 예비 실행의26통과/1실패는 TEST에서 읽기 위임 전 입력을 조회한 순서 오류였고 수정 후 고정 회귀에 합산하지 않았다.
수정된 연결/분리 역할의 별도1통과씩도186에 더하지 않았다.

분리된 실제 로컬 API 역할의 등록과 DB-owner만 허용되는 결속, 별도 CLI 프로세스→loopback HTTP→서명 JWT→
현재 DB 역할을 수용했다. 같은 키/식별명의8동시 요청, commit 응답 유실 뒤 재시작, 감사 실패 rollback,
입력/tenant/자가 승격 거절, 권한 철회 후 멱등 재생 거절과 기존 driver 심사·재무 불변을 검증했다.
현재 감사25참조·직전 실제 감사219참조와 SQL001..067/uv.lock·원본11/동결45/원래92를 보존했다.
보존35DB 비기동·실제 pilot 공급/계정·심사·회계/GPU 변경0이다.

## 사고 종결 후 남은 사용자 실행 수용

이번 변경은 신원 등록 결손과 기존 결속 도구의 DB 소유자 검사 결손을 보완한다.
최종 사고 결정과 기존 중앙 원장/Credit·quota·slot 원자 처리는 [schema068](incident-disposition.md)에 구현·공급했다.
지정 개발 계정의 공식 연결과 원래 사고의 최종 결정은 위 11월6일 실제 적용에서 완료했다.
미측정 사용량이나 기존 보류액을 실제 사용량/손실 상한으로 만들지 않으며, 과거 Unknown/Gap은 보존해야 한다.
현재 증거/source/boot 변경·정상 정산과의 경쟁·CAS/중복·응답 유실·감사 실패/재시작은 기존 로컬 시험이며,
실제 같은 키 재생과 원래 사고에 한정된 회계 변경도 대조했다. 다음은 같은 GPU의 새 정상 사용자 실행이다.
완료한 source 회전·Before/reboot·GPU 진단과 변경 없는 node 설치는 반복하지 않는다.
이어 실제P1 비영 정상 정산/다중노드·LWS→동일P2 사용자 여정→P3/고정RC를 수용한다.
