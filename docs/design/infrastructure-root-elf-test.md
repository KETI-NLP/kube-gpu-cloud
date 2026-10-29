# 인프라 실행파일 시험의 root 소유 ELF와 사용자 child 분리

## 원인과 변경 계약

기준 HEAD는 `0e177ec71058b1cccdf5bfb6ae7038f57b92bc0d`, 개발 v0.829 후속/schema064다. 제품915파일 SHA `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`와 기존 공급은 그대로다. [검증 기록](../evidence/infrastructure-root-elf-test-2026-10-30.json)은 이전 중단·관련 회귀·전체 수집을 분리한다.

잔여 개발 회귀에서 `test_actual_local_cached_executable_rejects_FD_identity_drift`와 `test_actual_local_original_executable_and_pidfd_not_host_GPU_custody`가 실패했다. 제품 `_InfrastructureExecutable`은 원래 프로세스의 실행 ELF가 root 소유·일반 파일·쓰기 제한·해시 일치인지 검사한다. 두 TEST는 `--copies` venv의 사용자 소유 Python ELF를 root 소유로 가정했다. 해당 guard의 정상 거절이며 제품의 root-owner 검사를 낮출 근거가 아니다.

실제 회귀와 같은 host PID namespace `4026531836`, UID1000에서 venv Python 소유자1000·system `/usr/bin/python3.12` 소유자0·둘 다0755·동일 SHA `e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f`를 확인했다. 기본 sandbox에서 보이는 namespace-mapped UID65534를 실제 host 소유자로 판정하지 않았다. 조회만 했으며 sudo/chown/설치/권한 변경은 없다.

`tests/test_runtime_gpu_infrastructure.py`의 두 시험과 새 공유 fixture만 보정했다. `sys.base_prefix`의 같은 major/minor Python ELF를 선택하고 실제 root 소유·일반 파일·실행 가능·setuid/setgid/그룹·전체 쓰기 금지를 확인한다. 그 파일을 `-I -B`로 실행하는 자기 CPU child는 원래 사용자 UID여야 한다. 파일 소유권과 프로세스 권한을 구분하며 host GPU participant·Root/물리 반환 권위는 만들지 않는다.

실제 원래 ELF/pidfd·동일 해시·FD ctime drift 거절·5회 현재성·다른 FD 거절·원래 child 종료 후 거절을 유지했다. 원래 assertion 표현3개는 그대로이며 ready 검사는 fixture로 이동했다. fixture 소유권/모드/동일 UID 단언3개를 추가했다. 두 함수·fixture·필요 import 외의 AST와 나머지4486파일 SHA는 문서 갱신 전까지 동일했다. 제품/script/새 TEST case 추가는 없다.

## 실제 결과

| 실행 | 결과 | 수용 경계 |
| --- | --- | --- |
| 이전 잔여 개발 회귀 | 계획8,464; 종료56묶음; 선택3,459; exit0 고유3,331통과 | call2실패; 비정상2묶음 부분74통과 제외; 전수 미완료 |
| 보정 뒤 관련4전체파일 | 289수집/289실행/289통과; 실패·오류·skip0; 경고2 | 같은4487 SHA; JUnit28.465초; 새PG pidfile/프로세스0 |
| 보정 뒤 전체 목록 | 32,240수집; 이전 ordered ID와 동일 | collect-only; 전수 실행0 |
| 실제 소유권 거절 진단 | 사용자 소유 venv ELF는 계속 거절·FD 수 불변 | 진단1은 pytest 수에 가산0; root-owner 투영/권한 상승0 |

관련 파일은 GPU infrastructure/allocation end, CRI peer, scoped runtime guard다. 실제 자기 CPU/pidfd/ELF 검사와 명시적 TEST PID1/Kubernetes/Root/GPU/중앙 양성 투영을 구분한다. 실제 cluster/GPU 또는 P1/P2/P3/RC 수용은 아니다.

이전 중단 감사971참조를 재확인했고 SHA는 `df3e93b28e053042191c9de8e879c9a1e05cb90e0d1f46bf3ef7017efb08fafc`다. 새 관련·수집·source/소유권 진단 감사30참조 SHA는 `1ad473be7d6692155038425f02088b6915b8baaa7e222cb6de6b2ceba1577ae2`다. 모든 원래 실행은 종료했다. 이전 소스3,331통과와 부분74 제외를 현재 전수 수용에 합치지 않는다. 실패/중단/미실행을 포함한 남은 개발 목록은5,133개다.

## 보존과 다음 단계

기존 고정 TEST 도구·같은 공개 native 입력·새 private `/tmp`만 사용했다. 원래 종료 묶음의 중복 공개 TEST ELF1개/15,318,811바이트는 backup archive에 해시 검증·복구 가능하게 보관한 뒤 해당 임시 사본만 정리했다. 새 관련 fixture는4,177,920바이트이며 Go cache 추가 회수0·관측 원문/DB/키/정본 native 이동0이다. 루트 여유10GiB·종료 fixture2GiB 제한을 유지한다.

이번 제품/script/SQL001..064/uv.lock/원본11/동결 자료 변경0·보존35DB 접근0·실제 cluster/GPU/Secret/PVC/Unknown/Credit/slot 변경0이다. 사용자 삭제 전 `/tmp` 원문·자격을 복구했다고 주장하지 않는다. 문서는 모든 실행·수집·감사 종료 뒤 갱신했다.

다음은 명시적 잔여 개발 회귀와 발견 결함 보정이다. 미해결 host 읽기 범위 해결 뒤 같은915 실제 Root/진행 중 IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 source/S1/raw/archive/headACK/current 및 비영GPU/LWS/지원 다중노드 중앙 usage/release·원장·Credit 정산 → 동일P2/P3/RC·고정 최종 전수가 남는다. 이전 privileged 조회 거절의 재시도/SSH/다른 Pod 우회·높은 kubeconfig 요구·과거 Unknown 전체 해제·관리 이동/선택 기능 추가는 하지 않는다. 첫 배포판은 미완료다.
