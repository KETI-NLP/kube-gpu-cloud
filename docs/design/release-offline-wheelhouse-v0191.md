# v0.191 lock-bound offline dependency wheelhouse

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-offline-wheelhouse-v0191-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.190은 제품 wheel 7개를 새 venv에 설치했지만 제3자 package는 개발 venv bridge로 제공했다. 이번 변경은
현재 `uv.lock`의 전체 workspace runtime graph를 `--no-dev --no-emit-workspace --frozen`으로 export하고,
CPython 3.12/x86_64 GNU Linux에서 활성인 제3자 wheel을 hash-pinned wheelhouse로 고정한다.

requirements에는 33개 항목이 있고 Windows marker의 colorama/tzdata 2개를 제외한 31개 wheel을 PyPI에서
`--require-hashes --only-binary --no-deps`로 취득했다. 취득 단계는 네트워크를 사용했지만 이후 install 검증은
새 빈 uv cache와 `--offline --no-index --find-links --require-hashes --no-deps`만 사용한다. `uv.lock`과
requirements는 변경하지 않는다.

## v2 검증 경계

`scripts/verify_release_install.py`의 v2 계약은 다음을 추가한다.

- requirements bytes가 현재 lock export와 정확히 같아야 한다.
- wheelhouse는 owner 소유 non-writable regular `.whl`만 포함하고, package별 정확히 하나이며 모든 SHA-256이
  requirements의 허용 hash여야 한다.
- 검증된 dependency31·product7 wheel과 requirements를 새 owner-private `/tmp` 디렉터리에 O_EXCL/fsync로
  복사하고 그 사본만 설치한다. 검사와 설치 사이 원본 경로 교체를 설치 입력으로 사용하지 않는다.
- 새 venv의 설치 distribution name/version이 wheelhouse 31개와 정확히 같아야 하고 `uv pip check`를 통과해야 한다.
- 제품 module 7개는 새 venv에서 로드되고 고정 console entry point 23개 모두 non-writable 상태로 실행돼야 한다.
- 개발 bridge와 완전 wheelhouse 입력은 함께 사용할 수 없고, wheelhouse 세 입력 중 일부만 주면 실패한다.
- 개발 저장소의 기존 mode0664 `uv.lock`은 수정하지 않는다. bounded read 후 hash를 고정하고 전체 실행 뒤 bytes를
  다시 읽어 중간 drift를 거부한다. world-writable lock은 허용하지 않는다.

첫 완전 실행은 `uv.lock`과 다운로드 wheel의 개발 umask 0664를 release input으로 거부했다. lock은 보존하고
시작/종료 byte 재검사 대상으로 분리했으며, 새 wheelhouse만 0644로 고정했다. 최종 실행은 dependency **31/31**,
제품 wheel **7/7**, 제품 module **7/7**, CLI **23/23**, dependency check를 source bridge 없이 통과했다.

## 시험과 의미 제한

신규/확장 단위·부정 시험은 **20/20**, pilot deployment/boundary/archive 관련 시험은 새 `/tmp` PostgreSQL에서
**55/55 통과**했다. 최신 전체 수집은 238파일·4,726건이며 이번 단계에서 전체 4,726건을 실행한 것은 아니다.
직전 전체 회귀는 v0.189의 4,706/4,706이다. ruff/format, mypy, compileall, offline lock과 design 검사를 별도로
수행한다.

이 결과는 현재 개발 host와 같은 CPython 3.12/x86_64 GNU Linux용 P3-RC 로컬 package gate다. aarch64/다른
manylinux, 취약점·license 정책, registry/image, 실제 service account/systemd, managed DB, cluster/GPU 또는 운영
backup 의미를 수용하지 않는다. 실제 P1-O3/P1-V1 입력과 P1-V2, 같은 설치의 P2 사용자 여정, P3 배포/복원은 남는다.
