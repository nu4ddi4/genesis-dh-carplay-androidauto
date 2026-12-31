# 제네시스 DH 9.2" 안드로이드 오토 & 무선 카플레이 설치


**PC 시작 방법**은 [DH-Patcher.cmd](DH-Patcher.cmd) 실행 후 [1] 패치 적용, [2] 상태·무결성 점검, [3] 로그 수집 + 즉시 판정, [4] 완전 순정 복원 중 선택입니다. [배포와 업데이트 안내](README.txt)를 확인하세요.

빌드 시 깨끗한 Git 작업 폴더에서 루트 `VERSION`을 배포 태그와 일치시킨 다음 `python3 tools/build-release.py ../dh-release`를 실행합니다. 전체 ZIP, 선택형 `DH-Patcher-Online.cmd`, `SHA256SUMS.txt`가 생성됩니다. ZIP 내부에는 온라인 스크립트를 넣지 않습니다. 온라인 스크립트는 이 레이아웃이 없는 이전 릴리즈를 실행하지 않습니다.

2014~2015 제네시스 DH 9.2" DIS 2세대 순정 내비의 **순정 기능(지도·후방카메라·라디오·블루링크)을 그대로 유지**하면서 **유선 Android Auto**, **무선 Apple CarPlay(CarLinkit 동글)**, **동글 없는 아이폰 USB 화면 미러링(보기 전용)**을 쓰게 해 주는 비공식 패치입니다.

| 대상 | 브랜치 | 버전 | 업스트림 |
|---|---|---|---|
| 2014~2015 제네시스 DH 9.2" DIS 2세대 (i686 / MeeGo 1.2 / Linux 2.6.37) | `needs-car-test` | `aahu 2026-12-29 R1.1.2 (v8.4)` · `dhcp 2026-12-25 R1.1.1 (v8.3)` · `imirror 2026-12-23 v1.5` | [`PAPA-H/genesis-dh-carplay-androidauto`](https://github.com/PAPA-H/genesis-dh-carplay-androidauto) (원본) |

> [!CAUTION]
> **비공식 패치입니다.** 개인 연구·취미 목적으로 공개되며, 다운로드·설치·사용으로 발생하는 모든 민·형사상 법적 책임, 차량/기기 오동작·손상, 보증 제한 및 사고에 대한 책임은 전적으로 사용자 본인에게 있습니다. **반드시 안전한 정차 상태에서만 설정·조작하세요.** (면책·라이선스는 맨 아래 접어 둔 블록 참고)
>
> **`dist/`는 쓰지 마세요.** `androidauto/car/dist/`·`carplay/car/dist/`는 2026-12-22 구버전이며 `DEPRECATED.txt`가 붙어 있습니다. **페이로드 정본은 `sd_patch/payload/` 하나뿐**입니다(`AppUpgrade`, `AA_INSTALL`, `CP_INSTALL`, `IM_INSTALL`). SD에는 `DH-Patcher.cmd`로만 반영하고, `androidauto/car` 소스 폴더를 SD에 직접 넣지 마세요.
>
> ✅ **안심하세요**: 사용 중인 내비 SD카드를 포맷하지 않으며 지도 파일은 전혀 건드리지 않습니다. 원할 때 순정 상태로 되돌릴 수 있습니다. *(SD카드와 차량 내부를 모두 지우는 완전 복원은 차량 `업데이트` 1회가 포함됩니다 — 아래 「원래 순정 상태로 되돌리기」 참고)*

## 📚 문서 바로가기

| 문서 | 내용 |
|---|---|
| **[설치·복구 매뉴얼](docs/install-and-recovery-manual.md)** | `needs-car-test` @ `6d81d5e` 기준. PC 사전 준비 → 첫 설치·재부팅 전 확인 → 로그 수집·`Check-Logs` 판정 → 복구 리허설. 해시 지문·`dist/` 경고·이전 `361e344` 대비 변경점 |
| **[실차 기능 테스트 체크리스트](docs/car-feature-checklist.md)** | 주차·조수석에서 하나씩 탭하는 `[ ]` 기능 체크리스트 — 핸들·물리 버튼 / 화면·전환·카메라 / 소리·통화·블루투스 / HUD·계기판·마이크·주행 |

> 고급 설정·복원·로드맵·변경 이력·기술 정보는 아래 접어 둔 `<details>` 블록에 있습니다.

## ⚡ 빠른 시작 (3단계)

1. **SD 백업** — 차에서 쓰던 순정 내비 SD를 PC에 꽂아 루트를 폴더째 백업(최소 `.lge.upgrade.xml`, `GENESIS_DH_2014_DIS_Bluelink.ver`, `AppUpgrade` 3파일). 받은 ZIP은 통째로 풀어 `sd_patch`와 `recover`가 같은 상위 폴더에 나란히 오게 한다
2. **PC에서 패치** — `DH-Patcher.cmd` → **`1`** (`CarPlay + Android Auto 패치 적용`) → `>>> 검증 결과: SD카드 패치 정상 (PASS) <<<` 확인 → `DH-Patcher.cmd` → **`2`**으로 한 번 더 확인 → **하드웨어 안전하게 제거** 후 SD 분리.
3. **차량에서 설치** — SD를 내비 슬롯에 꽂고 **주차 + 시동 ON** 상태에서 **`홈 > 설정 > 시스템 정보 > 업데이트` 1회** → 초록색 `DH CarPlay + AA PATCH INSTALLED OK!` / `Build: aahu 2026-12-29 R1.1.2 (v8.4)` → 재시동.

- **받는 곳** [GitHub Releases](https://github.com/nu4ddi4/genesis-dh-carplay-androidauto/releases)에서 원하는 프리릴리즈의 전체 ZIP을 받으세요.
- 해시 대조·`cp-appupgrade.log`/`diag-logs.txt` 확인·로그 판정·복구 리허설은 **[설치·복구 매뉴얼](docs/install-and-recovery-manual.md)**을 그대로 따라갑니다.

<details>
<summary>📱 [필수!] 안드로이드 폰 사전 설정 (최초 1회 · 펼치기)</summary>

> ⚠️ **이 설정을 안 켜면 차량에 케이블을 꽂아도 연결되지 않습니다!** (안드로이드 폰 사용자 필수)

1. 스마트폰 **`설정`** → **`연결된 기기`** (또는 `애플리케이션`) → **`Android Auto`** 열기
2. 화면을 **맨 아래**까지 내려 **`버전`** 글자를 **10번 연속 빠르게 터치**
3. *"개발자 설정을 허용하시겠습니까?"* 팝업이 뜨면 **`확인`** 누르기
4. 오른쪽 위 점 3개 **`⋮`** → **`개발자 설정`** 들어가기
5. 아래로 내려 **`알 수 없는 출처`** 에 **체크 ✅** *(가장 중요!)*
6. *(권장 확인)* **`애플리케이션 모드`** = `출시` / **`비디오 해상도`** = `차량 및 휴대전화에서 최대 720p까지 협상 허용` 그대로 두기
7. **차량에 처음 케이블 연결 시**:
   * 폰 화면에 뜨는 권한 허용 팝업은 모두 **`허용`**
   * USB 연결 모드가 뜨면 **`파일 전송 / Android Auto`** 선택
   * 음악 소리는 평소처럼 차량 **순정 블루투스**로 연결해 들으세요. *(내비 안내음성은 자동 믹싱)*

</details>

## ✨ 주요 기능 요약

| 동작 | 지원 | 비고 |
|---|---|---|
| **Android Auto (유선)** | ✅ | USB 케이블만 꽂으면 자동 실행. 1280×720·터치. 폰 개발자 설정에서 `알 수 없는 출처` 허용 필요 |
| **Apple CarPlay (무선)** | ✅ | **CarLinkit CPC200-CCPA** 동글. 아이폰은 순정 BT 직결(`DHCP_BT_AUDIO=1`) 권장 |
| **iPhone USB 화면 미러링 (보기 전용)** | ⚠️ iOS 16 이하 | 동글 없이 USB 직결. iOS 17/18은 Apple USB Valeria 차단으로 미지원 |
| **순정 HUD 길 안내** | ✅ | AA/CarPlay 회전 화살표·남은 거리·도로명·300m 정밀 게이지. 순정 AppNavi 안내 중에는 순정 HUD 우선(양보). AA 화면 중 순정 제한속도 아이콘(`0x01E5`) 숨김·복귀 |
| **계기판 iPod 표시** | ✅ | 곡 제목·가수·재생시간·비례폭 마키 스크롤. 순정 라디오/BT 재생 시 양보 |
| **화면 · 카메라 안전** | ✅ | 후진 R → 순정 후방카메라 즉시 최우선(`<=100ms`), D 복귀. 헤드라이트 연동 주·야간 다크모드 |
| **핸들 · 콘솔 버튼** | ✅ 부분 | DIS 조그(회전·방향·확인), DIS BACK 짧게=뒤로 / 0.65초 길게=Gemini, 핸들 음성버튼(AA 복귀/CarPlay Siri), 물리 HOME/NAVI/RADIO/SETUP·DIS HOME/NAVI 전환, 통화 화면(`AppBtPhone`) 보호. 핸들 볼륨↑/↓·음소거는 관찰만 하고 건드리지 않음(순정 앰프 경로) |
| **핸들 이전/다음곡 · 재생/정지** | ❌ 미매핑 | `dh-ui.py`에 AA 키코드 매핑 없음 — [실차 기능 테스트 체크리스트](docs/car-feature-checklist.md)에서 확인 후 매핑 추가 대상 |
| **안내음 믹스 · 순정 음성 겹침 차단** | ✅ | 순정 내비 음량 연동, 안내음 종료 ~1초 내 원복. AA/CarPlay 화면 중 순정 내비 음성 차단·HUD 아이콘 숨김, `AppNavi` nice +10 |
| **내장 마이크** | 🔧 진행 중 | 차량 I2S 마이크(`aa-mic.sh`/`cp-mic.sh`). BT 직결 모드(`DHCP_BT_AUDIO=1`)는 순정 HFP 마이크 |
| **순정 복원** | ✅ | `DH-Patcher.cmd [4]` + 차량 `[업데이트]` 1회 → `DH FACTORY STOCK RESTORED OK!` |

## 🔎 실차 로그 점검 (Windows)

저장소 압축을 풀고 `sd_patch` 폴더의 도구를 사용하세요. Windows PowerShell 5.1 이상에서 실행하며, 분석은 PC에서 한 번만 수행합니다. 별도 설치나 인터넷 연결은 필요 없습니다.

| 입력 | 실행 방법 | 결과 |
|---|---|---|
| 내비 SD카드 | [DH-Patcher.cmd](DH-Patcher.cmd) → [3] | 즉시 판정, ZIP에 diagnostics.txt와 coverage.txt 포함 |
| 기존 DH 로그 ZIP | [기존 ZIP 판정](sd_patch/legacy/Check-Logs.cmd)에 ZIP을 끌어 놓거나 더블클릭 후 선택 | 원본 ZIP을 변경하지 않고 결과 표시 |

- 차량에는 기존 로그 수집만 유지됩니다. SD가 읽기 전용이면 SD 사본이 최신 상태가 아닐 수 있습니다. 수집 시각과 파일명을 먼저 확인하세요.
- `WARN`은 오류나 불완전한 기록, `SEEN`은 동작 기록, `UNKNOWN`은 판단 근거 부족입니다. AA 연결, 영상, HUD, 안내음, 설치·복구를 해당 파일에서 검사합니다. 이전 로그와 복구 전 사본은 분리하며 합산하지 않습니다.
- 로그에 Bundle B 동작이 기록돼 있으면 `B1`(디코더 복구 grace 9초·긴급 IDR 펄스), `B2`(네이티브 디코더 90초 TTL 재시도·legacy 폴백), `B4`(OEM 경로 안내 양보·가드 TTL 재시도), `B5`(AAHU_MIX_TAIL_MS·믹스 on/off 구간) 항목을 추가로 표시합니다. 기록이 없으면 이 줄은 나오지 않습니다.
- `diag-logs.txt`는 마지막 스냅샷을 분석합니다. 최근 로그 일부에는 이전 연결 기록이 섞일 수 있습니다. 지도 앱별 실제 HUD 방향·거리와 렉시콘 출력 음질은 실차에서 확인하세요.
- ZIP에는 목적지, 도로명, 곡명, 실행 중인 앱 등 개인 정보가 남을 수 있습니다. 공유 전에 내용을 확인하세요.

## 🐛 버그 제보 & 차량 로그 보내기 (개선 참여)

사용 중 끊김·마이크·HUD·화면 문제나 개선 의견이 있으면 **차량 로그 1개**만 올려주시면 빠르게 개선할 수 있습니다!

1. 주행 후 시동을 끄기 전에 차량에서 **`홈` → `설정` → `시스템 정보` → `업데이트`** 를 1번 누릅니다. *(순정 지도 보호를 위해 주행 중에는 SD에 쓰지 않고, 정차 후 업데이트 시 최신 로그를 SD로 안전하게 복사합니다)*
2. 차량에서 뺀 SD카드를 PC에 꽂습니다.
3. 루트의 **DH-Patcher.cmd**를 열어 **[3] 로그 수집 + 즉시 판정**을 선택합니다.
   * 바탕화면에 **`DH_Logs_날짜.zip`** 파일이 자동 생성됩니다. *(휴대폰 시리얼·블루투스/MAC 주소·IP·이메일·휴대폰 번호·토큰 값은 자동 가림 처리)*
   * ⚠️ **자동 가림은 완전하지 않습니다.** 로그에는 목적지·도로명·곡명 같은 사용 정보, `myip.sh` 내용, 실행 중인 앱(`ps`) 목록 등이 남아 있을 수 있으니 **공개 이슈에 올리기 전 ZIP 내용을 한 번 확인**해 주세요.
4. 이 페이지 위쪽 **`Issues`** → **`New issue`** → **`🐛 버그 제보 / 차량 로그 제출`** 클릭 후, 바탕화면의 ZIP 파일 1개를 글쓰기 창에 끌어다 놓아주세요!

<details>
<summary>🛠️ 설치 방법 상세 (5단계 · 약 3분)</summary>

### 1단계. 패치 파일 내려받기
* 릴리즈의 Assets에서 `Genesis_DH_CarPlay_AA_*.zip`을 내려받습니다. 루트 `VERSION`과 패쳐 상단은 배포 태그를 표시합니다. 차량 완료 배너의 `AA engine`은 `AA_INSTALL/VERSION`의 엔진 빌드로, 이번 패키지에서도 R1.1.2 (v8.4)입니다.
* 내려받은 압축 파일(`.zip`)을 **바탕화면**에 압축 풀기

### 2단계. 차량 내비 SD카드 PC에 꽂기
* 차에서 잘 쓰던 순정 내비게이션 SD카드를 빼서 PC에 꽂습니다.

### 3단계. 자동 패치 실행
1. 압축을 푼 최상위 폴더를 엽니다.
2. **DH-Patcher.cmd**를 더블클릭합니다.
3. 검은 창이 뜨면 키보드에서 **`1`** 을 누르고 **엔터(Enter)** 를 누릅니다.

### 4단계. 완료 확인 후 SD카드 뽑기
1. 화면에 **`PASS`** (패치 정상) 문구가 뜨면 창을 닫습니다.
2. PC 화면 오른쪽 아래 작업표시줄에서 **하드웨어 안전하게 제거**를 누른 뒤 SD카드를 뽑습니다.

### 5단계. 차량에 꽂고 업데이트 1번 누르기
1. SD카드를 차량 내비 슬롯에 꽂고 시동을 겁니다.
2. 차량 화면에서 **`홈` → `설정` → `시스템 정보` → `업데이트`** 를 **딱 1번** 누릅니다.
3. 화면 위쪽에 초록색 **`PATCH INSTALLED OK!`** 안내가 뜨면 설치 완료! *(재시동 후 바로 사용 가능)*

</details>

<details>
<summary>🚗 차량에서 쓰는 법 (AA·CarPlay·미러링·버튼·후방카메라)</summary>

* **안드로이드 폰 (Android Auto · 유선)**: USB 케이블만 꽂으면 자동 실행됩니다.
* **아이폰 (CarPlay · 무선 — 순정 블루투스 직결 권장)**: **CarLinkit CPC200-CCPA** 동글을 차 USB에 꽂고 아이폰 블루투스/CarPlay 연결.
  * **🎙️ 아이폰 권장 설정 (`DHCP_BT_AUDIO=1`)**: SD카드 `CP_INSTALL\dhcp.conf` 파일에 **`DHCP_BT_AUDIO=1`** 한 줄을 넣고 아이폰을 차량 순정 블루투스에 직결(오디오 소스 BT)하면, **차량 순정 HFP 마이크(통화·Siri 완벽 동작)·순정 스피커·물리 볼륨 노브·핸들 버튼**을 에코 없이 가장 안정적으로 사용할 수 있습니다. *(구형 동글 펌웨어 `2022.04`에서도 Siri 마이크 정상 동작!)*
* **음성인식 (Siri / Gemini 호출)**:
  * **추천 (순정 음성인식 간섭 없음)**: AA·CarPlay 화면에서 센터 콘솔 **DIS `BACK` 버튼을 0.65초 길게 누르기** *(짧게 누르면 일반 뒤로가기, 0.65초 길게 누르면 순정 `AppVR`을 깨우지 않고 바로 Siri/Gemini 호출)*.
  * **핸들 음성인식 버튼**은 Android Auto에서 AA 복귀용입니다. 순정 AppVR 창 진입 또는 4차 실차에서 확인한 event1 키 59를 감지하면 AA를 열고, 이미 AA가 보이면 유지합니다. CarPlay의 Siri 연결은 유지됩니다.

**R1.1.6-car-test.5 복귀 조작** — USB가 연결된 순정 화면에서 상단 홈 버튼 오른쪽의 은색 AA 아이콘(대체 표시 `[ AA ]`)를 한 번 누르면 AA로 전환합니다. 통화·문자 화면에서도 직접 전환할 수 있습니다. 후방카메라와 대기 화면에서는 표시하지 않습니다. 직접 복귀가 실패하면 순정으로 돌아갑니다.

SD의 `AA_INSTALL/` 또는 차량의 `/rw_data/aahu/`에 빈 파일을 두면 기능별로 끌 수 있습니다. `disable-return-bar`는 복귀 바를 숨기며 `disable-vr-return`은 VR 복귀를 끄고 기존 AA 음성 검색 동작으로 되돌립니다. `disable-navi-backing`은 AA 화면 뒤 AppNavi 배경 재배치를 끕니다. DIS BACK을 0.65초 이상 누르면 Gemini를 호출합니다.

조그 회전은 확인된 전용 장치에서만 독점합니다. 기울임은 X grab 실패 시에도 AA로 전달하므로 순정 중복 가능성이 있습니다. 선택 키 82 입력과 함께 AppMediaPlayer에서 `stock audio cmd 0x0114 ints=[7, 0/1]`과 iPod 표시가 관찰됐습니다. 기울임(75/77/80/72)과 클릭(82)의 `BadAccess`는 다른 X 클라이언트의 키 선점과 충돌했다는 뜻입니다. X 오류만으로 소유자를 알 수 없습니다. 키 바인딩을 별도로 확인해야 합니다. 통화·볼륨 키를 공유하는 event1 전체를 독점하지 않습니다.

AA는 전체화면 전환이 0.4초 지속되면 순정에 양보합니다. 후방카메라는 즉시 우선합니다. 통화 화면에서 바를 누른 뒤 3초, 핸들 키 59 이후 2.5초 안에 AppVR이 나타나면 키 입력부터 4초 동안 통화·VR 잔여 전환을 흡수합니다. 이때 새 수신 화면도 잔여 전환으로 판단할 수 있습니다. 통화 키 61과 HOME·MAP 입력은 보호를 취소합니다. 순정 마이크 점유는 강제로 해제하지 않습니다.

**AppNavi 배경 재배치 (기본 켜짐)** — AA를 열 때 순정 홈뿐 아니라 미디어·설정·통화 등 후방카메라와 대기 화면을 뺀 모든 순정 화면에서 이미 표시 중인 전체화면 AppNavi를 AA 아래로 올려 봅니다. 위 경로 중 한 곳에 `disable-navi-backing` 빈 파일을 두면 다음 활성화부터 요청하지 않습니다. 창 관리자가 요청을 무시할 수 있어 `AA backing requested`와 `AA backing observed`로 실제 변경을 확인하세요. 통화·문자 표시 방식에 미치는 영향은 미확인입니다.
* **아이폰 (동글 없는 USB 화면 미러링 · 보기 전용)**: 동글 없이 아이폰을 USB 직결 후 화면 왼쪽 위 **미러링 버튼**(폰→화면 아이콘) 터치 → 최초 1회 아이폰 **`이 컴퓨터 신뢰`** 허용 *(소리는 차량 순정 블루투스 유지, 터치 시 우측 상단 `[ X EXIT ]` 또는 DIS `HOME`/`BACK`으로 종료. iOS 16 이하 지원 — iOS 17/18은 Apple USB Valeria 프로토콜 차단으로 CarLinkit 무선 CarPlay 사용을 권장합니다)*.
* **후방카메라**: **후진(R)** 시 즉시 순정 후방카메라로 전환되고, **주행(D/P)** 시 자동으로 다시 돌아옵니다.
* **순정 화면 ↔ 전환**: 차량 **`HOME` / `NAVI` / `RADIO` / `SETUP`** 버튼으로 순정 이동, 순정 홈 버튼 옆의 **Android Auto**(A 모양 화살표) / **CarPlay**(고리와 재생 화살표) 아이콘 버튼으로 다시 복귀. *(CarPlay도 연결 시 Android Auto와 동일하게 자동 화면 전환)*
* **안내음 크기 & 순정 겹침 방지**: 안내음 크기는 순정 내비 설정의 **음성안내** · **알림소리** 음량으로 조절합니다(화면 볼륨 바는 기본 숨김). AA·CarPlay 화면이 떠 있는 동안 순정 내비 음성과 HUD 순정 제한속도 아이콘이 자동으로 가려지고 순정 내비(`AppNavi`) CPU 우선순위만 `nice +10`으로 낮춰 **720p 무드롭 영상과 스마트 크루즈(SCC) 도로 정보를 동시에 유지**하며, 순정 화면·후방카메라로 나가면 즉시 원복됩니다.

</details>

<details>
<summary>⚙️ 고급 설정 / 개별 기능 끄기</summary>

| 기능 | 변경 / 끄는 방법 (`dhcp.conf`는 SD `CP_INSTALL/dhcp.conf`에 넣어도 바로 적용) |
|---|---|
| CarPlay 중 순정 내비 음성 차단 끄기 | SD `CP_INSTALL`에 빈 파일 `disable-navi-mute` 또는 `dhcp.conf`에 `DHCP_NAVI_MUTE=0` |
| Android Auto 중 순정 내비 음성 차단 끄기 | SD `AA_INSTALL` 폴더에 빈 파일 `disable-navi-mute` |
| AA·CarPlay 중 순정 내비 CPU 양보(`nice +10`) 끄기 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `disable-navi-pause` |
| AA·CarPlay 중 CPU-0 코어 고정(`sched_setaffinity`) 끄기 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `disable-cpu-pin` |
| CarPlay HUD 길 안내 끄기 | `dhcp.conf`에 `DHCP_HUD=0` *(2023+ 동글 펌웨어 지원, 2022.04 구형은 미지원)* |
| HUD 전체 끄기 (제한속도 숨김 포함) | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `disable-hud` |
| HUD 순정 제한속도/단속 아이콘(`0x01E5`) 계속 표시 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `disable-hud-speed-hide` *(길안내 HUD는 유지)* |
| 계기판 iPod 미디어 제목/재생시간(`0x0114`+`0x048F`) 끄기 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `disable-cluster-media` |
| 순정 Intel EMGD HW H.264 가속(`MixVideo`) 켜기 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `enable-mixvideo` *(또는 `AAHU_MIXVIDEO=1` / `DHCP_MIXVIDEO=1`, `libdh-mixwin.so`로 `+0+0` 정규화 + 후방카메라 가드 내장, 오류·3초 정지 시 `dh-h264dec` 자동 복구)* |
| CarPlay 마이크를 차량 마이크로 전환 (실험) | `dhcp.conf`에 `DHCP_MIC_OWNER=os` *(기본값 `phone` = 아이폰 자체 마이크)* |
| CarPlay / AA 화면 배율 변경 | CarPlay: `dhcp.conf`에 `DHCP_DPI=180` *(기본값 `180`)* / AA: `AAHU_DPI=180` *(80~320, 기본값 `180`)* |
| CarPlay 디코더 옵션 변경 | `dhcp.conf`에 `DHCP_DEC_OPTS="-t 1 -l default"` *(기본값; 시험용 2스레드는 `-t 2 -T frame -l default`)* |
| CarPlay 블루투스 직결 모드 (**아이폰 권장**: 순정 BT 오디오·HFP 마이크·물리 볼륨) | SD `CP_INSTALL\dhcp.conf`에 `DHCP_BT_AUDIO=1` |
| 일부 차량 후방카메라 색감 이상(분홍/녹색) 시 Xv Blend 포트 우회 | CarPlay: `CP_INSTALL\dhcp.conf`에 `DHCP_XV_PORT=64` / AA: `AA_INSTALL\aahu.conf`에 `AAHU_XV_PORT=64` |
| 화면 우측 상단 볼륨 바 다시 표시 | SD `AA_INSTALL` 또는 `CP_INSTALL` 폴더에 빈 파일 `show-volpill` |

**AA 설정** (`sd_patch/payload/AA_INSTALL/aahu.conf.example` 참고, SD `AA_INSTALL\aahu.conf`를 UTF-8로):

| 설정 | 기본 | 설명 |
|---|---|---|
| `AAHU_DPI` | `180` | AA 화면 배율 (80~320) |
| `AAHU_MIX_TAIL_MS` | `200` | AA 안내음 종료 뒤 스피커 믹스(`0x70`) 유지 꼬리(ms), 20~1000. 무효값은 200으로 폴백 |
| `AAHU_HUD_TX` | `1` | `0`이면 HUD CAN 송신을 끄고 관찰만 |
| `AAHU_APP` | `DHSwitchHost` | AA 화면을 띄울 순정 앱 프록시 |
| `AAHU_SCREEN` | `1280x720` | 터치 좌표 환산 기준 화면 크기 |
| `AAHU_TOUCH` | 자동 | 터치 패널 `eventN` (event1/event2는 DIS 하드키/조그이므로 지정 금지) |
| `AAHU_VOICE_DEV` | `plughw:0,0` | 안내 음성 출력 장치 |
| `AAHU_VIDEO` | `gst-launch … ffdec_h264 ! xvimagesink` | 영상 재생 명령 (vaapisink는 EMGD 상단 핑크 버그 유발) |
| `AAHU_QUIET` | `-q` | 비우면 상세 로그 |

</details>

<details>
<summary>↩️ 원래 순정 상태로 되돌리기 (완전 복원 · 이전 버전 롤백)</summary>

> ⚠️ **중요**: `DH-Patcher.cmd → [4]`만 실행하고 차량 `업데이트`를 하지 않으면 **SD카드만** 정리되고 차량 내부(`/rw_data/aahu`·`dhcp`·`imirror`, `myip.sh` 시작 훅)는 그대로 남아 **재시동해도 AA/CarPlay가 계속 실행**됩니다. 아래 3~4단계까지 꼭 진행하세요.

1. SD카드를 PC에 꽂고 **`DH-Patcher.cmd`** 를 더블클릭합니다.
2. 키보드에서 **`4`** (완전 순정 복원)를 누르고 **엔터**를 누릅니다.
   * 저장소 ZIP의 `sd_patch\` 옆에 함께 들어 있는 `recover\AppUpgrade`를 SD카드 루트에 배치하고, 패치 폴더(`AA_INSTALL`/`CP_INSTALL`/`IM_INSTALL`)와 패치 로그를 SD에서 정리합니다. (`DH_LOGS\`와 `AppUpgrade.stock.bak`은 보존되며, 차량 복원 시 순정 `AppUpgrade.stock.bak`(ELF)을 `AppUpgrade` 자리로 되돌려 놓고 `.stock.bak`을 정리합니다)
   * 화면에 **`차량 완전 순정 복원 SD 준비 완료`** 안내가 뜨면 다음 단계로 진행합니다.
   * 복원 파일이 없으면 런처가 중단됩니다. 전체 ZIP을 다시 풀고 [4]를 선택하세요.
3. SD카드를 안전하게 제거해 차량 내비 슬롯에 꽂고 시동을 켭니다.
4. 차량에서 **`홈` → `설정` → `시스템 정보` → `업데이트`** 를 **1회** 누릅니다.
   * 초록색 **`DH FACTORY STOCK RESTORED OK!`** 배너가 뜨면 차량 내부 패치와 SD 패치 파일·`AppUpgrade`까지 모두 제거된 것입니다. 재시동하면 **100% 공장 순정**으로 돌아갑니다. *(복원 직전 로그는 `DH_LOGS\`에 보존)*
   * 차량 내부 정리가 실패하면 **`STOCK RESTORE PARTIAL - INTERNAL CLEANUP FAILED`**가 표시되고 복원용 SD의 파일을 보존합니다. 복원용 SD로 업데이트를 다시 실행하세요. **`SD CLEANUP FAILED`**·**`STATUS WRITE FAILED`**·**`SD REMOUNT FAILED`**가 표시되면 차량 내부 정리는 이미 끝난 상태(순정)이고 SD카드 마무리만 실패한 것이므로, SD 쓰기 상태를 확인한 뒤 같은 카드로 업데이트를 한 번 더 실행하면 됩니다.

> 💡 더 자세한 그림 설명서는 `sd_patch` 폴더 안의 **`설치설명서.html`** 을 더블클릭해 보세요.

> [!TIP]
> **⏪ 이전 버전으로 되돌리기 / 완전 순정 복원 (`recover`)**
> * **업스트림 원본(구버전)으로 롤백**: 업스트림 `PAPA-H`의 **[전체 릴리즈 목록](https://github.com/PAPA-H/genesis-dh-carplay-androidauto/releases)**(예: [`R1.0.1`](https://github.com/PAPA-H/genesis-dh-carplay-androidauto/releases/tag/R1.0.1) · [`R1.0.0`](https://github.com/PAPA-H/genesis-dh-carplay-androidauto/releases/tag/R1.0.0))에서 원하는 버전의 ZIP(평탄 구조 — `DH-Patcher.cmd`가 루트)을 받아 `DH-Patcher.cmd` → **`1`** 실행 후, 차량에서 **`업데이트` 1회** 누르면 즉시 해당 버전으로 돌아갑니다. *(이 fork의 `needs-car-test` 수정·`recover` 보강은 들어 있지 않은 업스트림 원본입니다)*
> * **완전 순정 복원 (`recover`)**: 이 저장소 `needs-car-test`의 **[`recover\` 폴더](https://github.com/nu4ddi4/genesis-dh-carplay-androidauto/tree/needs-car-test/recover)**(`legacy\Patch-Recover-SD.cmd`·`patch-recover-sd.ps1`·`AppUpgrade`)를 통째로 받아 **`legacy\Patch-Recover-SD.cmd`** 를 실행(또는 `recover\AppUpgrade` 1개만 SD 최상위에 복사)한 뒤 차량에서 **`홈` → `설정` → `시스템 정보` → `업데이트`를 1회** 누르면 차량 내부(`/rw_data`, `myip.sh`)와 SD카드 패치 파일이 모두 제거되어 **100% 공장 순정 상태**로 돌아갑니다. *(복원 전 기존 로그는 `DH_LOGS\`에 자동 보존)* 저장소 ZIP을 통째로 푼 경우에는 **`DH-Patcher.cmd` → `4`** 만으로도 같은 완전 복원(내부 동봉 `recover\AppUpgrade` 배치)이 됩니다. *(업스트림 `PAPA-H`의 `recover` 릴리즈 `Genesis_DH_Recover_Stock.zip`은 구버전이라 훅 손상 복원·`AppUpgrade.stock.bak` 되돌리기 같은 최신 복원 보강이 없으므로 쓰지 마세요)*

</details>

<details>
<summary>🧭 로드맵 — 앞으로 개선할 내용</summary>

> 여러분이 올려주시는 **`DH-Patcher.cmd [3]` 차량 로그**를 바탕으로 우선순위를 정합니다. `R1.0.0`에서는 720p 무드롭(AA 20~30 FPS · CarPlay 19.3~20.0 FPS), CarPlay 자동 전환, `AppNavi nice +10` 안정화가 완료되었으며, 아래 항목을 후속 릴리즈(`R1.1.0+`)에서 이어서 개선합니다.

| 순서 | 개선할 것 | 지금 상태 | 다음 단계 |
|---|---|---|---|
| **1** | **차량 내장 마이크 완성 (AA Gemini · CarPlay Siri)** | `R1.0.0`에서 I2S 클럭(`0x741b`/`0x741c`) 안전 제어 완료; BT 직결 모드(`DHCP_BT_AUDIO=1`)는 순정 HFP 마이크 사용 가능 | 순정 `UIStateManagerDaemon` 루프 마이크 아날로그 스위치 제어(`LgeDBus_SetPhoneMicControl` 등) 분석 후 AA/CP 내장 마이크 완전 개통 |
| **2** | **안내 중 노브로 안내음 크기 조절** (Android Auto·CarPlay 공통) | 현재는 순정 내비 설정 음량과 연동되며 노브는 메인 음량만 조절 | `0x0211` 52바이트 응답 diff 확정 후 안내 중에만 노브로 순정 내비 음량 조절 |
| **3** | **핸들 음성버튼으로 AA 복귀** | AppVR 창 및 키 59로 전환 | 5차 실차에서 AppBtPhone 연쇄 전환 확인 |
| **4** | **CarPlay 길 안내 HUD & DPI (동글 펌웨어)** | `R1.0.0` 구현 완료 (`DHCP_DASHINFO=7`, `DHCP_DPI=100`); 2022.04 구형 동글은 미지원 | 2023+ 동글 펌웨어 실차 로그 기반 미세 보정 |
| **5** | **CarPlay 두 손가락 확대, 나머지 순정 버튼, HUD 특수 아이콘** | 기본 회전·유턴·회전교차로 지원 | 1~4번 완료 후 순차 확장 |

</details>

<details>
<summary>🗂️ 변경 이력 — v1 → R1.1.0 (한눈에 보기 · 버전별 상세)</summary>

### 한눈에 보기 (`R1.1.0` 정식 릴리즈 현황)

| 항목 | 바뀐 점 | 실차 확인 |
|---|---|---|
| Android Auto / CarPlay 720p 영상 & 배율 | 네이티브 `dh-h264dec` + `AppNavi nice +10` + `CPU 0` 고정 + **AA·CarPlay DPI 180 통일** + **순정 `MixVideo` HW 가속 opt-in(`enable-mixvideo`, 자동 폴백 포함)** | ✅ 적용 (`R1.1.0`) |
| 순정 HUD 확장 안내 (AA · CarPlay 공용) | 회전 화살표·도로명 + **목적지명(`0x49B F4`)·남은 거리/시간/실시간 나침반(`0x0506`)·300m 정밀 게이지·`0x09` 경로탐색 20초 양보·400ms 디바운스** + 제한속도 아이콘 독립 스위치(`disable-hud-speed-hide`) | ✅ 적용 (`R1.1.0`) |
| 계기판 iPod 미디어 표시 (AA · CarPlay 공용) | **곡 제목·가수·실시간 재생시간(`0x0114`+`0x048F`) + 비례폭 마키 스크롤 + 정확한 KS X 1001 2,350자 한글 필터 + 순정 라디오/BT 양보** (`disable-cluster-media`로 끄기 가능) | ✅ 적용 (`R1.1.0`) |
| 안전주행 경고음 & 순정 내비 음성 겹침 차단 | `aa-mix.py` root 비동기 `Line-Out(numid=3)` 자동 언뮤트 + `plughw:0,0` 가드로 안전주행 과속음 무음·겹침 차단 | ✅ 적용 (`R1.0.1`) |
| 핸들 음성버튼 및 키 보호 | AA 복귀 / CarPlay Siri, 통화·볼륨·카메라 순정 유지 | 실차 확인 필요 |
| 후방카메라·스마트 크루즈(SCC) 안전성 | 후진 시 `<=100ms` 최우선 전환, `AppNavi` 무중단(`nice +10`)으로 SCC 도로정보 유지·중복 실행 0건 | ✅ 정상 (`R1.0.0`) |
| 상단 아이콘 버튼 & 볼륨 바 숨김 | 순정 홈 버튼과 같은 은색 아이콘 버튼 적용, 화면 볼륨 바 기본 숨김 | ✅ 정상 |
| 차량 내장 마이크 (`plughw:1,0,3` + GPIO) | I2S 클럭(`0x741b`/`0x741c`) 7ms 안전 복구·순정 `card 1` 보호·`p=4096` 진단. BT 직결(`DHCP_BT_AUDIO=1`)은 순정 HFP 마이크 사용 | 🔧 진행 중 *(루프 마이크 경로 진단 중)* |
| CarPlay HUD 길 안내 & 화면 배율 (`DPI`) | `DHCP_DASHINFO=7` · `DHCP_DPI=180` · `hn.dist_valid` 거리 정합성 보강 | ⚠️ 동글 펌웨어 의존 *(2022.04 구형은 미지원, 2023+ 필요)* |
| 동글 없는 iPhone USB 미러링 (`imirror`) | USB 직결 + Valeria 720p 미러링 | ⚠️ iOS 16 이하 *(iOS 17/18 Apple USB 차단)* |

### 버전별 상세

* **기능 확장 릴리즈 (`R1.1.0` · 2018 G80 순정 이식 [`emrdole-kr`](https://github.com/emrdole-kr/genesis-dh-g80-gcs-aa) 참고 · Codex `gpt-6-astra xhigh` · Claude `opus` 2회 교차검증 완료)**:
  * **순정 Intel EMGD HW H.264 가속(`MixVideoDecoderH264 ! MixVideoSink`) 프로브 수정 및 opt-in 지원 (`run-aahu.sh`, `aa-video.sh`, `cp-video.sh`, `run-dhcp.sh`, `aahu.c`, `dhcp.c`, `dh-ui.py`)**: 기존 `mixvideoplugin` 오타 프로브를 `MixVideoDecoderH264`/`MixVideoSink` 개별 조회로 바로잡고, SD `AA_INSTALL`·`CP_INSTALL`의 `enable-mixvideo` 파일(또는 `AAHU_MIXVIDEO=1` / `DHCP_MIXVIDEO=1`)로 순정 VPU 하드웨어 가속을 시험할 수 있게 추가. 비의도 종료·크래시·3초 정지 시 해당 부팅 동안 자동 블랙리스트(`/tmp/{aa,cp}-mixvideo-failed`) 후 `dh-h264dec`로 즉시 폴백(정상 숨김/후방카메라 종료는 오차단 없음).
  * **HUD 길안내 확장 & 상태 머신 고도화 (`aa-hud.py`, `aahu.c`, `dhcp.c`)**: 목적지 남은 거리·시간·실시간 순정 나침반(`CAN 0x0506`), 목적지명(`CAN-TP 0x049B F4`, 1.5초 재확인·15초 유지·BMP 안전 인코딩), 300m 이하 정밀 카운트다운 게이지(300m 초과 시 OFF로 310→300m 튐 제거), 순정 경로탐색(`0x0115=0x09`) 20초 일시정지 및 중도 수신 최신 턴 즉시 복원, `status 0` 400ms INACTIVE 디바운스(중도 도착 `mturn` 버퍼링 포함), CarPlay ETA 단독 갱신 시 `0m`/구 거리 오송신 차단(`hn.dist_valid`).
  * **계기판 iPod 미디어 표시 & 정확한 KS X 1001 2,350자 필터 (`aahu.c`, `dhcp.c`, `aa-hud.py`)**: AA `MediaPlaybackStatusService(CH 9)`와 CarPlay 미디어 JSON(`MediaPlayStatus`·별칭 키 포함)을 계기판 iPod 채널(`CAN 0x0114` + `CAN-TP 0x048F`)로 출력. 비례폭 마키 스크롤, Python `euc_kr` 2바이트 길이 검증으로 **정확한 KS X 1001 2,350자 한글만 통과**(미지원 음절·이모지·한자 깨짐 방지), 순정 라디오/BT `0x0114` 감지 시 30초 자동 양보 및 양보 종료 후 짧은/긴 제목 자동 복구, 60초 일시정지 자동 해제(`disable-cluster-media` 지원).
  * **AA · CarPlay 화면 배율 `DPI 180` 통일 & HUD 제한속도 아이콘 독립 스위치 (`aahu.c`, `run-dhcp.sh`, `dhcp.conf.example`, `dh-ui.py`)**: 기본 화면 배율을 `DPI 180`으로 통일하고, AA·CarPlay HUD 길안내는 유지하면서 순정 제한속도·단속 아이콘(`0x01E5`)만 계속 표시할 수 있는 독립 스위치 `disable-hud-speed-hide` 추가(세션 중 생성 시 즉시 복원).

* **안정화 릴리즈 (`R1.0.1` · Codex `gpt-6-astra xhigh` · Claude 구현 전/후 2회 교차검증 완료)**:
  * **안전주행 경고음 무음 해결 — root 비동기 ALSA `Line-Out` 자동 복구 (`aa-mix.py`)**: `DHCP_NAVI_MUTE=1` 상태에서 순정 `AppNavi`/`AppVR`가 하드웨어 `Line-Out Playback Switch(numid=3)`를 `off,off`로 끄면서 안전주행 중 과속방지음 등 짧은 알림음이 들리지 않던 문제를 해결. D-Bus 세션 합류(`uid 500`) 전에 root 비동기 헬퍼를 포크해 `0x70 ON` 전송 직후(`<0.07ms` 무지연) 및 활성 중 2초마다 `numid=3`을 자동 복구(`rc == 0` 검증 포함).
  * **AA · CarPlay 화면 배율 `DPI 160` 통일 (`aahu.c`, `run-aahu.sh`, `run-dhcp.sh`, `dhcp.conf.example`)**: Android Auto 기본 720p DPI(`140 → 160`, `AAHU_DPI` 80~320 설정 지원)와 CarPlay 기본 `DHCP_DPI`(`100 → 160`)를 160으로 통일.
  * **Atom 2-HT `CPU 0` 동일 코어 고정으로 CarPlay/AA FPS 개선 (`dh-ui.py`, `start-aa.sh`, `start-cp.sh`, `AppUpgrade`)**: `AppNavi`(`nice +10`)와 `dh-h264dec`(`nice 0`)를 모두 `CPU 0`에 고정해 Atom 2-HT에서 디코더가 `CPU 0`을 우선 점유하고 `Xorg`/USB는 `CPU 1`을 사용하도록 개선(`SIGSTOP` 없음, 복귀·크래시 시 원래 CPU 마스크 및 `taskset` 미설치 환경 Python `sched_setaffinity` 복원, `disable-cpu-pin`으로 비활성화 가능).
  * **핸들 음성버튼(`key 59`) 직접 연결 & 비화면전환 키(65) FPS 드롭 제거 (`dh-ui.py`)**: 실차 로그로 확정된 `event1 code=59`를 즉시 Siri(`c 5`) / Gemini(`KEYCODE_SEARCH 84`)로 라우팅하고, 직후 배경 `AppNavi` 복귀만 1회 흡수(`AppBtPhone`·라디오·홈·후방카메라 절대 미흡수, `_vr_lock` 동기화 및 12초 만료 가드). 키 65 등 비화면전환 키로 `AppNavi`가 5초간 풀리던 동작 제거.
  * **마이크 프로브 보정 & D-Bus `0x018B` 진단 추가 (`aa-mic.sh`, `cp-mic.sh`, `dh-ui.py`)**: 잘못된 `--buffer-size` 제거, 폴백을 `STEREO_L:16000:plughw:1,0,3`으로 보정, 프로브 중 `arecord` stderr 대량 출력 동시 드레인(파이프 멈춤 방지), `p=4096` 비교 진단 및 `com.lge.car.micom.dtc` `0x018B`/`0x8377` 감시 추가.

* **정식 릴리즈 (`R1.0.0` · Carbon High · Claude · Codex `gpt-6-astra xhigh` 3중 전수검증 완료)**:
  * **`AppNavi` 크래시/중복 실행 원천 차단 — 무-시그널 `nice +10` 스레드별 CPU 양보 (`dh-ui.py`, `start-aa.sh`, `start-cp.sh`, `AppUpgrade`)**: 순정 `BIN/APPNAVI` 역어셈블로 `SIGCONT(18)`가 크래시 핸들러(`afw id=3225`)를 발동해 `AppNavi`를 중복 재시작·화면 탈취시키던 원인을 규명하고 `SIGSTOP`/`SIGCONT`를 전면 폐기. 대신 `libc.setpriority(0, tid, 10)`으로 모든 `AppNavi` 스레드 우선순위만 낮춰 `dh-h264dec`(`nice 0`)에 >90% CPU를 보장하면서 스마트 크루즈(SCC) 1Hz 도로정보와 `Xorg`/`AppCamera` 반응성을 유지하며, 화면 복귀·종료·크래시 시 스레드별 원래 `nice`를 정확히 복원(`/tmp/dh-navi-throttled`).
  * **실차 720p 무드롭 검증 완료 (`aa-video.sh`, `cp-video.sh`, `dh-ui.py`)**: 실차 주행에서 **Android Auto 720p 20~30 FPS (0 drops)**, **CarPlay 720p 19.3~20.0 FPS 고정 (0 drops · 연결 후 0.3초 자동 전환)** 검증 완료. 디코더는 `nice 0` 유지로 `Xorg`/USB 수신 스레드 기아를 방지.
  * **차량 I2S 마이크 클럭 제어 안전성 전면 강화 (`aa-mic.sh`, `cp-mic.sh`, `run-dhcp.sh`)**: `libDHAVN_gpioCtl` `0x741b`/`0x741c` 클럭 제어 전체를 `try/finally`로 보호하고 종료 시 **`6.8ms` 내 `0x741c` 원복**(상위 `200ms SIGKILL` 예산 내 30배 여유), 순정 통화/VR의 `card 1`(`pcmC1D0c`/`pcmC1D0p`) 점유 실시간 감지·즉시 양보, 역위상(`R=-L`) 소거 가드, 무제한 `/tmp` 에러 파일 제거(메모리 80줄 실시간 필터), BT 직결 모드(`DHCP_BT_AUDIO=1`) 부팅 프로브 완전 차단 및 기본 `DHCP_MIC_OWNER=phone` 유지.
  * **버전 자동 업그레이드 하위 호환 (`start-aa.sh`, `start-cp.sh`, `VERSION`)**: `R1.0.0 (v8.0)` 표기 및 `R<maj>.<min>.<pat>` 파서 추가로 기존 `v7.8~v7.10` 차량에서도 부팅 자동 동기화가 정상 동작하며 구버전 SD로의 다운그레이드를 차단.
  * **마이크·VR D-Bus 진단 보강 (`dh-ui.py`)**: `com.lge.car.micom.system` `LgeDBus_SetPhoneMicControl` 호출 및 VR 키 진단 전용 버킷 추가.

* **순정 내비 안내 겹침 방지 · 아이폰 마이크 · CarPlay HUD (`v7.10`, 실차 확인 대기)**:
  * **AA·CarPlay 화면 중 순정 내비 음성 차단 (`aahu.c`, `dhcp.c`)**: AA 또는 CarPlay 화면이 떠 있는 동안 소리 장치(`plughw:0,0`)를 믹스 OFF 상태로 유지해 순정 내비 음성이 끼어들거나 AA 안내가 `-EBUSY`로 누락되는 문제를 방지. 순정 화면·후방카메라로 나가면 즉시 해제(`awr_wake` `<5ms` 즉시 반응), 순정 음악/타 앱이 먼저 잡고 있으면 빼앗지 않음. 끄려면 CarPlay는 `dhcp.conf`에 `DHCP_NAVI_MUTE=0`, AA는 `AA_INSTALL`에 빈 파일 `disable-navi-mute`.
  * **CarPlay 저지연 디코더 옵션 정리 (`cp-video.sh`)**: `v7.9` 실차 로그에서 CarPlay 스트림이 `nonref=0`으로 확인되어 무의미했던 `-l nonref`를 저지연 1스레드 기본(`-t 1 -l default`)으로 정리(`DHCP_DEC_OPTS`로 옵션 변경 가능).
  * **HUD의 순정 제한속도·단속 아이콘 숨김 (`dh-ui.py`, `aa-hud.py`)**: CarPlay·Android Auto 화면이 떠 있는 동안 순정 내비의 `0x01E5`(80·100·30 등) 아이콘을 "단속 없음" 신호로 지우고, 순정 화면으로 나가면 최신 아이콘을 되돌림(AA·CarPlay 중 일반 DIS 버튼 입력 시 오해제 방지, `CP_INSTALL/disable-hud` 독립 지원). AA·CarPlay 규격에는 제한속도 항목이 없어 휴대폰 값으로 대신 표시할 수는 없음.
  * **AA·CarPlay 화면 중 순정 내비(`AppNavi`) 자동 일시정지 & `dh-ui.py` X11 CPU 대폭 절감 (`dh-ui.py`, `start-cp.sh`)**: AA 또는 CarPlay가 표시되는 동안 백그라운드 `AppNavi`(실측 ~39% CPU·500MB RAM)를 자동 `SIGSTOP` 정지하고, 순정 화면 전환·후방카메라(`AppCamera`)·종료 시 즉시 `SIGCONT` 복구(스마트 크루즈 내비 연동을 유지하려면 `AA_INSTALL` 또는 `CP_INSTALL`에 빈 파일 `disable-navi-pause` 추가). 아울러 `dh-ui.py` X11 폴링 부하를 이벤트 드리븐으로 대폭 절감(`17~22% → <3%`).
  * **CarPlay 연결 시 AA 동일 자동 전환 · AA 화면 깜빡임 제거 · CarPlay DPI 보강 (`dh-ui.py`, `aahu.c`, `dhcp.c`)**: CarPlay 무선 연결(`phone plugged`·`phase 8`) 시 AA와 동일하게 자동 화면 전환, AA·CarPlay 비디오 큐 확대(`6 → 12`슬롯) 및 AA `VideoFocus` 펄스 지연(`1초 → 4.5초`)으로 삼성 폰 `ch3 stop/start` 화면 깜빡임 차단, CarPlay `screen_dpi`를 `Open` 전·후 + `boxSettings` JSON(`"dpi"`)에 함께 전송.
  * **순정 `AppVR` 마이크 경로(`plug:vr_chan`) 우선 탐색 & `plughw:1,0,3` 노이즈 오판 차단 (`aa-mic.sh`, `cp-mic.sh`)**: 실차 `AppVR` 분석으로 확인된 `plug:vr_chan`을 1순위 프로브에 추가하고, CPU 부하 시 `plughw:1,0,3`이 `S16_BE`로 오판되던 버그를 원천 차단.
  * **CarPlay 마이크를 아이폰 자체 마이크로 전환 & 캡처 점유 진단 보강 (`dhcp.c`, `dh-ui.py`)**: 차량 마이크 입력이 모두 무음이라 동글에 휴대폰 마이크 사용(명령 `21`)을 요청(차량 마이크로 되돌리려면 `dhcp.conf`에 `DHCP_MIC_OWNER=os`). 아울러 MeeGo 2.6.37 커널에서 빈 파일인 `/proc/asound/.../status` 대신 **`/proc/*/fd` 심볼릭 링크(`/dev/snd/pcmC*D*c`)** + 5초 저부하 스캔 + `amixer` 전체 컨트롤(`numid=1..11` 무절단 분할 출력)로 AA·CarPlay 양쪽에서 순정 통화/VR의 마이크 경로를 정확히 기록.
  * **CarPlay HUD 길 안내 (`dhcp.c`, `run-dhcp.sh`)**: 동글이 보내는 길 안내 정보를 AA와 같은 형식으로 바꿔, AA에서 쓰는 `aa-hud.py`를 그대로 사용(`AAHU_HUD_MODE=cp`). 동글과 내비 앱이 실제로 정보를 보내는지는 실차 확인 대기. 끄려면 `dhcp.conf`에 `DHCP_HUD=0`.
  * **CarPlay 화면 배율 `120 → 100 DPI` (`run-dhcp.sh`)**: 글자와 버튼이 작아지고 지도가 넓게 보임. `dhcp.conf`의 `DHCP_DPI`로 변경.
  * **CarPlay 소리 재시도 간격 단축 (`dhcp.c`)**: 최대 4초 → 1초.
  * **`dmesg` `Overlay2 Check failed` 가림 방지 & Xv 후보 포트 진단·선택 (`dh-h264dec.c`, `start-aa.sh`, `AppUpgrade`, `dh-ui.py`, `run-dhcp.sh`)**: EMGD 커널의 `Overlay2 Check failed` 반복 출력이 실제 USB·오디오·스토리지 `dmesg` 오류를 덮지 않도록 1줄 건수 요약(`count=N`)으로 분리하고, 모든 Xv 어댑터·후보 포트를 기록하며 `DHCP_XV_PORT`/`AAHU_XV_PORT`(`-p <port>`)로 2번째 후보 포트 전환 시험 지원(점유·미존재 시 기본 포트 자동 폴백).

* **실차 진단 보강판 (`v7.9`)** — 다음 주행 한 번으로 남은 원인을 가리기 위한 버전. 순정 음량을 바꾸는 명령(`0x0113`)은 보내지 않음:
  * **화면 볼륨 바 숨김 (`dh-ui.py`)**: `[ - | NAV | + ]` / `[ - | CP | + ]`를 기본으로 숨김. 안내음 크기는 순정 내비 설정의 음성안내·알림소리 음량으로 조절(AA에 즉시 반영됨을 실차 확인). 저장된 증폭값은 유지하고 100% 미만이면 100%로 올림. `AA_INSTALL`/`CP_INSTALL` 폴더에 빈 파일 `show-volpill`을 넣으면 다시 표시.
  * **순정 디자인 아이콘 버튼 (`dh-ui.py`, `im-ui.py`)**: 상단 `Android Auto`/`CarPlay`/`iPhone Mirror` 버튼을 순정 홈 버튼과 같은 크기·색·모서리의 은색 아이콘 버튼으로 교체(`152,8` `135x76`). 그리기에 실패하면 기존 글자 버튼으로 표시.
  * **순정 음량 읽기 전용 기록 (`dh-ui.py`)**: 순정이 음량을 바꿀 때마다 `0x0211`(Ask Volume Info) 전체 응답(실차 52바이트 확인)을 읽어 바뀐 위치를 기록.
  * **핸들 음성버튼 신호 기록 수정 (`dh-ui.py`)**: `LgeDBus_EventFrontSpecialKey`를 실제 소속인 `micom.system`으로 구독(`v7.8`은 `micom.sysinfo`라 수신 불가), 순정 앱 이벤트(`ReceiveEvent`)와 새로 뜬 창 이름도 횟수를 제한해 기록.
  * **안내 누락 순간의 소리 장치 점유자 기록 (`aahu.c`, `dhcp.c`)**: 재생 실패·안내 폐기 시점에 `pcmC0D0p`를 잡고 있는 프로그램을 별도 스레드에서 기록(최소 5초 간격).
  * **디코더 `-l nonref` + 계측 (`dh-h264dec.c`)**: 비참조 프레임만 루프필터를 생략(화질 영향 없음), 비참조 비율과 프레임당 슬라이스 수를 통계에 추가. 비참조 프레임이 없으면 속도 효과도 없음.
  * **CarPlay HUD 실험 스위치 (`dhcp.c`, 기본 꺼짐)**: `dhcp.conf`의 `DHCP_DASHINFO=5`로 동글에 길안내 정보를 요청. 동글에 저장되는 값이므로 되돌리려면 `1`로 한 번 연결.
  * **진단 파일 분리**: 위 기록은 `bus-diag.log`에 따로 저장하고 SD `DH_LOGS`로 전체 복사, `DH-Patcher.cmd [3]`에도 포함.

* **실차 로그 3중 포렌식(Codex Astra 6.3 · Carbon · Opus 5.6) 10종 수정 (`v7.8`)**:
  * **CarPlay 화면 복귀·우선순위 수정 (`dhcp.c`, `dh-ui.py`)**: CarLinkit `VideoFocus` 명령 `500`(화면 회수)↔`501`(화면 부여) 반전 버그 수정 — 화면 복귀 시 `501`+`12(C_FRAME)` 송신 및 복귀 실패 시 `1.5 → 3 → 6초` 간격 재요청, 숨김 시 `500` 미송신으로 20초 USB 끊김 차단, `phone plugged` 및 3초 복구 자동 화면 우선순위 적용(AA와 동일).
  * **CarPlay 고해상도 DPI 120 & 20 FPS 안정화 (`dhcp.c`, `run-dhcp.sh`, `dhcp.conf.example`)**: CarPlay 화면 밀도를 `160 → 120 DPI`(`-p` 옵션 지원)로 개선해 지도·글자 표시 영역을 AA 수준으로 선명하게 확장, 동글 요청 `20 FPS`로 53% 큐 드롭 제거.
  * **네이티브 디코더 FPS 급락 수정 (`dh-h264dec.c`)**: `v7.7` 페이서(`24→12 FPS`)의 비트 주파수 반감으로 AA `8.8 FPS`·CarPlay `4.8 FPS`까지 떨어지던 버그 수정 — **`30 → 24 → 20 FPS` 고속 티어 + 8ms 페이싱 허용치**로 EMGD Overlay2 보호를 유지하면서 `20~25 FPS`를 목표로 조정.
  * **AA 안내음성 시작부 버벅임(씹힘) & 순정 무음 해제 (`aahu.c`, `aa-voice.sh`, `cp-audio.sh`, `aa-mix.py`)**: 첫 음절 직후 2배속 제로-스터핑 버그 제거, `audio focus 3->1` 1.5초 사전 예열 + 유휴 종료 `2초 → 3초` + `EBUSY` 인내 `3.5초`, 순정 `AppNavi`가 끈 ALSA `Line-Out Playback Switch`(`numid=3`) 자동 언뮤트 + `0x0113` 순정 내비 볼륨 패시브 진단 추가.
  * **AA·CarPlay 통합 내장 마이크 노이즈 차단 & 48kHz 대응 (`aa-mic.sh`, `cp-mic.sh`)**: `plughw:1,0,3`의 3배속 디지털 풀스케일 노이즈(`rms=20852`) 오선정 차단(`nbytes`/`rms` 필터링), `ml26124` 48kHz 자동 프로브 및 3:1 실시간 다운샘플러 추가, `arecord --dump-hw-params`·캡처 점유 프로세스 진단 기록.
  * **iMirror `v1.4` 스트림 복구 · DIS 흡수 확장 · SD 다운그레이드 방지 (`imirror.c`, `im-ui.py`, `dh-ui.py`, `start-*.sh`)**: `0x52` 후 `600ms` 안정화·중복 `StartSession` 제거·강제 `SET_CONFIGURATION(5)`로 `CMIO timeout` 해결, `im-ui.py` 종료 스레드 정리, `dh-ui.py` `in_bytes ]` 파서/VR D-Bus 진단/`_alsa_snap` `/proc/*/fd` 보강/DIS 배경창 흡수 확장, 구버전 SD 자동 다운그레이드 차단.

* **CarPlay 독립 볼륨 바 · AUX 동시 오디오 · BT 무-메아리 차단 · 마이크 5종 버그 수정 (`v7.7`)**:
  * **CarPlay 화면 독립 볼륨 바 `[ - | CP 15 | + ]` & 16-bit SW PCM 게인 (`dhcp.c`, `dh-ui.py`)**: 순정 `plughw:0,0` + `0x70` 오버레이 출력 시 화면 우측 상단 컴팩트 볼륨 바(`0~30`, `/rw_data/dhcp/cp-vol` 별도 저장, `-2dB`/스텝 로그 커브 + 상향 클리핑 포화)로 즉시 음량 조절·음소거 가능. **`v=0` 음소거 시 `aplay` 종료 + `0x70` 믹스 즉시 해제**로 AUX/라디오 감쇠 방지.
  * **AUX + CarPlay 동시 출력 강화 & 메인 소스 감시 (`dhcp.c`, `aa-mix.py`, `CP_INSTALL/install.sh`)**: 무음(all-zero) PCM은 유휴 타이머를 연장하지 않아 일시정지 시 `0x70` 자동 해제(AUX 원복), 믹스 ON 직후 `220ms` 무음 선행으로 첫 음절 잘림 제거, `aa-mix.py`에 `0x0110` 메인 오디오 소스 패시브 로거 추가 및 `CP_INSTALL` 단독 설치 번들에 `aa-mix.py` 포함.
  * **BT 직결 모드(`DHCP_BT_AUDIO=1`) C-레벨 무-메아리·무-경합 강제 (`dhcp.c`, `run-dhcp.sh`, `dh-ui.py`)**: `-B` 모드 시 `dhcp.c` 내부에서 로컬 `aplay` 큐잉·`0x70` 믹스·`cp-mic.sh` 실행을 전면 차단(차량 순정 물리 노브·핸들 버튼·HFP 마이크 단독 사용, 잔여 USB PCM 억제 카운터 로깅, 중복 `c 22` 정리, 플로팅 바 자동 숨김).
  * **CarPlay 마이크 인식 5종 버그 수정 & 실시간 진단 (`dhcp.c`, `cp-mic.sh`)**: `mic_worker()` 조기 종료 시 `mic_active` 미해제·재시작 불가 버그 수정, `C_STARTREC(1)`/`C_STOPREC(2)` 및 `AC_IN_CONFIG(3)` 처리, **32ms 고정 청크(1024B)** 전송, **`peak=`/`rms=`/`zero=`/`first_ms=` 영구 진단 로그(`/rw_data/dhcp/mic-diag.log`)** 추가, `cp-mic.sh` `IEC958` 컨트롤명 검증·폴백 `trap` 복원·불필요한 `card 0` 게인 변경 제거.

* **CarPlay (`dhcp`) 네이티브 디코더 · 온디맨드 오디오 · DIS 조그/Siri · 마이크 자동 선택 전면 고도화 (`v7.6`)**:
  * **CarPlay 네이티브 H.264 디코더 (`dh-h264dec`) & 비동기 비디오 스레드 (`dhcp.c`, `cp-video.sh`)**: AA/iMirror와 동일한 FFmpeg 4.4.9 SSSE3 네이티브 XvShm 디코더 + 동적 FPS 페이서 적용(실패 시 `gst-launch` 자동 폴백, `rc=31` 일시 재시작 오-블랙리스트 방지), 3슬롯 비동기 비디오 쓰기 스레드(`vwr_thread`) + 전용 제어 송신 스레드(`ctrl_tx_thread`)로 USB RX·`AppCamera` 감시 블로킹 완전 제거, IDR/SPS+PPS 캐시 및 손실 시 즉시 키프레임 재요청.
  * **CarPlay 온디맨드 오디오 & `0x70` 믹스 연동 (`dhcp.c`, `cp-audio.sh`, `run-dhcp.sh`)**: 상시 `plughw:0,0` 점유를 유휴 2초 자동 해제로 전환(순정 `AppNavi`/오디오 침묵 충돌 방지), 스트림 타입별 비트마스크(`OUT/MEDIA/NAVI/ALERT`) 및 350ms 드레인 가드로 내비/Siri 음성 잘림 방지, `aa-mix.py` 사전 예열·파이프 복구·`-EBUSY` 지수 백오프 적용.
  * **CarPlay DIS 조그다이얼(`XGrabKey`) & 핸들 음성버튼 Siri 연동 (`dh-ui.py`, `dhcp.c`)**: CarPlay 화면에서도 DIS 6키 `XGrabKey`로 순정 라디오/재생 오작동 차단, 조그 회전(`c 100/101`)·클릭(`c 104/105`)·뒤로(`c 106`)·핸들 음성버튼(`AppVR` 가로채기 → `c 5` Siri) 완전 지원, 종료/후방카메라/3초 grace 시 즉시 언그랩.
  * **CarPlay 내장 마이크 8경로 자동 선택 & 3중 AI 교차검증 (`cp-mic.sh`, `aa-mic.sh`, `run-dhcp.sh`, `build.sh`)**: `/tmp/aa-mic-best-dev` 공유 및 자동 폴백, Siri↔통화 핸드오프 소유권 분리, `cleanup_mic` `IEC958` 원복 보호, Claude Sonnet 구현 후 Codex Astra 6.3 (`xhigh`) · Gemini Carbon (`High`) · Claude Opus 5.6 (`max`) 3중 전수검증 결함 전량 반영.

* **네이티브 H.264 디코더 · 동적 FPS 페이서 · 안정성 전면 고도화 & 아이폰 USB 미러링 (`v7.5`)**:
  * **최신 FFmpeg 4.4.9 SSSE3 네이티브 XvShm 디코더(`dh-h264dec`) 도입**: 2010년판 `gst-launch` / `ffdec_h264`를 대체하는 독립 i386 네이티브 디코더(Atom SSSE3+CMOV 최적화, SSE4/AVX 0개, SHM 누수 0개) 적용으로 **720p HD 선명도 유지** 및 실패 시 `gst-launch` 자동 폴백(일시 스트림 재시작 `rc=31` 오-블랙리스트 차단).
  * **동적 FPS 제한(`24 ↔ 20 ↔ 15 ↔ 12 FPS`) & Overlay2 깜빡임·먹통 방지 (`dh-h264dec.c`, `aahu.c`)**: 디코드 시간 EMA·Overlay2 혼잡도에 따라 FPS를 자동 조절하고 이른 프레임의 SHM 복사·출력을 생략해 Atom CPU/Xorg 부하를 절감. 모든 SHM 버퍼 완료 대기(`wait_overlay_idle`) + 비재귀 `Expose` + 세대-안전 `MediaAck` 백프레셔(`max_unacked=3`)로 4초 정지·`VideoFocus` 폭풍 차단.
  * **DIS 조그 클릭 시 라디오/재생 오작동 차단 & 후방카메라 최우선 안전 (`dh-ui.py`, `im-ui.py`)**: AA·iMirror 영상 표시 중 DIS 6키 `XGrabKey` 적용(키별 `BadAccess` 검증 + 모든 종료/후방카메라/3초 grace 경로에서 `XUngrabKeyboard` 즉시 해제), 모든 전체화면 창 `WM_CLASS` 매회 조회로 `AppCamera` 사각지대 제거.
  * **AA 안내음성 온디맨드 전환 & 내장 마이크 부팅 자동 프로브 (`aahu.c`, `aa-mix.py`, `aa-mic.sh`, `start-aa.sh`)**: `plughw:0,0` 유휴 2초 해제(순정 `AppNavi`/오디오 침묵 충돌 방지), `aa-mix.py` 반복 경보음 재어설션(0.35초) 및 에코 역전 수정, 부팅 1회 8경로 내장 마이크 자동 프로브(`IEC958 Capture Switch` 자동 원복·녹음 시 즉시 양보), 화면 전환·USB 드롭 시 실시간 ALSA 점유 진단 로그.
  * **동글 없는 아이폰 USB 화면 미러링 (`imirror v1.3`, 보기 전용)**: MFi 동글 없이 USB 직결 → 내장 usbmux v2 + lockdownd 페어링(차량별 RSA-2048 인증서 저장) → CoreMedia CMIO(Valeria) 720p H.264 미러링, 동적 USB 설정 전환·롤링 12초 마일스톤 타임아웃·상태바 X11 충돌 제거·후방카메라 즉시 양보.

* **실차 로그 7종 전면 개선 & 3중 AI(Carbon + Astra 6.3 xhigh + Opus 5.6 max) 전수검증 반영 (`v7.4`)**:
  * **HUD 톨게이트/`10원` 고정 버그 100% 해결 (`aa-hud.py`)**: `BIN/APPNAVI` 역어셈블로 확정된 `0x0123 Byte 3=0x40`(톨게이트 요금 화면 강제 트리거) 제거 → 순정 일반 TBT 포맷(`00 00 00 00 FF FF 0F <bar>`) 적용 + `hud.log` 256KB `EACCES` 0바이트 초기화 방지(32KB 꼬리 보존).
  * **안내음성 끊김·반복재생 해소 & AA 최우선 (`aahu.c`, `aa-voice.sh`, `aa-mix.py`)**: 매 문장 `aplay` 재실행 방식 → AA 세션 동안 `plughw:0,0`을 단일 파이프로 유지하는 **AA 우선 상시 PCM 스트리머** 도입(`FIONREAD ≤ 40ms` 배압 제어로 문장 끝 잘림·볼륨 반응 지연 제거, 부분 패킷 제로패딩 제거, `0x70` 믹스 OFF 세대 원자적 보호 + 30초 만료 해제).
  * **AA 독립 내비 볼륨 컨트롤 (`dh-ui.py`, `aahu.c`)**: AA 화면 우측 상단 플로팅 바 **`[ - | NAV 15 | + ]`** 추가(순정 앰프·AUX·BT·순정 내비 볼륨은 일체 건드리지 않고 실시간 16-bit SW 게인 `0~200%` + 우측 세로 주황 `NAVI` OSD 연동) + `src=2` 메인 볼륨 오표기 및 2-int `EventMessage` 버그 수정.
  * **프레임 B→A 자동 폴백 (`aahu.c`, `aa-video.sh`, `run-aahu.sh`)**: **Mode B**(`720p vaapidecode ! vaapidownload ! xvimagesink`) 우선 시도 → 실패·3초 스톨·15초 저프레임(`<23fps` 배압) 시 자동으로 **Mode A**(`800×480@30` + `xvimagesink force-aspect-ratio=false` EMGD HW 업스케일 + 터치 좌표 자동 스케일링) 즉시 재협상 및 `/rw_data/aahu/auto-480p` 영구 저장 + 후방카메라(`AppCamera`) 진입 시 MSVDX 디코더 즉시 해제.
  * **DIS 조그다이얼 & 핸들 음성버튼 연동 (`dh-ui.py`, `aahu.c`)**: 조그 좌·우(`r -1/+1`), 클릭(`DPAD_CENTER=23`), 뒤로가기(`BACK=4`), 홈(안전 탈출, 1.8초 배경 순정창 오작동 흡수), 핸들 음성버튼(`AppVR` 가로채기 → `KEYCODE_SEARCH=84` + `AppVR` 자동 종료 시 AA 유지).
  * **내장 마이크 폴백 & 영구 진단 (`aa-mic.sh`, `aahu.c`, `AppUpgrade`)**: `plughw:0,0` 실패 시 `plughw:1,0`(`ml7213i2s`) 자동 폴백, `/rw_data/aahu/mic-diag.log` 영구 기록, 부팅 시 `amixer -c 0/-c 1` 전체 덤프, `HOME` 자동 재진입 함정 제거, 부팅 직후 `LgeDBus_AskLcdSetInfoValue` 동기 조회로 야간모드 즉시 반영, 주행 중 `/navi` 강제 RW 리마운트 차단(순정 지도 SD 보호) + `AppUpgrade` 후방카메라 배너 양보.

* **실차 로그 포렌식 반영 (`v7.3`)**: TMAP 도로명 교대 송신 시 HUD 잔여거리 막대 100% 리셋 완전 수정(실차 102개 샘플 리플레이 0건 검증) + 밀린 거리 최신 1건 병합 + 정차 중 순정 해제 개선, 순정 내비(`0x70`) ↔ AA 믹스 충돌 차단 + 안내 시작 `250ms` 무음 선행(Micom 221ms ON 지연 흡수 → 첫 음절 잘림 제거), `AppUpgrade` SD 읽기 오류 시 허위 초록 성공 배너 차단, `start-aa.sh` MMC/FAT/IO 커널 오류 분리 보존 및 비필터 상위 CPU(`Xorg` 등) 진단 추가.

* **설치·안전성**: 순정 서명 펌웨어 무변조 설치, 원클릭 SD 패처(`DH-Patcher.cmd`)·순정 복원·MD5 자동 검증, 설치 완료 4초 초록 배너, 부팅 시 SD 자동 동기화, `DH-Patcher.cmd [3]` 원클릭 로그 수집기(시리얼 자동 마스킹) 추가.
* **연결 안정화**: Linux 2.6.37 USB 단일 URB(`16KB`) 패치로 반복 끊김(`-121`/`-99`) 해결, 삼성 폰 40초 워치독 자동 해제, 실경과시간 `11초` USB 디바운스, CarPlay 깨진 비디오 싱크 자동 복구(`C_FRAME`).
* **화면·FPS·터치 최적화**: Intel EMGD 상단 핑크 깨짐 해소(`xvimagesink sync=false qos=false`), AA 720p `30 FPS`·`max_unacked=3`·H.264 AUD 즉시 플러시·`ffdec_h264 max-threads=2` 자동 감지·5초 주기 실측 FPS 계측 로그, CarPlay `30 FPS` 상향, 8ms 드래그 코얼레싱 + **2핑거 핀치 줌(멀티터치)** + 듀얼 디스플레이 앞좌석 터치 보정.
* **순정 HUD 실시간 연동**: 제네시스 DH `0x0115`/`0x0123`/`0x049B` 규격 역분석 완료 — 좌·우회전/유턴/회전교차로(`30~46`)/진출입 화살표, 잔여거리·카운트다운 막대, 도로명 표시, 순정 내비 자동 양보 및 180초 신호대기 깜빡임 억제 *(ADAS/SCC CAN 송신 전면 차단)*.
* **차량 통합 UX**: 후방카메라(`AppCamera`) 최우선 전환 및 후진 종료 `0.6초` 후 자동 복귀, AA 메인화면 자동 복귀(`[HOME]`/`[MEDIA]`/`[SETUP]` 정상 동작), 헤드라이트/터널 연동 **자동 주·야간 다크모드**, 우측 세로 대형 볼륨 OSD(`VOL`/`NAVI`/`MUTED`) + 워처 자동 복구.
* **내비 안내음성 & 마이크**: `aa-mix.py` 사전 예열(첫 음절 잘림 제거) + 비동기 드레인·150ms 테일 홀드(음성 종료 시 영상 2초 멈춤 제거) + 내비 음성 알림음 선점, Gemini/Siri 온디맨드 마이크(`32ms` 저지연 청크 + 부팅 1회 `amixer` 캐시).
* **다중 AI 교차검증**: Gemini Carbon · Codex (`gpt-6.3-astra xhigh`) · Claude (`opus-5-6`, `fable-5-2`) 반복 전수검사 및 결함·보안 수정 완료.

</details>

<details>
<summary>📋 실차 로그 수집 오류 및 v7.4 개선 상세 내역 (초기 7가지 확인사항)</summary>

> ℹ️ 아래 표는 초기 `v7.4` 실차 로그 개선 기록입니다. 이후 `v7.5~v7.10`에서 영상은 네이티브 `dh-h264dec` 720p 디코더로, 볼륨은 순정 내비 음량 연동(화면 볼륨 바 기본 숨김)으로, 오디오는 `AAHU_NAVI_MUTE`/`DHCP_NAVI_MUTE` 가드로 한 단계 더 고도화되었습니다.

| # | 실차 증상 / 확인 항목 | 로그·바이너리 확정 원인 | `v7.4` 개선 내용 | 상태 |
|---|---|---|---|---|
| **1** | **HUD 톨게이트·`10원` 화면 고정** | `BIN/APPNAVI` 역어셈블 확정: `aa-hud.py`가 `0x0123 Byte 3=0x40`(톨게이트 요금 모드 ON) + `meters//10`(`14m → 10원`)을 매번 송신. `hud.log` 256KB 초과 시 `EACCES`로 0바이트 초기화됨. | `0x0123`을 순정 일반 TBT 포맷 **`00 00 00 00 FF FF 0F <bar>`** 으로 수정(114개 프레임 테스트 통과). `hud.log` 32KB 꼬리 보존 + 루트 로테이션 추가. | **해결 완료** |
| **2** | **안내 음성 끊김·반복 재생 / AA 음성 최우선** | 매 문장마다 `aplay`를 재실행해 `plughw:0,0` 단일 재생 채널에서 순정 `AppNavi`와 충돌(`-EBUSY`·DMA 반복) 및 문장 끝 잘림 발생. | **AA 우선 상시 PCM 스트리머** 도입(AA 세션 동안 `plughw:0,0` 단일 파이프 유지, 유휴 시 0dB 무음). `FIONREAD ≤ 40ms` 배압 제어 + 부분 패킷 제로패딩 제거 + 파이프 배수 후 440ms 테일 홀드 + `mix_set_off_if_gen` 원자적 보호. | **해결 완료** |
| **3** | **내비 볼륨 조절 불가 (노브·핸들이 앰프만 조작)** | 물리 노브·핸들 볼륨은 `src=2`(메인 앰프/AUX/BT)만 제어. `mix=1`일 때 `src=2`를 `NAVI`로 오표기하고 `EventMessage` 2-int 오파싱 발생. | AA 화면 우측 상단에 독립 플로팅 바 **`[ - \| NAV 15 \| + ]`** 추가(순정 앰프·AUX·BT·순정 내비 볼륨 일체 무변경, 실시간 16-bit SW PCM 게인 `0~200%` + 우측 세로 주황 `NAVI` OSD 연동). `src=2 → VOL` 고정 및 3-int 가드 수정. | **해결 완료** |
| **4** | **프레임 저하 (`14~20 FPS`) / B→A 자동 폴백** | Atom 단일 코어 `720p` SW 디코딩 병목 + USB RX 스레드 내 동기 파이프 쓰기 블로킹. | 비동기 비디오 쓰기 스레드(`VWR_SLOTS=3`) 분리. **Mode B**(`720p vaapidecode ! vaapidownload ! xvimagesink`) 우선 시도 → `<5초` 크래시·3초 스톨·15초 `<23fps` 배압 시 즉시 1회 재협상으로 **Mode A**(`800×480@30` + `force-aspect-ratio=false` EMGD HW 업스케일 + 터치 좌표 자동 스케일링) 전환 및 `/rw_data/aahu/auto-480p` 영구 저장. 후방카메라 진입 시 MSVDX 즉시 해제. | **해결 완료** |
| **5** | **DIS 조그다이얼 & 하드키 미연동** | 실차 `keyobs` 수집 확정: `event2 code=1 val=±1`(좌/우), `event1 code=82`(클릭), `36`(뒤로), `37`(홈). 클릭 시 1.1초 뒤 배경 순정창 오작동 확인. | 조그 좌/우(`r -1/+1`), 클릭(`DPAD_CENTER=23`), 뒤로(`BACK=4`), 홈(안전 탈출) 연동. `event1`/`event2` 비독점 안전 가드 + 클릭/뒤로 후 1.8초 배경 순정창 전환 흡수 + 키 릴리즈(`UP`) 보장. | **해결 완료** |
| **6** | **내장 마이크 미동작 & 핸들 음성버튼 순정 `AppVR` 열림** | 핸들 음성버튼이 순정 `AppVR`을 실행해 AA를 이탈시킴. 마이크 실패 원인이 `/tmp`에만 남아 재부팅 시 유실됨. | AA 활성 중 `AppVR`/`AppVoice` 가로채기 → `KEYCODE_SEARCH(84)`(Gemini) 전송 + 5~10초 뒤 `AppVR` 자동 종료 시 AA 유지. `plughw:0,0` 즉시 실패 시 `plughw:1,0`(`ml7213i2s`) 자동 폴백 + `/rw_data/aahu/mic-diag.log` 영구 기록 + 부팅 시 `amixer -c 0/-c 1` 덤프. | **1차 적용 (실차 로그 최종 확인)** |
| **7** | **홈 탈출 함정 / 야간모드 미반영 / 연결 지연 / SD 안전성** | `AppHomeMenu` 진입 시 자동 AA 재진입 함정; `LgeDBus_AskLcdSetInfoValue` 응답 폐기; AOA 1초 폴링·매번 `gst-inspect`; `/navi` 읽기전용 시 `op-latest.log` SD 미복사. | `AppHomeMenu` 자동 재진입 제거; `AskLcdSetInfoValue` 동기 조회로 부팅 즉시 주·야간 반영; 250ms 고속 AOA 폴링 + GStreamer 캐시 사전 워밍 + 대기 `25초`/펄스 `5.5초`; 주행 중 `/navi` 강제 RW 리마운트 차단(순정 지도 보호) 및 `AppUpgrade` 정차 시 `op-latest.log`·`mic-diag.log`·`/tmp/aa-*` 일괄 SD 복사. | **해결 완료** |

</details>

<details>
<summary>🙏 참고 및 감사의 글 (Acknowledgements)</summary>

본 프로젝트의 **`R1.1.0`** 고도화(HUD 목적지·남은 거리/시간·300m 정밀 게이지, 계기판 iPod 미디어 표시 및 비례폭 마키 스크롤, 순정 경로탐색 `0x09` 일시정지·`status 0` 400ms 디바운스, 그리고 2014 DH 순정 `MixVideoDecoderH264 ! MixVideoSink` 하드웨어 가속 활용 단서)는 **2018년식 제네시스 G80 순정 GCS를 2014~2015 DH에 이식해 실차 검증 결과를 오픈소스로 공개해 주신 [`emrdole-kr/genesis-dh-g80-gcs-aa`](https://github.com/emrdole-kr/genesis-dh-g80-gcs-aa) (MIT License)** 프로젝트의 연구 성과와 실차 프로토콜 분석을 깊이 참고하여 우리 순정 비침습(`aahu` + `dhcp` + `aa-hud.py`) 아키텍처에 맞게 독자 재구현했습니다.

귀중한 실차 분석과 프로토콜 지식을 커뮤니티에 아낌없이 공유해 주신 **`emrdole-kr`** 님께 진심으로 감사드립니다.

</details>

<details>
<summary>🔧 개발자·기술 정보</summary>

* **대상 기종**: 2015 한국형 제네시스 DH 9.2" DIS 2세대 (Intel Atom i686, MeeGo 1.2, Linux 2.6.37, Python 2.6, glibc 2.15, `DH.KOR.SOP.10.065`)
* **최신 버전**: `aahu 2026-12-29 R1.1.2 (v8.4)` / `dhcp 2026-12-25 R1.1.1 (v8.3)` / `imirror 2026-12-23 v1.5`
* **주요 기능**: 최신 FFmpeg 4.4.9 SSSE3 네이티브 XvShm 디코더(`dh-h264dec`, **720p HD 무드롭 — 실차 AA 20~30 FPS · CarPlay 19.3~20.0 FPS 0 drops**), **무-시그널 `AppNavi` 스레드별 `nice +10` CPU 양보**(스마트 크루즈 1Hz 도로정보 유지 + `AppNavi` 크래시/중복 실행 원천 차단), CarPlay **연결 시 0.3초 자동 전환** · **VideoFocus(`501`/`12`) 즉시 복귀** · **AA 동일 화면 우선순위** · **HUD TBT 연동(`DHCP_DASHINFO=7`, 2023+ 동글 펌웨어)** · **아이폰 자체 마이크(`DHCP_MIC_OWNER=phone`)**, **AA·CarPlay 화면 중 순정 내비 음성 차단(`AAHU_NAVI_MUTE` / `DHCP_NAVI_MUTE`) & HUD 순정 제한속도(`0x01E5`) 숨김**, `MediaAck` 백프레셔, **DIS 조그다이얼 & 핸들 음성버튼**, **순정 내비 음량으로 안내음 조절(화면 볼륨 바 기본 숨김) + ALSA Line-Out 자동 언뮤트**, **CarPlay AUX 동시 출력(`0x70` 믹스) 및 BT 직결 무-메아리·HFP 분리**, 순정 HUD TBT 연동(ADAS/SCC CAN 송신 전면 차단), 무-끊김 AA·CarPlay 안내음성 스트리머, 차량 I2S 마이크 클럭(`libDHAVN_gpioCtl` `0x741b`/`0x741c`) 안전 제어 및 순정 `card 1` 점유 보호, 헤드라이트 동기 자동 주·야간 다크모드, 우측 세로 볼륨 OSD, 16KB 단일 URB USB 안정화.
* **수동 복사 설치**: SD카드 루트의 기존 `AppUpgrade`를 `AppUpgrade.stock.bak`으로 이름 변경 후 `sd_patch/payload/`의 `AppUpgrade`, `AA_INSTALL`, `CP_INSTALL`, `IM_INSTALL` 항목 복사.
* **폴더 구성**: `androidauto/`(AA·`dh-h264dec` C 소스·LGPL 고지·빌드), `carplay/`(CarPlay C 소스·빌드), `imirror/`(아이폰 USB 미러링 C 소스·테스트), `sd_patch/`(SD 자동 패처·로그 수집기·페이로드·설치설명서·기술기록·진단도구).

</details>

<details>
<summary>⚠️ 면책 · 라이선스</summary>

* 본 프로젝트는 **현대자동차(주)·제네시스·LG전자·Google·Apple·CarLinkit과 어떠한 공식 제휴·승인·보증 관계도 없습니다.**
* 제작자 및 기여자는 본 소프트웨어의 동작·안정성·특정 목적 적합성에 대해 어떠한 명시적·묵시적 보증도 하지 않습니다. (`MIT License`, "AS IS")
* **본 파일을 다운로드하거나 설치하는 것은 위 면책 조항 전체에 동의한 것으로 간주됩니다.** 동의하지 않으시면 다운로드 및 설치를 중단해 주세요.
* **라이선스**: 이 저장소의 [LICENSE](LICENSE)는 **MIT License**입니다. `androidauto/`의 네이티브 디코더(`dh-h264dec`, FFmpeg 기반) 관련 LGPL 고지는 [FFMPEG-LGPL-NOTICE.txt](androidauto/src/FFMPEG-LGPL-NOTICE.txt)를 참고하세요.

</details>
