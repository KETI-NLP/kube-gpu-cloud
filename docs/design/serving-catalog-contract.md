# v0.64 — 서명된 추론 수용 자료·파일 catalog

후속 v0.66: [독립 live witness·전체 UID graph 검증기](serving-witness-contract.md)와 운영 root 회수·CLI를 추가했다. 실제 측정 observer/reader 권한과 GPU 수용은 아직 필요하다. 기본 catalog/실행 gate는 비활성이다.

후속 v0.65: [독립 요청 종료·복구](invocation-recovery-contract.md)를 중앙에 연결했다. catalog/registry 교체 자체는 여전히 Unknown을 해소하지 않는다. 별도 수용된 관측자와 durable request fence 증거가 필요하며 실제 provider는 미확인이다. 아래는 v0.64 이력이다.

2026-09-19, 기반 `ae00c70`, R-04c3b3의 **로컬 검증기·adapter·운영 검토 도구**를 구현했다. [등록/호출 권한](serving-backends-contract.md)에 연결한다. 실제 GPU 수용 자료, 독립 live witness 구현, 운영 배포는 아직 없다. `serving=false`와 기존 launch gate는 유지하며 기본 서버는 catalog를 구성하지 않는다.

## 무엇을 신뢰하는가

파일/hash의 존재는 수용을 뜻하지 않는다. 서버 운영자가 별도로 관리하는 private catalog가 검토자 Ed25519 공개키·issuer UID·epoch와 **현재 승인한 bundle의 정확한 바이트 SHA256**을 지정한다. 검토자는 실제 시험 원본을 독립적으로 검토하고 별도 private key로 서명한다. 서버·사용자는 검토자의 private key를 갖지 않는다. 서명 domain은 `gpu-platform:serving-acceptance:v1` 뒤 NUL이며 usage/release/관측 서명과 다르다.

이 구현은 신뢰한 검토자의 증언과 원본 무결성을 검증한다. 로그 의미를 자동 분석하거나 실제 GPU 시험을 대신 수행하지 않는다. 키 소유자가 거짓 보고서에 서명하는 문제를 암호학으로 해결했다고 주장하지 않는다. 테스트는 매번 폐기되는 키와 `fixture_only` 원본을 사용하며, 이 키·문서를 운영 trust root에 등록하면 안 된다.

신뢰 경로는 운영 root → 승인 bundle digest·검토자 키/epoch → 서명된 configuration digest·시험 원본 digest → 현재 local CA/credential·group binding → 별도 live witness다. 사용자 등록 API는 계속 profile UUID·revision·reason만 받으며 URL/키/증거를 업로드하여 이 경로를 구성할 수 없다.

## 데이터 계약

정확한 JSON Schema는 다음 명령으로 생성한다. 새 설치의 console entry point는 `gpu-platform-catalog`이며 기존 개발 환경에서는 아래 module 실행을 사용한다.

```bash
python -m gpu_platform.entrypoints.serving_catalog schema
python -m gpu_platform.entrypoints.serving_catalog review --config /absolute/private/catalog.json
```

`schema`는 파일·DB·네트워크를 사용하지 않는다. `review`도 DB/네트워크·서명 생성·credential 발급·등록·GPU 실행을 수행하지 않는다. 성공은 `LocalReviewVerified`, `live_witness_verified=false`, `launch_authority=false`이며 공개 descriptor만 출력한다. 실패는 exit1과 고정 문구만 출력한다. credential·원본 자료·Pydantic 입력값/traceback은 출력하지 않는다.

| 구조 | 필드·검증 |
|---|---|
| catalog | contract=`serving-catalog-v1`, authority, profiles 1~32개; 중복 profile 금지 |
| authority | issuer_id, epoch UUID, 32byte Ed25519 public_key hex |
| profile | configuration, 현재 승인 acceptance_sha256, ca_file/token_file/bundle_file, artifacts 이름→절대 경로 |
| configuration | profile/group/LWS/cluster/namespace UID, 서로 다른 node UID2개와 같은 순서의 image SHA2562개, model=`trial-model`, model SHA256, 고정 IP HTTPS origin, CA SHA256, credential epoch·바이트 SHA256 |
| bundle | body, 64byte signature hex; body의 원래 JSON을 canonical 직렬화하여 서명 검증 |
| body | contract=`serving-acceptance-v1`, issuer/epoch, acceptance_id, trial_id, environment=`real-gpu`, configuration_sha256, started_at/completed_at/expires_at, checks |
| checks | model/two_node_ranks/completion/worker_recovery/cleanup의 서로 다른 원본 SHA2565개; 누락/추가 항목 거절 |

모든 모델은 알 수 없는 필드를 거절한다. JSON 중복 key도 거절한다. configuration은 검증·정규화된 모델의 canonical JSON digest이며 node/image 순서도 포함한다. UUID·모델·이미지·CA·credential 세대·endpoint 중 하나라도 바뀌면 새 수용 보고서와 운영 승인이 필요하다. 절대 경로 자체는 configuration digest에 포함하지 않지만, 현재 프로세스는 root 파일의 바이트 변경도 차단한다.

시간은 timezone을 요구한다. `started_at ≤ completed_at ≤ 현재시각 < expires_at`, 시작부터 만료까지 최대24시간을 적용한다. 과거 signed bundle이 유효기간 안에 있더라도 현재 승인 digest가 아니면 거절한다. `trial_id`는 정리까지 완료한 시험이고 현재 서비스 group_id와 달라야 한다. 운영 검토자는 시험 환경/이미지/모델이 대상 configuration과 같은지 검토해야 하며, 정리된 시험 그룹을 살아 있는 그룹으로 재사용하지 않는다. 시간 제한은 첫 계약의 보수적 값이며 장기 운영 재수용/갱신 정책은 별도 티켓이다.

원본 5개는 각각 최대1MiB다. 원본 내용을 자동 판정하지 않으며 검토자가 확인해야 할 기준은 다음과 같다.

| 원본 | 독립 검토의 필수 내용 |
|---|---|
| model | 모델 manifest/hash, 양 rank의 실제 모델 로딩, 이미지 digest·GPU/runtime와 실패 여부 |
| two_node_ranks | 서로 다른 node UID, 전체 LWS/StatefulSet/Pod owner UID graph, rank/world size, 실제 GPU 연산 참여 |
| completion | 고정 모델의 요청·응답, 양 rank 실행 근거, 기한·호출 ID, 실패/중복 여부 |
| worker_recovery | worker 장애 주입, 기존 요청의 처리 판정, 새 Pod UID·rank 재확인과 재호출 결과 |
| cleanup | 시험 group/Pod UID 및 관련 시험 자원 정리 확인; 별도의 물리 GPU 반환/정산 authority를 대체하지 않음 |

현재 실환경에는 이 형식으로 수용·서명·승인한 자료가 없다. 기존 CPU/LWS Ready 자료를 여기에 대입하지 않는다.

## 실행과 변경 경계

`AcceptanceFiles`는 크기 제한·현재 UID 소유·regular file·최종 경로 O_NOFOLLOW를 적용한다. root/bundle/artifact/token은 group/world 권한이 없어야 한다. CA는 공개 읽기를 허용한다. token은 최대16KiB의 출력 가능한 ASCII 비공백 bearer이며 hash는 개행을 포함한 파일 원본 바이트 기준이다. root는 최대1MiB, profiles 최대32개다. symlink/FIFO/초과 크기와 잘못된 JSON을 거절한다. 디렉터리 체인은 신뢰 운영자가 소유하고 보호해야 한다. 모든 상위 디렉터리/하드링크 격리까지 제공하는 sandbox로 주장하지 않는다.

`FileBackendCatalog(config_file, witness)`는 시작 시 모든 profile을 검증하고 고정 TLS client를 만든다. 실패하면 이미 만든 client를 닫는다. `resolve()`는 로컬 파일·시간·현재 group binding만 확인하며 원격 I/O/새 client 생성은 하지 않는다. DB transaction 안에서 부를 수 있고, live witness와 추론은 기존 application의 transaction 밖에서 실행한다. 종료 시 `close()`를 호출한다.

live witness는 `witness(configuration, group)` 신뢰 port로 반드시 제공한다. configuration의 model/image digest와 현재 node/owner UID graph를 독립 reader로 대조하고 기존 5초 witness 계약을 반환해야 한다. 단순 catalog echo/Pod Ready는 구현이 아니다. **이번에는 운영용 witness provider를 만들지 않았으므로 기본 `build()`/서버 설정에 자동 연결하지 않는다.** Python composition과 테스트에서 명시적으로만 주입할 수 있다.

```python
catalog = FileBackendCatalog(private_catalog_path, independently_verified_live_witness)
try:
    app = create_app(service, db.run, cursor_secret, completion_catalog=catalog)
    # 기존 서버 lifecycle에서 app을 실행한다.
finally:
    catalog.close()
```

각 resolve, witness 전후, completion 전후에 현재 root/bundle/원본/CA/token·기한·group 신원을 다시 검증한다. token은 transport에서 O_NOFOLLOW로 읽은 **동일 바이트**를 hash 대조한 뒤 Authorization에 사용한다. CA도 검증한 PEM 바이트로 SSL context를 구성한다. 파일을 검사한 뒤 다시 읽어 다른 credential/CA를 보내는 간격을 줄였다. endpoint는 DNS 없이 정규화된 IP HTTPS origin이며 proxy·redirect·자동 retry를 사용하지 않는다.

원본·설정·권한이 바뀌어 검증에 실패하면 새 등록/전송 전에는503과 함께 durable intent를 만들지 않는다. 전송 후 실패는 기존 Unknown 규칙에 따라 결과를 보류한다. 만료는 물리 엔진 취소를 의미하지 않으며 이미 전송된 요청의 종료를 보장하지 않는다. 파일 복구·서버 재시작·새 수용·등록 교체로 Unknown slot을 해제하지 않는다. 이미 확정된 결과의 멱등 조회는 기존 현재 caller 권한 규칙을 유지한다.

root 파일을 교체하면 기존 인스턴스가 거절하며 검토 후 재시작해야 한다. 새 인스턴스의 descriptor가 DB 등록과 다르면 다시 승인 등록해야 한다. 기존 active generation1의 교체는 기존 CAS 규칙으로 revision3이며 token도 기존 규칙에 따라 회수한다. root를 잠시 바꿨다가 정확히 원복하면 원복 후 변경 이력을 감지하지는 못한다. 매 검사 시점의 승인 근거를 검증하는 계약이다.

## 운영 검토와 복구

1. [workstation1 건강/재등록 gate](workstation1-rebuild-handoff.md)를 통과하고 새 node UID와 controller 배치를 확인한다. 이 단계는 이번에 실행하지 않았다.
2. 별도 시험 group으로 실제 model/rank/생성/worker 복구/정리를 수행한다. 독립 검토자가 원본과 대상 configuration의 적합성을 확인한다.
3. 플랫폼 외부 검토자가 전용 key로 보고서를 서명한다. 운영자가 신뢰 키·현재 epoch와 정확한 bundle digest를 private root에 승인한다. 이 도구는 서명·승인을 자동 생성하지 않는다.
4. offline review를 통과한 뒤 별도 live witness 구현·권한·network 제한을 검토하고 서버 composition을 배포한다. 현재는 여기까지 운영 수용되지 않았다.
5. 재시작 후 tenant admin이 현재 revision으로 등록한다. 잘못된 승인/키 유출이면 등록 회수와 root/key epoch 교체를 수행하고, 진행 중인 요청은 독립 종료 증거가 확보될 때까지 보존한다.

DB backup 복구뿐 아니라 **catalog root까지 과거 버전으로 함께 되돌리고 프로세스를 재시작하면 로컬 검증만으로 rollback을 알 수 없다.** 외부 최신 epoch/승인 기록 대조와 credential 회전 없이 운영을 재개하지 않는다. 독립 key 관리·외부 rollback authority·자동 갱신·HA 갱신 전파는 이번 구현 범위가 아니다. 파일 삭제/서버 중지 역시 GPU 반환 증거가 아니다.

DB migration/API 경로 변경은 없다. migration001~040, 기존 원장/Credit/예약/실행 group, frozen45 자료·과거 DB23개·기존 Unknown attempt는 보존한다. 실제 클러스터 접속·설치·GPU 실행은 없다.

## 요구사항·검증·다음 티켓

| 요구/티켓 | 이번 구현과 검증 기준 | 남은 수용 |
|---|---|---|
| FR-49/50/87·R-04c3b3 | 다른 서명 domain/key/epoch·만료·이전 bundle 거절, config/UID/CA/credential 결합, 원본 바이트 교체 검출 | 실제 GPU 자료·독립 live witness·운영 배포 |
| FR-02/03/05/26·UR-02 | 사용자 등록 API에 증거 입력을 추가하지 않음, offline schema/review, 실패의 비밀 비출력 | 외부 reviewer key/epoch 관리·OIDC |
| FR-07/14/15/16 | 전송 전 무기록 차단, 전송 후 Unknown·slot·Credit/원장 불변, 수용 교체 후 명시적 재등록 | 독립 종료/취소·물리 반환·정산 |
| NFR-01/03 | DB 안 원격 I/O 없음, 잘못된 파일 유형/크기/권한, 재시작/기존 등록과 drift 비교, TLS credential 교체 경합 | HA·부하·외부 rollback 탐지 |

[파일/서명 시험](../../tests/test_serving_catalog.py), [DB/TLS 경합 시험](../../tests/test_serving_catalog_integration.py), [검증 결과](../evidence/serving-catalog-2026-09-19.json)를 따른다. 모의 증언을 실제 GPU 수용 건수로 계산하지 않는다.

다음 큰 묶음은 **R-04c3c 독립 호출 종료/회수 증거 계약**이다. 엔진의 durable request lookup/cancel receipt 지원을 먼저 확인하고, 미지원 상태를 명시적으로 유지한다. 현재 registry/시간 만료/Pod Ready·단순 부재만으로 slot을 해제하는 API를 추가하지 않는다. 외부 request/group/Pod/credential epoch·단조 sequence·서명된 종료 증거를 검증하고 전송 중 경합·receipt replay·복원·Credit 불변을 수용 기준으로 삼는다. 실제 runtime capability가 없으면 복구를 활성화하지 않는다. 실환경 GPU 수용과 독립 allocation/deadline/fencing은 별도 남은 gate다.
