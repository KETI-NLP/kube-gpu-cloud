# S1 outbox 중앙 자격 파일 경계 — v0.159

2026-09-22 KST, 기반 `4b02e1c`, schema057. [검증 JSON](../evidence/nri-s1-outbox-token-boundary-2026-09-22.json)을 따른다.
S1 outbox CLI의 `flush --token-file`은 기존에 symlink·mode를 경로에서 확인한
뒤 `read_text()`로 다시 열었다. 경로 교체 시 확인한 파일과 실제 전송 자격이
달라질 수 있고, owner·hardlink·regular/크기·비정상 문자를 검사하지 않았다.

이제 등록 신원 검증 후 outbox 생성·중앙 head 조회 전에 토큰을
`O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC` 단일 descriptor에서 읽는다. 현재 실행 UID
소유의 단일 owner-only regular file, 1~16,384바이트, 정확한 크기·EOF와
ASCII 인쇄 가능 문자(내부 공백·제어 문자 없음)만 허용한다. 선행·후행
whitespace 제거는 기존 Bearer 토큰 동작과 같다. 파일 open/검증 실패는
`PrivateCredentialRequired`로 중단하며 outbox 생성이나 원격 전송을 하지
않는다. 별도 Kubernetes projected service-account 토큰 reader의 symlink 회전
계약은 변경하지 않았다. 이 CLI에는 materialized owner-private 토큰이 필요하다.

경로 교체 후에도 이미 연 descriptor의 원래 값을 읽는 시험, 빈/과대/비ASCII·
내부 whitespace/control, symlink/hardlink/FIFO/directory·group-readable
음성 시험을 추가했다. 관련 S1 outbox/archive/canary/review/image/ingest 7개
파일 **169/169 통과**(경고2), 현재 전체 **4,411건 수집만** 확인했다.
v0.158의 깨끗한 전수 4,402/4,402는 이번 코드 변경 전 결과이며 새 버전의
전수 성공으로 소급하지 않는다. Ruff 검사·형식 검사도 통과했다.

이어서 잠금 wheelhouse·해시 고정 Bookworm pcre2 패치로 무네트워크 amd64
로컬 이미지 `sha256:a3c7dec942a7c7030aa6953a5d18485ee56c03a70db76360fa22fc04c555eb1f`를
빌드했다. USER `10001:10001`, `RepoDigests=[]`다. 설치된 outbox 소스
SHA256 `43250ca080aeb587e4d4f37969e1ed39d662d0c14128d677cd6ad5055bb83a6b`은
저장소와 같고, 비루트·무네트워크·read-only 이미지에서 정상 토큰 읽기와
symlink 거부를 확인했다. 첫 Syft 실행은 full file metadata 설정이 없어
6,110개 중 3,270개 해시만 보고했다. 이를 전수 파일 검증으로 사용하지 않고
`SYFT_FILE_METADATA_SELECTION=all`로 재실행했다. 최종 고정 Syft 1.52.0의
6,110개 파일 해시와 dpkg 105/Python 15개 패키지가 독립 인벤토리와 맞았다.
고정 Grype 0.119.0·동일 DB v6.1.9 재스캔은 275 match row/132 ID,
Critical10/High63이다. 이전 보고서와 전체 `matches` 배열은 다르지만
ID·severity·package/version/type·fix 필드 정렬 결과는 같다. scanner
검증기 66/66 통과(경고2). 이는 CVE 수용, first-party 네 패키지 license 결정,
registry pull digest·target architecture 실행 또는 S1 설치 승인이 아니다.

실제 cluster/host NRI·managed DB·GPU·중앙 usage/release·원장·Credit은 변경하지
않았다. 이 파일 경계와 로컬 이미지는 독립 allocation/fence 또는 GPU 물리
반환 권한이 아니다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용을 유지한다.

다음 필수 작업은 명시된 pilot host·managed DB·registry/허용 변경 범위의
공급망·PSA/RBAC·host 영향 대조, 별도 실제 source allocation/fence→중앙
정산 수용이다. 이후 P2
동일 설치 사용자 여정과 P3 배포·복원을 검증한다. 다른 H200 context를
대체 대상으로 사용하지 않는다.
