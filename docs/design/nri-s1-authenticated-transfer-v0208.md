# v0.208 exact image artifact의 TLS·bearer·ACK 전송 경계

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-authenticated-transfer-v0208-2026-09-27.json),
[v0.207 import 준비](nri-s1-current-target-import-v0207.md)를 함께 본다.

## 제거한 위험

v0.207의 실제 import create는 개발 host의 wildcard clear HTTP와 구체 payload/destination, node containerd mutation이
명시 승인되지 않아 실행 전에 거절됐다. 이번 변경은 그 결과를 우회하지 않고 전송 경계만 로컬에서 교체한다.
`scripts/serve_exact_artifact.py`는 `0.0.0.0` bind, 무인증 요청, 임의 path/file, 무제한 재시도와 TCP write만으로
완료 처리하는 방식을 모두 거절한다. cluster Pod나 containerd는 이번 단계에서 만들거나 변경하지 않았다.

## 구현 계약

입력 artifact/certificate/private key/bearer 파일은 모두 absolute path, owner UID, direct parent0700, file0600,
regular·single-link·NOFOLLOW여야 한다. gzip artifact는 최대128MiB이고 선언 size/SHA-256과 exact 일치해야 한다.
서버는 시작 전에 artifact 전체를 읽고 source inode/size/mtime/ctime 불변과 hash를 확인한 뒤 immutable Python
`bytes` snapshot으로 고정한다. 이후 원본 path가 바뀌어도 다시 열지 않는다.

서버는 명시 IPv4에만 bind하며 wildcard/multicast를 거절한다. allowed client CIDR은 최대8개 private/loopback
IPv4로 제한한다. TLS1.2 이상과 exact certificate/key를 사용하고, path는
`/artifact/<sha256>`, Authorization은 single `Bearer <64 lowercase hex>`만 수용한다. Range·transfer encoding,
다른 method/path/token/client는404로 동일하게 닫으며 header/token을 log하지 않는다.

다운로드는 connection fault를 위해 최대3회 허용하지만 성공 write만으로 종료하지 않는다. receiver가 전체 bytes와
SHA-256을 검증한 뒤 같은 TLS/bearer로 `/ack/<sha256>`에 exact `sha256=<digest>` body를 POST해야 한 번의 ACK가
내구 실행 결과가 된다. premature/wrong/duplicate ACK는 거절하며 전체 server deadline은420초 이하이다. 결과에는
token/certificate가 아니라 download 수, ACK, bytes/hash와 TLS/immutable flags만 나온다.
각 accept/TLS handshake/HTTP request에도 남은 deadline 이하 timeout을 적용해 정지 client가 전체 제한을 붙잡지
못한다.

## 실제 로컬 검증

실제 v0.206 gzip 78,337,830 bytes/SHA-256 `b71795f1…20b`를 새 loopback self-signed IP-SAN certificate와
bearer로 전송했다. TLS CA 검증을 켠 client가 전체 파일을 받은 뒤 size/SHA를 재검사하고 authenticated ACK를
보냈다. 서버는 downloads1/ACK true로 종료했고 시험 key/token/수신 copy는 삭제했다. 원본 owner-private archive만
남겼다.

집중 **15/15 통과**(경고2). 최초 구현은 이 Python build에 없는 `memfd_create`를 잘못 필수로 판정해9통과·3실패했고,
보호를 약화하지 않고 size-bounded immutable bytes snapshot으로 교체했다. 정상/잘못된 path·token, premature ACK,
원본 변경, hash/size drift, file/parent/symlink 권한, wildcard/public CIDR, timeout, download retry3/4번째 거절을
검증하고 stalled TLS handshake도 deadline 안에 닫았다. transfer+image/release 관련 **120/120 통과**(경고2), 전체
suite는 **4,932건 수집**만 했다.
최신 전체 실행 통과는 v0.200의4,867/4,867과 구분한다.

현재 workstation1의 cached NVIDIA toolkit BusyBox wget은 HTTPS와 custom header를 지원하지만 별도
`--ca-certificate`는 없다. 기본 `/etc/ssl/certs/ca-certificates.crt`와 `/usr/bin/openssl`은 존재한다. 실제 helper는
ephemeral public CA ConfigMap을 그 bundle path에 read-only mount하고 `--no-check-certificate`를 사용하지 않으며,
bearer는 owner-private 생성 후 ephemeral Secret으로만 전달해야 한다. 이 조합의 actual cluster download는 아직
실행하지 않았다.

## 남은 승인과 다음 단계

전송 위험은 TLS/bearer/single ACK로 축소됐지만, helper가 exact host ctr와 containerd socket을 통해 workstation1
image store를 변경하는 효과는 그대로 별도 명시 승인이 필요하다. 승인 대상은 public CA ConfigMap1, bearer Secret1,
한 IP/port egress NetworkPolicy1, import Pod1, exact78MB payload, 최대420초, SHA 이중 검사, UID cleanup이다.
runtime restart·기존 image 삭제·content GC·GPU·DB·NRI socket chmod는 포함하지 않는다.

승인 뒤 actual TLS transfer/import/content/no-hostPath smoke를 수행하고 그 manifest digest를 새 LWS/source에 묶는다.
그 후 exact source path가 생기면 별도 socket permission lease 승인을 받아 connection→Restored→raw/head/ACK/restart→
기존 중앙 settlement를 수용한다.
