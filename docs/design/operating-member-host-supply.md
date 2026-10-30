# 운영 member 보정본의 두 노드 실제 공급

2026-10-30 · 기준 `74fcbd3a` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-member-host-supply-2026-10-30.json) ·
[보정 구현](operating-member-execution-path.md) · [원래 source 연결](operating-host-source-connection.md).

## 완료한 실제 공급

같은 `gpu-platform-pilot-release-v0829` 중앙을 유지했다. 중앙 이미지/DB/worker rollout은 하지 않았다.
workstation1(AMD64/TITAN RTX)과 spark-6bd6(ARM64/GB10)에 보정한 제품927/`18c45577`을
새 prefix `/var/lib/gpu-platform/runtime-pilot-18c45577445c77bdb2f030af379985ca`에 각각 단회 배타 설치했다.
이 prefix는 양 노드의 별도 host 파일시스템에 있다. 기존 설치를 덮어쓰지 않았다.

공식 `install_runtime_pilot_inputs.py`를 사용했으며 각 CLI27·제품927파일·45artifact의
전체 bytes/mode·root 소유권·원래 prefix inode/manifest SHA를 확인했다.
두 노드의 **실제 설치 CLI smoke54회**는 pytest 수에 더하지 않는다.
daemon·kubelet/native frontend·GPU 프로그램은 기동하지 않았다.

보정한 설치 script 두 개를 포함한 공개 script4개씩은 별도 root 소유0700 경로
`/var/lib/gpu-platform/runtime-first-tools-18c45577445c`에 배타 보존했다.
파일은0600·SHA/크기/문법을 확인했고 실행하지 않았다. 공식 원래 frame은 향후 같은 내구 공급본을
사용해야 하며, 이 파일 복사를 원래 프로세스/FD custody나 runtime 기동 성공으로 해석하지 않는다.

## 전달물과 검증된 입력

직전 검증한 제품7wheel을 재사용했으며 이번 새 wheel 빌드로 표시하지 않는다.
고정 Go/upstream1409·native 입력을 대조해 native6 ELF를 실제 새 빌드했고 직전과 모두 bytes 동일했다.
현재 whole frontend/package927 결합 metadata는 새 payload를 가리킨다.
고정 의존성31·현재 uv.lock offline export·원래 pause image를 검증했다.
각 capsule은 manifest를 포함46파일 전체 bytes/크기/mode를 검증했고, 직전 대비 바뀐 artifact는
agent wheel과 새 prefix를 쓰는 runtime.toml 두 개뿐이다. 기존 전달물7파일과 delivery는 보존했다.

- AMD64 capsule:144,168,960바이트·SHA `2a8d9609383ae5d258ddde648a68f40e7781a8f229fbca637b49d2e2230f165d`.
- ARM64 capsule:138,700,800바이트·SHA `fa3a6cc825b51780071069a8475db40b519b3b61a3296d8cc1f80cac27312dab`.
- 공개 전달 metadata: `.local/release-operating-offline-18c45577445c/delivery.json`,
  SHA `a2f512e505e92e34b3672b734212a30f62d0035bb1c9f668af18c1bbb18ff493`.

공개 staging은 새 private `/tmp`에서 수행했고 전달물/원래 증거는 backup에 따로 보존했다.
공개 source/capsule/script만 전송했으며 자격·개인 키·DB 데이터·관측 원문을 넣지 않았다.

## 현재 환경·영향·원래 자료 보존

실제 작업 전후 동일 Kubernetes 주체와 cluster/system/product namespace UID,
node UID/boot/Ready·기존 helper UID/container/image·중앙 API/worker4 metadata를 대조했다.
기존 승인과 동일한 system namespace·hostPID·AppArmor Unconfined·세 capability·RO host root·
정확 platform-parent RW mount·GPU 요청0·SA token 비장착·API8443 전용 egress 범위다.
두 설치는 quota2CPU/2Gi 안에서 순차 실행했다. quota/RBAC/새 namespace·노드/driver 변경은 없다.

자기 installer Pod·정책 **4객체를 원래 UID 조건으로 정상 정리**하고 부재·quota 사용량0을 확인했다.
이 삭제/부재는 GPU 물리 반환 증거가 아니다.
정리 후 별도 기존 read-only helper와 새 설치 Python이 다음을 독립 대조했다.

| 노드 | 새 설치 | 공개 script | 기존 manifest 보존 | 원래 source 파일 보존 |
| --- | --- | --- | --- | --- |
| workstation1 | 927파일·45artifact | 4파일 | 32개 hash/inode/device | 42파일 SHA |
| spark-6bd6 | 927파일·45artifact | 4파일 | 45개 hash/inode/device | 43파일 SHA |

원래 source4의 실제 TLS 현재 등록·원래 ID/epoch를 확인했다. central session0·local retained/ACK0이며
원래 파일은 기존 모드로 열기 전후 동일했다. source API 조회만 했으며 등록/철회/회전·직접 DB/SQL·회계 쓰기는 없다.
기존 키/epoch/이력·Unknown/Credit은 변경하지 않았다.

준비 driver의 수기 prefix가 한 글자 길었던 최초 읽기는 효과0이었다. 실제 설치 preflight는
검증된 delivery의 정확 prefix를 사용·부재를 확인한 뒤 실행했다.
Spark의 첫 준비 입력에는 AMD node UID가 남아 있어 현재성 검사가 dry-run/CREATE 전에 거절했다.
실패 자료와 기존 script를 보존하고 실제 Spark UID·Pod/정책 부재를 확인한 뒤 입력 한 곳만 보정했다.
로컬 JSON 조합 오류도 실제 리소스 생성 전이었다. 제품 검사나 권한을 완화하지 않았다.
임시 Pod own emptyDir만 같은 inode의1777로 준비했고 host `/tmp`는 바꾸지 않았다.

## source build 결합은 다음 사전 작업

중앙은 기존927/`41b8353f` 그대로이고, 두 host의 새 설치는927/`18c45577`이다.
원래 네 source의 현재 등록은 **옛41b8353f 설치/build binding**을 유지한다.
새 설치 prefix/manifest/build로 계산한 binding은 두 노드 모두 다르다는 것을 명시적으로 기록했다.
옛 현재 등록을 새 build의 allocation/fence·원문 생산 권위로 재표시하지 않았다.
새 binding은 아직 등록되지 않은 사전 계획이며 grant/양성 head/정산 권위가 아니다.

다음은 기존 material **v2·expected-revision CAS**를 재사용해 동일 source ID의 새 build용 epoch를
사전 연결하는 것이다. 실제 현재 등록/session·원래 outbox를 다시 대조하고 새 material/outbox만 배타 생성한다.
원래 키·epoch·원문·Gap은 보존하며 기존 파일을 덮어쓰거나 새 source ID/프로젝트로 과거 Unknown을 우회하지 않는다.
이번에는 그 회전·중앙 변경을 수행하지 않았다.

## 관련 회귀와 다음 필수 P1-O3/R2

같은4548 소스 SHA·관련4전체파일 **134수집/134실행/134통과**, 신규0·실패/오류/skip0·경고2·
pytest/runner exit0·새TMP PG pidfile0이다. 외부 양성은 TEST·실제 설치/CLI와 합산하지 않는다.
전체32,497은 직전 수집 이력·이번 전체 수집/전수 실행0·최신 고정 전수 수용 미완료다.
제품/script/TEST 변경0·SQL001..066/uv.lock·원본11/동결45를 대조·보존35DB 접근/기동0이다.
새 pytest134와 직전499/설치 재검증28을 합산하지 않는다.

비공개 `.local/regression-evidence/operating-member-supply-20261030/audit.json`의258참조 SHA는
`995c66eb518186138ef5458fefae9a688ac03ecad9d6222bdc3250cb96d66ca4`다.
원래 공급/native·두 설치/UID/terminal·독립 bytes/source/current·새 binding 비교·고정 소스/JUnit을 결속한다.

**다음:** 같은 v0829 중앙과 이번 새18c45577 host를 유지한다. 기존 v2 CAS의 사전 epoch/build 연결과
원래 host bootstrap·grant 전 운영 policy/pin·NRI/live custody를 한 경로로 연결한다.
운영 계약과 물리 경로의 구분도 전체 공식 입장/설치 경로에서 대조한다.
같은 실제 비영GPU/LWS의 두 S1/raw/archive/headACK·유실/재전송/재시작/current·
독립 심사/기존 원자 정산/정산 뒤 claim·지원 다중노드→동일P2/P3/RC·고정 최종 전수가 남아 있다.
완료한 중앙 설치/노드 공급·내부 backing 연구·반복 승인을 되풀이하지 않는다. 첫 배포판 미완료다.
