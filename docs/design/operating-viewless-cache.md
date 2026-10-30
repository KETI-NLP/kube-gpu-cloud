# 완료 이미지 캐시의 읽기 전용 재검사

## 범위와 원인

P1-O3/R2의 캐시 검사 수명 문제를 보정한다. 기준 HEAD는 7d43f73c, 개발 v0.829 후속, DB schema066이다.

기존 검사는 공식 metadata snapshotter에 임시 View를 만든 뒤 Remove했다. containerd 2.2.3의 논리 Remove는 native backend View를 즉시 제거하지 않는다. 앞선 실제 inventory 거절과 공식 API 재현은 [기존 기록](operating-image-store-actual-rejection.md)에 보존한다. 이번 수정은 이미 남은 View의 소유권을 추정해 삭제하거나 GPU 반환 조건을 낮추는 방식이 아니다.

## 현재 계약

완료 캐시의 check/recover와 inventory는 두 공식 Bolt DB를 ReadOnly로 연다. metadata wrapper의 Stat이 호출하는 공식 storage.GetInfo에서 원래 backend key와 ID를 얻는다. 새 런타임 snapshotter/등록 플러그인, namespace issuer, 회계기를 만들지 않는다. 원래 committed inode와 OCI/ref/config/ChainID/full rootfs 검증, 동일 root FD/flock 및 ACK 전후 현재성은 유지한다.

content local.NewStore는 생성자에서 fs-verity 확인용 임시 파일을 만들므로 읽기 전용 검사에서 사용하지 않는다. 공식 local.OpenReader를 원래 O_RDONLY/O_NOFOLLOW FD에 연결하고 모든 쓰기 메서드를 거절한다. metadata ingest뿐 아니라 backend ingest 디렉터리도 확인하여 기록되지 않은 미완료 다운로드를 통과시키지 않는다.

inventory/v2는 기존 v1과 혼용하지 않으며 retained_readonly_views 정수 0..256을 닫힌 응답에 추가한다. logical snapshot은 모두 flat Committed여야 한다. 공식 namespace는 k8s.io 하나, container/sandbox/lease는 없어야 한다. extra Committed, Active, logical View, 알 수 없는 lease/ingest와 예상 밖의 항목은 보존·거절한다.

native View는 다음 조건을 모두 만족하는 경우에만 **보존할 읽기 전용 캐시 별칭**으로 분류한다.

- 공식 backing key가 k8s.io/<양의 ID>/gpu-platform-image-<64hex>-<0..15> 형태다.
- parent는 공식 metadata가 해석한 기존 committed 이미지 backend 중 하나다.
- 공식 native ID에 해당하는 별도 rootfs 경로가 없다. symlink도 거절한다.
- 논리 View·작업·lease는 없고 총수는 256 이하다.

이 분류는 원래 요청/ACK의 귀속을 소급 증명하지 않는다. View를 채택·제거·GC하지 않으며 native_authority=false다. 첫 seed의 불명확한 ACK와 비기한 lease는 기존대로 보존한다. cache ACK는 관측 source head/ACK도, allocation/end/fence·GPU 반환·중앙 정산 권위도 아니다.

## 실제 검증과 경계

현재 권한/exec SSAR, kube-system UID, node/helper UID·containerID·restart/boot와 기존 pilot을 전후 대조했다. 새 paired 제품 shim을 각각의 기존 helper에서 sealed RAM으로 실행했다. 새로운 host 설치나 설치된 Python v2의 종단 수용이 아니다.

| 실제 노드 | 이미지 | logical Committed | 보존한 native View | 결과 |
| --- | ---: | ---: | ---: | --- |
| workstation1 | 4 | 2 | 2 | inventory/v2 통과 |
| spark-6bd6 | 4 | 2 | 2 | inventory/v2 통과 |

두 cache DB SHA와 root/주요 디렉터리의 inode·mode·owner·mtime·이름 목록이 전후 같았다. AMD 기존35 및 새 ac45 manifest, ARM 기존48 manifest를 보존했다. 원문/키·DB/PVC·worker·RBAC·노드/서비스·GPU 호출·Unknown/Credit 변경은 0이다. 전체 rootfs의 모든 파일을 이 실제 inventory에서 다시 해시한 것으로 확대하지 않는다. 실제 native active/GPU/LWS/정산과 physical_backing_verified는 미수용/false다.

초기 공개 전송 driver의 생성 코드 문법 오류로 120초 응답을 얻지 못했다. 해당 코드가 compile될 수 없음을 로컬 확인했고 원래 코드 SHA의 잔여 프로세스 0을 조회했다. 별도 점검 driver의 NUL 인자 오류는 원격 실행 전에 실패했다. 수정 driver는 전송 전 compile, 압축 전송 후 원래 ELF SHA 확인·동일 root FD/ReadOnly 대조를 거쳐 양 노드에서 성공했다. 실패를 실제 검사 통과나 GPU 장애로 바꾸지 않는다.

## 시험과 공급물

최종 수치는 [검증 JSON](../evidence/operating-viewless-cache-2026-10-31.json)을 따른다. 관련75 전체 파일은 소스와 별도 새 오프라인 설치 환경에서 각각 2,731 수집/실행/통과했고 두 환경을 합산하지 않는다. 같은4,623파일 SHA를 환경별4개 disjoint 묶음에서 고정했다. 실패/오류/skip 0이다.

전체33,295 ID는 수집만 했고 전수 실행은 0이다. 직전33,291 ID를 모두 보존하고 Python4 ID를 추가했다. Go race는334 run/pass, 일반 daemonport는137 run/pass다. Go 수는 parent/subtest를 포함하며 Python 수에 더하지 않는다.

새 Go 시험은 성공/ACK 유실 시 파일 bytes·inode·mode·owner·mtime 불변, 반복 조회/재시작, 기존 View 보존, logical/foreign/자체 rootfs/한도 초과 View, Unknown lease, extra active/committed, backend ingest, blob symlink/hardlink/오염, 모든 쓰기 메서드 거절을 포함한다. 기존 경쟁/FD/권한/CAS/Owned 시험도 같은 전체 파일 묶음에 포함한다.

개발 중 readonly blob 오염 fixture의 쓰기 권한 오류와 sandbox의 SO_PASSCRED 제한으로 난 실패를 보존했다. fixture만 보정하고 정상 커널의 자기 /tmp 시험에서 전부 다시 검증했다. 추가 native 파일의 닫힌 공급 closure 거절은 기존 cache_linux.go 안에 구현을 유지하여 해결했다. 기존 capsule 해석/SQL/go.mod/go.sum/uv.lock은 바꾸지 않았다.

제품931파일 SHA는 6bf3564ec55daf7713cfc13298860d2de80d4666a5d72e66bfd59978400f3a53이다. 새7wheel/31 runtime 의존성, TEST packaging29, 양 아키텍처 native6 및 capsule각45입력을 독립 대조했다. 공개9artifact와 manifest는 .local/release-image-store-offline-6bf3564ec55d/에 있다. 이번 실제 노드 새6bf prefix 설치는 0이다.

## 다음 개발·시험

1. 같은 검증 공급물의 필요한 실제 설치·설치된 Python/shim의 기존 cache 연결을 수용한다. 현재 공간·기존 승인·권한을 effect 직전에 재검사한다. RAM inventory 통과를 설치본 수용으로 대체하지 않는다.
2. 원래 Go daemon FD/store와 native active 복사·전체 startup을 검증한다. AMD의 전체 active 포함 공간 계획은 여전히 부족하다. 재생성 다운로드 cache의 필요한 최소 정리와 정확한 대상/보존 대조 없이 큰 복사를 시작하지 않는다. 5% floor·30초 시작 창·60초 제한은 유지한다.
3. 같은 실제 GPU/LWS/TLS 실행의 raw/headACK/current·유실/재전송/재시작, 기존 원자 usage/release·원장·Credit 정산과 지원 다중노드 → 동일 P2 설치/사용자 여정 → P3/RC와 최종 고정 전수로 닫는다.

첫 배포판은 미완료다. 보존35DB 접근 0·SQL001..066/lock/원본11/동결45와 직전 감사92/276/95/174의 원문 참조를 보존한다.

비공개 감사는 `.local/regression-evidence/operating-viewless-cache-final-20261031/audit.json`의 188참조이며 SHA256은 `765002c66d637c691e46e3a957329654c01edb5d4e95dc2e1b992bef820bcae0`이다. 개발 중 실패와 최종 성공을 함께 보존한다.
