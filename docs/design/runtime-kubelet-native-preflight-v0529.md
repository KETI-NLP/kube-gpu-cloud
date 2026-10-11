# FIRST native envelope와 kubelet 전환 전 사전 검사

## 발견과 계약

v528은 `_configured`에서 첫 writable S1 전에 native/CNI envelope를 검사했다. 그러나 `--check-kubelet`/ACTIVATE_CHECKED는 별도의 FIRST 입력 검사만 거쳐 `activate`로 진입했다.
따라서 기존6 cap으로 입력 검사를 통과하고 route/원래 kubelet 전환을 실행한 뒤, serve의 S1 앞에서 예측 가능한 native 부족으로 거절될 수 있었다. 이는 코드 순서와 로컬 시험의 증거이며 실제 node 전환·실패를 실행한 증거가 아니다.
새 요구조건을 만들지 않고 같은 `_validate_launch_envelope`를 `_first_resources.current`에 연결했다. FIRST actor/current·원래 kubelet/primary·parent/ELF를 확인한 같은 frame에서 기존 native/CNI mask를 검사한다.
`check_first_inputs`와 manager constructor·first resource provisioning·checked activation이 같은 검사를 사용한다. callback/mask/PID를 외부 입력으로 받지 않는다. caller의 snapshot은 readiness/native lease가 아니다.
OriginalKubeletResources constructor는 별도 socket 생성 뒤 같은 current를 atomic bind 직전 다시 실행한다. snapshot 뒤 기술적 envelope가 바뀌면 leaf를 만들기 전에 거절·원래 borrowed FD/foreign leaf를 보존한다.
기존 `_configured`의 S1 앞 검사와 native 효과 직전 재검사는 그대로다. namespace·kubelet·GPU·source·current authority·CAS·회계 조건을 대체하지 않는다.
이 검사는 FIRST v2/v4 bound frame에만 적용한다. inherited read/recovery의 v1/v3·inspect·이미 recorded resource current/inherited/close는 새 native admission을 요구하지 않는다.
metadata child CNI mask3·native parent의 기존13·Owned의 기존 최소 읽기/정리 조건을 합치거나 새 권한을 부여하지 않는다. 실제 signed Owned/GPU/물리 반환 수용은 아직 미완료다.

## 최종 결과

기준 `ea1a698` / schema062다. 개발528의 S1 이전 검사만으로는 checked activation의 원래 kubelet 전환보다 먼저 부족을 거절하지 못하는 코드 순서를 확인했다. 실제 전환은 실행하지 않았다.
기존 `_validate_launch_envelope`를 FIRST 공통 current에 재사용·atomic listener bind 직전 재검사한다. manager constructor/check/provision/checked activation이 동일 기존 native/CNI13을 검사하며 새 mask·권위·회계기0이다.
metadata/read/기존 recorded resources close에는 NEW native admission을 요구하지 않는다. 그 읽기 성공은 실제 signed Owned 복구나 native authority가 아니다.
신규35 포함 관련13파일 **449 수집/실행/통과**·fail/error/skip0·경고2·동일 final source/고유 case/collection-JUnit exact다. 전체551파일 **15,233 수집만/전수 실행0**이다.
root/cap/central·metadata producer early-floor 긍정은 TEST이며 실제 kernel/pidfd/Unix/원래 FD·leaf 보존과 구분했다. 기존 실제 unprivileged writable-S1/native 거절과 신규 실제 부모의 child/publication 이전 거절은 유지한다.
source1480 중 기존5 변경/신규 test1·native70/SQL-lock63/원본11/frozen45/history/직전private94 보존·시험 실행 호스트의 새 /tmp PostgreSQL 잔존0이다.
이번 actual cluster GET/변경·host exec/write·kubelet 신호·추가 capability·source CAS/새 예약·GPU·수동 DB·보존35DB/old pilot 접촉0이다. 개발529 미설치·마지막 실제 제품 image523/host527/source6와 구분한다.
**첫 native/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. v528에서 실제 확인한 기존6 대비 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7의 workstation1 전용 Pod 변경분은 여전히 미승인·부여0이다.
**다음 P1-O3 개발·시험:** 위7 변경분 확정→current coherent 설치 조합/독립 opaque·actual group/Pod selector/원래 manager FD 준비→효과 직전 scope/권한/UID/boot/primary feature·공유 Pod 영향→checked first whole/조건부 원복·Owned→GPU/독립 allocation·fence/raw/headACK/current/물리 반환/기존 비영 중앙 정산·멀티노드다.
이어 같은 P2 공식 사용자·복구→P3 수용/RC/최종 전수 실행이다. 동일 승인 반복 질의/새 Unknown 성급한 생성·강제 해제/원장·Credit 우회/optional 기능/종료 조건 축소0이다.

## 시험·초기 실패와 TEST 경계

신규35는 six와13개 bit 누락×check/provision28·비root 거절1·snapshot 뒤 bind 직전 eff/KILL 누락1·32 동시 새 검사1·recorded metadata resource read/close1·공식 check/checked activation 무효과 거절2·실제 비특권 부모의 child/publication/S1 이전 거절1이다.
새 FIRST timing의 UID/cap/central 긍정은 TEST namespace-like os seam과 닫힌 mask 입력이다. 실제 호출 thread syscall matrix40은 기존 launch-envelope suite에서 실행한다. 둘을 실제 host native 권위로 주장하지 않는다.
기존 shared envelope fixture는 metadata/root/native 긍정이 TEST임을 명시하고 새 FIRST alias만 TEST port로 둔다. 새35는 실제 product validator를 복원해 타이밍/거절을 검증한다.
metadata manager의 resolved/pending 고정 TEST bootstrap과 local crash/SCM producer2에도 early-floor TEST port를 명시했다. 이는 실제 publication/원래 FD 수명 시험을 위한 것일 뿐 기존 REAL `_configured`/S1/native unprivileged 거절은 해제하지 않았다.
신규 actual-unprivileged 부모 시험은 real guard를 사용해 child/metadata publication path/입력 파일/listener/S1 부재 및 원래 borrowed kernel handles 보존을 확인한다. node의 root/capability grant와는 다르다.
첫34는24 통과/10 실패: 기존 CNI와 GPU 오류 이름을 하나로 기대했고 CLI exit/stderr assertion이 틀렸다. 두 번째34는32 통과/2 실패: snapshot을 TEST 입력 파일 작성 전에 찍었다. 제품 guard 완화 없이 TEST assertion만 보정했다.
focused66은65 통과/1 실패 후 pending metadata child의 새 early-floor seam을 명시해66 통과했다. initial related449는446/3 실패·다음은447/2 실패였고 TEST producer 수정 중 source_changed로 최종에 합산하지 않는다.
producer3 집중 통과와 focused66 통과는 최종449에 중복 합산0이다. 최종13파일은 고정된 동일 source·고유 nodeid·full collection/JUnit exact로 다시 실행했다.
첫 local 감사 재실행은 `_write_new` 출력 이름 충돌로 중단됐다. 기존 출력을 보존하고 closure 이름으로 새 감사만 실행했다. 최초 patch context/order 두 실패는 파일 변경0이었다.

## 실제 실행·다음 범위

이번 실제 Kubernetes·host 작업은0이다. 마지막 실제 v528은 승인6-cap Pod에서 부족7을 확인·원래 UID로 임시 객체 정리·같은 Draft1/placement1/Ready scope5/policy2/Credit 금액을 대조했다.
현재 관측을 수행하지 않았으므로 그 snapshot을 새 current proof로 취급하지 않는다. 마지막 installed image523/host527/source revision6·immutable prefix `runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`와 개발529의 수준을 구분한다.
신규7 변경분의 승인 응답은 없다. 자동 goal continuation은 권한 변경 승인이 아니다. native/S1·새 group 예약·kubelet signal·7 cap 추가를 이번에 실행하지 않았다.
static 독립 입력 준비 후 실제 효과 직전 current subject/권한·scope expiry/UID·node boot·FD/primary feature/영향을 재검사해야 한다. scope 만료 `2026-10-11T15:08:20.940314Z` 임의 연장0이다.
unknown 예약/Credit/slot 강제 해제·수동 SQL·새 회계기·API404/Pod 종료/fixture/ACK로 allocation/fence/물리 반환 추정0이다. 기존 P1 실제 수용→같은 P2→P3/전수 실행으로 종료 조건을 유지한다.
