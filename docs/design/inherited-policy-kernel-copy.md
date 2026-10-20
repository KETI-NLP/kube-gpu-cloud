# v0.805 — 성공한 원래 kernel copy·기존 S1/전송 연결

기준 `5477593`/v0.804/schema062. [검증 기록](../evidence/inherited-policy-kernel-copy-2026-10-20.json). 사용할 수 없던 직접 handler 대신 실제 등록 가능한 `os_memcpy_from_user` 경계를 사용한다. 새로운 선택 backend·회계기·상태 권위나 지원 GPU 확대가 아니다. 과거 진단 mode/Raw/닫힌 Gap의 의미는 변경하지 않는다.

## 원래 복사본의 결속과 보존

동일 native epoch/scope/cgroup·worker·미반환 ordinal과 원래 kernel arg-copy를 사용한다. 0x2a/NVOS54/32바이트·0xd04·root object·flags0·paramsSize12인 원래 header에서 params **주소 값**만 kernel read로 읽어 실제 copy의 source 인자와 비교한다. 길이나 가까운 시점만으로 결속하지 않고, 이 사용자 주소는 역참조하지 않는다.

관련 없는 copy의 entry/return은 원래 slot을 만들거나 채택하지 않는다. 원래 입력과 길이가 일치한 경우에만 private active 여유 word에 kernel 목적지를 한 번 CAS로 보관한다. 매칭 copy가 pending인 동안 중첩 copy는 Gap이다. 같은 원래 반환에서 copy status가 0일 때만 kernel 목적지의 scalar11바이트(8+3)를 읽는다. copy 실패/부분 실패는 payload를 읽거나 만들어내지 않고 실패 status와 payload 부재를 보존한다. padding byte11·사용자 bytes·포인터는 내보내지 않는다.

기존 호출별 64바이트 descriptor 공간을 명시 tag3로 재사용한다. payload/copy status/별도의 outer-control status와 phase `0→1→3→7→15`, wrapper `0→1→2`로 구분한다. wrapper가 복사 누락/중복/불완전 반환을 완료로 만들어주지 않는다. 기존 native 범위1024·task256·자원1024·22frame255440바이트를 유지한다. 새 검색 map 없이 기존 private active/descriptor maps를 사용하며 임시 hook2·loader map1(값64바이트)·FD7만 추가한다. PID/FD/handle 숫자로 늦게 세대를 채택하지 않는다.

옛 typed native와 구분되는 정확한 `_CopyPolicyNative` 타입만 compact graph·guarded-page 경로에 연결했다. 일반 하위 타입·noncompact·기동 후 늦은 arm/채택을 허용하지 않는다. 기존 legacy generator/wire/profile의 바이트 호환은 별도 검증한다.

## 원래 source/S1와 전송

개발 소스의 명시 profile `runtime-original-rm-inherited-policy-copy-1024/v1`·mode `rm-native-task-inherited-policy-copy-1024`만 기존 FD actor·S1/journal·33개 Ready/Raw link·동일 Read/Raw COMMIT·현재 권한/lease/CAS·종료/역순 정리 경로에 연결했다. 별도 actor나 보조 journal은 없다. 의미 해석은 원문 COMMIT 후에만 한다. 이미 닫힌 Gap은 보정 decoder로도 재개·재작성·재서명하지 않는다.

기존 v2 chunk/outbox/archive/headACK는 같은 22개 frame을 전달한다. 최대 ID/카운터/sequence/time과 false status 조건의 한도를 검증 기록에 남긴다. 유실 HTTP ACK 뒤 key 없는 outbox 재시작·원문 archive 재생, partial Raw 중 현재 권한 철회, out-of-order/동시 중복·불변 receipt와 비영 Credit 불변은 새 `/tmp` PostgreSQL/API fixture로 시험한다. 이 LOCAL 시험의 native bytes는 합성이며 실제 클러스터 source enrollment/중앙 ACK의 수용 증거가 아니다.

## 실제 Spark 관측과 정책 의미

같은 승인 cluster/node/helper/boot·현재 module SHA·기존 mount/권한·설치를 확인했다. 첫 실제 시도는 typed graph의 닫힌 타입 연결 누락으로, 두 번째는 시험 코드의 새 tracer FD 집계 누락으로 각각 GPU 실행 전에 종료됐다. 두 시도 모두 자기 FD/cgroup/controller/sibling 정리와 기존 상태 보존을 확인했다. 정확한 타입 연결과 시험 FD 목록을 수정한 새 실행에서만 성공을 기록하며 원래 실패 자료를 보존한다.

성공한 새 실행은 33hook/57map/FD159·map-value761792바이트(커널 부가 메모리 제외)이며, 원래 user pidfd를 GPU 전부터 보유했다. 단일 CUDA25/16KiB 완료와 양성 종료/exit0 뒤 같은 원래 관측을 seal/sample하고, private Raw 파일+디렉터리 fsync ACK 뒤에 해석했다. native404/error0·task4·typed 구성요소·probe miss0·자기 정리를 확인했다. 제품 source/S1·사용자 window/종료 결속·중앙 ACK·전체 GPU inventory·물리 반환·fence·비영 정산은 이 시험으로 수용하지 않는다. 기존 제품 image v0.718은 변경하지 않았다.

원래 control5/6에서 성공한 복사 요청 두 건은 모두 type4(PID), 각각 mask1/action0과 mask4/action4였다. **PID 정책의 target 숫자는 수신 PID가 아니다.** 공개 `client_resource.c`는 source/destination RM client의 cached ProcID를 비교하며, parent ref+kernel-privileged destination에서는 current process와 비교한다. `rs_access_map.c`는 CLIENT type3 외에는 target을 정책 동등성 비교에서도 무시한다. 따라서 관측된 target과 native worker/cut PID의 숫자가 달라도 다른 PID로 위임됐다고 결론내리지 않는다.

이는 source client의 원래 process 신원·대상 client 생성·실제 duplicate/위임 수명이 검증됐다는 뜻도 아니다. 새 decoder는 복사된 요청과 두 status만 보고하며 기존 소유권 replay의 `unclassified-control`/후속 불확실성·참조 미확립을 유지한다. 조회 whitelist나 PID 숫자 매칭으로 이 문제를 우회하지 않는다. phase27·native Free·프로세스 종료·Raw/ACK만으로 물리/회계 권위를 만들지 않는다.

## 다음 필수 개발·시험

다음 P1-O3/R2-A는 공개 PID 정책의 권리/action/REQUIRE/COMPOSE/REVOKE와 **원래 RM client/process** 이력을 정확히 모델링하는 것이다. 관측된 native 참조 생성·duplicate·retirement와 미해결 외부 위임/FD/VMA/deferred 수명을 분리하되 전체 권위 false를 유지한다. 실패·중첩/경쟁·재사용·동시 client·현재성·재시작·같은 원문/S1의 불변성을 시험하고 fresh actual 두 정책을 대조한다. 단순히 0xd04를 READS로 넣지 않는다.

이어 새 profile의 공식 설치물/실제 원래 source/S1·내구 Raw/headACK 수용과 user cut/각 자원 구간·원래 pidfd 양성 종료를 같은 S1에 결속한다. 독립 allocation/end/fence·whole live source/전체 GPU 증거 → 같은 사용자 LWS 비영 중앙 usage/release·원장·Credit 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수를 완료해야 한다. DB35·SQL001..062·lock·원본11·동결45·역사적 원문·Unknown/Credit/slot은 보존한다. 첫 팀 사용 배포판은 아직 미완료다.
