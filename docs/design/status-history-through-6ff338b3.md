# 6ff338b3까지의 개발 상태 이력

이 파일의 현재/다음 표기는 해당 증분 당시의 기록이다. 현재 작업은 [status.md](status.md)를 따른다.
아래 구분선 이후에 6ff338b3의 status.md 본문을 bytes 그대로 보존한다.

---

# 공용 GPU 플랫폼 현재 개발 상태

2026-11-08 · 실제 중앙·gateway 코드 `3e2de0ec` / v0.829 후속 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. PodSpec 비교 수정의 검증 배포물·양 노드 비활성 공급/준비를 완료했다.
현재 필수 작업은 **준비/기동 전체 시간 대조·보완 → 같은 P1 정상 사용자 GPU·비영 정산 수용**이다.
[남은 전체 범위](../handoff/sol-development/04-remaining-work.md) ·
[현재 공급·검증·다음](pod-defaults-runtime-supply.md) ·
[최신 검증](../evidence/pod-defaults-runtime-supply-2026-11-08.json).

## 현재 수정 agent 두 노드 공급·설치본 수용

제품a7c501d2의 wheel7/의존31·986 payload와 양 아키텍처 native/V6 자료45개씩을 offline으로 대조했다.
source-free 설치본9전체파일365수집/365실행/365통과·실패/오류/skip/중복0·경고2·665.01초다.
새 `/tmp` PG 종료·2,379 source pin·986 설치 payload 불변이다. 소스365/신규44와 같은 고유 사례로 합산하지 않는다.
workstation1/Spark의 새8bce3de6 경로에만 설치·초기29디렉터리/seed2/CNI6을 준비하고
독립986파일/45자료/27진입점/모듈8·FIRST 빈 root를 확인했다. CPU 생략 비교2/명시적 잘못된 값 거절30은 GPU 수용이 아니다.
임시4객체 UID/RV 정리·system/trial Pod0/quota0·중앙 READ ONLY35 동일을 확인했다.
기존967/985/986·source119/S1/봉인·현재 route3·SQL68/lock/원본11/동결45/내구92/보존35DB 비기동을 보존했다.
비공개 감사159와 기존473/174참조를 대조했다. 개인 어댑터의 옛 영수증/정책 기준 오류는 원격 쓰기 재실행 없이 정정했다.
새 bootstrap/S1·GPU/BPF/CNI 실행·서비스·RBAC/driver/reset·source 회전·예약/정산은0이며 전체 회귀도 아직이다.
직전 실제 Ready42.789초/남은 창47.227초에 비춰 새 원래 실행 전 전체 준비/기동 예산을 맞춘다.
남은5회 같은 속도의213.945초는 추정이며 실제 새 측정이 아니다. 이번에는 제한/시각/권한 검사를 변경하지 않았다.
다음 P1-O2/O3 정상 GPU/비영 중앙 정산 → 지원 P1 → 동일 설치 P2/P3다. 완료한 공급·사고·source/driver를 반복하지 않는다.
아래는 공급 전 원인 수정과 이전 증분의 이력이다.

## 직전 실제 Pod graph 거절 원인과 보완

새 group5bc0be68/attempt9dc872c4는 실제 Ready42.789초 뒤, start_before보다47.227초 앞서 첫 bind를 요청했지만 거절됐다.
새 제한 진단이 실제 member-graph291을 가리켰다. 중앙 원래 manifest/해시를 READ ONLY gp_api로 대조했고,
보존한 실제 두 Pod에서 nodeName은 맞지만 hostPID/hostIPC/hostNetwork=false 키만 생략된 것을 확인했다.
공식 PodSpec의 false/omitempty 표현과 맞는다. 거절 후 새 Pod 조회는 빈 목록이었으며 이 자료를 현재 허가로 취급하지 않는다.
원래 값·해시·전후 raw spec 동일성·권한/UID/owner/source 검사는 유지하고 정확히 이 세 False/누락만 비교 사본에 기본화한다.
True/null/0/문자열·임의/포인터 bool·다른 누락·중간 사양 변경은 거절한다. 실제 사전 객체의 로컬 투영 재검증2개도 통과했다.
이 변경은 agent 모듈이라 새 packet만으로 적용되지 않는다. 기존 native5ec9/986·source119는 보존했으며 새 공급은 아직이다.

원래 frame2 exit0/FD·자격 제거·namespace 복귀·S1 24,576바이트, NRI434/420초 exit0/DurationElapsed·raw49/109,
독립 socket stat·이번26 UID 정리/system quota0을 확인했다. observer restart0/coordinator restart6을 구분한다.
이번 사고a4881051만 기존 source 각4기록/자기4KiB/free/destroy·별도 계정 원자 결정83f83f60으로 종결했다.
GPU예약2/hold780μC·quota6만 반환하고 Unknown 이력·영구 retirement·물리 반환/정상 정산 false를 보존했다.
결정35테이블 delta7/보존28·재생 추가 쓰기0·GET8/route/설치·기존 사고 보존이다. 계정 분리는 독립된 사람의 심사가 아니다.
관련9전체파일 고유 **365수집/365실행/365통과·신규44**, 실패/오류/skip/중복0·경고2·668.35초다.
새 `/tmp` PG 종료·고정 소스·Ruff/format2·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동,
기존2,378 pin 중2,377 보존/1변경·신규 시험1을 확인했다. 비공개 감사473/174참조다.
직전382는 재실행/합산하지 않았고 전체 회귀는 아직이다. activation/start·정상 사용자 GPU·비영 정산은0이다.
다음은 같은 검증 소스의 양 아키텍처 공급·설치본 검사 → 정상 GPU/비영 정산 P1 → 지원 P1 → 같은 설치 P2/P3다.
완료한 source 회전/권한·driver/reset·과거 사고를 반복하지 않는다. 아래는 직전 증분의 이력이다.

## 직전 실제 시간 감소와 원래 거절 진단

새 group7289250a/attemptd1ddcc4e의 실제 전체 Ready는43.168/41.626초·각164 kubectl 호출이었다.
첫 bind까지95.314초로 직전156.602초보다 줄었고 start_before보다6.021초 앞서 요청했지만 거절됐다.
양 노드 UTC 오차 구간은 약±0.28초 이내, 같은 실제 member/template의 읽기 전용 compile은 통과했다.
이 검사들은 현재 admission/Driver 생성 권한이 아니다. 원격 상세가 없어 시간 초과만을 원인으로 단정하지 않는다.
activation/start·정상 사용자 GPU·비영 정산0이며 같은 실패 attempt를 재기동하지 않았다.

원래 실패 응답에 고정 component/행 번호·최대12개/4KiB·authority=false의 제한된 진단을 추가했다.
메시지/args/locals/소스/임의 경로/자격은 내보내지 않는다. 잘못된 진단은 같은 pending/transport 거절을 유지하며
timeout은 같은 원래 응답만 관측한다. 불변 stopped/uncertain·FIRST·재전송/자동 반환 금지는 그대로다.
첫 bind 앞의 중복 전체 Ready 한 번만 제거했고 bind2/activate2/start2 각각 새 전체 검사6회는 유지한다.
원래 frame2 exit0/FD·자격 제거·namespace 복귀·S1 24,576바이트, NRI437/424초 exit0/DurationElapsed·raw49/114,
독립 socket stat·이번26 UID 정리/system quota0을 확인했다. observer restart0/coordinator restart6을 구분한다.
이번 사고c4555bf2만 기존 source 각4기록/자기4KiB/free/destroy·별도 계정 원자 결정36e92722로 종결했다.
GPU예약2/hold780μC·연결quota6만 반환하며 Unknown 이력·원래 영구 retirement·물리 반환/정상 정산 false는 유지한다.
결정35테이블 delta7/보존28·재생 추가 쓰기0·source119/과거 S1/GET8/route/설치를 확인했다. 독립된 사람의 심사는 아니다.
관련10전체파일 고유 **382수집/382실행/382통과·신규21**, 실패/오류/skip/중복0·경고2·159.47초다.
새 `/tmp` PG 종료·고정 소스 pin·Ruff/format6·mypy3·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동,
기존2,377 pin 중2,372 보존/5변경·신규 시험1을 확인했다. 비공개 감사475/174참조다.
초기363의327통과/1횟수 단언 실패/35 환경 오류와 태그 보완 전363통과는 보존·미합산이다. 전체 회귀는 아직이다.
새 packet의 실제 진단 수용과 P1 정상 정산은 아직이다. 아래는 직전 증분의 이력이다.

## 이번 실제 시간 대조와 publisher 보완

새 group80db9f99/attempt40e86b52에서 양 노드의 실제 새 batch 사용을 확인했지만 준비161.047초 뒤 첫 bind까지
156.602초로 직전과 거의 같았다. start_before보다50.509초 늦었고 activation/start·정상 사용자 GPU·비영 정산은0이다.
원래 caller current 합계4.716초·같은 kubeconfig whoami/SSR 약0.1초, helper current/공개 import exec도 짧았다.
이 개별 측정만으로 전체 원인의 비중을 단정하거나 권한·driver·transport 문제로 되돌리지 않는다.

publisher 전체 검사의 중첩12회를 원래 source별 전후 검사로 묶어 paired Ready4회로 줄였다.
NRI 전후4회·두 교차 노드 라운드·실제 helper/local/central prefix12 IO와 매 IO의 exec 권한/subject·raw/headACK는 유지한다.
원래 publisher API/journal/head pin·최대2읽기·실패 문맥 영구 거절·Pending→Running 승격 금지·매 효과의 새 전체 검사를 유지한다.
기존 개별 경로는 그대로이며 권한 캐시·기동 창 연장·자동 재시작·새 회계기는 없다. 실제 속도/GPU 개선은 아직 수용하지 않았다.

원래 frame2 exit0/FD·자격 제거·namespace 복귀·S1 24,576바이트 보존, NRI437/425초 exit0/DurationElapsed·raw49/115,
독립 socket stat·이번26 UID 정리/system quota0을 확인했다. observer restart0과 coordinator restart6을 구분한다.
이번 사고1a830e7c만 원래 봉인·기존 source 각4기록/자기4KiB와 별도 계정 원자 결정8edbc8cf로 종결했다.
예약GPU2/hold780μC·quota6만 반환하며 Unknown 이력·영구 retirement·물리 반환/정상 정산 false는 유지한다.
결정35테이블 delta7/보존28·재생 추가 쓰기0·source119/과거 S1/GET8/route/설치를 확인했다. 독립된 사람의 심사는 아니다.
관련11전체파일 고유 **499수집/499실행/499통과·신규12**, 실패/오류/skip/중복0이다.
10파일461/542.81초·경고4와 추가 전체파일38/46.57초·경고2를 별도 실행했고 새 `/tmp` PG 종료·소스 pin 불변을 확인했다.
Ruff/format4·mypy3, SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·기존2,377 pin 중2,373 보존을 확인했다.
초기 import 수집 오류·무효화된 예비39·시험 파일명 준비 오류·mypy 보정은 보존·미합산이다. 전체 저장소 회귀는 아직이다.
다음은 실제 단계별 시간과 같은 정상 GPU·비영 정산 P1-O2/O3→P1-V1/V2→동일 설치 P2/P3다. 아래는 직전 증분 이력이다.

## 이번 실제 장벽 지연과 읽기 묶음 보완

새 group29ec9d89/attempt6865d783는 자격1,800초/필요1,380초를 대조했고 실제 NRI2/publisher2의 현재 raw/headACK를 통과했다.
관측 예산은439/427초·제한 수명 정상 종료/exit0이었다. 준비151.101초 뒤 첫 bind까지 약156초의 중첩 조회가 더 걸렸고,
start_before보다38초 늦게 bind가 거절됐다. 원격 상세 예외가 없어 이것이 유일한 거절 원인이라고 단정하지 않는다.
native activation/start·정상 사용자 GPU·비영 정산은0이다. 권한/driver 문제나 관측100초 만료로 되돌리지 않는다.

두 교차 노드 라운드와 helper/local/publisher 실제 읽기, 현재 subject/권한·UID/spec·등록/raw/headACK 검사는 유지한다.
같은 원래 source의 중첩 NRI7회를 읽기 묶음의 전후2회로 줄였고 paired Ready 한 번은28→4회다.
매 native 효과마다 새로 검사한다. PID/thread·정책/head pin·최대2읽기·실패/완료 문맥 재사용 거절·Pending/typed 종료
false와 다른 노드/현재 graph 검사를 유지한다. 실제 시간 개선·새 GPU 성공은 아직 수용하지 않았다.
실제 publisher 정리의 두 GET 사이 소멸도 typed 미전송 예외→현재 부재/CAS만 기록하며 가짜 DELETE 성공이나 재시도는 없다.

관련10전체파일 **449수집/449실행/449통과·신규36**, 실패/오류/skip/중복0·경고4·498.60초다.
초기307의255통과/52 PG 기동 오류와 수집 후 pin 변경, 다음449의396통과/1 TEST 실패/52 PG 오류를 별도 보존·미합산했다.
Unix socket bind의 sandbox EPERM을 새 `/tmp` 대조로 확인했고, 허용 환경의 새 PG와 Pending false 계약의 TEST 단언만 보정했다.
Ruff/format9·mypy7모듈·PG pidfile0을 확인했다. 전체 저장소 수집/전수는 아직이며 이전426·예비19/23은 합산하지 않는다.

원래 frame2 exit0/자격 제거·S1 24,576바이트 불변·NRI socket stat·직접26 UID 정리/system quota0을 확인했다.
이번 사고e029e362만 공식 접수/원래 S1 봉인·기존 source 각4기록/자기4KiB/free/destroy·별도 계정 원자 결정aae8b88c로 종결했다.
GPU예약2/hold780μC·연결quota6개만 반환했고 과거 Unknown·원래 영구 retirement·물리 반환/정상 정산 false는 유지한다.
현재 설치/source119·기존 S1·GET8/route와 결정 재생 추가 쓰기0을 확인했다. 계정 분리는 독립된 사람의 심사가 아니다.
지원 P1 다중노드/ETA·실패/경쟁/재시작→같은 설치 P2→P3/전체 회귀는 계속 필수다.
완료한 공급·source 회전·종결 사고·GET8·driver/reset은 반복하지 않는다. 아래는 이전 증분의 이력이다.

## 직전 실제 두 노드 관측 이미지 공급

제품 소스a246350e의 wheel7개·소스/wheel/source-free 로컬 설치본986파일을 offline 대조했다.
amd64/arm64의 새 tag 부재→공식 TLS import2·ACK/서버 exit0→no-hostPath CPU smoke2 exit0/restart0을 수용했다.
노드별 server dry-run4개/합계8이며 임시 import8개+CPU Pod2개를 원래 UID로 정리했다. 새 이미지는 보존했다.
양 노드 새 모듈32개/current SHA와 기존 이미지/reference/config/manifest/모듈32 보존을 캐시 bytes로 대조했다.
중앙 READ ONLY35테이블 동일·system/trial Pod0/quota0·source119/과거 S1 봉인·GET8/route/정책을 확인했다.
native 설치/source4·권한·driver/reset·Unknown/회계 변경은0이다. 보호자료/code2375 SHA와 기존459/175 감사도 보존했다.

개인 glue의 후처리 import·엄격한 공유경로 거절2곳·빈 journal 디렉터리·읽기 영수증 필드 오류는 별도 보존했다.
검사를 완화하지 않고 공개 build 입력만 private `/tmp`에서 검증했으며 완료 빌드/원격 효과는 반복하지 않았다.
이번 제품/시험 코드 변경·pytest 수집/실행/통과는0이고 직전426을 재실행/합산하지 않았다. 비공개 감사2,885참조다.
직전 publisher 설명을 정정한다. publisher는 새 plan에 embedded code를 넣으므로 옛 image150 상한이 공급 장애가 아니다.
실제 교체 대상은 이미지에서 import하는 NRI canary였다. 새600초 세션·정상 사용자 GPU/비영 정산은 아직0이다.
다음은 새 packet의 준비→deadline/drain 자격 수명 대조 뒤 같은 새 GPU/raw·headACK/종료·차단/비영 정산이다.
완료한 공급·사고·source 회전/GET8/driver는 반복하지 않는다. 지원 P1·같은 설치 P2/P3/전체 회귀는 남는다.

## 이번 실제 관측 준비와 수집 수명 보완

새 groupba699ceb/attempt211b1209는 검증한 native backend6443/정확 egress에서 NRI stage/observer2가 Ready,
publisher2가 준비됐으나 고정100초 수집이 현재 raw/ACK 조회 중 만료됐다. 두 observer는 exit0/DurationElapsed이며
원래 native bind/activation/start·사용자 GPU·비영 정산은0이다. 별도 비관리자 meter publisher2도 기존 API로 준비했다.
그룹 전체 deadline+drain120초를 NRI/publisher에 함께 고정하고 최대600초로 제한했다. 과거30/100초 계획과 이력은
그대로 검증한다. 중첩 조회 중 종료도 typed 진단만 false이며 다른 노드/graph·권한·source/head 검사는 유지한다.

관련10전체파일 **426수집/426실행/426통과·신규38**, 실패/오류/skip/중복0·경고4다.
초기414의 옵션 전달4실패·PG 기동60오류/350통과를 보존하고 보완 후 전체10파일+경쟁12개를 새 `/tmp` PG로
재검증했다. 초기/직전304는 합산하지 않는다. PG pidfile0·Ruff/format12·mypy7모듈을 확인했고 전체 회귀는 아직이다.

원래 frame2 exit0/자격 제거·S1 24,576바이트 불변·독립 socket stat·이번 직접26 UID 정리/system quota0을 확인했다.
새 사고cfe56c54만 공식 접수·원래 S1 봉인·기존 source 각4기록/자기4KiB/free/destroy·별도 계정 원자 결정으로
종결했다. GPU예약2/hold780μC를 반환했지만 미측정 이력 Unknown·원래 attempt 영구 retired·물리 반환/정상 정산 false다.
이전 사고·source119/기존 S1·GET8/route·보호자료는 보존한다. 이 계정 분리는 독립된 사람의 심사가 아니다.
아래는 직전 증분 당시 기록이다. 당시 미공급이던 canary 변경은 위 두 노드 공급으로 완료했다.
publisher는 plan embedded code이므로 옛 image150 때문에 교체해야 한다는 당시 설명은 위에서 정정했다.
완료한 사고·source 회전·옛 공급/GET8·driver/reset을 반복하지 않는다. 지원 P1·같은 설치 P2/P3는 남아 있다.

## 직전 API 접속 관측 중단의 공식 종결

이번 group27becae2/attempt5000875d만 새 사고4e9388bb로 접수·원래 attempt 영구 거절·정확한 원문 참조를 보존했다.
원래 S1 두 파일24,576바이트의 거절/immutable 봉인·구967 write-open EPERM·명시적 재생을 수용했다.
양 노드 기존 source가 원래 bytes·현재 빈 root/차단·장치·자기 context4KiB/free/destroy와 각4기록을 검증했다.
status/재생은 같은 bundle이며 GPU를 재호출하지 않았다. 기존 별도 개발 관리자의 현재 권한·CAS·원자 회계/감사로
GPU예약2/Credit보류780μC·연결quota6개만 반환했고 node 사고 quarantine을 해소했다. 과거 Unknown·원래 retirement는 유지한다.
물리 반환/정상 측정 정산은 false이며 계정 분리는 독립된 사람의 심사가 아니다. 이전 사고는 다시 열지 않았다.

중앙 공식 CLI32개 중31 exit0/일반 사용자 관리자 조회 Forbidden1, 노드 공식 CLI20개 exit0을 확인했다.
거절된 조회 하나만 기존 심사 계정으로 이어 받았고 결정/재생·성공한3조회는 반복하지 않았다.
결정 전후35테이블 중7개만 변경·28개/원장·사용량/다른 실행 보존, 같은 키 재생·최종 조회 뒤 추가 쓰기0이다.
source119·기존/이번 S1/차단·GET8/route·원래 설치/노드·system Pod0/quota0·2,375 code SHA/이전498참조를 보존했다.
제품/시험 코드 변경·pytest 수집/실행/통과·전체 회귀는0이다. 직전304를 재실행/합산하지 않았다.
비공개 감사179참조를 고정했다. 다음은 현재 backend/정확 egress의 새 원래/관측 수명→같은 사용자 GPU·비영 정산이다.
종결한 사고·source probe/회전·봉인·공급/GET8·driver/reset은 반복하지 않는다. 지원 P1·같은 설치 P2/P3는 남아 있다.

## 직전 실제 S1 수용과 관측 API 목적지 보완

최신 frame으로 원래 S1/이미지 준비2개·예약 전 원문24,576바이트를 실제 확보했고 정상 종료 뒤 같은 SHA를 보존했다.
같은 Draft의 공식 reserve/prepare/route/start와 실제 Pod 신원의 NRI stage2개까지 진행했다.
observer2는 최초 Kubernetes API TCP timeout/exit1이며 native bind·activation·frontend/GPU·비영 정산은0이다.
Service-IP-only 정책과 변환 후 backend6443의 차이를 확인했고, backend-only 정책의 별도 CPU Pod2에서
양 노드 backend/Service IP TLS1.3·CA/IP SAN, 총4연결을 수용했다. 권한/driver 문제로 오인하지 않는다.

종료된 observer를 Pending으로 소모하지 않는 정확한 진단과 기존 boolean barrier의 false를 함께 유지했다.
관련5전체파일 **304수집/304실행/304통과·신규9**, 실패/오류/skip/중복0·경고4다.
초기303통과/boolean 계약1실패를 보완해 같은5파일을 재검증했으며 중복·직전317/808은 미합산이다.
새 `/tmp` PG 종료·Ruff/format3·mypy2를 확인했다. 전체 저장소 수집/전수는 아직이다.
원래 frame2 exit0/자격 제거·NRI 원래 lease 복구/독립 stat·이번22 UID 정리·system quota0을 확인했다.
source119·새/은퇴 S1·GET8/route UID와 원래 중앙/gateway/node를 보존했다. 중앙35 중14개는 공식 실행으로
변경됐고 원장/사용량/Credit postings 등21개는 같다. **이번 새 GPU2/Credit780μC Unknown은 보존**했다.
다음은 이 새 기동 전 중단의 기존 공식 복구/독립 결정→검증한 API backend의 새 수명→같은 GPU·비영 정산이다.
종결된 이전 사고·공급/GET8·source 회전·driver/reset은 반복하지 않는다. 같은 설치 P2/P3는 계속 필수다.

## 이번 원래 TLS-stage 누락 보완

새 원래 bootstrap2개는 native 권한/읽기 전용 infrastructure 준비를 통과했지만 첫 운영 TLS 파일명이
원래 tmpfs writer 허용 목록에서 빠져 S1/이미지 child·GPU·예약 전 exit1에 종료됐다.
정확한 운영/관측 PEM10개와 각64KiB 상한을 원래 dirfd/O_EXCL/소유권·현재성 writer에 연결했다.
임의 경로나 source 키·새 회계기는 없고 기존 root/tmpfs·부분 쓰기 보존·재시작 거절을 유지했다.
packet으로 전송하는 installer script만 변경했다. 노드986 payload는 그대로여서 재공급/회전은 필요하지 않다.

관련7전체파일 **317수집/317실행/317통과·신규39**, 실패/오류/skip/중복0·프로세스별 경고2다.
초기 새 TEST2실패는 fake root의 real/effective UID 가정만 보정했고 제품 검사는 유지했다.
진단/예비·기존150/808은 합산하지 않았다. Ruff/format2·mypy1·새 `/tmp` PG pidfile0을 확인했다.
이번4UID 정리·RO mount/Memory 자격/S1 부재·빈 native root·quota0와 중앙35테이블 동일,
같은 Draft1/배치/route·GET8·source119/원래 S1 차단을 보존했다.
전체 회귀·실제 S1/GPU/비영 정산은 아직이다. 다음은 새 caller가 최신 frame으로 새 attempt/stage의
예약 전 S1→같은 GPU/비영 정산을 수용하는 것이다. 변경 없는 공급/GET8·사고/driver를 반복하지 않는다.

## 직전 실제 예약 전 권한 실패와 조회 연결

새 설치986의 원래 bootstrap2개가 실행 SA의 GET 누락으로 exit1·ready0에 종료됐다.
S1/이미지 child/native activation·GPU·예약 전 실패이며 자동 재전송하지 않았다.
원래 scope/gateway 권한은 실행 SA에 상속되지 않는다. 기존 공식 member/infrastructure renderer와
같은 owner/current catalog 원장으로 GET-only8개를 설치했다. 실제 POST8/DELETE0·완료 재개 POST0/DELETE0,
두 노드의 실제 SA/TLS·원래 검사 함수에서 각34종(허용13/거절21)과10 UID GET이 통과했다.
새 cluster-admin/Secret/exec/생성 권한이나 driver·source 변경은 없다.

원래 caller의 종료/pipe 확인 뒤 이번 임시4객체만 UID/RV 정리했다. 별도 RO 확인으로 해당 Pod mount/Memory 자격·
S1 부재/빈 native root·quota0, 같은 Draft1 미예약/배치/route·중앙35테이블 동일과 source119/원래 S1 차단을 보존했다.
관련6전체파일 최종 고유 **150수집/150실행/150통과·신규0**, 실패/오류/skip/중복0·프로세스별 경고2다.
초기149통과/AST 단언1실패는 운영 제어로 재검사3→4곳이 된 것을 TEST에 반영하고 해당 전체파일37을
재검증했다. 변경 없는5파일113과 최종37만 합산했고 제품 권한 검사는 완화하지 않았다.
Ruff/format·새 `/tmp` PG 종료를 확인했다. 전체 회귀·추가 공급·실제 GPU/비영 정산은0이다.
다음은 이미 연결한8권한을 유지하고 새 attempt/stage의 원래 수명·예약 전 S1→같은 GPU/비영 정산이다.
완료한 권한·공급·source/사고/driver 작업을 반복하지 않는다.

## 직전 실제 두 노드 공급과 새 실행 경로 준비

제품 `5ec9cace`의986파일을 두 노드의 새 `85543c92` 비활성 prefix에 offline 설치했다.
각45자료·entrypoint27개·설치 모듈7개를 독립 대조했고, 새 layout29개·빈 native root·native journal seed2개·
자격 없는 CNI6개 복사와 공식 FIRST를 준비했다. 기존 source 키/epoch·967/985·source119/S1/차단은 보존했다.
임시4객체 UID/RV 정리·quota0·중앙35테이블 동일·기존 중앙/gateway/노드 current를 확인했다.
개인 어댑터/CNI 현행 자격 pin·읽기 lock 중단은 원래 결과를 보존하고 완료 단계 재실행 없이 재개했다.

wheel-only 관련23전체파일 **808수집/808실행/808통과·신규0**, 실패/오류/skip/중복0·경고3다.
제품986·소스2,375 SHA와 새 `/tmp` PG 종료를 확인했다. 직전 소스808과 합산하지 않으며 전체 회귀는 아직이다.
이번 bootstrap/S1·GPU·예약/비영 정산은0이다. 다음은 **이 새 설치/준비 경로의 원래 수명·운영 TLS·예약 전 S1→
같은 실제 GPU/독립 raw·headACK/종료·차단/비영 중앙 정산**이다. 공급·사고·driver 작업을 반복하지 않는다.

## 직전 예약 전 실제 준비와 운영 반환 통로 구현

새 Draft/profile·같은 두 GPU의 입력을 실제 재검사했다. 양 노드 전체 packet 검증과 자기 holder2/egress2·
TLS4 peer씩, 새 구역의 deny route slot2/webhook coverage를 준비했다. 그러나 기존 v4의 반환 생산자를
원래 installer에서 호출할 통로가 빠져 있어 **bootstrap/S1·예약·GPU 전에** 확인하고 보완했다.
권한이나 물리 반환 기준을 완화하지 않았다. 원래 caller를 종료하고 임시4객체를 UID/RV 정리·quota0,
새 Draft 미예약·배치 검사·중앙35테이블 동일을 확인했다. 새 route slot2와 과거 원문/회계는 보존했다.

명시적인 v4 `operating_control`/private `operating_tls`를 기존 loopback mTLS·원래 Node/issuer·
현재 중앙 권한에 연결했다. 종료·운영 Close·기존 allocation/release outbox의 raw/headACK·심사·
정산 뒤 원래 claim CAS를 호출하며 Create/Start/device-allow·물리/GSP 동작은 거절한다.
응답 유실은 같은 pending pipe를 유지하고, 이미 접수된 요청은 close 중 취소하지 않고 drain한다.
새 회계기나 DB schema 변경은 없다. 관련23전체파일 **808수집/808실행/808통과·신규70**,
최종 고유 실패/오류/skip/중복0이다. Go 환경 준비 오류20개는 해당 전체파일20개를 같은 코드로
재검증해 수용했고 원래 실패 출력도 보존했다. 시험 중2,375 source pin 불변·새 `/tmp` PG 종료,
Ruff/format12·mypy10모듈을 확인했다. 전체 저장소 수집/전수는 미실행이다.

당시 이 변경의 실제 공급은 아직이었고 위 후속에서 완료했다. 새 bootstrap/S1·GPU 호출·예약/비영 정산은 아직0이다.
다음은 이번 설치/준비 prefix의 원래 수명·예약 전 S1→GPU/비영 중앙 정산이다.
완료한 gateway 인계·scope/권한 설치·사고 종결을 반복하지 않는다.

## 직전 실제 gateway 복귀와 새 사용자 초안

기존 gateway를 새 scope `348e6215/Ready5`에 실제 인계했다. CPU 중지 CAS2개 뒤 완전 CPU/CRI census2회와
원래 두 DB역할의 TLS/READ ONLY 연결 종료를 확인했다. 같은 SA의 제한 권한10개·재생 POST/DELETE0,
입력3개·준비 CAS3개·복귀 CAS2개와 설정2개를 수용했다. 새 API/worker는 같은 원래 Deployment UID의
새 Pod이며 Ready/restart0이다. 중앙과 같은 runtime이고 원래 TLS/자격을 보존했다.

마지막 확인 중 개발 호스트의360초 DB 터널이 종료됐다. 원래 intent·현재 UID를 대조해 이미 생성된
API 설정은 재전송하지 않고, 미요청 worker 설정만 최초 생성해 공식 seal을 완료했다.
옛 미사용 권한10개 중 namespace에서 이미 없어진2개를 제외한8개만 원래 UID/RV로 철회했다.
새10 UID와 철회 후 배치 검사는 정상이다. 원본 이력은 그대로다.

같은 프로젝트/풀·프로그램·이미지/자원으로 정책 기한 CAS4→5와 새 미예약 Draft `7fc3769c`,
배치 승인 `813ba17e/generation1`을 만들었다. 실제 TLS API/CLI·현재 의존성·quota/Credit 사전 검사를 통과했다.
관리자 전용 검사의 일반 사용자 Forbidden도 확인했고 기존 운영자 계정으로만 검사했다. 권한을 완화하지 않았다.

gateway 복귀까지35테이블은 동일했다. 최종 변경은 정책·새 Draft/intent·배치 승인과 추가 audit/idempotency뿐이며
나머지29테이블과 과거 실행/Unknown·retirement·예약·Credit·원장·source를 보존했다.
공식 CLI25명령의24 exit0/예상 권한 거절1개와 감사258참조를 보존했다.
제품/시험 코드 변경·새 pytest 수집/실행은0이며 직전321을 다시 세지 않는다. 같은2,372 source pin과 보호자료를 대조했다.
이번 실제 GPU 호출·새 예약/보류/사용량/정산은0이다. 다음은 위 새 실행의 원래 native/관측 수명과 정상 GPU·비영 정산 P1이다.

## 직전 gateway 인계 구현과 실제 목적지 설치

정상 폐쇄된 이전 구역과 이미 철회된 차단 때문에 CPU gateway 중지/복귀가 막히던 전제를 보완했다.
같은 번들의 제한된 후속 계보, 실제 폐쇄 owner/UID 이력, 원래 차단 철회 영수증을 연결한다.
새 복귀에는 정확한 다음 구역의 현재 Ready/승인·목적지 원장과 기존 CPU/DB 종료·CAS를 요구한다.
옛 파일/해시 목록은 보존하고 유지보수도 기존 내구 gateway 디렉터리 검증기를 재사용한다.

실제 원본에 대한 `prepare --closed-scope`와 새 scope `348e6215/Ready5`의 canonical 목적지3개
설치·정확 재생 추가 CREATE0·같은 UID·동일 TLS를 수용했다. 중앙35테이블과 gateway/중앙의
UID/spec·Secret SHA는 모두 그대로다. 기존 CPU gateway는 아직 이전 구역에 연결되어 있다.
이번 CPU 중지/복귀 CAS·실제 GPU 호출·DB migration·runtime 공급은0이다.

[관련10전체파일321수집/실행/통과·신규53](../evidence/gateway-closed-scope-successor-2026-11-07.json),
실패/오류/skip/중복0·3프로세스 각각 경고2·2,372 시험 pin 불변·새 `/tmp` PG 종료다.
Ruff/format9·mypy6모듈을 확인했다. 원래 source 중 검토한 운영 도구6개만 변경했고
나머지2,484 SHA·보호자료·이전151참조를 보존했다. 전체 저장소 수집/전수는 미실행이다.
다음은 실제 CPU 중지/종료 확인→새 제한 catalog 접근→현재 runtime 복귀/seal→새 사용자 Draft/placement다.
같은 새 실행의 정상 GPU·비영 정산 P1과 같은 설치 P2·P3는 남아 있다.

## 직전 실제 차단 철회와 실행 구역 준비

명시 승인된 원래 임시 GPU/scoped 차단2개를 공식 생성 원장·현재 권한·UID/RV로 철회했다.
`verify-removed`와 CPU/GPU/scoped/init-GPU 서버 dry-run4개가 통과했고 철회 전후35테이블은 동일했다.
어젯밤 이전 사용자 scope의 승인 TTL이 만료되어 공식 자동 정리가 완료된 사실도 확인했다.
이는 권한 부족이나 노드 장애가 아니며, namespace 부재를 GPU 반환 근거로 쓰지 않았다.

같은 프로젝트·두 노드·자원 상한·default-deny의 새 scope `348e6215`를 **Ready5**로 수용했다.
원래 제한 worker의 첫 CREATE 거절 뒤 실제 pidfd2개와 DB 연결 종료를 확인하고,
공식 one-shot owner로11객체를 설치했다. 이름 제한 GET/DELETE 권한4개와 정확 재생 추가 쓰기0을
검증한 뒤 같은 worker의 원래 spec을 복귀했다. 새 Pod는 두 컨테이너 Ready/restart0이다.
최종35테이블 중29개는 동일하며 변경은 새 scope4테이블·추가 audit/idempotency뿐이다.
기존 사고·Unknown·retirement·예약·Credit·quota·원장과 원래 source119파일 SHA를 보존했다.

[실제 범위와 다음](maintenance-exit-new-scope.md) ·
[관련5전체파일164수집/실행/통과·신규0](../evidence/maintenance-exit-new-scope-2026-11-07.json).
실패/오류/skip/중복0·경고2·새 `/tmp` PG 종료·제품 소스2,490 SHA 불변이다.
전체 저장소 수집/전수와 실제 GPU 호출은0이다. 기존 gateway는 아직 이전 scope에 연결되어 있으며
새 scope로의 인계·새 정상 GPU/비영 정산 수용은 남아 있다. 새 기능·schema·이미지 공급은 하지 않았다.

## 직전 로컬 후속

[실행 요청 중단 뒤 공식 조회](admission-restart-inspection.md)를 추가했다. 첫 HTTP 전에 대상/키 SHA를
내구 기록하고, 별도 process는 원래 intent/응답과 현재 API를 GET-only로 대조한다. 응답 유실과
NetworkPolicy CAS 유실을 재발행하거나 현재 상태·404로 실행/반환·회계 권한을 만들지 않는다.
실제 보존된29파일의 옛 형식도 무변경으로 대조했다. 새 원격/GPU 호출·공급은0이며 아래 실제 P1 수용을 대신하지 않는다.
[관련6전체파일246수집/실행/통과·신규43](../evidence/admission-restart-inspection-2026-11-06.json),
실패/오류/skip/중복0·경고2다.2,490 SHA·새 `/tmp` PG 종료·Ruff/format3·mypy2를 확인했다.
TEST 한 단언의 형식 정리/AST 동일 대조 뒤 재검증1개는 고유246에 더하지 않는다. 전체 저장소 수집/전수·실제 공급은0이다.
오래된 수정계획·운영 계약의 현재/이력 표기도 사고 종결 상태에 맞춰 보정했다. 조회 도구를 GPU 시험의 새 gate로 만들지 않는다.

## 11월6일 사고 종결

후보 `50967912` 제품985파일의 중앙·두 노드 offline 공급과 설치본795수집/실행/통과·신규0을 완료했다.
실제 두 source가 원래 원문·현재 원래 root/파일 차단·장치를 검증하고 자기 context4KiB A5/free/destroy를 수용했다.
각4기록과 GPU를 반복하지 않는 status/metadata 재생, source119·원래 S1 24,576바이트/차단 보존을 확인했다.
실제153,608바이트 요청의 공통64KiB 한도413을 수정해 정확한 보존 POST만266,240바이트로 전달한다.
관련4전체파일 **소스94수집/실행/통과·신규25**, **설치본94수집/실행/통과·신규0**을 확인하고 중앙에 공급했다.
같은94를188로 더하지 않으며 이전 후보795와도 합산하지 않는다. 실패/오류/skip/중복0·pytest별 경고2다.
동일한 원래 두 journal/body/key를 GPU 재호출 없이 보존하고 기존 별도 관리자·CAS·원자 회계/감사로 해당 사고를 종결했다.
원래 GPU예약2/Credit보류780μC·연결quota6개만 반환했다. 과거 사용량/attempt Unknown·grant·영구 retirement는 보존했다.
물리 반환·정상 측정 정산은 false이며 계정 분리는 독립된 사람의 심사를 뜻하지 않는다.
2,488 code SHA·Ruff/format5·mypy4·새 `/tmp` DB 종료를 확인했다. 전체 저장소 수집/전수는 미실행이다.

[앞선977 공급과 원래 inode2개 실제 차단](incident-original-S1-installed-fence.md)의174참조는 보존했다.
이번 실제 공급236참조·HTTP 구현21참조·최종 실제 결정145참조를 보존했다. TEST fixture와 실제 source 판정을 구분한다.

## 실제 상태와 남은 조건

중앙은 `3e2de0ec`의 기존3 Ready/사용자 worker0, 새 노드 비활성 설치/준비는`5ec9cace`/986파일, gateway는`3e2de0ec`의2 Ready다.
노드 새 설치와 중앙·gateway 전체가 같은 최종 후보라는 P2 수용은 아직 아니다.
사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`는 **ResolvedOperatorBorneUnmeasured**다.
원래 보류와 해당 node quarantine을 해소했다. 선택35테이블의 정확한 delta와 별도 동일-key 재생의 추가 쓰기0을 확인했다.
11월6일에는 guard2를 유지했다. 11월7일 위의 명시 승인된 공식 철회로 종료했으며 우회하지 않았다.
당시 GPU 호출은 자기 context 진단2회이고 이번 차단 철회·scope 준비의 GPU 호출은0이다.
driver·BPF·reset/reboot·DB migration은0이다.

다음 개발·시험은 아래 순서다.

1. gateway 인계·새 초안/배치 검사·실제 시작 입력과 운영 반환 제어의 offline 공급/설치본 검증·새 prefix 최초 준비,
   실행 SA의 member/infrastructure GET-only8개 실제 연결·허용/거부 검사까지 완료했다.
   이번 설치/준비 경로를 같은 Draft/profile/route의 원래 paired/native·독립 관측 수명·운영 TLS와 예약 전 내구 S1에 연결한다.
   실패한 pre-S1 child/packet은 재전송하지 않고 새 명시적 attempt/stage를 사용한다.
   완료한 공급/준비·인계/권한 설치·철회·종결 attempt 재실행은 반복하지 않는다.
2. 같은 새 실행의 GPU 정상 사용자 계산→원문/headACK→실제 종료/차단→비영 중앙 정산·반환을 수용하고,
   지원 다중노드 학습/LWS·진척/ETA·기한·rank 장애·재전송·worker 재시작을 검증한다.
3. 같은 설치의 P2 offline/TLS/분리 DB 역할·공식 사용자 여정, P3 비영 원장 복원·운영·고정RC/최종 회귀로 마친다.

이전 종결 사고·완료한 접수/참조·설치·source 회전·driver/reset/reboot를 다시 다음 작업으로 만들지 않는다.
SQL001..068·uv.lock·원본11·동결45·내구92·보존35DB 비기동과 기존 중앙 회계 경로를 유지한다.

## 상세 계약과 이력

[현재 복구 적용성](current-recovery-applicability.md) · [운영 반환 계약](first-release-operating-contract.md) ·
[수정계획](release-simplification-revision-plan.md) · [시험 안내](../handoff/sol-development/05-test-runbook.md).
이전 상태19,639줄은 [3f761794까지의 상태 이력](status-history-through-3f761794.md)에 bytes 그대로 보존했다.
그 안의 당시 다음 작업은 현재 지시가 아니다. 티켓별 원래 상세 계약도 남은 작업 문서의 이력 링크에서 확인한다.
