# 현재 실행 선언을 원래 SSH pair에 연결하기

2026-11-13 · 기반 `216e0f27` · [현재 상태](status.md) ·
[직전 pair 계약](native-ssh-pair-handoff.md).

## 이번 수정

`OriginalOperatorNativePair.from_inputs()`는 종전에는 target/attempt와 실행 namespace/subject만
묶었다. 따라서 두 번째 선언의 설치 경로·manifest·stage나 기존 typed 입력 오류를
SSH/sudo 인증 뒤에야 발견할 수 있었다. 인증 실패나 과거 GPU 사고의 원인을 이 공백으로
소급 확정하지 않는다.

기존 startup의 wire 검사만 모듈 함수 `validate_packet()`으로 추출했다. 새 검사기나
권한 제공자를 만들지 않았다. 기존 startup은 같은 함수를 호출하며 원래 PID/thread·pipe·
expected pin·단회 송신·현재 권한 callback은 그대로 유지한다.

`from_inputs()`는 caller 입력의 detached copy에서 다음을 수행한다.

1. 기존 transport 행 두 개를 검증하고 관리 신원과 실행 신원을 분리한다.
2. 노드별 설치 prefix/manifest와 해당 transport의 정확한 단회 stage를 대조한다.
3. 기존 `packet()`과 공유 검사로 양쪽 선언을 검사한 뒤에만 pair 디렉터리를 만든다.
   기존 static/image-store/bootstrap TLS 및 코드·hash 계약을 재사용한다.

선언/token/packet은 pair 객체나 디스크에 저장하지 않는다. 경로를 자동 치환하거나 과거
credential/FD를 채택하지 않는다. 준비 이후에는 기존 `authenticate_next()` 두 개와
`create_driver_once()` → `driver.bootstrap_pair_once()`를 사용한다. driver도 송신 전에
양쪽을 다시 검사한다. 준비 검사가 native의 모든 커널 사실·실행 권한·TLS 자격의 현재성을
증명하는 것은 아니며, 그 검사는 기존 실제 frame에 남아 있다.

## 현재 실제 API 상태

기존 r2 API Pod UID와 Secret UID/전체 hash, 현재 관리 subject·노드 UID/boot를 대조하고
원래 TLS CA/SNI의 loopback 경로로 공식 Client를 사용했다. 기존 개발 fixture 발급자의
서명키·issuer·두 subject를 그대로 사용해 짧은 token을 메모리에만 발급했다. 새 제공자나
계정·상위 Kubernetes 자격을 만들지 않았다. 자기 로컬 터널만 종료했다.

공식 API GET은 **9개 성공·1개 NotFound**다. 그중 현재 목록 조회 5개에서 실행12개는
모두 `ExecutionUnknown`이고 활성 engine profile 목록은 비었다. scope3개는 `Absent`다.
이 목록만으로 현재 물리 GPU·보류 Credit·미해결 사고 수를 산정하지 않는다.
후속 4개 성공 조회에서 기존 사용자 프로그램, 정책 revision5/기한
`2026-11-08T08:22:44.009577Z`, 기존 rate와 scope 이력을 보존했다.

NotFound 1개는 과거 **배치 profile** ID를 engine-profile GET에 사용한 개인 조사 코드의
종류 혼동이다. 권한 부족·node/GPU 반환의 근거가 아니며 fallback/새 자격 요구는 없다.
그 전 개인 조회 코드의 CA 파일 위치 오류와 `Client.whoami` 메서드명 오류도 별도로 보존했다.
각 오류는 공식 API HTTP 이전이며, 이를 제품 실행 실패나 테스트 성공으로 합산하지 않는다.

기존 정책 기한과 실행 구역은 현재 정상 실행에 재사용할 수 없다. `Absent` 구역에 Ready
전용 renew를 요청하거나 과거 Unknown을 Draft로 바꾸지 않는다. 실제 실행을 시작할 때
기존 공식 경로로 새 유효 scope·정책 CAS·미예약 Draft·배치/route 및 기존 gateway의
현재 구역 연결을 준비해야 한다. 만료된 승인을 무기한 연장하거나 임의 SQL로 복구하지 않는다.

## 다음 필수 묶음

GPU 없는 실제 SSH/kubelet 수명은 이미 수용했고 반복하지 않는다. 새 scope의 UID/Queue/SA·
기존 제한 gateway 접근과 현재 실행/관측 TLS, 현재 노드 선언을 한 실제 실행에 맞춰 준비한다.
그 원래 두 SSH 수명에서 예약 전 S1 → 같은 사용자 LWS의 GPU/raw/headACK/end/fence →
기존 중앙 비영 정산·반환을 수용한다. 실제 sudo는 기존 운영자 TTY이며 비밀번호를 파일/채팅으로 받지 않는다.

이번 실제 scope/정책/Draft 변경·SSH/sudo/native/S1/GPU/정산·DB 쓰기는0이다.
지원 P1, 같은 설치 P2, P3 비영 복구·고정 RC·전체 회귀와 첫 배포판 종료는 아직 남아 있다.

## 검증 기록

[기계 판독 증거](../evidence/native-pair-input-preparation-2026-11-13.json).
관련20전체파일 **688수집/688실행/688통과**·신규20부분집합·실패/오류/skip/중복0·경고2다.
pytest74.17초/runner75.02초이며 실행 전후 source pin이 같았다. 새 `/tmp` PostgreSQL은 종료·제거했다.
Ruff/format4파일·mypy2모듈, SQL001..068·uv.lock·원본11·동결45·내구92와 보존35DB 비기동을 확인했다.
비공개 감사50참조와 직전 감사26참조를 보존했다. 전체 저장소 회귀는 이번에 실행하지 않았다.

새20개는 명시적 TEST 입력으로 설치/store/config/접속 선언을 조립한다. 올바른 양쪽 입력,
잘못된 두 번째 입력16종의 연결 전 거절, wire hash 변조·caller 입력 변경·기존 디렉터리 재시작 채택 거절을 검사했다.
기존 원래 CPU Popen/pending·thread/철회·송신 유실·DB 회귀는 최종 관련 집합에 포함된다.
초기64/44/20오류는 fixture import 누락, 중간317/313/4실패는 TEST prefix 형식이 transport 정책과 맞지 않은 오류다.
TEST만 수정했고 초기/중간·직전668을 최종688에 더하지 않는다. 합성 선언은 실제 node/FD/권한 증거가 아니다.
