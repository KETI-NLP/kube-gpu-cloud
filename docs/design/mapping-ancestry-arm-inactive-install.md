# 최신 mapping 계보의 Spark ARM 비활성 설치 수용

2026-10-24 · 개발v0.829/schema064 · 검증 기준 `6d363ec8c15e311f0ee00b19293db3a597b7c18e`.
[검증](../evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json) · [현재 상태](status.md).

## 완료 범위와 실제 영향

[직전 준비 산출물](mapping-ancestry-offline-supply.md)의 제품2모듈 차이를 포함한 현재897 payload를
Spark의 새 content prefix에 공식 설치기로 **한 번만 비활성 설치**했다. 기존37a3a524를
재설치/채택하지 않았다. 제품·TEST·SQL·lock 수정과 native 재빌드는0이다.

실제 대상은 기존 개발 클러스터의 spark-6bd6 UID
`3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot
`1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`, driver580.178.04다.
현재 subject/namespace·UID/boot·원래 parent 완료head/Secret의 메모리 비교·core5/기존 설치를
전후 확인했다. Secret 원문/관측 원문/source365 키는 출력·저장·전송하지 않았다.

기존 승인 조합(hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·
정확 platform-parent RW)의 임시 단일 installer Pod와 deny-all NetworkPolicy만 만들었다.
SA token0·imagePullNever·기존 cache image·RO rootFS·privileged false·전용 emptyDir다.
새 host 권한/RBAC/노드·서비스/드라이버/재부팅/reset 변경은0이다.
TLS exec로 공개 ARM 캡슐/기존 공식 installer만 O_EXCL/NOFOLLOW·0600·SHA/fsync 수집했다.
daemon/layout/native keys/CNI/source/hook/BPF/GPU는 시작하거나 만들지 않았다.

## 정확 입력·설치·정리 결과

새 prefix는 `/var/lib/gpu-platform/runtime-pilot-0fabe6c62c719aeba1e3a5a79f38f6e1`이다.
payload SHA `0fabe6c62c719aeba1e3a5a79f38f6e110455cb9d8bfc7f8c2d0c423d7c20a7e`,
ARM V6 138588160byte SHA `f20f6195b627908da9db529c8f534dbb28043b40a9d0772cf693f414b0eb957b`,
manifest SHA `78f1acb5c6009fc03ae7324f90ae295030110aa3b22878a675cebacec8327f36`다.
공식 installer SHA는 이전 승인 때와 같은
`e5e33a476caaebe0cff7f2b9ab868cda0f94fd7c049a2e4909b4b204d8c182a4`다.
native6 ELF는 직전 빌드에서 이전 바이트와 동일했으며 이번 새 native 기능으로 표현하지 않는다.

새 wheel-only Python3.12.3의 CLI27, artifact45+manifest1, 전체 설치897 SHA·경로·소유/모드,
핵심 import15·계보 필드·권위 false·이전35/37 및39frame/358992byte/선언62link를 확인했다.
62link는 장착하지 않았다. native 버전3개와 containerd config dump는 exit0,
권위FD 없는 frontend는 예상 exit2였다. daemon/권위FD/GPU 호출은0이다.

임시 Pod UID `fc99eda8-a246-4216-86e2-8c01484cc7f3`와 NetworkPolicy UID
`3e300d2e-53d4-451e-b033-c745108a8a2e`를 **원래 UID 조건**으로 정리했다.
Pod 부재 뒤 정책을 정리했고 두 API 부재를 확인했다. ephemeral 업로드 복사본만 제거됐다.
원본 캡슐·installer는 개발 호스트에, 새 prefix와 빈 stage는 Spark에 보존했다.
기존 RO helper에서 재개방한 prefix의 device66306/inode11816259·root0700과 전체 해시가
정리 전후 동일하다. 기존33 manifest·144 parent 항목의 metadata/manifest digest를 보존했다.
이를 기존 모든 payload 바이트의 재해시나 GPU 물리 반환으로 해석하지 않는다.
core5 spec/UID/generation/Ready·원래 중앙4Pod/컨테이너 영수증·parent/Secret 비교도 동일했다.
운영 DB fingerprint나 잔액은 이번에 조회하지 않았다. DB/Unknown/Credit/slot 쓰기는0이다.

workstation2 cordon 유지가 불필요하다는 사용자 답변은 확인했다. uncordon과 원래 DB/archive
healthy/RW3는 [이미 완료한 이력](status.md)으로, 이번에 중복 변경하지 않았다.

## 관련 시험과 감사

원래 session93865/PID4172841/birth922093878에서 **6전체파일260수집/260실행/260통과**·
780phase·pytest/driver exit0·JUnit26.663초/경고2다. 설치 입력·공식 installer·content install·
startup·release smoke/과거 import의 실패·변조·재시작 거절 회귀다. 이번 신규 TEST0이다.
동일4194파일 SHA가 시험 전후와 실제 설치/정리 후까지 일치한다.
전체 프로젝트 수집/실행0·새PG/SQLite0·새 Ruff/mypy0·이전312/209/과거260 합산0이다.

실제 외부 명령 기록422개 모두 exit0, 실제 단계12개와 preflight의 원래 driver exit0이다.
native 내부 예상 exit2를 실패 없이 성공한 실행으로 고쳐 적지 않는다.
세션4218 재조회는 handle 소멸로 실패했으나 재실행하지 않고 원래 native terminal exit0을
검증했다. 단회 설치/삭제 재시작0·검증 완화0이다.

문서 전 `/tmp/gp-ancestry-arm.OOJfOjFN/audit-result.json` SHA
`d06a1b22af7beb131379b6b8cf2a189a4b72740e5bf2d4f48ecda81a4378e0ea`/529참조는
원래 시험·phase/JUnit/terminal·source·실제 명령·설치·정리·사후 결과와 정확 캡슐을 결속한다.
SQL001..064/uv.lock·원본11/동결45·보존35DB·역사 Raw/Gap을 보존한다.

문서 후 검토는 변경11파일·감사529참조·원래4194 비문서 SHA·SQL64/lock·빌드도구161/
upstream1409 보존·요구사항268/원본hash11·상대링크9582개·fence 균형을 통과했다.
새 실제 작업이나 전체 회귀를 추가한 결과는 아니다.

## 미완료와 다음 개발·시험

이 완료는 **실제 ARM의 비활성 설치/CPU 수용**이다. 실제 source/S1/물리 allocation/backing/
end/fence·사용자 LWS GPU 정산 수용은 아니다. 로컬 새 중앙 image3912a4e0의 노드 반입/제품
전환도0이며 기존 중앙4개는 그대로다. 이 두 단계가 완료됐다고 혼합하지 않는다.

P1-O3/R2의 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제
사용자/source/S1/Raw/archive/headACK·유실/재전송/재시작/current·비영GPU 중앙 정산·다중노드는
필수 잔여다. 별도27map/14program 비장착 BPF scope 승인은 미수신·우회0이며 이 설치가 그
승인을 대신하지 않는다. 다음 정확 중앙 산출물 공급은 현재 권한/UID/parent/Secret/DB역할·
영향 대조와 공식 반입/CPU 수용/CAS/보존 검증을 필요로 한다.

이어 동일P2의 offline/TLS/분리 DB/API·CLI·worker/제한 자격/복구와 P3 무결성/공동복구/
RPO-RTO/동시·in-flight/최종 전체 회귀/RC를 닫는다. 완료한 옛 설치/uncordon/RW3/Raw 행렬을
반복하거나 Unknown timeout/SQL 해제로 대체하지 않는다. **첫 배포판 미완료**다.
