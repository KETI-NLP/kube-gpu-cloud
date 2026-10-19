# v0.764 — native와 GSP remote의 서로 다른 client/object 수명

P1-O3/R2의 [원래 joint S1](original-gsp-joint-s1.md) 후속이다. [증거](../evidence/gsp-native-remote-lifetimes-2026-10-19.json)는 실제 원문의 **로컬 재해석**, 합성 kernel 입력의 로컬 시험, 새 live 클러스터 수용을 구별한다. 첫 배포판은 미완료다.

## 구현 계약

`rm_gsp_rpc_lifetimes.replay`는 기존 strict joint decoder의 결과만 받아 기존 native lineage를 재사용한다. 같은 process label 안의 공유 client 호출이 겹치면 완료 순서로 직렬화하지 않고 미해결로 남긴다. 독립 process 사이의 같은 숫자 handle은 합치지 않는다. process label은 birth/source 인증이 아니다.

native generation은 원래 capture epoch+native slot이다. remote client는 `("remote-client", 원래 allocation TX copy token)`, remote object는 `("remote-object", 원래 TX copy token)`으로 도메인을 구분한다. native slot과 copy slot이 우연히 같은 숫자여도 동일 세대가 아니다. remote object는 원래 native object generation과 해당 remote client generation을 모두 보유한다. 살아 있는 native client의 lazy remote 생성→명시 Free 응답→재생성을 서로 다른 remote 세대로 보존한다.

pair는 collector가 stamp한 **같은 원래 invocation** 안에서 function/RPC sequence·worker·대상·allocation metadata·copy 경계를 대조한다. handle/TID/time-only join은 없다. native Root 생성에 GSP client 생성이 반드시 동반된다고 가정하지 않는다. checksum은 관측 prefix의 XOR 검증일 뿐 firmware 소비 증거가 아니다. allocation의 declared RPC64byte와 고정 metadata prefix112byte만 해석하며 `paramsSize`120/56/4가 가리키는 가변 params는 읽거나 관측했다고 주장하지 않는다.

이 한정 모델의 Free RPC parent는 공개 ABI와 보존 actual에서 확인한0만 받는다. native subtree parent로 RPC parent를 대체하지 않는다. 각 remote object의 명시 TX/RX Free와 원래 native retirement call을 대조하며 native parent-Free0만으로 remote 자식을 지우지 않는다. remote client도 알려진 자식의 명시 Free 응답 전에는 닫지 않는다. 실패 status·없는 TX/RX·orphan/opaque/부분 prefix·target 변경·없는 생성·미분류 native/공유/위임·동일 client overlap·queue/RPC sequence 재사용/역전/wrap은 미해결이다. queue epoch를 만들어 재시작/여러 queue를 묵인하지 않는다.

`observed_rpc_lifetimes_closed`는 **이 캡처에서 관측된 한정 metadata 그래프**만 뜻한다. 모든 allocation의 관측을 보장하지 않으며 아래9개 권위는 생성자로도 주입할 수 없는 false다: original source, queue lifetime, firmware reply consumption, 전체 allocation parameters, RM linearization, generation authority, 전체 GPU inventory, physical authority, accounting eligibility. 실제 전체 지원/비동기·공유·위임·지연/독립 end·fence·FD-VMA는 별도 잔여다.

## 같은 원래 S1, 기존 전달과 정산 경계

기존 순서 **Read intent → 단회 seal/sample → Raw COMMIT → 현재 lease/scope 재검사 → strict joint decode → 순수 replay**를 유지한다. 결과는 `last_rpc_lifetimes` 메모리에만 두며 기존 `last_diagnostic`과 반환 Raw bytes는 그대로다. 해석 오류가 나도 커밋된 원문은 남고 기존 Gap·자체 FD 정리로 닫는다. 멱등 재요청은 같은 원문만 재해석하며 설치/arm/sample을 반복하지 않는다.

wire/mode/profile/한도/서명·같은 source/attempt·현재 권한/CAS·기존 outbox/API/archive/headACK·서명자 없는 복구는 변경하지 않는다. 새 source/key/table/journal/회계기는 없다. 원래 source196/Unknown180/oldGap·Credit·slot·중앙 usage/release·원장·감사는 변경하지 않는다. DB35를 시작하거나 migrate하지 않는다.

## 검증과 다음 필수 범위

최종 관련 **7파일279수집/실행/통과·새사례49 포함·실패/오류/skip0·warning5(3+2)**다. 같은 최종 source1784의 겹치지 않는140/139 실제 terminal·JUnit/nodeid·전후SHA를 대조했다. 전체 **724파일23109수집만·최신 전수 실행0**이다. 정적7·검토2명령exit0·audit19db31/resultc95fc9/raw164·offline agent wheel303source byte/import2명령exit0다. Raw 선 저장·동일 retry/단회 sample·해석 실패 Gap/자체 정리·현재 권한/철회/CAS·경쟁·API/archive/ACK·서명자 없는 복구를 검증했다. 실제 로컬 S1/DB와 TEST kernel/권한을 구분한다.

보존 actual69840byte를 로컬 재해석해 native15/copy36·18pair·native client3/remote client3(연결 native2)/remote object6·관측 metadata 미해결0을 확인했다. 독립 fresh interpreter2회 결과도 같으며 새 source/key/관측 상태를 복원하지 않는다. 이는 새 live source/S1·queue 수명·firmware 소비·가변 params 전체·physical/정산 증거가 아니다.

초기 lint/type 진단, 새 TEST의 내부 오류 노출 기대2실패·알려진 기대값 실패에 대한 명시 중단, 기존 repr 문자열의 주소 우연성1실패를 보존했다. 변경 전 코드에서도 기본 객체 주소에 시험 handle 숫자가 들어가는 현상을 재현했다. TEST는 비노출 표현 방식 자체를 검사하도록 바꾸고 생산 보호 조건은 유지했다. 중간/이전 통과·중단 결과는 최종279건에 가산하지 않는다. 이 증분의 새 cluster/host/RBAC/OS/driver/pilot 설치·GPU/정산 수용은0이며 기존1779source/SQL001..062/uv.lock/동결45/원본11/옛 서명을 보존한다.

다음 **P1-O3/R2**는 이 mode를 새 실행 생성 이전의 **실제 원래 source/S1**에 결속해 이미 승인된 같은 pilot에서 수용하고, queue의 실제 수명·비동기/공유/위임/지연·exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA를 검증하는 것이다. 완전 지원 조건은 진단 flag 승격이나 partial 합집합으로 대체하지 않는다. 그 뒤 같은 사용자GPU/LWS와 기존 중앙 **비영** 정산·지원 다중노드 → 동일 설치 P2 공식 사용자 여정 → 고정 P3/RC·최종 안정 소스 전수로 닫는다. 완료 OS/ALL3 재시험·동일 승인 재질문·새 source 우회·선택 기능 확장은 없다.
