# 사고 복구 키 호환성과 유지보수 백업

2026-11-04 · 기반 `49b2b0ea` · v0.829 후속 / schema067 유지.
[직전 노드 설치](incident-node-installation.md) · [검증](../evidence/incident-maintenance-readiness-2026-11-04.json).

후속 [실제 Before와 중앙 Prepared](incident-maintenance-before.md)에서 수정967의 양 노드 공급과
원래 키의 실제 CLI 기록·공식 사전 고정을 완료했다. 아래 미공급 표기는 이 준비 증분 당시의 이력이다.

기존 source의 바이너리 개인 키를 사고 복구 도구가 그대로 읽도록 수정했다.
실제 두 노드의 원래 키4개는 영속 private 파일이며 등록 공개 키·원래 파일 SHA와 일치했다.
유지보수 영향 범위의 PostgreSQL5개를 읽기 전용으로 백업하고 새 `/tmp` PostgreSQL에만
격리 복원한 뒤 모든 테이블·시퀀스를 재시작 전후 대조했다. archive PVC5개도 원본과 대조했다.
키 수정은 로컬 구현이며 중앙·노드의 기존966 설치본에는 아직 공급하지 않았다.

## 기존 키 형식과 도구 수정

기존 `runtime_release_material`은 Ed25519 개인 키를 원래32바이트 파일로 저장하지만,
새 사고 CLI 세 곳은 ASCII hex로만 읽었다. 실제 원래 키를 읽는 첫 검사에서
`UnicodeDecodeError`가 발생했다. 키를 새로 만들거나 변환 파일로 복제하지 않았다.

공유 `incident_keys.decode_private_key`가32바이트 원본과 기존64자리 hex 입력을 수용한다.
바이너리는 앞뒤 공백과 비ASCII까지 원래 bytes로 보존하고 메모리에서만 hex로 표현한다.
잘못된 입력은 원문을 포함하지 않는 `IncidentSigningKeyInvalid`로 거절한다.
maintenance/reboot/driver CLI가 이 함수를 사용하며 기존 private·symlink·hardlink·크기·
고정 FD·영속 파일시스템 검사는 유지한다. 서명 형식·source 등록·회계 경로는 바꾸지 않는다.

실제 키 검사는 기존 원본 파일의 root 소유·private mode·single link·ext4와 공개 키·파일 SHA를
두 노드에서 확인했다. 이 검사는 원래32바이트 의미를 적용한 읽기 어댑터로 수행했다.
키/token 반출·재생성·source 회전·새 journal은 없으며 새 CLI의 실제 설치 검증과 구분한다.

## 실제 백업과 격리 복원

| 원래 pilot | 실제 schema | 대조한 테이블과 시퀀스 | 원본 접근 |
| --- | --- | --- | --- |
| v0829-r2 | 067 | 151 | 공식 capture와 verify-full TLS |
| v0457 | 062 | 149 | verify-full TLS와 내보낸 MVCC snapshot |
| v0580 | 064 | 149 | verify-full TLS와 내보낸 MVCC snapshot |
| v0829 | 066 | 151 | verify-full TLS와 내보낸 MVCC snapshot |
| v0235 | 062 | 149 | 인증된 Kubernetes TLS exec와 원래 DB Pod의 Unix socket |

각 원본은 기존 migration 소유자 자격의 READ ONLY transaction으로 읽었다. 보존35DB와
혼동하지 않는다. 이5개는 이미 실행 중인 실제 pilot DB이며 원본 migrate·복원·SQL 변경은 없다.
현재 R2의 공식 restore audit는 원장·Credit 재계산과 원래 사고·Unknown/예약2·hold180 보존을
확인했다. 원래 위험 차단3개와 격리는 그대로이며 복원본에서 worker나 자격 발급을 시작하지 않았다.

v0235의 인증서는 2026-10-28에 만료됐다. 기존 TLS 연결은 SQL 전에 거절됐고 검증을 끄거나
인증서·설정을 교체하지 않았다. 원래 Pod UID와 Secret UID를 고정한 Kubernetes TLS exec로
그 Pod 내부의 명시적 Unix socket을 사용했다. 비밀번호는 원래 DB Pod 밖으로 내보내지 않았다.
이 경로는 과거 DB의 보존 백업이지 현재 배포판의 TLS 수용을 대신하는 경로가 아니다.

v0235는 물리 테이블895,434,752바이트로 임시64MiB 제한을 초과했다. 원본 변경 없이1GiB 상한,
정렬된 행별 SHA256의 스트리밍 대조와 동일한 UTC·C collation을 적용했다.4백만 행 규모에서도
행 원문 출력·전체 행 메모리 적재 없이 복원본을 대조했다. 덤프62,979,221바이트를 복원하고
재시작 후에도 같은149개 테이블·시퀀스 지문을 확인했다. 이 지문 계약은 다른4개에 재사용한
기존 restore audit의 JSON 행 지문과 구분한다.

초기 namespace 이름에 따른 schema061 가정은 실제062 조회로 보정했다. psql의 복합
`json_agg` 응답 줄바꿈도 단일 `jsonb_agg` 응답으로 보정했다. 이 중단들은 dump 시작 전이며
원래 READ ONLY session을 종료했다. R2 capture의 최종 출력에 남은 옛 파일명 때문에
wrapper는 exit1이었지만 공식 capture는 exit0이었다. 완성 bundle을 독립 검증하고 재백업하지 않았다.
최초 로컬 restore의 개발용 PG 도구 경로 오류는 PG 시작 전이었으며 제품은 설치본을 사용했다.

archive PVC5개는 API의 고정 archive mount만 읽었다. 원본 파일21개를 복사 전후 SHA로
대조하고 로컬 tar 내용을 별도로 확인했다. 다른 Secret·키 파일을 섞거나 클러스터에 복원하지 않았다.
덤프·원문 복사본은 backup 볼륨의 owner0700 디렉터리/0600 파일로 보존하며 커밋하지 않는다.
임시 복원 PG는 모두 종료했다. 실제 RPO/RTO와 정상 비영 정산을 포함한 P3 수용은 별도다.

## 관련 시험과 보존

고정 관련5전체파일은 **185수집·185실행·185통과**, 신규40·실패/오류/skip/중복0이다.
원래 material 생성물→reader→등록 공개 키, 바이너리 bytes 보존, hex 호환, 잘못된 입력의
비노출, 파일 경계, signed journal 재개와 reboot CLI의 고정 dispatch 연결을 검증했다.
GPU/커널 전환/실제 reboot 양성은 TEST이며 실제 하드웨어 호출은 없다.

전체 **35,447은 수집만 / 전수 실행·통과0**이다. 이전35,407 ID를 보존했고 예비·중복·과거
통과를 합산하지 않았다. collection/JUnit 정확 ID·전후2,440 source SHA·Ruff/format5·mypy4를
확인했다. 실제 백업·복원/키 읽기 결과를 pytest 통과 수에 더하지 않는다.
SQL001..067/uv.lock·원본11/동결45·원래92 SHA쌍·보존35DB 비기동을 대조했다.
감사176참조 SHA는 `05f9be76b2764ea5c903b8e40077ed3fd9cc5c5c33a4c306962f9883c5c85fef`다.

사후 원래 API·node/boot/helper·guard·gateway와 source9 등록4행은 그대로다.
GPU예약2·hold180·slot0·active command0을 gp_api READ ONLY/verify-full TLS로 대조했다.
실제 재부팅·GPU reset·서비스 변경·장치 재수용·사고 회계/예약 해제는 없다.

## 다음 개발과 실제 수용

키 수정의 필요한 노드 공급을 묶어 실제 Before/단회 Dispatch/After와 source 전환·driver의
장치 재수용을 연결한다. 동시에 독립 최종 심사와 기존 중앙 운영 부담·hold/quota/호출 slot의
원자 사고 종결을 완성한다. 이번 백업·키 확인만으로 유지보수 또는 회계 권한을 부여하지 않는다.
완료한 백업·설치·routine 승인을 반복 조건으로 만들지 않고 실제 사고 종결까지 이어간다.
그 뒤 실제 새 GPU 비영 정상 정산·다중 노드 학습/LWS→동일 설치P2→P3/고정RC를 수용한다.
