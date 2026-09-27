# v0.206 NRI socket lease 포함 observer의 offline AMD64 이미지

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-socket-lease-image-v0206-2026-09-27.json),
[v0.205 lease](nri-s1-socket-lease-v0205.md)를 함께 본다.

## 빌드 입력과 결과

현재 source에서 contracts/evidence/training-sdk/agent wheel4개를 새 `/tmp` context에 다시 만들었다. v0.202에서
검증한 lock 일치 dependency wheel10개와 고정 Bookworm pcre2 package를 다시 이름·version·SHA-256·deb metadata로
검증해 복사했다. base는 기존 exact digest, lock은 변경하지 않았다. agent wheel 안에
`nri_s1_socket_lease.py`와 `gpu-platform-nri-s1-socket-lease` entry point가 있음을 build 전에 확인했다.

Docker는 `--network none --pull=false --platform linux/amd64`로만 실행했다. 새 local tag는
`gpu-platform-nri-s1:local-v0206-socket-lease`, image ID는
`sha256:0eddcaa122830e6385a1cb2619d482fbde942f194c4de2471e23f4dba539574d`다. `RepoDigests=[]`이므로 이 값은
registry pull digest가 아니다. build context file digest는
`a12907eb7fb33951c8098e47adbe611b866c1ed06061aacd511000da2aced5c6`이다.

## 독립 로컬 검사

exact image ID를 사용해 다음을 확인했다.

- Linux AMD64, 기본 사용자10001:10001, canary entrypoint, dpkg105·Python15 inventory가 고정 입력과 일치한다.
- Docker-save config hash와10개 layer의 모든 byte/diffID가 일치한다.
- 최종 layer inventory는7,842 entries(file6,157, hardlink2, symlink843, directory840), digest
  `e3a47407071e46f20e6934f1446b0e60c0bbff23675ff9c01e6ebac2b24548b3`다.
- 비루트10001, read-only rootfs, network none, capability ALL drop에서 기존 canary/identity import surface가
  통과했다.
- 같은 제한에서 lease CLI `--help`가 시작됐다. 설치된 lease source SHA-256
  `27bd552b546a6a8ba1e06c4b33ddc86c912d8ccca364fdb950bbdee76a722776`과 console entry point가 현재
  source와 정확히 일치한다.

image/build/inventory/release entry point 계약 **105/105 통과**(경고2). 전체 suite는 v0.205와 같은4,917건이며
이번 문서 단계에서 다시 실행하지 않았다.

## 한계와 다음 단계

이 빌드는 개발 host의 local Docker image만 만들었다. cluster import/pull, registry 서명·attestation, ARM64/H200,
실제 helper/root capability, host socket mount와 변경, NRI connection/raw/head/ACK, 중앙 DB/회계는 수행하지 않았다.
layer 검사는 SBOM·취약점/license 수용이 아니며 dependency가 같은 과거 분석을 새 위험 수용으로 바꾸지 않는다.

다음 actual 단계는 현재 workstation1 UID/boot/runtime/disk와 기존 node-local reference를 다시 읽고 새 image archive의
size/SHA를 고정하는 것이다. 승인된 exact helper 범위에서만 node-local import 후 non-root/no-hostPath smoke를 하고,
그 exact manifest digest를 새 LWS/source/admission에 묶는다. 이어 lease root helper는 exact source와
`/run/nri/nri.sock`만 다루고 connection 직후 Restored를 증명해야 한다. H200은 이 source/CPU 기능 단계의 필수
조건이 아니며 H200 특화 실행은 별도다.
