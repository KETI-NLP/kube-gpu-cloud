# 새 실행 수명의 source 연결 주소 준비

2026-11-06 · 기반 `5d0f4899` · 중앙 `f6f4b9d8` / schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/source-transport-preparation-2026-11-06.json).

## 실제 원인과 수정 범위

같은 새 Draft의 실행 준비 중 두 노드 source 조회가 시간 초과됐다. 원래 설정은 교체 전 API Pod
`10.42.2.107`을 가리켰지만 현재 Pod는 `10.42.2.135`였다. 현재 동일 Service
`10.43.14.32`의 UID·selector·8443 포트와 EndpointSlice의 Ready·현재 Pod UID/IP를 대조했다.
이는 더 높은 권한이나 source 자격 회전이 필요한 오류가 아니라, 새 실행 입력의 오래된 연결 주소 문제다.

`gpu_platform_agent.runtime_source_transport.prepare()`와 module CLI는 기존 allocation/release
입력 검증·`AuthorityRemote`·등록 검사 `_registered`를 재사용한다. 독립적으로 제공한 원래 입력 SHA와
현재 cluster/node/boot scope를 요구하고, HTTPS 원점·CA·등록·epoch·키·token 경로를 보존한다.
달라지는 값은 **반환하는 새 입력 사본의 `transport.connect_address` 하나**다.

원래 source 디렉터리와 등록·키·token·CA의 열린 FD/경로 신원을 GET 전후에 대조한다.
등록 GET→세션 목록 GET→등록 GET이 모두 통과해야 새 입력을 반환한다. TLS/현재 권한 실패,
등록 변경·철회·404·부정확한 양성 flag·입력 교체나 유실은 그대로 거절하고 자동 재시도하지 않는다.
사용한 source의 비어 있지 않은 이력도 허용하되 SQLite/outbox를 열거나 원문·ACK를 수정하지 않는다.
세션 수는 조회 결과일 뿐 원자 head/ACK·실행/반환·정산 권한이 아니다.

이 도구는 **새 원래 실행 수명의 준비**에만 사용한다. 이미 살아 있는 source/remote의 목적지를
바꾸거나 소실한 FD를 재생성하지 않는다. 원래 `source.json`도 덮어쓰지 않는다. 후속 원래 생성자와
native current 검사는 그대로 수행하며, 반환된 사본이나 과거 조회 성공을 그 검사 대신 쓰지 않는다.
허용할 실제 주소 범위는 호출자가 먼저 현재 제품 Service/endpoint와 대조한다.

```bash
python -m gpu_platform_agent.runtime_source_transport \
  --kind allocation --source /absolute/private/source.json \
  --inputs-sha256 ORIGINAL_CANONICAL_INPUT_SHA256 \
  --scope-json '{"cluster_uid":"CURRENT_UUID","node_uid":"CURRENT_UUID","boot_id":"CURRENT_UUID"}' \
  --connect-address CURRENT_APPROVED_SERVICE_IP
```

출력에는 경로와 공개 신원·hash만 있고 key/token 원문은 없다. release source에는 `--kind release`를 쓴다.
새 등록·회계기·DB migration·설정 자동 탐색은 추가하지 않았다.

## 같은 두 노드의 실행 준비

기존 revision10 source가 결속된 967파일 설치 prefix를 유지했다. 더 나중의 별도 진단 prefix를
원래 실행으로 채택하지 않았다. 현재 공식 FIRST에서 두 설치의 `state/root/native/cni/keys`가
아직 없음을 확인한 뒤 기존 공식 도구로 각29개 layout 디렉터리·빈 native root1개·native journal
키2개·CNI 파일6개를 최초 준비했다. 이 키는 source 키 회전이 아니며, 아직 S1 journal 생성도 아니다.

임시 CPU Pod2/NetworkPolicy2는 기존 승인보다 좁게 hostPID false·SYS_CHROOT만 사용했다.
host root는 읽기 전용, RW는 정확한 기존 prefix만 허용했고 네트워크·SA token·GPU 요청은 없었다.
CNI 자격은 복사하지 않았으며 CNI·BPF·daemon·GPU를 실행하지 않았다. 자기 객체4개는 UID/RV 조건으로
정상 정리했고 system quota는0으로 돌아왔다. 준비 디렉터리·키·원문은 보존했다.

독립 기존 helper의 새 FIRST2와 현재 환경·드라이버 ELF5개/계산 mount28개씩을 확인했다.
새 도구만 검사 프로세스 메모리에서 실행해 같은 Service/TLS로 등록4개·GET12개를 검증했다.
이는 노드 전체 package/image 공급이나 실제 원래 native 수명을 확보했다는 뜻이 아니다.
source ID·revision10·epoch·키·기존 source 파일119개와 모든 bytes/hash는 그대로다.
같은 Draft/profile generation1·중앙 Secret 전체 bytes·선택35테이블도 보존했다.

## 로컬 실패와 경쟁 및 재시작 시험

최종 관련12전체파일은 432수집·432실행·432통과이며 신규90개, 실패/오류/skip/중복0·경고2다.
고정2,466 source SHA에서 기존 source 현재성·설치·release/중앙 원자 회계와 FIRST 준비 회귀를 함께 실행했다.
TLS는 실제 로컬 서버, source/장치 권한은 TEST다. DB 시험은 새 `/tmp` PostgreSQL만 사용했다.
원래 파일의 유실/교체·symlink/hardlink/공개 mode·잘못된 scope/hash/주소/CA·전후 권한 철회·404·양성 flag·
malformed catalog·동시 읽기·별도 프로세스 재시작·실패 후 FD 누수와 비영 원문 보존을 확인했다.

최초 신규50 시험 중 CLI2개는 기존 strict decoder의 함수 인자를 잘못 호출해 실패했다. 원래 decoder의
호출 계약과 입력 상한을 적용해 보정했고 최종 단일 실행으로 재검증했다. 예비165·222와 변경 전48통과는
최종432에 합산하지 않았다. 이번 전체 저장소 수집/전수 실행은0이며 과거35,652는 수집만이다.

## 다음 필수 실행과 시험

완료한 layout·native 키·CNI 최초 준비와 source 회전을 다시 수행하지 않는다. 다음 P1-O3/R2는
이 입력을 현재 이미지/ref·content·접근·용량과 연결하고, 새 원래 paired bootstrap/관측 수명 안에서
내구 S1 journal을 만든 뒤 예약하는 것이다. 선언·빈 native root·GET 결과는 Ready나 원래 FD가 아니다.

같은 GPU 정상 계산→원문/head/ACK→실제 종료·재실행 차단→기존 중앙 비영 usage/release/원장/Credit
정산과 예약 반환을 같은 실행 ID로 수용해야 한다. 이어 지원 다중노드 학습/LWS·rank 실패·Gap/재전송·
worker 재시작/중복 청구 방지→동일 설치P2→P3 비영 원장 backup/restore·운영/고정RC·최종 전수로 종료한다.
driver/reset/reboot·완료 사고·scope/gateway 재승인을 새 gate로 반복하지 않는다. 첫 배포판은 미완료다.
