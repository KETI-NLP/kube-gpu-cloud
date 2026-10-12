# v0.609 — 원래 observer ready/plan 읽기와 실제 helper 의존성 수용

기준 `48f3d44` / schema062. [검증](../evidence/original-observer-ready-files-v0609-2026-10-12.json). UTC 증거일 2026-10-12, 한국 날짜 2026-10-13이다. 목표는 첫 배포판 전체 P1→P2→P3이며 이번 reader 양성으로 완료 조건을 축소하지 않는다.

## 원인과 구현

v608는 publisher의 initialized/current adapter를 연결했지만 `read_runtime_ready`는 호출자가 제공하는 trusted callback이었다. 실제 plan은 root 소유0600, ready는 observer UID10001 소유0600이므로 비root observer에서 둘을 읽을 수 없다. socket-coordinator의 짧은 실행 창에 exec를 의존하거나 plan mode를 완화·복사·재시작하는 경로는 사용하지 않는다.

`scripts/runtime_observer_ready_files.py`의 `RuntimeReadyFilesReader`를 기존 callback에 사용한다. 기존 승인된 gpu-operator의 원래 RO host helper·container만 허용하며 같은 cluster/노드의 NRI current journal/ready를 전후 확인한다. helper namespace UID·Pod UID/full-spec digest·DaemonSet owner UID·node·image/imageID·containerID/restart·Running과 RO /host root mount를 current GET/권한/subject로 확인한다. 정상 resourceVersion heartbeat는 허용하고 같은 UID의 container 재시작/교체는 거절한다. 새로운 host observer/권한/노드 설정 변경은 없다.

bounded stdin은 public registration·attempt·ready/plan 해시·설치 prefix/manifest 해시뿐이다. 기존 설치 interpreter와 검토된 함수 코드를 memory에서 실행하며 key/CA/token/kubeconfig를 전달하지 않는다. 원래 `/var/lib/gpu-platform/boundary-observer/<source UUID>` 디렉터리를 조상 symlink 없이 열고 원래 dirfd를 유지한다. root plan0600과 observer ready0600 두 지정 파일만 NOFOLLOW/NONBLOCK·single-link·정규 파일·32KiB 이하로 읽고 FD/명명 경로의 inode·owner/mode/size/mtime/ctime를 전후 확인한다. 중복 JSON·현재 boot/설치 해시·기존 plan/ready schema/attempt·원래 coordinator 해시를 검증한다. 키·outbox를 읽거나 파일/ACK·lease·host를 변경하지 않는다.

같은 original 쌍은 기존 `LivePublisherLink`의 `read_runtime_ready`와 `LiveObservationReads`의 같은 callback에 연결한다:

```python
files = RuntimeReadyFilesReader(
    kube, nri_api, nri_journal, registered, helper_pin, prefix, manifest_sha256
)
link = LivePublisherLink(publisher_api, publisher_journal, outbox_reader, files)
reads = LiveObservationReads(
    binding, registered, nri_api, nri_journal, files, link.read_published_prefix
)
```

위 예시의 객체는 현재 실제 observer/source/Pod로 구성해야 하며 과거 receipt/fixture에서 만들면 안 된다. 이 read adapter는 original runtime FD owner나 allocation/fence/반환 권위가 아니다. 실제 group/member/deadline과 중앙 게시 prefix는 기존 paired barrier가 별도로 재검사한다. 중앙 usage/release·원장/Credit·현재 권한/CAS/멱등·불변 이력/원자 회계는 유지하며 새 API/SQL/회계기0이다.

## 시험과 실제 범위

최종 같은 source1571 관련8파일 **224 수집/실행/통과**·신규33·fail/error/skip0·경고2·JUnit140.682초다. literal case ID223은 정확히 일치하고 기존 recovery epoch UUID4 TEST1은 collection/실행에서 다른 UUID를 생성했다. 해당 한 함수/매개변수·UUID4 형식과 전체 case 수를 별도로 대조했으며 literal 전체 일치로 표시하지 않는다. 전체600파일 **17,355 수집만/전수 실행0**이다.

Kubernetes/host root·10001 소유권 양성은 TEST다. 실제 로컬 파일/FD를 읽고 inode/내용/권한/키·ACK 무변경·wrong owner/mode/link/hash/JSON/FIFO·읽는 중 교체/삭제·UID/이미지/subject/restart race·정상 RV·기존 publisher 최초 효과 전 거절을 시험했다. embedded CPU child의 root 요구 거절도 실제 로컬 subprocess다. 초기 TEST 준비 이력/로그 호출 표기·가상 조상 uid·ProtocolError 기대 오류2fail/24pass와 source drift focused26pass는 보존하고 최종에 합산하지 않았다. 생산 경계 완화0이다.

실제 current Rancher/제품/Secret/PVC/API·DB UID/Ready·node boot/RO helper를 GET-only로 확인했다. 두 기존 승인 helper에서 새 reader 함수 compile·설치된 의존성 import·원래 manifest/boot를 수용했다. **실제 NRI ready/plan/source 파일·키·자격 읽기0**이며 host writes·새 RBAC/NP/observer/제품 이미지 공급0이다. helper compile/import는 실제 ready 쌍 읽기나 관측/물리 권위가 아니다. 과거 실행 metadata/closed native FD를 채택하지 않았다.

만료된 로컬 시험 token2만 같은 기존 issuer/key/kid/subject/audience로 갱신했고 Secret/provider/JWKS/RBAC 변경0이다. 실제 API GET으로 같은 scope Ready5/policy3/placement2/Draft1/dependency·예산 적합성을 확인했다. native source8/managed TLS 중앙0은 v608 보존 증거이며 이번 native/DB 재조회로 주장하지 않는다. 실제 NRI source/observer/publisher/reserve/user LWS/native whole/GPU/독립 반환/비영 정산0이다. API404/Pod 종료/관측 누락/fixture/ACK를 물리 권위로 해석하지 않는다.

새 /tmp PostgreSQL fixture 제거·35DB 접촉0·SQL001..062/uv.lock63·원본11/frozen45/native70·서명 원문/직전77증거를 보존했다. Unknown/hold/slot 수동 해제0·첫 배포판 미완료·goal active다.

## 다음 개발·실제 시험

현재 scope/Draft/source8/최소 권한/공급 이미지2를 재사용해 예약 전에 전체 original 실행 수명·실패 원복을 연결한다. actual member의 NRI binding/source·observer/이 reader/publisher·v603 direct-parent/v600 순서→paired current Ready→whole/Create/Start/GPU→독립 반환/기존 비영 중앙 정산을 한 fresh 수명에서 수용한다. 실제 raw/headACK 유실·재전송·재시작/current·다중 노드→같은 설치 P2 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정소스 전수다. 완료한 권한/이미지/standalone 준비 수용·동등 승인 질의를 반복하지 않는다.
