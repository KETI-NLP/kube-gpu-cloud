# v0.756 — 실제 자기 RM root의 GSP Free 요청·응답 수용

2026-10-19 KST·schema062·고정 구현 `1fb8f76`/source1753. [봉인 증거](../evidence/gsp-free-actual-capture-2026-10-19.json). **P1-O3/R2 component의 실제 수집**이며 원래 사용자 source/S1·완전한 client/object 세대·queue custody·전체 allocation/end/fence·사용자 LWS 정산 수용은 아니다. [v755 loader](gsp-free-owned-loader.md)의 실제 verifier load에서 실제 양방향 capture까지 진행했다.

## 실행과 현재 승인 범위

전용 개발 클러스터에 대한 사용자의 계속 진행 승인과 기존 host observer envelope를 대조했다. 같은 Spark/helper/권한·global `os_mem_copy` 2hook·최대8관측FD·단회 arm RUN을 유지했다. 요청 전용328byte와 달리 private map은400byte(+72), 선택한 자기 Free TX/RX의96byte씩을 보존한다. 선택된 copy의 entry/return 읽기는 합계384byte·보존 원문192byte다. 필터의 function4/target16은 다른 대상에서 일치 여부만 검사하고 원문을 저장·전송하지 않는다. params 배열·다른 사용자 원문은 수집하지 않는다.

같은 namespace/node/helper UID·boot·kernel7.0.0-1019-nvidia·loaded module580.178.04/SHA·현재 권한/cgroup·고정 설치 manifest를 전후 검사했다. 현재 두 Python 모듈만 독립 메모리 namespace에서 실행하고 나머지는 manifest로 검증한 설치 모듈을 재사용했다. 설치 파일·whole payload·API/worker·OS/driver·RBAC·Secret·DB는 변경하지 않았다. 원래 설치물의 bytes를 최신 whole 배포로 표시하지 않는다.

기존 `_Session`으로 **자기 임시 RM root→explicit-VA-only Device→Subdevice**를 정상 생성하고 실제 GB10 UUID와 MIG 비활성/미지원 상태를 확인했다. 임의 handle 대신 이 성공한 자기 root에서 Free 대상 handle을 얻었다. application GPU VA·메모리·channel·프로그램은 생성하지 않았으나 native metadata 내부 관리 효과는 있었다. 관측FD8개와 nativeFD2개는 구분한다. source/실행/queue UUID와 양의 generation 값은 명시적인 **미적격 로컬 진단 label**이며 원래 사용자 custody가 아니다.

## 실제 결과와 정리

단회 arm 후 자기 root Free를 한 번 호출하고 동일 map을 **한 번만** 읽었다. 그 읽기의 TX/RX 원문을 해석 전에 먼저 보존했다. 기존 decoder와 별도의 offline 재해석에서96+96byte의 checksum·RPC sequence·native root 대상이 일치했다. TX rpc/private는 pending `0xffffffff`, parameter status0이고, RX rpc/private/parameter status는 모두0이다. exact R580 공개 `rpcWriteCommonHeader`가 body를 zero 초기화하므로 TX parameter status0은 해석 오류가 아니다.

root/Device/Subdevice 생성과 root Free의 native 호출이 모두0·actual exit0·stderr0이다. 링크2개의 ID/tag는 baseline/read/final에서 같고 kernel probe miss/recursion miss는0이다. current 검사40회·단회 arm/단회 map read·임시 profiler 복원·trace close true·자기FD집합 복원·cleanup 오류0을 확인했다. Kubernetes capture22명령 모두exit0이다. 불확실 Free를 재호출하거나 다른 숫자FD를 강제로 닫지 않았다. **이 성공은 자기 metadata root의 RPC 관찰이지 전체 GPU 반환·실행 fence·정산 권위가 아니다.**

독립 감사는 고정 구현/source1753·보존45·원본11·SQL001..062·uv.lock, 실제 원문/수신 status/링크/단회 읽기·FD 복원과 private raw56참조의 SHA를 대조했다. 감사 SHA `25eab74f8f14bee8b6714110a2f3c16004bf1aa86dc070b75fb6c8de84b4eae4`, 결과 SHA `4e1f8b4e899d370f2f463c7a9974af3aac052de02102903eb0178bf9064f18e0`이다. raw에는 자기 handle을 포함하므로 저장소에는 원문이 아닌 해시·참조만 남긴다. kernel 주소·자격·host ELF는 출력/커밋하지 않는다.

## 다음 성공 generation 연결의 확인된 진입점

동일 공개580 archive의 `kernel-open/nvidia/nv.c`에서 `nvidia_unlocked_ioctl`→`nvidia_ioctl` 전달, XFER(command/size/pointer) 해제와 최종 copy-to-user를 확인했다. syscall return0만으로 parameter status0을 대신할 수 없다. 현재 실제 kallsyms/available-filter-functions 양쪽에 `nvidia_unlocked_ioctl [nvidia]`가 하나씩 있다. `nvidia_ioctl`과 frontend 이름은 없었다. 고정 module/현재 검사6회·metadata22명령exit0의 **읽기 전용 적격성 확인**이며 hook/프로그램/RUN/GPU ioctl/host 파일 변경0이다. 최초 system Python 실행은 로컬 의존성 import에서 클러스터 접근 전 실패했고 고정 dev Python으로 확인했다.

다음 구현은 이 공개 boundary의 **원래 실행 생성 전부터 entry/return·native parameter status와 성공 root/client generation**을 기존 source/S1/current에 결속하는 것이다. 직접32byte Alloc/16byte Free뿐 아니라 XFER·legacy root/class·다른 allocation 명령·실패/중첩/동시 호출·전달/공유·FD close/deferred cleanup을 명시적으로 다루거나 불완전 coverage를 거절해야 한다. 필터 가능하다는 이유만으로 새 hook을 적격 완료로 취급하지 않는다. 첫 GSP root 요청 한 건과 이번 성공한 자기 root 한 건을 전체 census로 바꾸지 않는다. 원래 actor/source 경로·기존 raw/headACK/archive를 재사용하며 별도 회계기는 없다.

## 시험 수·잔여 종료 조건

이번 생산/TEST 변경·새 pytest·전체 재수집·새 전수 실행은0이다. 같은 구현의 v755 **관련692수집/실행/통과**와 **22537 전체수집만**은 이전 결과로 링크하며 이번 통과에 가산하지 않는다. 기준cd649fd/1751의22448 전수는 원래 session46489의8partition을 유지한다. 03:25:48UTC snapshot은13831 닫힌통과·관측실패/skip0·7live/1terminal이었고 직후 두 번째 partition의 exit0을 확인했다. 최종 전수 통과나 새1753 소스의 전수 통과는 아니다. main 고정 reader 종료 전 구현/문서 branch만 커밋하며 main HEAD/clean/source/frozen을 보존한다.

남은 필수 순서는 **P1-O3/R2 원래 성공 generation/queue/source/S1→기존 내구 raw/headACK/archive·철회/응답유실/재시작→exact580 명시적 완전 범위·독립 allocation/end/fence/FD-VMA→같은 사용자GPU/LWS·중앙 비영 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 고정소스 전수**다. 같은580 ALL3/OS/완료 hook 재시험·legacy diagnostic 승격/부분fallback·Unknown/source/oldGap 우회·DB35 접근·중앙 회계 변경·선택 기능0이며 첫 배포판은 미완료다.
