# 실행 요청 중단 뒤 원래 기록과 현재 상태 조회

2026-11-06 · 기반 `9ff1f638` · v0.829 후속 / schema068 유지.
[현재 상태](status.md) · [남은 필수 작업](../handoff/sol-development/04-remaining-work.md) ·
[검증](../evidence/admission-restart-inspection-2026-11-06.json).

## 요청을 재발행하지 않는 복구 조회

기존 `admit_user_serving`은 예약·준비·경로·시작 요청과 NetworkPolicy CAS 전에 intent를 내구 저장한다.
응답 유실 뒤 재실행은 거절하지만, 운영자는 원래 파일과 현재 API를 직접 대조해야 했다.
공식 `inspect_user_serving_admission`이 이 조회를 제공한다. 기존 API의 GET만 사용하며 새 회계기나
재시도·취소·보류 해제·GPU 동작은 추가하지 않는다.

admission은 첫 HTTP 전부터 대상 배포·placement·revision·네 멱등 키의 SHA를 `admission-input.json`에
exclusive0600으로 쓰고 파일과 부모를 fsync한다. 저장 실패 시 첫 HTTP도 발행하지 않는다.
이는 원래 실행/관측 FD나 실행 권한을 복구하는 기록이 아니다. 기존 준비·현재 권한·CAS·원자 회계는 그대로다.

조회는 원래0700 디렉터리의 inode/소유자/mode와 파일별 inode·SHA를 고정한다. 파일은 단일 링크·
자기 소유·비공개·최대1MiB, 전체는96파일/8MiB로 제한하고 symlink·중복 JSON key·비정상 수를 거절한다.
backup 경로의 상위 디렉터리를 chmod하거나 실행 파일/자격 파일용 소유자 규칙을 원문 metadata에 적용하지 않는다.
모든 경로 성분을 NOFOLLOW로 열고 실제 비공개 leaf를 pin하며, 자격 파일의 기존 엄격한 읽기 규칙은 바꾸지 않는다.
기존 `preflight.json`이 있는 옛 형식도 읽되 파일을 생성·수리하거나 새 키를 발급하지 않는다.

저장된 요청과 응답의 순서·대상 ID·키를 대조하고, 현재 배포·그룹·경로를 두 번 조회한다.
원래 기록이나 두 관측이 달라지면 성공 보고를 거절한다. 같은 두 응답도 원자 snapshot이나
미래 실행 lease가 아니다. 현재 API의 권한 거절·장애는 absence로 취급하지 않으며 자동 재조회하지 않는다.
권한에 따른 자원 숨김도404일 수 있다. 따라서404가 실제 삭제나 요청 미발행을 뜻한다고 판단하지 않는다.

| 로컬 기록 | 보고하는 의미 |
| --- | --- |
| `response-recorded` | 원래 응답 파일이 있다. 새 실행 권한이 아니다. |
| `intent-only-outcome-unknown` | intent는 있지만 응답이 없다. 현재 상태가 진행됐어도 원래 요청의 commit을 확정하지 않는다. |
| `no-intent-recorded` | 해당 중앙 단계의 intent 파일이 없다. 물리 실행 부재를 증명하지 않는다. |

NetworkPolicy CAS의 intent/응답 유실도 별도로 표시한다. 현재 정책을 조회·패치하지 않는다.
그룹·경로404는 해당 조회에서 관측하지 못했다는 뜻뿐이다. 결과의 실행·물리 반환·회계 권한은 항상 false다.
전체 binding·자격·멱등 키·원문은 출력하지 않는다. 원래 transcript와 Unknown은 그대로 보존한다.

## 운영 명령

기존 설치자 도구와 같은 Python 제품 환경에서 실행한다. 통합 sequence의 원래 admission 디렉터리는
`SEQUENCE_DIRECTORY/admission`이다. 토큰은 현재 허용된 비공개 파일을 지정하며 채팅에 붙여넣지 않는다.

```bash
python -m scripts.inspect_user_serving_admission \
  --url https://PLATFORM_API --ca PRIVATE_CA_FILE \
  --owner-token PRIVATE_OWNER_TOKEN --operator-token PRIVATE_OPERATOR_TOKEN \
  --deployment-id ORIGINAL_DEPLOYMENT_ID --directory ORIGINAL_ADMISSION_DIRECTORY
```

이 명령은 새 process에서 조회만 수행한다. 결과를 원래 parent/FD 채택이나 `admit_user_serving` 재실행에
사용하지 않는다. 중지가 필요하면 기존 공식 stop의 현재 권한·revision·멱등 키를 별도로 적용하고,
Unknown은 기존 정상 증거 또는 공식 사고 처리로 결정한다. 새 권한이나 `.local` 복구 어댑터가 필요하지 않다.

## 검증 결과

관련6전체파일은 **246수집/실행/통과·신규43**, 실패/오류/skip/중복0·경고2다.
실행 중2,490 source SHA가 불변이고 새 `/tmp` PG를 종료했다. 이후 한 TEST 단언의 줄바꿈만 정리하고
전체 TEST AST 동일·제품 소스 불변을 대조한 뒤 해당 사례1개를 재검증했다. 고유246을247로 늘리지 않는다.
Ruff/format3파일·mypy2파일과 원본11/동결45/내구92·SQL068/lock·보존35DB 비기동을 대조했다.
전체 저장소 수집/전수 실행과 설치본-only 시험은 이번0이다. 로컬 source bridge를 사용했다.

중앙 네 단계와 NetworkPolicy 응답 유실, 첫 기록 저장 실패, 실제 API의 권한 철회와404 숨김,
원래 기록/그룹 신원 변경·현재 조회 경쟁·동시 독자·별도 CPU process 재시작·엄격 JSON·경로/용량 한도를 검증했다.
최초 TEST SQL 정렬 오류1, JSON 거절 형식 정규화 전 실패1과 예비38통과는 최종246에 더하지 않는다.
실제 backup 경로 적용성 실패를 발견한 뒤 자기 pytest PID만 중단한56통과/단언2실패도 보존했다.
두 단언은 기존 권한 숨김404를403으로 기대한 TEST 오류였다. 제품 권한 정책을 바꾸지 않았다.

## 수용 범위와 다음 작업

새 `/tmp` PostgreSQL과 실제 로컬 API를 사용하며 Kubernetes·native/GPU 응답은 TEST다.
실제 보존된 원래 admission29파일에 새 판독기를 읽기 전용 적용해 옛 형식과 네 단계의 ID/키 연결을 대조했다.
입력은 불변이고 원래 사고를 다시 열지 않았다. 이 대조의 원격 API/GPU 호출은0이며 현재 실행 권한을 검증한 결과가 아니다.
새 명령은 실제 클러스터에 공급하지 않았고 정상 GPU 계산·비영 정산 수용을 대신하지 않는다.
조회 도구의 공급을 정상 GPU 시험의 추가 선행 gate로 만들지 않는다.
다음은 기존 임시 guard2의 정확한 원래 UID 조건 철회 범위 확인 뒤 새 정상 사용자 GPU 수용,
지원 다중노드 P1, 같은 설치 P2와 P3/고정RC다. 종결된 원래 사고나 source/driver 작업을 반복하지 않는다.
