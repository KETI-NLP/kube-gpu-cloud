# v0.714 — 공식 공개 드라이버 입력으로 고정 ABI 로컬 대조

기준 main `5bbf899a6f0ed7ed06832e9ba3b4777f54af124f` / schema062다. 생산/TEST 변경0인 독립 로컬 검증 기록이며 [서명·입력·정적 대조 증거](../evidence/public-driver-abi-v0714-2026-10-17.json)를 참조한다. 같은 전수10765/main source1712는 고정한다. 기록은 별도 문서 branch에서 검토/커밋하며 전수와 후속 source reader 종료 전 main에 통합하지 않는다. 제품690/수용694·후보712 로컬 준비/697 철회·첫 배포판 미완료다.

## 입력 출처와 실제 수행 범위

거절된 Spark source/단일 ELF 반출을 재시도하거나 재포장하지 않았다. 개발 호스트에서 **Ubuntu 공식 공개 저장소**만 직접 읽었다. 기존 Ubuntu Archive keyring으로 noble-updates InRelease의 유효 서명·현재 signed Date를 검증한 뒤, 서명된 SHA256→restricted arm64 Packages.xz→정확한 패키지 revision/SHA/크기 사슬을 대조했다. 임의 mirror 파일·비서명 metadata·인접 버전으로 대체하지 않았다.

`7.0.0-1019.19~24.04.2+2`의 modules/objects 패키지2개를 새 `/tmp/gp-public-driver-abi.45qMZJBl`에 다운로드·추출만 했다. dpkg 설치/postinst 실행·apt/keyring 변경·Spark/클러스터/DB/GPU 접근0이다. [서명 modules 패키지](https://ports.ubuntu.com/ubuntu-ports/pool/restricted/l/linux-restricted-signatures-nvidia-7.0/linux-modules-nvidia-580-open-7.0.0-1019-nvidia_7.0.0-1019.19~24.04.2+2_arm64.deb)와 [objects 패키지](https://ports.ubuntu.com/ubuntu-ports/pool/restricted/l/linux-restricted-modules-nvidia-7.0/linux-objects-nvidia-580-open-7.0.0-1019-nvidia_7.0.0-1019.19~24.04.2+2_arm64.deb)는 다른 입력이다.

modules의 공개 `nvidia.ko` **전체 SHA256 `b6ec4003…`·build ID `5a0ca94e…`·srcversion `B9F87D…`**가 기존 생산 pin과 과거 실제694 기록에 정확히 일치한다. kernel7.0.0-1019-nvidia/driver580.178.04다. objects의 SHA는 `871e1189…`로 다르므로 version 문자열이나 build 이름만으로 동일한 파일로 채택하지 않았다. 이는 과거 고정 입력과의 byte 일치이며 **현재 loaded 상태의 재검증은 아니다.** 다른 kernel/GPU/AMD64 driver로 일반화하지 않는다.

## 정적 callback/공개 ABI 결과

개발 호스트에 이미 있던 LLVM20.1의 [공식 C disassembler API](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-20.1.8/llvm/include/llvm-c/Disassembler.h)로 고정 공개 ELF만 해석했다. 새 분석 도구 설치0이다. release300바이트/75명령·export1276바이트/319명령과 ops96바이트/callback5개를 확인했다. ET_REL의 section+addend 참조를 exact symbol 시작점으로 정규화했으며 ops release slot48이 해당 callback을 가리킨다. export의 stack base32에서 ops+16/priv+48 저장과 `dma_buf_export` 호출이 기존 공개 BTF56/16/48 해석에 맞는다. 이미 승인·보존된 BTF snapshot은 hash 확인 후 기존 pure `_layout`로 다시 대조했으며 새 host BTF를 읽지 않았다.

release의 직접 호출6개를 모두 대조했다. 고정 바이너리에는 stack 할당/free 호출이 없으며, 공개 C의 잠재적인 stack-할당 오류 분기를 이 컴파일 산출물의 실제 분기로 옮겨 적지 않는다. 비NULL opaque private 입력·정상 instruction flow·외부 호출의 정상 복귀·warning trap의 다음 instruction 복귀라는 **명시적 추상 모델**에서 반환 경로는 `kfree` 호출을 지난다. NULL private 경로는 free를 지나지 않는다. 초기/추가 실제 예외·동적 실행·allocation의 완전성은 이 모델이 증명하지 않는다.

이 사실로 기존 독립 private-free 관측을 제거하거나 callback 반환을 새 free receipt로 승격하지 않았다. backing/device/firmware·전체 inventory·실제 물리 반환·allocation/end/fence/사용자 GPU/중앙 회계 권한은 계속 미증명/false다. 현재 module/owner/boot/identity·원래 generation/CAS/current/coverage·S1/중앙 검사는 불변이다. 현재 host의 실제 BPF verifier·새 hook·peer 마지막 참조를 수용했다고 표시하지 않는다.

처음 Go slim 도구에 objdump가 없었고, 초기 로컬 decoder는 named relocation만 기대해 실패했다. 원본을 보존하고 section+addend 처리 및 반복 section 복사만 보정한 v2로 대조했다. BTF/source pin 검사의 잘못된 metadata key 조회1건도 보존 후 실제 공개 source pin 경로로 재대조했다. 이 도구/분석 실패와 재대조는 pytest 통과로 가산하지 않는다. 공개 NVIDIA 원본2개와 BTF·생산 pin·signed/unsigned 파일 차이를 별도로 확인했다.

## 다음 필수 작업과 보존

이번 신규 pytest 수집/실행/통과0·생산/TEST 구현 변경0이다. main의 **21502건은 같은10765 실행 중**이며 부분/이전 전수 통과를 가져오지 않는다. source1712/SQL001..062/uv.lock/원본11/보존45·native/서명/dump·oldGap/Unknown180은 보존한다. 공개 패키지의 정적 ABI 대조를 위해 private ELF를 반출할 필요는 없지만, 새로운 실제 관측 code 전달/hook 영향/긍정 실행의 미완료 조건은 별개다.

다음 **CI/P1-O3/R2:** 같은10765 실제 종료·모든 실패/raw collection/report/JUnit/source 대조→같은 source AMD64 native/capsule→같은 build의 현재 환경/권한/영향·남은 실제 전달/core-hook 범위 검토다. 이후 같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC가 남는다. 새 권위/회계기·OS/기존 설치 반복·선택 기능·Unknown 소급 해제는 추가하지 않는다.
