# v0.709 — native Go 모듈 참조·checksum 정합화

기준 `fb7e79a` / schema062. [실제 LOCAL 증거](../evidence/native-module-graph-v0709-2026-10-17.json). 전체 native 패키지 조회가 `go.mod` 갱신을 요구하던 문제를 보정한다. 생산·TEST Go/Python 소스, wire, deadline, current/CAS, native drain, 중앙 usage/release·원장·Credit은 변경하지 않는다. 새 회계기·권한·실제 클러스터 변경은 없다.

## 변경 계약과 그래프 대조

기존 require 40개의 버전을 보존하고 이미 선택된 간접 참조 22개를 명시한다. 직접 import하는 기존 6개는 같은 버전으로 direct 구역에 옮긴다. Go 지시문 `1.24.3`·module·toolchain은 그대로다. 기존 checksum 236행을 원래 바이트 그대로 보존하고 37행만 추가한다. 각 추가 hash는 캐시와 기존 checksum으로 고정된 상위 manifest의 원문 모두와 대조했다. tidy가 지우려던 go-internal 1.11.0의 과거 두 행도 보존한다. canonical tidy 출력과 완전히 같게 만들기 위한 삭제는 하지 않는다.

초기 `go list -m -e all`의 부분 그래프234개가 전부 불변이라는 가정은 **실패**했다. 누락 참조를 명시하면 지연 로딩이 확장되어242개가 된다. checkpointctl/bbolt의 기존 상위 요구에서8개가 나타나고 auto/sdk 1.2.1의 기존 요구로 go-internal 1.11.0→1.14.1, check.v1의 선택이 바뀐다. 두 모듈은 실제 생산/TEST import에 없다. 오프라인 `.info` 조회 오류94→102개는 그대로 보존하며 건강 상태나 통과 증거로 쓰지 않는다. 이를 ‘선택 버전 전체 불변’으로 기록하지 않는다.

실제 빌드 입력은 별도로 검증했다. 원래 manifest의 정확한 임시 복사본에만 Go가 필요한 정합화를 수행하도록 하고, 저장소 수정본은 readonly로 해석했다. 양쪽 `list -deps -test -json`의 **587개 패키지·57개 모듈 path/version/replace가 동일**하다. 원래 저장소나 과거 검증 자료에 `-mod=mod`를 적용하지 않았다. 이는 의도적인 의존성 업그레이드가 아니라 기존 고정 상위 입력의 완전한 해석을 manifest에 반영한 것이다.

## 실제 LOCAL 검증

전체 native10패키지에서 오프라인 `list/build/vet -mod=readonly ./...`와 `test -json -mod=readonly -count=1 ./...`를 실행했다. TEST가 있는8패키지의 **129개 최상위 TEST·하위 항목 포함654 run/종료/통과**, 별도 race도654 run/종료/통과이며 TEST 실패/skip0이다. 나머지 controlfixture/transportfixture2패키지는 `no test files`이며 Go JSON의 패키지 skip을 TEST skip/통과 수에 가산하지 않는다. 두 실행은 합산하지 않는다. source1712 전후SHA는 같고 기준 소스 중 manifest2개 외1710개는 불변이다. Go 모듈 전체 metadata를 온라인에서 조회했다는 주장은 하지 않는다.

임시 작업트리의 VCS 탐색이 `/tmp/.git`를 선택해 실패한 최초 조회는 보존한다. 로컬 검증에서만 `-buildvcs=false`를 명시하고 실제 Git commit/source SHA를 별도로 고정했다. release 설치·서명·source pin 검사를 끄지 않는다. 최초 제한 sandbox 시험619 run/465통과/154실패는 소켓 syscall 금지를 포함한 환경 실패 원문으로 보존하고 최종 통과에 가산하지 않는다. 실제 최종 로컬 시험은 자신의 임시 소켓·자식 프로세스만 사용하며 실제 GPU/host 설정/DB35를 건드리지 않는다.

Python 소비자10파일의 최종 관련 검증은 **187수집/call/종료/통과·실패/오류/skip0**이다. raw collection/report/JUnit ID와 source1712 전후SHA를 대조했다. 첫 실행187수집/67call/56통과/11실패/120setup오류는 새 작업트리의 Go/gofmt 경로 누락으로 확인했고 별도 보존한다. 기존 고정 Go 도구 경로를 연결한 뒤 같은 계약을 검증했으며 생산/TEST 기대값·timeout을 바꾸지 않았다. 초기 통과56건은 최종187건에 가산하지 않는다. 전체681파일21492개는 새로 **수집만**, 현재 소스 전수 실행/통과0이다. OpenAPI/proto 정합성과 보존45개/source SHA를 대조했고 `go mod verify`도 실제 exit0/all modules verified다. 이는 모듈 캐시 검증이지 pytest나 실제 GPU 수용이 아니다.

## 미완료와 다음 개발·시험

관련 검증·문서 검토·커밋 후 고정 소스 Python 전수를1회 수행한다. 과거 원전수21490/21488통과/2실패와 CRI line194 원인 미확정은 보존한다. 단독·관련·원전수·부분 통과를 새 전수로 가산하거나 정상일 때까지 재시작하지 않는다.

이후 보정된 공식 offline 후보와 설치자 검토→동일 build 실제 사용자 GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 사용자 여정→P3 장애/backup·restore/RPO·RTO/runbook/RC다. 실제 제품690/마지막 수용694·후보697 철회·새 배포/GPU/정산0·oldGap/Unknown180 보존·첫 배포판 미완료를 유지한다. 완료한 OS/firmware/설치를 반복하지 않는다.
