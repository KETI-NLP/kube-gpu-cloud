# 실제 GPU 이미지 전송 복구·파일 트리 검증 병목 보정

2026-10-30~31 · 기준 `3bad03b8a39cf96fd2354075e1fe9ce87c29767f` · v0.829 후속 / schema066 유지.
[현재 상태](status.md) · [검증](../evidence/operating-gpu-image-supply-2026-10-31.json) ·
[직전 실제 FIRST 입력](operating-first-environment-inputs.md).

## 이번 구현과 실제 범위

같은 TLS Draft/policy와 캐시된 PyTorch 이미지 두 개를 사용했다. 별도 프로젝트·예약·회계기를 만들지 않았다.
실제 익명 NVIDIA registry의 manifest/config/layer digest를 캐시와 대조했다. 익명 bearer는 메모리에서만 사용하고 보존하지 않았다.
실행 cluster와 개발 호스트를 구분했으며 자격·키·관측 원문을 이미지에 포함하거나 전송하지 않았다.

| 노드/arch | 완전 공개 OCI TAR 크기 | TAR SHA256 |
| --- | ---: | --- |
| workstation1 / amd64 | 8,568,772,608 | `d487e3dbc19c4c6cbc42ef5a69d29055f5f68d21f0245d43c26959b963be8a1a` |
| spark-6bd6 / arm64 | 8,764,725,760 | `ef906cf8ed22c5c3a34ff60e45b8ce6331ecbfa25ac49063284d67e8d50a7b7e` |

이는 image reference digest와 다른 **TAR 자체**의 SHA다. reference는 기존 Draft의 architecture별 immutable digest를 유지했다.
`ctr images export --local --skip-manifest-json --platform`을 사용했다.
`--local`은 전송 API의 진행 메시지를 TAR stdout에 섞지 않기 위한 고정 구현의 선택이다.
근거: [현재 containerd 2.2.3 export 구현](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/ctr/commands/images/export.go).

처음 ARM stdout 전송은 child exit0이었지만 마지막 TAR 멤버가 잘려 있었다. 그 원문은 실패 자료로 보존했다.
종료 코드·길이 하한만으로 완전 이미지라고 인정하지 않았다. 원래 prefix의 별도 파일을 O_EXCL 생성·fsync하고 크기/SHA를 확정했다.
기존 승인 system namespace·동일 캐시 CPU 설치 Pod, hostPID false/SYS_CHROOT만/SA token 없음/deny-all을 사용했다.
RW는 원래18c prefix로 한정했고 GPU/daemon/CNI 실행 없이 임시 Pod·NetworkPolicy2개를 원래 UID 조건으로 정리했다.
Spark 원본 archive는 보존했다. workstation1 host에는 이 archive 공급·추출을 아직 하지 않았다.

## 4GiB 초과 이어받기 결함과 계약

정상 `kubectl cp --retries=3`도 중간에 끊겼다. helper의 `tail`이 `8761212929` 위치를 거절했다.
이미 받은 자기 파일 8,761,211,392바이트는 보존하고 source 재수출이나 같은 실패 명령 재시도로 덮지 않았다.

새 operator primitive `scripts/runtime_archive_slices.py`는 다음만 제공한다.

- root-owned0600/nlink1 원래 archive와 boot/manifest SHA·닫힌 선언을 검사하고 같은 read-only FD를 유지한다.
- manifest·archive의 held/named pin과 boot를 요청 전후 재검사한다. 경로는 원래 pilot prefix의 이미지 파일로 한정한다.
- `hash-prefix`와 최대64KiB `pread`를 사용한다. 64비트 offset·정확 길이·canonical base64·응답 SHA·선언 digest를 대조한다.
- stdin 세션을 유지하고 받은 응답을 소비·보존한 뒤 다음 요청을 보낸다. EOF/중복 JSON key/미확인 마지막 응답은 성공이 아니다.
- 고정 오류만 출력하며 host 쓰기·추출·GPU·journal·회계·native 권한은 없다. 응답의 authority는 항상 false다.

실제 복구에서는 source와 자기 partial 전체 prefix SHA가 같은지 먼저 확인한 뒤 54개 응답으로 3,514,368바이트만 추가했다.
같은 로컬 FD·이름 pin/fsync와 원본 전체 크기/SHA를 확인하고 명시 close 후 원래 exec의 exit0을 확인했다.
복구된 완전 ARM 파일은 backup에도 별도0600으로 보존했다. 실패했던 처음 TAR는 그대로 남겼다.
이는 아티팩트 복구이며 native owner·관측 ACK·allocation/fence/반환 영수증이 아니다.

## 검증 규칙을 유지한 반복 탐색 보정

큰 실제 이미지 검사에서 기존 `erase`의 전체 트리 순회가 반복되었다. 자기 순수 reader의 스택과 CPU 진행을 확인했다.
독립 로컬 계수에서도 새 파일3,000개에 기존 이름4,498,500개를 방문했다. 단순 관찰 timeout으로 같은 실행을 재시작하지 않았다.
원래 PID/시작시각/명령/UID를 확인해 자기 reader에만 SIGINT 한 번을 보내고 결과를 미완료로 보존했다.

`runtime_image.layer_tree`에 layer별 가상 경로 index를 추가했다. 새 파일마다 전체 트리를 훑지 않으며 실제 삭제 하위 트리만 방문한다.
implicit ancestor·root opaque whiteout·파일/디렉터리 교체·symlink 해석·forward hardlink의 원래 node identity를 유지한다.
압축 layer SHA·전체 padding/footer를 포함한 diffID·config·최종 tree digest·원래 FD 현재성·크기 제한은 그대로다.
호스트 경로를 따라가거나 압축을 파일 시스템에 풀지 않는다. 새3,000개 파일 시험의 lower 이름 방문은1회다.

새 개발 payload는 **928/c6b6a34b16ba43eeeb3694efa54fc2815fb6d68fd9ffc072a5799b5014d9dc7d**다.
기존928/fa36542f와 비교해 바뀐 제품 payload는 `gpu_platform_agent/runtime_image.py` 하나다.
원래 host18c·중앙41b8353f·gateway fa36542f를 새 코드가 설치된 것으로 표시하지 않는다.

backup 공용 조상0775는 기존 no-follow 신뢰 검사에서 거절되었다. 공용 디렉터리를 chmod하거나 검사를 완화하지 않았다.
자기0700 `/tmp` staging에 정확한 공개 bytes를 복사해 기존 공식 `prepare_user_serving_images.py`를 실행했다.
원문2와 복사본2의 완전 검증을 모두 통과했고 마지막 `OfflineImagesVerifiedNotAdmitted` manifest가 생성됐다.
원래 marker와 backup raw mapping을 보존했다. 전체 도구 실행은936.78초이며 중간 관찰을 재실행하거나 성공 수에 가산하지 않았다.
이는 offline 준비 완료다. 현재 정책/원래 native 권한·예약/실행 승인은 여전히 false이며 실제 GPU/LWS 수용이 아니다.

## 시험·보존·다음

고정4,586 파일 SHA·관련10전체파일 **404수집/404실행/404통과(신규93)**·실패/오류/skip0·경고2다.
새 offline7wheel/31의존성 설치에서도 같은404개를 제품 source bridge 없이 재검증했다. 두 실행을 합산하지 않는다.
새 시험은 전송72개·index21개이며 4GiB 초과 실제 sparse 파일·short read/EOF·오염 응답·경쟁·원래 세션 재시작 거절,
기존 전체 순회와 whiteout/hardlink 의미 비교·layer별 격리·탐색량 상한을 포함한다.
처음 TEST whiteout에 잘못된 비영 payload를 준7실패는 fixture만 고쳤다. 기존 empty whiteout 계약은 완화하지 않았다.
Go cold build timeout1건은 기존 backup build cache 환경을 따르도록 fixture를 보정했고180초 상한은 유지했다.
sandbox의 자기 kernel peer/systemd fixture 거절33건은 보존·같은 코드의 허용된 자기 process 뷰에서 최종404를 실행했다.
전체 **32,856은 수집만/전수 실행0**·직전32,763 ID 유지+신규93이다. 새TMP·잔여 PG pidfile0·보존35DB 미접촉이다.
프로젝트 도구의 Ruff/format5·mypy2·diff 검사를 통과했다. 처음 별도 system mypy가 보고한 미변경 import2건은 구분한다.

실제 node/helper UID/boot·기존 단일 worker·서비스 Ready는 유지됐다. source 회전/RBAC/노드 설정/서비스 중지·GPU/reset·DB/Unknown/Credit 변경0이다.
SQL001..066·uv.lock·원본11·동결45·이전 audit123/215/247참조를 최종 대조했다.
이번 private audit194참조 SHA는 `51a2ef3e3c435a98656e04c54d218a86239daaa9001b9f35383d07f60571eecc`다.
private 원문은 `.local/regression-evidence/operating-gpu-images-20261030/`에 보존한다.

다음 P1-O3/R2는 이번 검증 이미지를 사용해 실행 전 실제 디스크 여유/필요량 확인·보정 제품의 필요한 공식 공급과
완전 operating-v4 template·제한 executor 현재 GET·원래 startup/live FD·grant 전 policy/pin/NRI/실제 Group 권한 연결이다.
옛 prefix를 덮거나 준비 파일/닫힌 조회 FD를 실행 owner로 채택하지 않는다. 완료 worker 전환·무관한 설치/회전을 반복하지 않는다.
같은 실제 GPU/LWS/TLS·raw/archive/headACK/current/유실·재전송·재시작→기존 독립심사/원자 usage·원장·Credit 정산/정산 후 claim·
지원 다중노드→동일 P2/P3/RC·최종 고정 전수가 남았다. 실제 user Pod/LWS·GPU 계산·정산은 이번에도0이며 첫 배포판은 미완료다.
