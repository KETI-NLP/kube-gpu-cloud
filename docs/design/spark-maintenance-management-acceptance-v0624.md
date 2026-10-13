# v0.624 — 승인된 Spark 유지보수 착수·Rancher 외부 노드 실제 수용

기준 `5c81bc6` / schema062. [v623 원복 계획](spark-maintenance-recovery-plan-v0623.md)의 유지보수 범위를 사용자가 승인했다. [이번 실제 증거](../evidence/spark-maintenance-management-acceptance-v0624-2026-10-13.json)는 관리 접속 보호와 원복 준비이며 GPU·물리 반환·정산·첫 배포판 완료 증거가 아니다. 같은 TITAN RTX/GB10을 사용하며 새 GPU/클러스터를 필수로 요구하지 않는다.

## 실제 변경과 관리 접속 검증

- 현재 subject/클러스터·node UID/boot·제품 namespace/helper를 확인했다. Rancher Deployment UID `3bde7098-17d5-457d-af41-3a97c21bca06`의 replicas3·Ready3·generation7과 UID/RV를 검증하고 server dry-run 후 JSON Patch test/CAS로 replicas만 **3→4** 변경했다. effect 전 private 불변 intent, 단회 변경, 응답 후 같은 UID/spec 조회를 보존했다.
- 추가 Pod `rancher-67c8bfbd5b-j69w2`, UID `6bb98e6b-fb3d-4f01-9d49-b3dd52d0c2ff`가 **workstation1에서 Running/Ready**가 됐다. 기존 Spark의 세 Pod와 template/image/affinity·Service·Secret·RBAC는 유지했다. workstation2 uncordon은 하지 않았다. 새 복제본은 유지보수 보호용으로 보존한다.
- 기존 CA/인증으로 workstation1 IP `10.1.92.11`에 SNI를 고정해 Rancher `/ping` 및 실제 cluster UID GET을 TLS 검증했다(2/2). 이 외부 경로만으로 어느 backend인지 단정하지 않고, 정확한 새 Pod UID/Ready/endpoint와 현재 port-forward 권한을 별도 확인했다. 그 Pod에만 연결한 기존 Kubernetes TLS 운송/loopback HTTP에서 `/ping`·cluster UID GET도 통과했다(2/2). 자기 port-forward 프로세스만 정상 종료했다.
- 이 결과는 Spark 밖의 실제 Rancher backend/접속 준비다. Spark 장애·재부팅 중 실제 접속 지속, 모든 스토리지 장애 또는 P3 HA 수용까지 수행했다고 표시하지 않는다.

## 원복 준비와 SSH/현장 복구

최종 driver subset은 **중복 없는14개 arm64 deb(285,253,996 bytes)**의 전체 bytes/SHA256·Package/Version/Architecture 검증을 완료했다. 최초 Canonical 직접 다운로드는14개 중9개만 통과·부분5개/exit1을 보존했다. Snapshot 시도는78 Range 중69개 성공/9 timeout·완성 deb11개였고, 동일 immutable 자료의 실패9 Range만 새 경로에서 재조회해 나머지3개를 검증했다. 9+11+3을23개 성공으로 합산하지 않는다. 이14개는 kernel/module·공통all/다른버전 패키지·서명/의존성까지 포함한 전체 원복 완료가 아니다. 원래79개 패키지의 print-URI 조회는59개 성공/20개 미해석이었다.

현재 설치된 driver/kernel/OEM NVIDIA 관련 패키지의 정확한 버전을 `dpkg-query`로 읽고 각 `apt-get --print-uris download name=version`을 조회했다. 핵심580 패키지 일부는 현 apt 목록에서 해석되지 않아 아직 원복 파일을 모두 갖췄다고 하지 않는다. 설치·apt update·host 다운로드는 하지 않았다.

[Canonical arm64 빌드31328843](https://launchpad.net/~canonical-kernel-team/+archive/ubuntu/nvidia-graphics/+build/31328843)에서 동일580.95.05 manifest/파일을 조회했다. 큰 파일의 제한 시간 내 부분 다운로드는 보존하되 크기/SHA/Package/Version/Architecture를 만족한 파일만 성공으로 집계한다. 공식 [Ubuntu Snapshot](https://snapshot.ubuntu.com/) `20251021T000000Z`의 동일 deb를 별도 private 디렉터리에 받는 대안도 사용한다. 현재 ports 파일404와 snapshot Range206을 구분한다. 최종 성공/실패·파일 수/bytes/hash는 증거에 기록한다. build `.changes`는 PGP 서명 검증 증거가 아니며 kernel/module·의존성 closure·실제 원복 rehearsal을 이 driver subset으로 대체하지 않는다.

기존 SSH config의 `workstation3`/`jinwon`이 현재 Spark IP `10.1.92.13`에 연결됐고 boot ID 및 UID1000을 확인했다. 기본 개발 계정san의 첫 거절을 노드 다운으로 해석하지 않는다. 비대화형 sudo는 password required였으므로 SSH 일반 사용자 연결을 root 유지보수 권한으로 승격하지 않는다. 사용자는 부팅 실패로 SSH가 불가능하면 자신에게 요청하면 현장에서 처리한다고 확인했다. 이 현장 대응 확인을 원복 계획에 연결했으며 같은 유지보수 승인을 재질의하지 않는다. 비밀번호를 출력하거나 채팅·저장소에 요구하지 않는다.

## 스토리지·기존 제품 보존

현재 Spark assigned Pod47/Running42·Longhorn volume6·Spark replica6을 읽었다. 여섯 볼륨 모두 workstation1에 attached지만 **robustness=degraded**이며 workstation1 replica6/Spark replica6/미배치 replica5다. DB가 workstation1에 있다는 사실만으로 Spark 중단의 저장소 영향이 없다고 하지 않는다. 임의 replica 수 감소/volume 이동/강제 drain·delete는 하지 않았다. 유지보수 직전 실제 engine/replica 현재성·DB 및 archive 백업/복구성을 확인해야 한다.

제품 Ready4·기존 API TLS·DB/PVC·non-release Secret UID/해시·설치 모듈SHA를 확인했다. 기존 ExecutionUnknown revision6·예약 active·Unknown hold180·exposure blocked·raw/release/비영 정산 없음은 유지한다. OS/GUI/driver/kernel/reboot·host/source/key/epoch·GPU 실행/물리 권위·원장/Credit 변경은 없다. 보존35DB·SQL001..062·uv.lock·원본11/동결/native/서명 이력은 보존한다.

## 검증 수준과 다음 필수 작업

이번 제품 source1589는 불변이고 새 pytest 수집/실행/통과 **0/0/0**, 전체 회귀 수집/실행도0이다. 실제 검증은 server dry-run/CAS·Rancher Ready4/WS1 endpoint·TLS2/2·exact backend2/2·제품 TLS GET·SSH boot·Longhorn GET·다운로드의 hash/deb 검사다. 이전v622의147pass를 이번 실행으로 합산하지 않는다. 문서/OpenAPI/CRI/diff/보존 정적 검증 및 직전92증거/private hash 대조를 별도 기록한다.

다음은 이미 승인된 유지보수 범위에서 정확한 kernel/module·서명/의존성까지 원복 자료를 완결하고, Longhorn degraded의 실제 저장소 보호/백업·root 운영 경로를 준비하는 것이다. 이어 승인된 GUI 종료·검토된 driver/kernel 적용/필요 재시작·실제 ALL/headless/current/native gate를 검증한다. 새 boot는 미래 실행의 새 current 입력으로만 연결하고 과거 Unknown/원문/key/history를 유지한다. 이후 P1 실제 GPU/NRI/raw/headACK/독립 반환·기존 비영 정산/다중 노드→그 동일 설치 P2 사용자/설치/복구→P3 운영/RC/고정 source 전수다. 선택 기능/새 HA 제품/중복 회계기를 추가하지 않으며 첫 배포판은 미완료다.
