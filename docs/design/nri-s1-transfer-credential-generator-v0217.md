# v0.217 NRI S1 transfer credential 생성·재시작 검증

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-transfer-credential-generator-v0217-2026-09-28.json),
[v0.216 actual readiness](nri-s1-actual-import-readiness-v0216.md)를 함께 본다.

## 목적과 경계

v0.216까지 actual import용 IP-SAN CA/private key/64-hex bearer는 임시 Python 명령으로 만들었다. 이 방식은 output path
경쟁, 부분 생성 뒤 재사용, restart 검증과 secret-free stdout이 제품 계약이 아니었다. 새
`generate_nri_s1_transfer_credentials.py`는 한 transfer attempt의 local credential material만 생성·검증한다.

Kubernetes API 접촉, transfer listener, node image import, host/GPU/DB·회계 변경은 하지 않는다. 생성 성공도 v0.216에서
요구한 Secret payload delivery와 node-containerd 영향 승인이 아니며, H200은 필요하지 않다.

## 생성 계약

- endpoint는 non-loopback RFC1918 IPv4 하나로 고정한다.
- RSA2048 private key와 동일 public key의 self-signed CA certificate를 만들고 CN과 IP SAN을 exact endpoint에 고정한다.
- certificate는 생성 시각60초 전부터 유효하고 remaining lifetime은480~3,540초로 제한한다. 전체 certificate lifetime은
  1시간 이하이고 downstream renderer가 요구하는 최소420초를 보장한다.
- bearer는 cryptographic random32-byte의 lower hex64자와 newline이다.
- 새 absolute directory만 mode0700으로 만들고 `server.crt`, `server.key`, `bearer`, `receipt.json`을 각각 O_EXCL
  mode0600으로 쓰고 file/directory/parent를 fsync한다. 기존·symlink·부분 path는 재사용하지 않는다.
- private receipt는 endpoint, 생성/유효 시각, certificate fingerprint, 세 material의 byte/hash와 secret flag를 고정한다.
  stdout summary는 certificate fingerprint/만료/receipt hash만 포함하고 bearer, bearer hash, private-key hash는 내보내지 않는다.

## restart verifier와 실패 의미

`verify`는 exact 네 file만 허용하고 owner/mode/single-link/size/hash를 다시 읽는다. certificate PEM canonicality,
self-signature, RSA key와 certificate public-key 일치, exact CN/IP SAN, CA basic constraint, bounded current lifetime과 token
형식을 모두 다시 계산한다. 변조·추가 file·mode 변경·다른 endpoint·만료는 실패한다.

두 writer가 같은 output path를 경쟁하면 directory `mkdir` winner 하나만 성공한다. 생성 중단으로 부분 directory가 남아도
다음 generate는 덮어쓰지 않으며 새 path가 필요하다. verifier 실패를 certificate/bearer 유효나 transfer 권한으로 바꾸지
않는다. 생성 material은 attempt 종료/실패 때 exact private directory 전체를 삭제하되, 그 삭제를 cluster cleanup이나
credential 회전 증거로 해석하지 않는다.

## 실제 로컬 실행과 시험

실제 CLI로 endpoint `10.1.92.1`, 900초 lifetime의 새 private set을 생성하고 독립 `verify` summary가 exact 일치함을
확인했다. directory0700/file4개0600을 확인한 뒤 exact path를 삭제해 부재를 확인했다. secret 원문/hash는 출력하지 않았다.
이는 local credential custody 증거이며 API/cluster/node acceptance가 아니다.

집중 **21/21**, generator를 포함한 NRI/import/transfer/lifecycle/verifier/smoke 관련 **694/694**가 socket 허용 환경에서
통과했다(경고2). 전체 suite는 **5,053건 수집만** 했고 최신 전체 실행은 v0.200의4,867/4,867이다. Ruff/format781 files,
package mypy433 source+새 script1 source, compileall, design check를 통과했다. SQL/DB 접촉은0이다.

## 다음 gate

먼저 v0.216에 기록한 unrelated Rancher machine/registration credential을 회전한다. 이어 fresh generator output의
certificate/bearer를 사용해 exact Secret API delivery, system namespace4객체, TLS78,337,830-byte transfer,
workstation1 containerd import, v0.214 node verifier, v0.215 trial CPU smoke와 두 journal UID cleanup 범위를 명시 승인받아
실행한다. runtime restart, old image delete/GC, NRI socket lease, GPU, DB·회계는 이 범위 밖이다.
