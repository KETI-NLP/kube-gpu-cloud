# 최종 파일의 원래 containerd native-cache 연결 — v0.829 후속

2026-10-31 · 기준 `60625e8e` · schema066 · [검증](../evidence/operating-image-native-cache-2026-10-31.json).

큰 이미지를 layer마다 통째로 복사하지 않고, 검증한 최종 파일을 한 번 준비해 기존 containerd 저장소에 연결하는 로컬 구현을 완료했다.
실제 vendor 이미지의 노드 전개·GPU 실행·정산까지 완료했다는 뜻은 아니다. 기존 중앙 usage/release·원장·Credit 경로는 변경하지 않았다.

## 계약과 구현

`runtime_image._archive_tree(preparation=True)`가 같은 full verifier에서 원래 index/manifest/config 바이트를 추가로 반환한다.
기존 4항목 반환과 `prepare_image`의 `ImageRootfs` 반환은 유지한다. `prepare_cache_image`는 같은 단일 검증/작성 결과에 원문 JSON·총량·현재 archive pin을 결속한다.
`runtime_image_cache.prepare_cache`는 owner-private 빈 cache root와 같은 FS의 private staging만 사용하며, 이미지 전체의 byte/entry 예산을 합산한다.

기존 설치 shim의 명시적 `--gpu-platform-image-cache`/`--gpu-platform-image-cache-check` 모드만 추가했다. 정상 `scopedshim.RunGroup` 경로는 그대로다.
고정 SHA의 sealed ELF와 상속 directory FD·root pin을 사용한다. Go 쪽은 containerd **2.2.3**의 공식 content/metadata/native API와 고정 `k8s.io` namespace를 사용한다.
새 snapshotter·CRI 우회 실행기·회계기·이미지/ref/config/diffID 재작성은 없다.

1. 부모 없는 빈 native snapshot을 만들고 `RENAME_EXCHANGE`로 검증한 최종 root의 **같은 inode**를 이동한다. 원래 빈 디렉터리는 staging에 보존한다.
2. Python이 이동한 실제 전체 rootfs·원래 OCI/current pin을 다시 검증한 뒤에만 준비 ACK를 보낸다.
3. 원래 config diffID의 ChainID로 commit한다. snapshot parent는 빈 값이고 최종 파일 전체를 담는다. 원래 JSON content와 image/config-ID 이름을 공식 API로 등록한다.
4. 표준 config→native snapshot GC label과 image 참조를 연결한다. compressed layer content는 다시 복사하지 않는다. 실행 시 native의 active 복사 한 번은 여전히 필요하다.

batch는 최대16개이며 ref/config/ChainID가 서로 달라야 한다. 같은 이미지의 다중 alias 지원은 이번 필수 범위에 추가하지 않았다.
CLI는 `scripts/prepare_runtime_image_cache.py seed|check|recover --request <private JSON>`이다. `seed`는 `prepare_cache`, `check`는 반환 record와 helper pin,
`recover`는 원래 이미지 입력·cache root의 독립 pin·helper pin을 받는다. private 요청/이미지 config·환경 원문을 로그에 출력하지 않는다.

## 실패·재시작·권한 경계

ACK 유실/오염·프로세스 종료 시 미확인 cache data와 비기한 **containerd GC lease**를 보존한다. 중앙 Unknown·Credit·사용자 호출 slot과는 별개다.
완료 응답만 유실했다면 `recover_cache`가 원래 OCI 전체 검증+공식 committed image/view+실제 전체 rootfs에서 새 cache 증거를 만든다.
복원한 동일 OCI 파일은 새 pin으로 다시 검증할 수 있지만, 과거 pin/record를 live native owner로 채택하지 않는다. 미완료 partial의 승격·자동 수리/삭제·daemon 시작은 없다.
명시적 `check`/`recover`도 자기 temporary native view/lease를 만드는 metadata 쓰기이며 GET-only 조회가 아니다. 성공 후 정확한 자기 view만 제거한다.
기존 metadata lock이 잡혀 있거나 backend 디렉터리가 빠졌으면 거절한다. reopen에서 `DB.Init`/암묵적 migration을 하지 않는다.

출력은 `OfflineImageCacheVerifiedNotAdmitted`, `daemon_started=False`, allocation/fence/release/accounting authority=false다.
여기의 준비 ACK는 관측 source의 head/ACK가 아니다. cache/이미지 조회·API404·Pod 종료·관측 누락을 GPU 반환이나 재실행 차단으로 해석하지 않는다.
root/current/FD 검사와 기존 중앙 현재 권한·CAS·멱등성·원자 회계/감사 경로는 유지한다.

whole v6의 wire layout은 유지하되 legacy/current **두 개의 정확한 source 입력 집합**을 구분한다.
현재 payload에 cache 모듈이 있으면 새 native 파일과 verifier/preparer/cache Python 모듈이 빠질 수 없다. 혼합/누락/추가 집합은 거절하며 과거 동결 capsule은 바꾸지 않는다.

## 실제 검증 수준

| 대상 | 이번에 확인한 것 | 확인하지 않은 것 |
| --- | --- | --- |
| 로컬 합성 OCI | full verifier·실제 공식 native/metadata/content stores, 76층→committed base 하나, GC 후 보존·active 복사·실패/경쟁/재시작 | 실제 GPU allocation/fence |
| 개발 설치물 | 930/68ecce3a, offline7wheel/31 runtime 의존성, 양 아키텍처 paired ELF 각3개 | 새 제품의 실제 노드 설치·ARM ELF 실행 |
| 실제 vendor 원문2 | **이번930 설치 verifier**의 manifest/config/tree·최종 origin/mtime 일치, 각 non-root UID 항목6/GID 항목20 | 전체 vendor rootfs 작성/native 등록 |
| 실제 pilot | 같은 node/helper UID·boot·단일 worker·Ready, read-only FS 재조회 | host/RBAC/source/DB/Unknown/Credit 변경·GPU/LWS/정산 |

관련18전체파일 **731수집/731실행/731통과(신규 Python44)**·새 설치환경에서도731재검증이다. 제품 Python source bridge는 없다.
시험 CLI의 `-I` child에 빠진 `packaging`은 기존161개 고정 build-tool 파일 중29개를 **TEST 전용**으로 보충했다. runtime 의존성/lock/제품 파일은 변경하지 않았다.
초기 양 환경730통과/1실패를 보존하고 같은18전체파일을 모두 다시 통과시켰다. 두 실행·집중/중간 시험을 합산하지 않는다.
Go 최종 고정 소스는5package `-race` **297실행/297통과**, daemonport 일반 **137실행/137통과**(신규 Go4 포함)다. daemonport 전체 race 통과로 표시하지 않는다.
전체 **33,019는 수집만/전수0**이며 기존32,975 ID를 유지한다. Ruff/format7·mypy4·gofmt3·diff 통과, 잔여 TMP PG pidfile0이다.
private audit211참조·직전164 SHA·SQL001..066/uv.lock/원본11/동결45를 대조했다. 보존35DB는 시작/접촉하지 않았다.

## 남은 필수 P1-O3/R2와 다음 시험

실측 workstation1 available **56,330,219,520바이트**, Spark **3,644,062,965,760바이트**다. helper RO view의 관측이며 예약/설치 가능 판정은 아니다.
archive+최종 base+active+pause+새 capsule+metadata/여유·동시 변화를 포함한 총량을 실제 전개 전에 다시 검사해야 한다.
실제 이미지의 UID/GID와 공식 native copy의 `Lchown`/mode 보존을 대조했다. 현재 `rootful-cni-v1`의3cap은 CHOWN을 포함하지 않으므로
이를 native clone 권한 수용으로 확대하지 않는다. preparer와 active-copy caller의 소유권/mode/set-ID/xattr 시험·기존 승인 범위 대조가 다음 필수 보정이다. 이번 권한 변경은0이다.

그다음 필요한 보정 제품/원래 이미지 공급과 reserve 전 준비·60초 실행 연결, 완전 operating-v4 template/제한 executor GET·원래 live FD·사전policy/pin/NRI/현재 Group 권한을 잇는다.
같은 실제GPU/LWS/TLS·raw/archive/headACK/current/유실·재전송·재시작→기존 독립심사/원자 usage·원장·Credit 정산/정산후claim·지원다중노드→동일P2/P3/RC·최종 고정 전수 순서다.
실제 bounded 준비의 종단 수용과 첫 배포판은 아직 미완료다. 완료 worker 전환/준비를 반복하거나 새 GPU·driver·Rancher 이동·선택 UI를 조건으로 추가하지 않는다.
