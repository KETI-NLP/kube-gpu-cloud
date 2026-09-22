# S1 archive 입력 표면의 고정 이미지 소스 대조 — v0.149

2026-09-22 KST. [v0.148 JSON 신원 경계](nri-s1-kubernetes-json-input-boundary.md) 이후
Critical/High 카탈로그의 archive 입력 6건을 조사했다. 이는 archive를 실제로 추출하거나
악성 payload를 실행한 시험이 아니다. [검증 JSON](../evidence/nri-s1-archive-input-surface-2026-09-22.json)에
private 인벤토리·로컬 이미지·합성 시험·공급자 조회를 분리했다.

`scripts/probe_nri_s1_archive_surface.py`는 고정 v0.145 이미지
`sha256:be21e41cddab5d8e031d42c9975fad44f6d7920c687d1a951ed786226a1ef2ba`의
S1 관련 `gpu_platform_agent`·`gpu_platform_evidence` 두 first-party 패키지의 Python
`.py` 82개를 private 최종 파일 인벤토리의 SHA256과 하나씩 대조한다.
이미지는 비루트 UID10001·무네트워크·읽기 전용 rootfs·capability 전부 제거·권한 상승
금지로 일회성 실행했다. 마운트는 읽기 전용 probe 파일 하나뿐이고 인벤토리는 stdin으로
전달했다. 자격·NRI/DB/host socket은 마운트하지 않았다. 첫 실행은 이미지 기본
ENTRYPOINT가 canary여서 사용법 오류로 중단됐으며 `--entrypoint`로 Python을 명시해
재검증했다.

canary와 lazy identity 모듈을 import한 first-party 15개 모듈에는 `tarfile`/`zipfile`/
압축 모듈·`shutil`·`subprocess`의 직접 import나 포착한 동적 호출이 없었다. 설치된
검사한 두 패키지 전체에서는 S1 import 범위 밖의 `node_runtime.py`가 `subprocess`를
import한다.
현재 저장소의 두 first-party 소스 트리에서도 같은 직접 참조 하나만 확인하는 회귀
시험을 추가했다. 단, 이는 import 단계의 정적/어휘적 범위이며 `run_s1`의 모든 분기,
서드파티·stdlib 내부 호출, native 코드, 동적 실행 전체를 증명하지 않는다. v0.148의
JSON 코드 변경은 고정 v0.145 이미지에 아직 재빌드되지 않았다.

이미지 인벤토리에는 `/usr/bin/gzip`·`perl`·`tar`와 Python `tarfile.py`가 있다.
`Archive/Tar.pm`과 `IO/Uncompress/Unzip.pm`은 해당 이미지 파일 경로에서 보이지
않았지만, 패키지 수준 Grype 6건을 이 이유로 삭제·waiver하지 않는다. 공급자 현황은
[gzip 41992](https://security-tracker.debian.org/tracker/CVE-2026-41992),
[Perl 42496](https://security-tracker.debian.org/tracker/CVE-2026-42496)·
[42497](https://security-tracker.debian.org/tracker/CVE-2026-42497)·
[48959](https://security-tracker.debian.org/tracker/CVE-2026-48959)·
[9538](https://security-tracker.debian.org/tracker/CVE-2026-9538)의 Bookworm 상태가
vulnerable이다. 설치된 Python 3.12.14에 대한
[CVE-2026-82049 3.12 백포트 PR](https://github.com/python/cpython/pull/157454)은
2026-09-22 10:11 UTC 조회 시 open이다. 다른 배포판/상위 브랜치 수정판을 Bookworm
또는 Python 3.12 이미지의 검증된 수정판으로 대체하지 않는다. 6건 모두 pending,
위험 수용/설치 승인 0이다.

관련 로컬 회귀 154건 통과(경고 2), 전체 4,346건은 수집만 했다. 첫 기본 샌드박스
시도는 fake-peer `socketpair` 송신 차단으로 124 통과/30 setup 오류였고 허용된
개발 호스트 로컬 범위에서 같은 시험을 재실행했다. 기존 보존 DB·실제 cluster/host
NRI·중앙 usage/release/원장/Credit 변경은 0이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용. 다음은 v0.148 변경을 포함한 새 오프라인 이미지를 고정 빌드·
독립 스캔하고, 나머지 실제 입력 경로/같은 배포판 수정·first-party license 결정을
진행하는 일이다. 제품 registry/target·PSA/RBAC·host 영향 수용은 별도다.
