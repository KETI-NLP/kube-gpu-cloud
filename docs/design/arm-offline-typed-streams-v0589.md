# v0.589 — ARM offline stream 타입·실패 계약 보정

기준 `dfe2431` / schema062. [검증](../evidence/arm-offline-typed-streams-v0589-2026-10-12.json). v588 실제 ARM image/CPU 수용은 보존하고 클러스터 요청/변경 없이 builder 타입 오류5를 보정했다. 제품 API/worker·native host/source8은 source25ea357, 실제 공급된 ARM observer는 v0.588이다. 이번 LOCAL 보정을 새 배포/현재성 수용으로 표시하지 않는다.

## 변경·계약

base binary stream을 직접 소유하고 그 FD의 전후 identity를 검사한다. tar 내부 fileobj 타입에 의존하지 않으며 원래 path/FD 변경 거절·원문 blob 보존을 유지한다. manifest/layer/payload의 extractfile이 None이면 같은 `ARMObserverImageRejected`로 명시적으로 거절한다. 타입 ignore/cast나 Optional fallback은 없다. payload SHA256은 최대1MiB chunk로 계산해 IO.readinto 타입 불일치를 제거했다. owner/mode·전체 archive SHA/tree·exclusive 출력·authority 경계는 유지한다.

누락 stream 실패4개를 추가했다. 검증 뒤 stream 누락 시 append는 출력 전에 거절하고 completed artifact verify는 기존 파일을 변경/repair하지 않는다. plain/gzip × single/multi의 합성 OCI4조합에서 이전/새 builder의 archive 전체 bytes·config·검증 결과가 같다. 이는 합성 동등성 시험이며 실제 allocation/fence/GPU 증거가 아니다.

기존 실제 공급 artifact91,105,280 bytes·SHA `a64695d321aed74e9dfddfef030d17f0657b33f74d286b380dc23a222a979efa`·config `5187c8bff65fe95745601417d3749c2565623f58d490ed669002c256a8703d0f`를 read-only 재검증했다. 이전/새 verifier 결과 exact·새 image build/import/tag/rollout·source/key/epoch 회전0이다. v588 canonical ref와 성공/실패 Pod·원래 UID 정리 기록은 수정하지 않는다.

## 시험·보존

관련13파일 **409 수집/실행/통과**·신규4·failure/error/skip0·경고2·source1544/literal JUnit exact다. 전체586파일 **16,947 수집만/전수 실행0**·집중40 합산0이다. 첫 보정 후 남은 IO.readinto 타입 오류1은 최종 성공과 구분한다. 최종 mypy target5 및 ruff/format·설계 링크/OpenAPI/CRI descriptor/diff 결과는 검증 자료에 기록한다. 새 /tmp PG fixture·잔존0·35DB 접촉0이다.

기존 source1544 중 builder/TEST2 외·SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전57증거/private11,691을 보존했다. package/native/SQL/회계/권위 변경0이다. 이번 클러스터 요청0·actual NRI/GPU/정산 새 증거0이다.

## 다음 필수 작업

**P1-O1/O2/O3:** same v580/Ready13/API586/a762/native source8 revision2/정확한 기존 ARM image를 재사용한다. original custody·현재 권한/배치/영향을 재확인하고 actual admission/Submitted scheduled member·prospective observer/publisher Ready→실제 first GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 적격 반환/기존 중앙 비영 정산/다중 노드를 수용한다. 이후 same P2 사용자 여정·P3 fault/backup/restore/RC·전수 실행이다. 불필요한 rebuild/source 회전·과거 backfill·Unknown 해제·선택 확대·같은 승인 재질의 없이 진행한다. 첫 배포판 미완료다.
