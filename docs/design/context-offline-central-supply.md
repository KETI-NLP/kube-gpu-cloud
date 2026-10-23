# 문맥 관측 offline 캡슐·중앙 이미지 공급 준비

2026-10-24 · 개발 v0.829 / schema064 · 빌드 기준 `ae96132c`.
[검증 기록](../evidence/context-offline-central-supply-2026-10-24.json).

## 완료 범위

[문맥 S1 통합](mapping-context-s1-integration.md)의 새 모듈3개를 포함한 동일 제품897파일을
공식 wheel7개·AMD64/ARM64 native 각3개·기존 V6 offline 캡슐에 공급했다.
기존 source/native/의존성/이미지 검증기를 사용했으며 새 설치기·source·회계기는 없다.
패키지 payload SHA는 `37a3a524663d409016754c4ec9b604b74ee8b239d8323f7c43496389a6cb7ae7`,
향후 비활성 설치 prefix는 `/var/lib/gpu-platform/runtime-pilot-37a3a524663d409016754c4ec9b604b7`다.
아직 이 prefix를 실행 호스트에 생성하거나 설치하지 않았다.

각 캡슐은 artifact45개+manifest1개, 제품 wheel7·동결 의존성 wheel31개다.
현재 uv.lock export·모든 artifact/payload/native 입력 해시를 대조했다.
빌드 도구161개와 upstream1409개도 원래 해시를 유지한다.

| 산출물 | byte | SHA256 |
| --- | ---: | --- |
| AMD64 V6 | 144056320 | `d36bbff386ad2d2512843bd5889f3002431ca1c61cb148679db4c0dc71826967` |
| ARM64 V6 | 138588160 | `fda91cb0cd83c85721694d3997db6016ec7cbbfefdec39c16317652f18320fa3` |
| 중앙 image gzip | 132259456 | `a6c67d082c8b9f9e50c86eb6e5282526448789990f09cd1ad24d3f75637dbfe3` |

AMD64의 새 wheel-only 환경에서 CLI27·필수 import42·복구 help3을 실행했다.
개발 dependency bridge·네트워크·DB·클러스터 접촉은 없었다. ARM64는 생성·해시 검증이며
ARM 실행/실제 호스트 설치 수용은 아니다. manifest의 최소 glibc 표기는 AMD2.34/ARM2.27이다.

## 개발 호스트의 중앙 이미지 검증

공식 `deploy/pilot-runtime/Containerfile`과 검증된 기존 local-v0350 base를 사용했다.
새 태그는 `gpu-platform-pilot-runtime:local-v0829-context-37a3a524663d`, config ID는
`sha256:f5e964e82232171f5da8a4ce9a4929b82775ebf50028038dcda75977eed88cd0`다.
이 ID는 registry digest가 아니다. pull=false/network=none으로 빌드하고 base layer prefix와
기존 로컬 이미지39개의 ID를 보존했다. 산출물의 기준 revision은 ae96132c이며 RC 승격이 아니다.

Python3.12.14·nonroot10001·read-only·cap-drop ALL·no-new-privileges·network none·
host mount0 환경에서 기존 공식 검증으로 제품897파일·의존성31개·CLI27/import42/복구help3·
pip check를 수용했다. 별도 명시15모듈의 **실제 설치 경로와 바이트 SHA**를 대조하고
새39frame/358992byte·선언62link·기존35/37 형식·chunk 선택·FD집합 복귀와
physical/accounting flag 기본 False를 확인했다. 62link를 실제 장착한 시험은 아니다.

## 지연과 의도적 중지 기록

재사용한 로컬 recipe의 nice19 때문에 압축 프로세스가 약9분 동안 CPU 약3초만 받았다.
이는 클러스터·BPF 실패나 관측 timeout이 아니다. 정확한 소유자/PID/birth/명령과 자식 부재를
확인한 뒤 **자기 압축기만 pidfd SIGTERM**으로 중지했다. 원래 session75471의 실제 exit143과
부분 gzip을 보존했다. 완성된 tar·이미지·smoke 결과는 재생성/재실행하지 않았다.
일반 우선순위0의 별도 session21966은 같은 tar를 새 경로에 압축해 exit0으로 끝났다.
원본/부분 파일 전후 해시·새 gzip 해제 해시·tar config ID·기존 이미지 ID를 확인했다.
사용 가능한 gzip은 `/tmp/gp-context-supply.PfkvYBci/image-finalization/runtime.tar.gz`이며
`image-current/runtime.tar.gz`는 보존한 **미완성 부분 파일**이다.

대기 queue도 캡슐 자식 생성 전에 동일 소유/PID/birth/명령 검사를 거쳐 중지했고
session34517의 실제 exit143을 보존했다. 캡슐 recipe는 기존 봉인 코드에서 os.nice19 한 줄만
제거했음을 바이트 대조했다. 모든 소스/해시/설치 검사는 그대로다. 캡슐은 각1회 생성했다.
원래 native 빌드는 중지/재시작하지 않았고 session19503이 실제 exit0으로 종료했다.
불변 pair2개/ELF6개가 완성된 후 캡슐 생성을 병렬 시작했지만, 최종 native exit0도 감사에
별도로 요구했다. 생성 단계의 병렬화는 제품 권위나 최종 수용 조건을 바꾸지 않는다.

## TEST 보정·최종 관련 회귀

제품의 현재 필수 import는 원래 schema062의39개+복구3개=42개였다. TEST3파일이 현행 목록을
39/40개로 가정하거나 과거 fixture에서 새 모듈2개를 빼지 않았다. 과거39/원래33개 부분집합과
현행42/명시 복구3개의 정확한 관계를 TEST에 고정했다. 제품 검증이나 과거 probe를 완화하지 않았다.

최종 session47211/PID4050158은 **7전체파일312수집/312실행/312통과**, 936phase·
pytest/driver exit0·JUnit54.199초·경고2다. 실패/변조/누락/외부 경로·재시작 채택 거절과
과거 import/wheel 바이트·capsule 경계·새39 wire/link/chunk 회귀를 포함한다.
Ruff/format3파일·diff 통과다. 새 mypy·전체 프로젝트 전수·PG/SQLite fixture는0이다.

최초 기록 도구의 Go cache 환경 변수2개 누락은 수집 전 실패였다. 이어4파일204 중203통과/
1실패, TEST1 보정 후7파일312 중309통과/3실패를 보존한다. 이들과 이전287/473은 합산하지 않는다.
빌드4178파일과 최종 시험4178파일은 각각 전후 SHA가 동일하다. 두 cohort 사이 **TEST3만 다르며**
제품897/native/lock은 같다. 전체 저장소 SHA가 같거나 실패 source가 모두 통과했다고 하지 않는다.

문서 전 단회 감사 `/tmp/gp-context-supply.PfkvYBci/audit-result.json` SHA
`612d23e6f73b2515f1c74c9c89d194c8ff2475422aadb2773a7ff4e0bbd3adfc`/812참조가
원래 산출물·소스·phase/JUnit/terminal·실패·중지143·부분 보존·정적 결과를 결속한다.
이 감사나 과거 임시 guard를 새 HEAD의 현재성 검사로 재사용하지 않는다.

## 남은 필수 개발·시험

이번 결과는 개발 호스트의 공급 준비다. 실제 pilot 반입/설치/롤아웃·새 BPF/hook·source/S1·
GPU/운영DB 변경은0이고 P1/P2/P3 수용이 아니다. source365 키/원문 읽기·반출0,
보존35DB·SQL001..064/uv.lock/원본11/동결45·역사 Raw/Gap·Unknown/Credit/slot을 보존한다.

다음 P1-O3/R2는 정확한 새 캡슐/중앙 image 공급의 현재 권한·UID/boot·parent/Secret·기존 설치/
이미지·schema/DB 역할·4지점 영향을 대조하고 공식 절차로 수용하는 것이다. 별도 범위로 거절된
[비장착 BPF 검증](context-unattached-verifier.md)의 정확 scope 승인은 아직 미수신이며 우회0이다.
승인 후에도 동일 packet과 새 HEAD용 현재성 guard가 필요하다. 새 62link나 arm/source 실행은
이 로컬 준비를 근거로 시작하지 않는다. 기존894 설치/cordon/복제 복구를 반복하지 않는다.

적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence, 같은 실제 사용자/source/S1/Raw/
archive/headACK/유실·재전송·재시작/current·비영GPU 중앙 정산·다중노드 → 동일 설치P2 →
P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 계속 필수다. **첫 배포판 미완료**다.
