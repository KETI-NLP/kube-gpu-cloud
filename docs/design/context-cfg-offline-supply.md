# resolver CFG 보정본의 정확 offline·중앙 공급 준비

2026-10-24 · 개발v0.829/schema064 · 빌드 기준 `cd861b7d682873e03ba621d106c4da0cf1172909`.
[검증](../evidence/context-cfg-offline-supply-2026-10-24.json) · [현재 상태](status.md).

후속 [실제 ARM 비활성 설치·정리](context-cfg-arm-inactive-install.md)는 완료했다.
중앙image의 공식 노드반입/전환은 아직 남는다. 아래 미설치/다음 ARM 계획은 준비 시점의 이력이다.

## 변경과 완료 범위

[CFG 보정](context-unattached-verifier.md)의 제품1모듈
`gpu_platform_agent/rm_mapping_context_program.py`만 기존0fabe6c6 설치 payload와 다르다.
기존 설치를 반복하거나 옛 산출물에 최신 소스 이름을 붙이지 않고 공식 경로로 wheel7·
native pair2·AMD64/ARM64 V6 캡슐과 개발 호스트 중앙 후보 image를 새로 준비했다.
추가 제품/TEST/SQL·회계기 변경은0이다. 이전 Spark의 실제27map/14비장착 수락은
앞선 검증이며 이번에 BPF를 재실행하지 않았다.

현재897 payload canonical SHA는
`209b6e2e78c767b983c755770918c93e602b49292012b2a48b42899b9b9b9bdb`다.
새 설치prefix는 `/var/lib/gpu-platform/runtime-pilot-209b6e2e78c767b983c755770918c93e`이며
실행 호스트에는 아직 생성하지 않았다. root `/tmp/gp-cfg-offline.h8CZitV1` 아래 산출물을
보존한다. 과거 HEAD용 일회 공급 guard는 재생하지 않는다.

## 산출물과 입력 보존

| 산출물 | byte | SHA256 |
| --- | ---: | --- |
| AMD64 V6 `capsule-amd64/inputs.tar` | 144066560 | `c6902dc6d12f788dc3c4405071f5d1e34084c346ff0488d4d351b81fac014fe8` |
| ARM64 V6 `capsule-arm64/inputs.tar` | 138588160 | `8f22444109688e14c7993a7be274eead35d9ba1d55e2d0ac97ed27e04ba5bbbf` |
| 중앙 `image-current/runtime.tar.gz` | 132261901 | `b71af17bb18f5a0efda9733d86b4c130259379b3993f0a156d0251e5918cdcb4` |

각 V6는 artifact45+manifest1개·제품wheel7·의존wheel31개이며 전체897파일과 최신
frontend 입력을 결속한다. AMD/ARM manifest SHA는 각각4391a46d/b8807dc1이다.
uv frozen export/현재 lock·requirements 일치와 모든 stage artifact SHA를 확인했다.
공식 generate/build_pair를 사용했고 **native ELF6개는 이전과 모두 바이트 동일**하다.
새 kernel/native 기능으로 부르지 않는다. 빌드 도구161개·upstream1409개를 보존했다.

새 로컬 tag는 `gpu-platform-pilot-runtime:local-v0829-cfg-209b6e2e78c7`, config ID는
`sha256:9b591ea4f01f0491919dd6dbfc6840fbc780d7cab95bc523b81b819cbbc43746`다.
공식 Containerfile·고정 local-v0350 base에서 pull=false/network=none·빈 Docker 자격 설정으로
빌드했다. 기존41개 image ID와 base layer prefix를 보존했고 tar config·tag와 gzip roundtrip을
검증했다. registry digest/RC 승격·클러스터 반입·실제 중앙 전환으로 표현하지 않는다.

## 설치 바이트와 보정 기능의 로컬 검증

AMD64 새 wheel-only 환경에서 공식 CLI27·runtime import42·복구help3·pip check를
수용했다. 제품7/의존31은 offline wheelhouse에서 설치하고 개발 dependency bridge는0이다.
별도 새 wheel-only 환경의 cold 독자2개가 전체897파일과 핵심3모듈의 설치 경로/SHA를 확인했다.
보정된 resolver RETURN/ENTRY는 각각299/217명령·고정 SHA6f239223/68fd8b42와 같고
LDIMM64 후반을 명령으로 취급하지 않는 CFG에서 모든 명령이 도달 가능함을 확인했다.
실제 kernel load를 재실행한 검사가 아니다.

기존 공개 합성39의 직접/자식/손자/부모 미확인×user cut2종=고유8조합도 cold 독자2개에서
원래 객체 identity·부모 미확인 None·false 권위 flags·FD집합 복귀로 확인했다.
TEST helper는 fixture 생성에만 쓰고 독자는 설치 모듈만 사용했다. 실제 source 재시작이나
자식 kernel capture·S1·GPU 정산 증거가 아니며 pytest 수에 합산하지 않는다.

중앙 image는 nonroot10001·read-only·cap-drop ALL·no-new-privileges·network none·
host mount0에서 공식 CLI27/import42/help3·pip check·전체897 payload를 검증했다.
별도15모듈 SHA·보정 resolver2의 동일 bytecode/도달성·계보/false flags·39frame/
358992byte·이전35/37·선언62link를 확인했다. 실제62link 장착은0이다.
ARM64는 캡슐/전체 artifact·payload/native/manifest 검증이며 ARM 실행 수용은 아직0이다.

## 최종 관련 회귀와 감사

안정된4204파일 SHA의 **8전체파일348수집/348실행/348통과**·1044phase·원래pytest/
driver exit0·JUnit22.904초/경고2다. 공식 install/runtime/generation/previous/resource imports,
캡슐·39 wire·CFG 회귀를 포함한다. 이전323/348과 합산하지 않으며 전체프로젝트전수/
새PG/SQLite0이다. 이번 제품/TEST 수정·새 Ruff/mypy 실행은0이다.
모든 빌드/캡슐/새 설치 독자/image/회귀 원래 driver가 exit0이고 새 cache 실패는 없다.

문서 전 감사 `/tmp/gp-cfg-offline.h8CZitV1/audit-result.json` SHA
`ba8169d3abe9287495b67676273089d554dbf81098aff69d17a99fa6c1d1c1fa`/781참조가
원래 소스·phase/JUnit/terminal·산출물·설치 CFG 결과·기존 image 보존을 결속한다.
SQL001..064/uv.lock·원본11·동결45·역사Raw/Gap·source365/Unknown/Credit/slot을
변경하지 않았고 보존35DB 접근/새 실제 source·BPF/GPU/host설치/운영DB 변경0이다.

## 다음 필수 개발·시험

이번은 최신 보정본의 **개발 호스트 공급 준비**다. 다음은 새HEAD/current 권한/UID/boot·
원래 parent/Secret·기존 설치와 영향 대조 후 이 정확한 ARM 캡슐의 새prefix 비활성 설치/
설치897 SHA·CLI·보정 CFG·native·자기UID 정리 수용과 새 중앙image의 공식 반입/CPU/
현재 역할·데이터 보존·CAS 수용이다. 기존0fabe6c6/중앙3912a4e0는 아직 보정 전이며
완료한 옛 설치/CAS를 반복하거나 새 산출물의 실제 수용으로 올리지 않는다.

이후 같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current와
적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU 중앙정산·
다중노드→동일P2 공식 사용자여정→P3 무결성/공동복구/RPO-RTO/최종전수/RC가 남는다.
비장착 수락·공급물 SHA를 물리 권위나 장착 승인으로 해석하지 않으며 첫 배포판은 미완료다.
