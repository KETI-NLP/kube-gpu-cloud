# P1-O3/R2-A — 실제 CUDA kernel 실행·대기·완료 구성요소 검증

2026-10-22 / 기준 `ab6a9ae` / 개발 v0.829 후속 / schema062.
[검증](../evidence/cuda-kernel-qualification-2026-10-22.json) · [현재 상태](status.md).

## 이번 공백과 구현

이전 실제 CUDA 시험은 memset/복사/event·정상/비정상 종료를 검증했지만 명시적인 사용자 GPU kernel launch는 없었다.
실제 다중노드 학습/추론과 exact580 자원 범위를 수용하려면 이 구분을 지워서는 안 된다. NVML ALL mode3/OS 시험이나
완료한 DB/이미지 공급을 반복하지 않고 기존 `cuda_stream_completion_fixture.py`에 명시 `kernel=True`만 추가했다.
이것은 제품 admission·physical backend/profile·회계기 추가가 아닌 opt-in 구성요소 시험 도구다.

기존 기본 memset 모드/19개 ABI·결과 profile/계약을 유지한다. kernel 선택은 bool만 허용하며 네 module/kernel symbol을
모두 바인딩한 뒤에만 CUDA를 호출한다. 없음/오류 때 기본 memset으로 전환하지 않는다. incoming PTX·경로·인자·grid를 받지 않는다.
고정 PTX8.0/virtual sm_80은 현재 GPU 하드웨어 이름을 선언하는 값이 아니라 JIT 입력이다.

하나의 context/module/stream·event2와 기존 명시16KiB에서 grid16×block256의4096 thread가 각 자기 uint32에 `3*i+7`을 쓴다.
기존 host-function gate 뒤에 kernel과 기록 event를 넣는다. host callback은 CUDA API나 GPU 완료를 기다리지 않는다.
첫 대기 event destroy0과 두 번째 event의 NOT_READY600을 구분하고 명시 진행 후 event 동기화/조회·전체4096값을 대조한다.
숫자 handle 재사용/입력 shader 채택·loopback 재시도는 없다.

성공한 module은 다음 current 검사 전에 원래 소유 목록에 보관한다. 정리는 sampling 권한 철회와 분리된 같은 PID/thread만
stream sync→자기 memory/event/stream→module unload→context destroy 순서로 한다. module-owned function을 별도 free하지
않으며 불확실한 unload도 효과 전에 소비해 재시도하지 않는다. cleanup 오류나 callback 불확실성은 기존 실패/보존 계약을 따른다.
이 API 동작은 [NVIDIA module 관리](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__MODULE.html)와
[실행 제어](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__EXEC.html)를 참조한다.
문서·API status0 자체를 물리 반환 증거로 채택하지 않는다.

## 최종 로컬 시험

최종 source2097에서 **2파일72 수집·실행·통과(신규21/기존51)**·실패/오류/skip0·216 phase/JUnit·원래 pytest/driver exit0이다.
합성 CUDA port이며 실제 GPU 통과 수가72라는 뜻은 아니다. module 생성/함수 조회/launch/unload 오류, 데이터 변조,
current 철회·checkpoint 유실, 원래 pending 자식 exit86/부모 EOF, 잘못된 선택/필수 symbol 누락과 기존 stream 경계를 검사한다.
불확실한 cleanup과 종료를 성공으로 바꾸지 않고 자기 module/context만 단회 정리한다.

초기70 통과는 정적 type 보정·추가 두 중단 회귀 전 준비 결과로 보존하고 최종72에 더하지 않는다. mypy의 추론 오류4개는
resource/result dict와 cleanup tuple의 type 선언으로 보정했으며 runtime guard를 완화하지 않았다. 최종 정적4/exit0·새 PG
pidfile0이다. 이번 DB 시험/전체 프로젝트 수집·실행은0이다. 직전 통합419나 기준 전체27404를 새 전수로 표시하지 않는다.

## 실제 Spark 시험과 영향

같은 승인 개발 cluster/namespace/subject·Spark node/helper UID·boot `740756ad…`·restart2/Ready를 직전/직후 대조했다.
580.178.04 / kernel7.0.0-1019-nvidia / compiled module SHA `b6ec4003…`, libcuda SHA `b11359b0…`·공개 cuda.h·추가 포함
symbol23을 확인했다. 입력 단계의 CUDA API 호출은0이다. 기존 설치23manifest/parent·제품4개/Secret/Deployment UID·전체 및
비-release material hash가 전후 같았다. 설치된 dependency prefix에서 현재 client/tool source를 메모리로 실행했으며
새 전체 제품 설치나 원래 product source/S1 수용으로 표시하지 않는다.

GPU 전에 원래 자식의 pidfd/birth를 보유하고, 자식은 UID/GID65532·capability5종0·NoNewPrivs1로 실행했다.
하나의 고정 kernel launch·4096uint32 결과 SHA `a2bf0efeb4449ec91644e757b0fb262eb43b68d6c39730661010781386c3cc43`가
기대값과 일치했다. CUDA28호출은 status0 25회/예상 NOT_READY600 3회이며 pytest28건이 아니다.
명시 module unload/memory/stream/context 정리·원래 자식 exit0·부모 FD집합 원복·정리 오류0·gate 만료0이다.

PTX SHA는 `82242d8a39cb467139797304799db2170ba0c0fa6891e8fe356fe6133af7b301`이다. JIT cache를 껐다.
**16KiB는 명시 출력 allocation이며 context/module/JIT·driver 내부 총 GPU/host 영향의 상한이 아니다.**
새 hook·권한/RBAC·host 설치/설정·서비스·OS/driver·제품 rollout·GPU product admission·DB35/Unknown/Credit/slot 쓰기는0이다.

원래 자기 PID를 두 번씩 RM 조회했을 때 allocated/pending/complete의 memory6 mask는 같은 비영 형태였고, CUDA 정리 뒤
자식이 살아 있는 closed 단계는 모두0이었다. 계산 결과·명시 완료와 메모리 통계가 다른 사실임을 유지한다.
**이 결과는 full FD/VMA/위임·지연/GSP/독립 end/fence·물리 반환이나 실제 LWS/비영 중앙 정산 수용이 아니다.**

최종 로컬/실제/전후 보존114자료 감사 SHA는 `bf1a55b872bcd98f6a5fae073fa424dd1f3fa95c8f038c0735c3171bc882bf05`다.
다른 기존2095 source/제품867·SQL001..062·uv.lock·원본11·동결45·역사 원문/이전264 봉인을 보존했다.

## 다음 개발·시험

이 고정 kernel 실행을 **GPU 전 원래 capture/user cut부터** 기존 Root/native/GSP·단일 S1/current/내구 Raw/archive/headACK로
결속하고, 해당 module/kernel 자원 세대와 종료를 실제 관측한다. 이번 bare kernel/메모리 통계 시험을 반복하거나 오래된
unqualified Raw를 새 source로 인증하지 않는다. 그 증거를 exact580 적격 독립 allocation/end/fence/전체 FD-VMA와 대조해야 한다.

이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 학습/추론·진척/ETA/중지/drain→동일 설치P2 전체 API/CLI/worker
사용자·복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다. Unknown의 새 tenant/project/source/SQL/timeout 우회·진단 승격이나
전역 모든 Root/queue/heap0을 새 필수 조건으로 추가하지 않는다. **첫 배포판 미완료**다.
