# P1 현재 admission 대조와 clone 보정 포함 offline 후보

**후속 실제 상태:** [정확 후보의 ARM891 단회 설치/실제 clone](owned-vma-clone-actual.md)를 완료했다.
아래 “미설치/계산 prefix”는 이 문서 작성 당시 이력이며 현재는 prefix9f9ca35e가 실제로 존재한다.
기존 검증 JSON을 소급 수정하거나 설치를 source/S1·정산 수용으로 올리지 않는다.

2026-10-23 · 기준 `8f6d1f7f09c8d2a818e650b5df28e09b444bfe45` · v0.829 후속 · schema064.
[검증](../evidence/p1-current-admission-and-corrected-candidate-2026-10-23.json) · [현재 상태](status.md).

## 실제 중앙 상태와 복구 계약의 적용 범위

원래 TLS CA/현재 권한·cluster/namespace·API Pod UID/spec/generation/Ready와 완료 parent/Secret을
전후 대조하고 기존 OIDC 주체로 GET7+GET6을 수행했다. 발급 토큰은 메모리에만 보유했고 새 원격 issuer,
Secret·TokenRequest·deployment·group·프로젝트를 생성하지 않았다. 원래 두 임시 터널의 종료(-15)도 확인했다.

- deployment `220a9ff9-5ffd-4b08-8e34-dab7c6e0fed2`: ExecutionUnknown/revision6.
- group `ccb70706-7b36-4c0e-a22f-82bac690c263`: ApiAbsent, 알려진 LWS UID
  `f3ee97b5-942d-4a4f-9880-9f6b02c06379`. Pod/API 부재를 물리 반환으로 해석하지 않는다.
- hold `f3c7dee0-b636-47b4-af23-05d760ddcb78`: Unknown/미소비180µC,
  Credit held180/charged0/exposure_blocked=true. quota6개 scope 모두 GPU reserved2/cap2다.
- metering sources `{}`, latest report 없음, release verified=false다. 현재 API 응답의 결핍이지,
  모든 host 원문/FD의 부재를 새로 증명한 결과가 아니다. source365 키/원문 반출은 하지 않았다.
- scope의 Ready/revision5 표시에도 expires_at은 `2026-10-13T13:22:04.999225Z`로 지났다.
  Ready 문자열을 유효한 현재 grant로 채택하지 않는다. 다른 scope는 Absent다.

현재 **저장소 코드 계약**과 대조하면 `CreditExecution.uncertain(tenant)`는 tenant 전체의 불확실성을
차단한다. 새 프로젝트/tenant로 우회하지 않는다. `UserServingRecoveryService.snapshot`의 cleanup-only
UID 복구는 group Unknown/lws_uid 없음 조건이며, 이번 ApiAbsent/이미 알려진 UID에 적용할 수 없다.
`stop_group`도 이미 발행한 그룹의 Unknown hold를 해제하지 않는다. `RuntimeAllocationRawRecovery`는
원래 서명 bootstrap/S1의 committed Close를 요구하며, 이미 커밋된 원문을 기존 outbox에 복사·전송할 수
있지만 존재하지 않는 native Close/서명·소유권을 만들어내거나 메타데이터만으로 채택하지 않는다.
일반 batch RecoveryService도 inference용 만능 복구 경로가 아니다. 이 비교는 현재 코드의 적용성 분석이며
실제 설치 모듈 전체 SHA를 새로 확인했다는 뜻은 아니다. events 조회의 로컬 projection은 `type` 대신
실제 `kind`를 읽지 못했으므로 이번 기록으로 이벤트 종류/CreateIssued 이력을 새로 수용하지 않는다.

현재 API는 원래 image tag `local-v0829-vma-2398b1e`/generation19다. 아래 후보와 혼동하지 않는다.
실제 GET13·Kubernetes 명령28 exit0·원래 driver2개 exit0이며 원격 쓰기0이다.

## 필요한 보정을 포함한 후보 — 실제 설치 아님

기존 source207a1cd 후보에는 이후8eb70ff의 **clone 효과 전 thread/pidfd 거절**이 빠져 있었다.
이번 source8f6d1f7 후보는 payload891 중 `runtime_rm_vma_clone.py`, `runtime_rm_vma_probe.py`만
그 후보와 다르고 나머지889개 SHA는 같다. 동일 완료 후보를 단순 재생성한 것으로 집계하지 않는다.

- `/tmp/gpf.VIDipszx/capsule-arm64/inputs.tar`, 138567680바이트,
  SHA256 `34d6d91ffa7820d4aba8aa4e287e75b2ffefe9738ae4e659fe955692d262cfec`.
- manifest SHA256 `2993f992d29481d35de0905cc2be1a1d171098079e0168ed43173860df9aca0b`.
- 계산 prefix `/var/lib/gpu-platform/runtime-pilot-9f9ca35ea7527eae181bf51bc575b2de`는
  **클러스터에 생성하지 않았다**. 이전 후보/실제 ARM890 설치는 보존했다.
- 공식 v6 입력, 제품wheel7/의존wheel31/ARM native3, regular46(artifact45+manifest1), payload891.
  개발 호스트의 `/tmp` 추출로45 artifact SHA/whole frontend/현재 wheel payload/lock export를 검증했다.
  native 도구161/upstream1409도 고정했다. ARM 코드 실행·host 설치는0이다.
- fresh AMD offline venv CLI27/import42/help3/pip check, 별도 fresh venv6개 VMA/clone import를
  `-I`와 실제 wheel SHA/venv 경로로 검증했다. 개발 의존 bridge는 쓰지 않았다.
  완료 startup TEST packet의 반복 생성·전송은 하지 않았다.

## 실제 실행한 관련 시험

다음9개 **전체 파일 475수집/475실행/475통과**, 신규0,1425phase, JUnit8.497초,
원래 pytest/driver exit0, 실패/오류/skip0·경고2다. 과거427/157/151을 더하지 않는다.

```
tests/test_runtime_rm_vma_probe.py
tests/test_runtime_rm_vma_clone.py
tests/test_runtime_rm_user_mapping.py
tests/test_runtime_rm_shared_probe.py
tests/test_runtime_rm_cleanup_probe.py
tests/test_runtime_rm_root_lifecycle_probe.py
tests/test_runtime_first_vma_preflight.py
tests/test_runtime_pre_reservation_inputs.py
tests/test_runtime_pre_reservation_transport.py
```

기존 root-owned devsafe Python으로 수행했다. 전체 프로젝트 수집/실행0·DB 시험/새 PG0·실제 GPU/S1
양성 시험0이다. source4123파일은 실행/빌드/시험 동안 동일했고 제품·TEST 코드 신규 변경은 없다.
문서 갱신 이후 파일 수를 이4123과 혼동하지 않는다. 감사187참조/SHA는 연결된 검증에 기록했다.
보존35DB 접근/시작/migrate0·SQL001..064/uv.lock/원본11/동결45/역사 Raw·Gap 변경0이다.
마무리 검토에서 두 감사 파일 SHA와187/229개 전체 참조의 바이트/SHA를 다시 확인했다.
원래4123파일 중 의도한9개 문서만 달라졌고 나머지4114개는 동일하다. 새3파일도 설계/증거뿐이다.
추가한 상대 링크27개·증거 JSON·diff 공백/변경 범위를 검증했고 문서만의 변경으로 pytest를 재실행하지 않았다.

## 다음 개발·시험

저장소 장애는 [원래 두 volume healthy/RW3 복구](longhorn-replica-placement-diagnosis.md)로 해소했다.
그 이후 실제 GET7에서도 Unknown180/quota/API identity가 유지됐다. 하지만 그것이 새 GPU admission이나
물리/fence 증거는 아니다. **P1-O3/R2**는 정상 admission과 원래 source/FD custody를 갖춘 전향적
실행창·독립 증거 또는 구체적인 위험 분리를 먼저 확보하고, 필요한 보정 후보의 단회 공급 후 같은
사용자/source/epoch/holder의 post-arm VMA/clone→S1/Raw COMMIT/archive/headACK/유실/재전송/current와
적격 allocation/end/fence·비영 GPU 중앙 정산·다중노드를 실제 연결하는 것이다.
모든 역사 Unknown이0이어야 한다는 새 종료 조건은 추가하지 않지만 기존 hold를 임의로 풀거나
새 프로젝트로 회피하지 않는다. 동일 설치P2와 P3의 실제 DB/archive 무결성·공동 복구/RPO-RTO·
동시/in-flight·최종 전체 회귀/RC가 남는다. **첫 배포판 미완료**다.
