# v0.190 release wheel 새 환경 설치 smoke

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-wheel-install-smoke-v0190-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 계약

v0.189에서 빌드한 제품 wheel 7개가 hash manifest 생성에 그치지 않고 새 `/tmp` 가상환경에 실제 설치되며,
설치 환경의 제품 module과 모든 console entry point가 실행되는지 검증한다.
`scripts/verify_release_install.py`는 기존 `gpu-platform-wheel-set/v1` 검사를 먼저 재사용하고 다음을 수행한다.

1. ambient `PYTHONHOME`·`PYTHONPATH`·`VIRTUAL_ENV`를 제거하고 `/tmp`에 새 venv와 빈 uv cache를 만든다.
2. 정확한 제품 wheel 7개만 `--offline --no-deps`로 설치한다.
3. 7개 distribution/module이 source tree가 아니라 새 venv의 site-packages에서 해석되는지 검사한다.
4. 설치된 23개 console script가 owner 소유 regular executable이며 group/other writable이 아닌지 검사한다.
5. 모든 console script의 `--help`를 bounded subprocess로 실행하고 임시 환경을 정리한다.
6. 선택한 결과 파일은 owner-private O_EXCL/fsync로 쓰며 기존 receipt를 덮어쓰지 않는다.

이번 실행은 잠긴 개발 venv의 제3자 package를 module import에만 임시 제공했다. 제품 module은 모두 새 venv에서
로드됐지만, 이는 제3자 wheelhouse의 독립 오프라인 설치가 아니다. receipt는 이 사실을
`third_party_dependencies_installed_from_wheelhouse=false`와
`development_dependency_bridge_used=true`로 보존한다.

## 실패·수정과 시험

첫 순수 offline resolve는 cache에 `grpcio==1.84.0` wheel이 없어 실패했고, system-site venv도 제품 의존성 13개를
제공하지 못했다. 이를 성공으로 세거나 네트워크 설치로 우회하지 않았다. 최초 verifier는 호출자의 `PYTHONPATH`가
새 interpreter에 전파되어 server module의 source-tree shadow를 탐지해 실패했다. Python 환경 변수를 제거해
source shadow를 닫았다. 다음 실행은 host umask 때문에 생성된 0775 console script를 거부했다. 모든 자식에
umask 022를 고정해 설치 결과 자체가 비-writable 조건을 만족하도록 수정했다.

신규 단위·부정 시험은 **14/14**, 기존 pilot deployment/boundary/archive 관련 확대 시험은 새 `/tmp`
PostgreSQL에서 **49/49 통과**했다. 샌드박스 안 첫 확대 실행은 Unix socket `Operation not permitted`로
44통과·1실패·3오류였고 제품 실패로 세지 않았다. 동일 명령을 승인된 격리 `/tmp` 범위에서 다시 실행한 수치가
최종 49/49이다. 최신 전체 수집은 238파일·4,720건이며 이번 단계에서 전체 4,720건을 실행했다고 주장하지 않는다.
v0.189 수정 소스의 전체 4,706/4,706 회귀는 별도 근거다.

실제 install smoke는 제품 wheel **7/7**, 새 환경 module **7/7**, console entry point **23/23**을 통과했다.
dependency bridge 없이 실행한 음성 시험은 예상대로 실패했다. cluster, host service/systemd, managed DB, GPU,
production accounting 접촉은 모두 0이다.

## 남은 수용

이 결과는 P3-RC 로컬 packaging gate 보강이며 RC 또는 P2-D1 host 수용이 아니다. 배포용 제3자 hash-pinned
wheelhouse, 승인된 pilot host의 실제 account/credential/systemd, managed DB와 실제 P1 authority/LWS 입력은
여전히 필요하다. 최우선 순서는 P1-O3/P1-V1 live, P1-V2 GPU, 같은 설치의 P2 사용자 여정, P3 배포·복원 수용이다.
