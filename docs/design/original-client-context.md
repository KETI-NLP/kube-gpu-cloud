# 원래 RM client 생성의 저장된 프로세스·OS-info 관측

## 계약과 범위

v0.811은 P1-O3/R2-A의 원래 root client 생성 출처를 연결하는 증분이다. 새 source나 회계기를 만들지 않는다. 명시 개발 profile `runtime-original-rm-client-context-1024/v1` / mode `rm-native-task-client-context-1024`만 기존 FD actor·S1 원문 COMMIT·v2 전송/archive/headACK에 연결한다. 기존 profile/Raw와 닫힌 Gap은 소급 변경하지 않는다.

목표는 **실제로 저장된 cached ProcID와 clientOSInfo의 private 세대**를 원래 native 호출·task generation/start에 결속하는 것이다. PID getter가 불렸다는 사실만으로 client 필드가 저장됐다고 추정하지 않는다. 실패한 생성 시도는 원래 canonical replay의 live client로 승격하지 않는다. 전체 client 업데이트/Unix FD alias/held reference/deferred cleanup/외부 위임·GPU 전체 allocation/end/fence·사용자 권위·정산 수용은 별개다.

## 실제 ABI와 지점

기존 고정 ARM64/kernel7.0.0-1019-nvidia/driver580.178.04 profile을 유지한다. 실제 module SHA256은 `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`다. 다른 module/숨겨진 주소/이름 유사 variant를 추정하여 적용하지 않는다.

공개 archive SHA256 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 수정하지 않은 실제 headers로 LOCAL 및 Spark ARM64 `-fsyntax-only` C ABI 단언 6개를 통과했다. 의존 header97개와 본문을 포함한100파일을 archive 바이트와 대조했다. RmClient 크기624, ProcID offset280/폭4, pOSInfo400/폭8, name416/길이100이다.

보호된 `rmclientConstruct_IMPL`의 disabled entry/return 등록은 errno22로 거절됐다. 우회하거나 constructor 내부 offset probe를 설치하지 않는다. 실제 module disassembly에서 constructor의 공개 getter 호출과 두 공개 wrapper의 tail branch, 원래 x19/x23 client 보존 및 저장 순서를 확인했다.

| 원래 지점 | 선택·검사 | 기록 |
| --- | --- | --- |
| `os_get_current_process` entry/return | 원래 constructor LR +0x84, 원래 native/root/task/start, x19 client, getter 반환과 worker TGID 일치 | private client pointer·getter PID·phase1→3 |
| `os_get_current_process_name` entry/return | 원래 LR +0xa4, x23 client, x0=client+416, 길이100; 실제 저장 필드280/4 및400/8을 양쪽에서 재독 | 저장된 PID/OS-info 불변·phase7→15 |
| 원래 native return | source private 세대 재검사 뒤 selected OS-info 세대와 depth/phase 재검사 | 고정 원문의 metadata만 발행 |

이름 bytes·해제된 client 메모리·임의 주소를 읽지 않는다. pOSInfo는 nonnull/aligned/non-ERR_PTR여야 하며 관측한 prospective private birth가 없으면 명시 unknown0이다. 끝난/교체된 세대를 늦게 채택하지 않는다. caller LR은 유일한 정확 module symbol에서 내부적으로만 해석하고 runtime kernel 주소는 원문/문서/출력으로 내보내지 않는다.

## 중첩·경쟁·실패 경계

같은 함수의 비선택 중첩/interrupt 호출도 depth로 짝 맞춘다. 선택된 원래 depth의 return만 phase를 진행시킨다. 최대8·선택 depth CAS·phase CAS·원래 task/native slot·현재 arm/scope를 재검사하며 누락·중복·overflow·읽기 실패·PID/client/OS-info 변경은 sticky Gap이다. 단순히 다음 getter return을 원래 return으로 오인하지 않는다.

정확한 root는 NVOS21(32byte/kind1) 또는 NVOS64(48byte/kind2), command0x2b, 원래 root=parent=0, class0/1/0x41다. 성공 root에는 완결 phase15가 필요하다. constructor 전에 실패한 root만 phase0/PID0을 유지할 수 있으며 task PID를 대신 채우지 않는다. 실제 필드를 관측한 실패 시도 역시 생성 성공이 아니며 live client 여부는 기존 policy replay의 `client_origins`로 판정한다.

## 원문·비용·기존 경로

native private active80→128byte, 기존37+공개4=41hook, 66map/FD192, map-value866464byte(커널 오버헤드 제외)다. Raw는 기존24frame/256528byte로 늘지 않는다. native row 마지막8byte는 **새 mode에서만** 다음과 같다.

| 위치 | 의미 |
| --- | --- |
| +120 u32 byte0 | 원래 source NVFP generation0..64 |
| +120 byte1 | 실제 저장된 pOSInfo의 관측 generation0..64 |
| +120 byte2 | phase+route: 0(미관측),31(source와 동일),47(다름) |
| +120 byte3 | 명시 marker0xc1 |
| +124 u32 | 실제 저장된 ProcID 또는 미관측0 |

해석기는 관측 세대 수, marker·phase·PID·원래 worker·동일성·nonroot zero를 검증한다. **파생 copy에만** 구 mode의 source ordinal/marker로 복원해 기존 file/registration/policy/task replay를 재사용한다. 원본 signed Raw는 바뀌지 않는다. 기존 원장의 nonzero hold·예약·quota 및 release/usage/Credit 경로를 건드리지 않는다. 최대 signed Raw522603/524288byte(여유1685), link41개·miss counter82개/정수 상한을 검사했다.

## 실제 수용과 미완료

새 실제 Spark CUDA25호출(성공22/예상 pending600 3회)·16KiB에서 native404/task4, root 생성1/4의 저장된 PID와 원래 worker 일치 및 pOSInfo/source private 세대1/2 일치를 확인했다. private birth34/정리 반환34, native 출처404/404, 등록9, copied 정책2, Core7, miss0이다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 private Raw file+directory fsync ACK를 받은 다음 해석했다. 이 ACK는 제품 중앙 source ACK가 아니다.

자기 FD·빈 cgroup 제거·원래 group/controller/sibling 원복과 제품 ready Pod6/4Deployment image718, 기존 설치 payload770/regular46/기존22prefix 해시 보존을 확인했다. 새 host 설치/RBAC/권한·제품 rollout·업무 DB/source/Unknown/Credit/slot/정산 쓰기0, DB35 접근0이다.

LOCAL 합성 시험과 실제 증거를 구분한다. 관련 최종 회귀·정적·offline build/호환·원문 봉인 수치는 [검증 기록](../evidence/original-client-context-2026-10-20.json)에 기록한다. 준비 실패/부분 성공은 최종 통과 수에 가산하지 않는다. 전체 전수 수용은 남는다.

**다음 필수 작업:** 정확한 live Device class0x80/control0x801402/inline3byte query의 양쪽 handler·wrapper·ABI 분류와 실패/퇴역/재사용/경쟁 replay 시험, FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map 수명 연결을 진행한다. 이후 같은 공식 설치물의 source/S1/내구 원문/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. 선택 기능 확대 없이 **첫 팀 사용 배포판 미완료**를 유지한다.
