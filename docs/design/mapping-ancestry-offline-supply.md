# 사용자 mapping 계보의 최신 offline·로컬 중앙 이미지 공급 준비

2026-10-24 · 개발v0.829/schema064 · 빌드 기준 `071cff31aa6ef47692a9e5c5505f889818e107aa`.
[검증](../evidence/mapping-ancestry-offline-supply-2026-10-24.json) · [현재 상태](status.md).

## 필요한 공급과 완료 범위

직전 [계보 연결](mapping-context-user-ancestry.md)의 제품2모듈은 기존37a3a524 설치물과
달랐다. 과거 설치를 반복하거나 같은 bytes를 새 소스로 표시하지 않고, 현재897 payload의
공식 wheel7·native pair2·V6 캡슐2·개발 호스트 중앙 후보 이미지를 준비했다.
새 제품/TEST 코드·source·회계기·SQL은 추가하지 않았다.

payload canonical SHA는
`0fabe6c62c719aeba1e3a5a79f38f6e110455cb9d8bfc7f8c2d0c423d7c20a7e`다.
새 content prefix는 `/var/lib/gpu-platform/runtime-pilot-0fabe6c62c719aeba1e3a5a79f38f6e1`이며
실제 실행 호스트에 생성/설치하지 않았다. 캡슐의 stage는 새 /tmp 작업 디렉터리다.

기존 공식 generate/build_pair·prepare_runtime_pilot_inputs·install_files·
verify_release_install/verify_release_runtime_image와 전체 payload 검증을 재사용했다.
native6개를 공식 경로로 빌드했고 **ELF6 바이트는 이전과 모두 동일**하다. 새 pair manifest의
전체 입력 결속은 최신897 payload를 사용한다. native 코드 변경/새 kernel 기능으로 표현하지 않는다.
빌드 도구161개와 upstream1409개·기존 lock/export/dependency31개를 보존했다.
캡슐은 각각 artifact45개+manifest1개·제품 wheel7·의존 wheel31개다.

## 실제 생성한 산출물

| 산출물 | byte | SHA256 |
| --- | ---: | --- |
| AMD64 V6 | 144066560 | `6c7b33b8ef3512b53969919160ba727f404ffe111fe8cc9b0b589e6a01210437` |
| ARM64 V6 | 138588160 | `f20f6195b627908da9db529c8f534dbb28043b40a9d0772cf693f414b0eb957b` |
| 중앙 image gzip | 132271080 | `3f63df080d2213b043c90fdccd5b6b97f73de5a0b1ec831fa4e873ee154a7636` |

산출물 root는 `/tmp/gp-ancestry-offline.qSqdXi5S`다. 캡슐은
`capsule-amd64/inputs.tar`·`capsule-arm64/inputs.tar`, 중앙 archive는
`image-current/runtime.tar.gz`이며 완성된 tar의 해시로 압축 roundtrip도 검증했다.
이번 산출물에는 이전의 미완성 gzip을 사용하지 않았다.

로컬 새 태그는 `gpu-platform-pilot-runtime:local-v0829-ancestry-0fabe6c62c71`,
config ID는 `sha256:3912a4e088763fe3515b360f3df760c506c61dc0cf8868f1ea760643eddffa4f`다.
registry digest가 아니며 기존 local image40개의 ID와 base layer prefix를 보존했다.
실제 pilot 이미지가 이 ID로 전환됐다고 주장하지 않는다. RC 승격/노드 반입/설치/롤아웃0이다.

## 로컬 offline·설치 바이트·합성 기능 검증

AMD64 새 wheel-only Python3.12.3 환경에서 CLI27·필수 import42·복구 help3·pip check를
수용했다. 제품7/의존31개를 offline wheelhouse에서 설치했고 개발 dependency bridge0이다.
ARM64는 생성·전체 artifact/payload/native/manifest 해시 검증이며 ARM 실행 수용은0이다.
manifest 최소 glibc 표기는 AMD2.34/ARM2.27이다.

추가 새 wheel-only 환경에서 설치897파일 전체와 변경2모듈의 실제 import 경로/SHA를
검증했다. 공개 합성39의 직접/자식/손자/부모 미확인4종×user cut2종=**고유8조합**을
새 Python 독자2개에서 해석했다. 원래 Observation/MappingLink/같은 호출 ResourceLink
identity·빈 cut·부모 미확인 None·모든 물리/정산 flag False·FD집합 복귀를 확인했다.
fixture 생성은 개발 TEST helper이고 독자는 `-I -B`의 설치 모듈만 사용한다.
실제 source 재시작·S1·child kernel capture·GPU 실행의 증거가 아니다.

중앙 image는 공식 Containerfile/고정 local-v0350 base에서 pull=false·network=none으로
빌드했다. Python3.12.14·nonroot10001·read-only·cap-drop ALL·no-new-privileges·
network none·host mount0에서 공식 CLI27/import42/복구help3·pip check·payload897을
검증했다. 별도15모듈의 설치 경로/SHA와 MappingAncestry/새 view 필드·false flags,
39frame/358992byte·이전35/37·선언62link를 확인했다. 실제62link 장착은0이다.
같은 image config ID에서도 공개 합성8조합을 검증했다. 이를 pytest 수에 합산하지 않는다.

## 실패·최종 관련 회귀·보존

최초 캡슐 두 실행은 uv frozen export 단계에서 기본 HOME cache가 읽기 전용이어서
각 driver exit1로 종료됐다. 별도 진단의 uv exit2/출력0도 보존했다. runtime config/
캡슐 output 생성 전 실패였으며 같은 wheel/native 완성물을 다시 빌드하지 않았다.
cache만 작업 전용 /tmp로 지정한 새 accepted driver에서 각각 한 번 생성했다.
기존 출력 덮어쓰기·부분 archive 채택·권한 확대·HOME 재지정·검증 완화는0이다.

원래 session39866/PID4163225/birth922021887에서 **7전체파일312수집/312실행/312통과**·
936phase·pytest/driver exit0·JUnit49.688초/경고2다.
빌드와 최종 시험4192파일 SHA는 각각 전후 및 cohort 사이 동일하다. 관련 install/import/
과거 schema fixture/변조·누락·재시작 채택 거절/캡슐·39 wire 회귀다.
전체 프로젝트 수집/실행0·새PG/SQLite fixture0·이전209/312 결과 합산0이다.
이번 제품/TEST 수정과 새 Ruff/mypy 실행은0이며 직전 정적 결과를 새 실행으로 표시하지 않는다.

문서 전 감사 `/tmp/gp-ancestry-offline.qSqdXi5S/audit-result.json` SHA
`f66cc1f0500aeead960afb26d876e2f0068dd42d3163bfcb117130affde02724`/776참조가 원래
소스·시험/phase/JUnit/terminal·실패/accepted 실행·산출물·설치 probe를 결속한다.
SQL001..064/uv.lock·원본11·동결45·역사 Raw/Gap은 보존한다.
source365 key/raw·보존35DB 접근·실제 Unknown/Credit/slot 변경은0이다.

문서 후 검토는 변경11파일·감사776참조·원래4192 비문서 SHA·SQL64/lock·빌드도구161/
upstream1409 보존, 상대 링크9562개·요구사항268항목/원본hash11·fence 균형을 통과했다.
새 제품/TEST 수정0이며 준비 산출물을 실제 수용/전체 회귀로 승격하지 않았다.

## 남은 필수 개발·시험

이번은 최신 코드의 **개발 호스트 공급 준비**다. 실제 P1/P2/P3 수용이 아니다.
다음 실제 공급은 현재 UID/boot/권한·원래 parent/Secret·기존 설치·DB역할·실행 창과
변경 영향을 대조해 이 정확한 캡슐/이미지로 한 번 수용해야 한다. 이미 끝난37a3a524
단독 설치를 재실행하거나 이름만 바꿔 채택하지 않는다.

P1-O3/R2의 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와
같은 실제 사용자/source/S1/Raw/archive/headACK·유실/재전송/재시작/current·비영GPU 중앙
정산·다중노드가 먼저 남는다. 별도27map/14program 비장착 BPF scope는 승인 미수신이며
우회0이다. 승인 후에도 새HEAD/current·동일packet 검증이 필요하고 loader 성공도 물리
권위가 아니다. 이 준비를 이유로 source/Unknown 보호를 우회하지 않는다.

이후 동일 설치P2 공식 offline/TLS/분리 DB/API·CLI·worker/제한 자격/복구와
P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종 전체 회귀/RC를 닫아야 한다.
완료 uncordon/RW3·과거 Raw 유실 행렬은 반복하지 않으며 **첫 배포판 미완료**다.
