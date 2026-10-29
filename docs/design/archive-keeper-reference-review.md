# FD 보관자 직접 참조 목록의 누락 보정

## 원인과 변경

기준 HEAD는 `07eac22eaa89614cde4c35343441fd523cb7189c`, 개발 v0.829 후속/schema064다. 제품915파일 SHA `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`와 기존 offline 공급은 그대로다. [검증 기록](../evidence/archive-keeper-reference-review-2026-10-30.json)은 개발 회귀 중단과 보정 뒤 관련 시험을 분리한다.

공식 실행파일을 설치한 회귀 환경에서 잔여16,492개를 검증하던 중 `test_current_first_party_archive_reference_inventory_is_reviewed`가 실패했다. 이미 제품에 있는 `runtime_native_fd_keeper.py`의 `subprocess` import가 명시적 검토 목록에서 빠져 있었다. archive 파서가 새로 활성화됐다는 증거나 제품 실행 실패로 판정하지 않는다.

해당 보관자의 유일한 `Popen`을 검토했다. 기존 Python 실행파일의 `-I -B -c` 고정 bootstrap, 제어 socket FD 하나, `close_fds=True`, 최소 환경 `LANG=C`, 표준 입출력 DEVNULL을 사용한다. bootstrap은 자기 `NoNewPrivs`를 설정하고 기존 `serve`를 호출한다. archive 해제·shell·사용자 명령을 추가하지 않는다. 기존 실제 handoff 시험은 manager6FD/keeper1FD, TLS·private FD 제외, native 사전 거절과 keeper 정상 종료를 검증한다.

`tests/test_nri_s1_archive_surface.py`의 정확한 전체 목록에 경로 한 항목과 검토 주석만 추가했다. 그 항목을 제거한 뒤의 AST는 이전과 같고 기존 단언·시험 함수는 모두 유지된다. wildcard/부분집합 허용·probe/제품 변경·CVE 면제는 없다. 나머지4484파일 SHA는 문서 갱신 전까지 동일했다.

## 실제 시험과 증거 수준

| 실행 | 실제 결과 | 경계 |
| --- | --- | --- |
| 보정 전 잔여 개발 회귀 | 계획16,492; 종료219묶음; 선택8,284; exit0 고유8,028통과 | 원래 call1실패; 비정상4묶음의 부분126통과 제외; 전수 미완료 |
| 보정 뒤 관련5전체파일 | 126수집/126실행/126통과; 실패·오류·skip0; 경고6 | 같은4485파일 SHA; JUnit198.638초; 새PG pidfile/프로세스0 |
| 보정 뒤 전체 목록 | 32,240수집; ordered ID 이전과 동일 | collect-only; 전체 실행0 |
| 새 프로세스의 실제 source probe | 486소스 해시 확인; 비활성 직접 참조11/활성0 | keeper를 활성 import하면 기존 `S1ArchiveActiveDirectReference` 거절; 진단2는 pytest 수에 가산0 |

관련 파일은 archive surface, kubelet manager, native FD keeper, observation handoff/lifetime이다. 실제 자기 CPU/pidfd/SCM·부모 소실·경쟁·로컬 TLS와 native 거절을 검사한다. Root/GPU/중앙 승인 양성은 TEST이며 실제 GPU·fence·P1/P2/P3 수용은 아니다. probe의 동적/native 도달성은 여전히 `unproven`, archive CVE 수용·설치 권한은 false다.

원래 중단 감사 SHA는 `287423dce15d9ca776353508c67558bcaa82b5ce9a75abfdf0b1acc22d1f50b0`이다. 기존3,821참조를 다시 확인했고 새 관련·수집·source 감사30참조 SHA는 `61b6d6edafacca6ad444d458d4474bc5efb0f944a673322ecaaaf2c4e0885ee2`다. 모든 원래 실행은 종료했다. 이전 소스8,028통과와 부분126 제외를 현재 전체 수용에 가져오지 않으며, 남은 개발 목록8,464개는 실패/중단/미실행을 포함한다.

## 임시 공간·보존·다음 단계

새 private `/tmp`와 기존 고정 TEST 도구만 사용했다. 원래 종료 묶음의 중복 공개 TEST ELF41개/723,763,298바이트와 파생 Go cache14,470파일/1,142,258,415바이트는 backup archive에 복구 가능하게 보존·해시 검증한 뒤 해당 원래 임시 사본만 정리했다. 관측 원문·DB·키·정본 native는 이동/삭제하지 않았다. 새 관련 fixture는34,844,672바이트다. 루트 여유10GiB·종료 fixture2GiB 제한, 실행별 등록 경로만 사용하며 과거 `temporary.json` 전체를 한 prefix로 가정하는 전역 스캔 도구는 재사용하지 않는다.

이번 제품/script/SQL001..064/uv.lock/원본11/동결 자료 변경0·보존35DB 접근0·실제 cluster/GPU/Secret/PVC/Unknown/Credit/slot 변경0이다. 사용자 삭제 전 `/tmp` 원문·자격을 복구했다고 주장하지 않는다. 문서는 관련 실행·수집·감사 모두 종료한 뒤 갱신했다.

다음은 명시적 잔여 개발 회귀와 발견 결함 보정이다. 실제 단계는 미해결 host 읽기 범위 해결 뒤 같은915의 Root/진행 중 IO·컨테이너/host 복구 및 적격 allocation/end/fence → 같은 실행의 source/S1/raw/archive/headACK/current와 비영GPU/LWS/지원 다중노드 중앙 usage/release·원장·Credit 정산 → 동일 설치 P2 → P3/RC·고정 최종 전수다. 이전 privileged 조회 거절의 재시도/SSH/다른 Pod 우회는 하지 않았고 높은 kubeconfig 부족으로 판정하지 않는다. 과거 Unknown 전체 해제·동일 공급/관리 이동·선택 기능을 새 종료 조건으로 추가하지 않는다. 첫 배포판은 미완료다.
