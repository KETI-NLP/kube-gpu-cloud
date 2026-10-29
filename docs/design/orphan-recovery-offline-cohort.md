# 원래 FD·orphan 복구914/87d4의 offline 공급과 설치 코드 검증

제품 소스 `5184d9e329ee271866f17720be804e4c2f6f675a` / v0.829 후속 / schema064. [검증](../evidence/orphan-recovery-offline-cohort-2026-10-29.json) · [복구 계약](unissued-orphan-metadata-retirement.md). 누적된 원래 FD 보관·새 SELF/Owned 정리·미할당 사본 회수를 **같은 최신 release 입력**으로 고정했다. 이번 제품·script·TEST 소스 변경은0이며, 공급·로컬 설치 검증을 실제 Root/GPU/정산 수용으로 표시하지 않는다.

## 공급물과 실제 설치의 구분

전체914 payload SHA는 `87d4182c04c9b0557077abfab82459c1458d9011cf98b8afcbd0bd2a0d75a608`다. 선언 prefix는 `/var/lib/gpu-platform/runtime-pilot-87d4182c04c9b0557077abfab82459c1`이며 이번에 실제 host 경로를 만들거나 부재를 확인한 것은 아니다. 기존 b0b5 ARM 설치/중앙317 이력은 이 새 cohort 수용이 아니다.

| 공개 공급 파일 | bytes | SHA256 |
| --- | ---: | --- |
| amd64-inputs.tar | 144138240 | `598ee0b90caa9ff0339b066a8e9459503a9337570c68e740c8f79a0f93567594` |
| arm64-inputs.tar | 138670080 | `cb4c6494435f59fa168f20e9cc5bdd734ce123b5970321dcd06535d438700798` |
| install_runtime_pilot_inputs.py | 56115 | `e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36` |
| runtime_first_driver_probe.py | 19073 | `8ca546e455b1b7aa3b2ba2671af581304c451003b95103b9e46e6080dc61ed41` |

[전달 metadata](../../.local/release-orphan-offline-87d4182c04c9/delivery.json)는 추가로 현재 `runtime_first_kubelet.py`, `runtime_original_installer_port.py`, `runtime_original_native_frame.py`를 각각 원래 `scripts/` 상대 경로와 SHA로 결속한다. 총 공개7파일+metadata1파일을 새0700 디렉터리/0600·O_EXCL·fsync로 보존했다. 이 세 모듈은 신뢰된 기존 설치자 내부에 쓰는 공개 입력이지, 종료한 원래 frame을 재구성하는 새 독립 실행기나 실제 host 수용 증거가 아니다. 별도 FIRST/모듈을 V6 capsule artifact로 추가하지 않았다. 자격·키·DB 데이터는 없다.

각 V6는 기존45artifact+manifest다. b0b5 대비 agent wheel·runtime.toml·containerd·shim **4artifact**만 다르고 나머지41은 같다. 현재 source/wheel914·현재 lock export·양 아키텍처 dependency31·원래 pause image·각 전체 artifact의 bytes/SHA/mode·같은 빌드 pair를 확인했다. 부분/기존 prefix 자동 채택, v1 fallback, 새 source/회계기/SQL은 없다.

## /tmp 삭제 뒤 복원한 것과 복원하지 않은 것

개발 호스트는 `san-Precision-5820-Tower`이며 Spark/실행 클러스터와 다르다. 시작 시 루트 여유 약1.5TB·backup 약549GiB였다. 큰 wheel/native 빌드·cache·검증 로그는 backup에 두고, capsule 생성/byte staging·socket 시험은 새 private `/tmp`만 사용했다. 완료 시 등록된 자기 임시 자료는 **2,023,059,456byte**, 시작 guard10GiB·이번 임시 예산4GiB 미만이다. 삭제/이동은 하지 않았다.

보존된 공개 b0b5 capsule을 알려진 SHA/bytes로 확인하고 새 private `/tmp` 사본을 공식 reader로 검증해 원래 ARM 의존성·uv·pause image·설정을 회수했다. 공유 backup 경로를 runtime custody로 인정하거나 공유 부모를 chmod하지 않았다. 과거 삭제된 비공개 원문·자격·진행 중 FD/SQLite를 재구성한 것이 아니다.

고정 빌드 도구161·upstream1409를 확인했다. Go cache 소실은 기존 mod/sum의 명시 버전과 h1을 가진 **공개152모듈**만 공식 공개 proxy/checksum 경로로 복원했다. 버전 선택·원본 Go mod/sum·uv.lock 변경0이다. Go가 GOMODCACHE 아래 overlay를 거절해 같은1409 bytes를 cache 밖 새 빌드 경로에 복사했다. 실패한 출력은 보존했고 아키텍처별 부분 출력을 덮어쓰지 않았다.

native6은 모두 실제 새 빌드다. 같은 compiler/native 소스·변환 소스·dependency 버전/h1을 대조했다. frontend2는 이전 ELF와 같은 bytes지만 containerd/shim4는 **전체 SHA와 `.text` 모두 다르다**. `go version -m`의 차이는 원래 upstream의 local replacement 경로이며, 이 사실만으로 전체 binary가 metadata만 다르거나 기계어가 같다고 주장하지 않는다. 초기 동일성 가정2회 실패를 보존하고 새 ELF SHA와 실제 새 pair에 고정했다. 이전 ELF를 새 빌드로 재명명하지 않았다.

## 실행한 설치·실패·경쟁·재시작 시험

기존 공식 `verify_release_install.py`의 새 venv에서 dependency31/product7을 완전 offline 설치했다. CLI27·runtime import51·recovery help3·전체914 bytes를 검증했으며 개발 의존성 bridge가 없다.

별도 새 offline 설치 환경의 **관련3파일93수집/93실행/93통과**, 실패/오류/skip0·경고6·JUnit499.182초다. 기존 keeper43·retirement43·reader7이며 새 TEST 추가0이다. pytest에 필요한 고정 TEST 의존성463파일과 저장소 tests/scripts만 별도로 허용하고, 제품 `packages/*/src` bridge/PYTHONPATH는 사용하지 않았다. 매 TEST setup/teardown/session 종료에 설치914 bytes와 모든 로드된 제품 모듈의 설치 위치를 확인했다. 자기 CPU/pidfd/SCM·원래 owner SIGKILL·별도 CLI·ACK 유실·현재 권한 철회·cache/서명 변조·fsync 실패/명시 재요청은 실제 코드로 실행했다. **Root/native 권위·cgroup Empty 양성은 TEST 투영**이며 실제 GPU/host 복구 수용이 아니다.

같은 overlay의 Go **6패키지·최상위117실행/117통과**·fail/skip0을 검증했다. 하위 TEST를 포함한 pass event547은117에 가산하지 않는다. 새 amd64 ELF의 containerd/shim version2와 입력 없는 frontend exit2/무출력 거절도 확인했다. daemon은 시작하지 않았고 ARM ELF를 실행하지 않았다.

양 아키텍처 실제 capsule의 byte staging **16사례/18child**는 경쟁 승자2·예상 거절16이다. 각 아키텍처의 경쟁1승자/1거절, 완료 후 재시작, 부분 실패/부분 재시작, 잘못된 pin, 전송/내부 변조, 잘림을 검증하고 원래 capsule/staging46파일을 보존했다. 이 숫자는 pytest가 아니며 설치/물리 권위도 아니다.

초기 설치 TEST 도구의 `py.py` 누락은 수집 전 실패1, scripts 검색 경로 누락은 수집 오류3/수집0이었다. 제품 source bridge 없이 도구 경로만 보완해3파일 전체를 재시험했다. 초기 Go117은90통과/27실패였고 긴 backup TMPDIR의 Unix socket bind 제한이 원인이었다. 짧은 새0700 `/tmp/n.XXXX`에서 같은6패키지 전부117통과했다. 초기 통과·오류·반복 CLI 확인을 최종 통과 수에 가산하지 않는다. 기존 전체32,200은 **이전 collect-only**이며 이번 전체 수집/실행0, 새 PG0, 보존35DB 접근0이다.

## 실제 환경 확인과 남은 경계

첨부 kubeconfig의 정적 인증/TLS 검증과 기존 product/system namespace·두 노드 UID/boot/Ready를 읽기 전용 확인했다. 두 노드는 Ready=true였으며 기존 Spark helper UID/image/container/restart3·hostPID/privileged·mount와 get pods/create pods/exec 권한도 확인했다. Secret/DB/GPU·실제 mutation0이다. Kubernetes 권한 부족이나 더 높은 kubeconfig 필요로 판정한 것은 아니다.

그러나 같은 privileged helper 내부에서 원래 prefix/공개 manifest·host Python SHA·자기 UID/capability/boot를 읽는 **host 사전 조회는 자동 안전 검토가 실행 전에 거절**했다. 구체 범위에 대한 사용자 응답은 대기 중이며 재시도·SSH/다른 Pod 우회0이다. host 조회·새 Root 설치·추가 프로세스/권한 하향 수용을 완료했다고 표시하지 않는다. GPU reset/드라이버 교체·서비스/노드/RBAC·DB/PVC·Unknown/Credit/slot 변경0이다.

감사244참조·4473 source SHA 전후 동일·SQL001..064/lock/원본11/동결45를 확인했다. [비공개 감사](../../.local/regression-evidence/root-qualification.Gqztgng3/audit-result.json) SHA는 `ed2f869e492461e2672b24b1d814bcaaef8e08c110868cc3b0ba4884b34a4355`이며 backup0700에 보존한다.

## 후속 개발915와 공급 경계

[정산 완료 원래 사본 정리](settled-orphan-metadata-retirement.md)에서 기존 agent4+신규1을 보정했다. payload915/8863a200은 관련339개 로컬 회귀를 통과했지만 아직 미공급이다. 이 문서의914/87d4 capsule/설치93·Go117·실제 환경 조회는 이전 cohort의 증거이며 새915의 설치/Root/GPU 수용으로 합산하지 않는다.

2026-10-30 후속 [915의 실제 offline 공급·설치 코드 검증](settled-recovery-offline-cohort.md)에서 새 양 V6·설치된 제품의 고유339통과·Go117·byte staging16사례를 완료했다. 앞의 미공급 설명은 그 이전 증분 이력이다. 실제 Root/GPU/정산 수용으로 확대하지 않는다.

## 다음 필수 개발·시험

같은914 cohort로 현재 권한/UID/boot·추가 helper1/자기 capability 하향·정확한 새 prefix 영향을 대조한 실제 Root CLI/진행 중 IO·컨테이너/host 복구를 수용한다. 이미 할당된 원래 사본은 기존 claim/CAS와 적격 allocation/end/fence 경로가 필요하다. 미할당 회수·CPU 종료·Pod 부재·NRI ACK로 Unknown을 해제하지 않는다.

이어 같은 실행 P1 source/S1/Raw/archive/headACK/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산 → 동일 설치 P2 공식 사용자 여정 → P3 고정 장애/backup/recovery/RC·최종 전체 회귀다. 완료한 공급·미할당 회수·앱 정리·동일 설치·Rancher 이동을 반복하거나 선택 기능을 추가하지 않는다. 첫 배포판은 아직 미완료다.
