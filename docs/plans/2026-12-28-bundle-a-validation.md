# 검증 기록 — PAPA-H 묶음 A (`fix/bundle-a-safety`, commit `5d2fa9d879dd513132d8ffad846cbca525d3488f`)

환경: Linux 컨테이너 (pwsh 없음, gh 토큰 아님 → `git push` via credential helper 성공).
원격: `origin` = `https://github.com/nu4ddi4/genesis-dh-carplay-androidauto.git`
- `refs/heads/main` = `d99a4eda24c7e6d1c1281a28c505a511b58992f3` (변경 없음)
- `refs/heads/fix/bundle-a-safety` = `5d2fa9d879dd513132d8ffad846cbca525d3488f`
- compare: https://github.com/nu4ddi4/genesis-dh-carplay-androidauto/compare/main...fix/bundle-a-safety

## 1. 셸 문법 (`sh -n`, `dash -n`, `bash -n`)
OK: `recover/AppUpgrade`, `sd_patch/payload/AA_INSTALL/start-aa.sh`, `run-aahu.sh`,
`androidauto/car/start-aa.sh`, `run-aahu.sh`

## 2. MD5SUMS
`md5sum -c MD5SUMS`: AA_INSTALL 16/16 OK, CP_INSTALL 14/14 OK, IM_INSTALL 9/9 OK
(AA 변경: run-aahu.sh `87fc3132…`, start-aa.sh `086ac865…`, aahu.conf.example `a55a672a…`)
payload CRLF 없음, `androidauto/car/*` ↔ `sd_patch/payload/AA_INSTALL/*` 바이트 동일.

## 3. PowerShell 정적 검사 (pwsh 미설치 → 미실행)
`check_ps.py`(임시 정적 검사 스크립트): patch-sd.ps1(21 funcs), patch-recover-sd.ps1(4 funcs), collect-logs.ps1(1 func)
따옴표 종료, `() {} []` 균형, 블록주석, 함수 중복/미호출 없음 → OK.
collect-logs 마스킹 정규식 7종 샘플 로그 테스트: SerialNumber/bt addr/MAC/IPv4/email/010전화/
token·password·Authorization Bearer 마스킹 확인, 버전문자열·시각·3쌍 콜론은 오탐 없음.

## 4. 셸 로직 시뮬레이션 (`dash` 임시 테스트 스크립트) — 전부 PASS
- T1: recover/AppUpgrade step-6 — 쓰기 가능 SD에서 AA/CP/IM_INSTALL, AppUpgrade, .stock.bak,
  cp-appupgrade.log, dh-hwinfo.log, diag-logs.txt(.old) 제거 후 `SD_CLEAN_FAIL=0`,
  DH_LOGS·DH_STOCK·.ver 보존.
- T2: SDROOT 없음/쓰기 불가 → `SD_CLEAN_FAIL=1`, why="SD not writable".
- T3: read-only dir → `SD_CLEAN_FAIL=1`. T3b: rm 실패(쓰기 가능하나 삭제 실패) →
  `SD_CLEAN_FAIL=1`, why="AA_INSTALL(left) AppUpgrade(left) cp-appupgrade.log(left)".
- T4: 최종 배너 분기 정적 확인 (green `show_banner 1` / red `show_banner 0` + 색상 ternary).
- T5: start-aa.sh export_boot_logs_once — 기본(마커 없음)은 `/navi` 검사 전 return,
  `$D/boot-log-copy`가 있으면 `/navi` 마운트 검사까지 진행, `disable-boot-log`가 마커보다 우선.
- T6: run-aahu.sh load_aahu_conf — `AAHU_QUIET`(빈 값 포함) 적용, `AAHU_HUD_TX`·`AAHU_HUD_LOG`·
  `AAHU_DPI`는 자식 프로세스에 export, `AAHU_HUD`는 무시(UNSET).

## 5. 경로/범위 확인
- `Find-RecoverAppUpgrade`: 저장소 구조(`sd_patch/../recover/AppUpgrade`) ✓,
  릴리즈 ZIP 평탄 구조(`r111/recover/AppUpgrade`) ✓.
- `.github/workflows`, `dhcp.c`, `cp-*`, `imirror`, A5 대상(`aa-hud.py`/`dh-ui.py`/`aa-mix.py`) 미변경.
- `androidauto/car/dist/AA_INSTALL`(빌드 산출물, 원래부터 소스와 불일치)는 갱신하지 않음.

## 미검증 한계
- pwsh 미설치로 `patch-sd.ps1`·`patch-recover-sd.ps1`·`collect-logs.ps1` 실제 실행·임시 SD 트리
  시뮬레이션 없음(문법 구조·정규식·경로·로직 설계만 검증).
- 실차 `업데이트` 실행, X11 배너(빨간 partial 배너), Windows PowerShell 5.1 동작은 실기 필요.
