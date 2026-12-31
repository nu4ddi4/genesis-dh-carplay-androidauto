제네시스 DH 9.2" 무선 CarPlay + 유선 Android Auto SD카드 자동 패처 (최종 검증판)
=================================================================================

[필수] 안전한 보관 위치
- 이 sd_patch 폴더를 반드시 Downloads\NaU\ 바깥(예: 내 문서\DH_CarPlay_Patch 또는 바탕화면)
  으로 복사해 보관하세요.
- 현대/제네시스 내비게이션 업데이터(NaU)가 다음 업데이트를 받을 때 Downloads\NaU\ 내부를
  비우거나 덮어쓸 수 있습니다.
- sd_patch 폴더 하나만 있으면 WSL·Python 없이 일반 Windows PC에서 바로 실행됩니다.

---------------------------------------------------------------------------------
[1] 다음 내비게이션 업데이트 시 패치 절차
---------------------------------------------------------------------------------
1) 평소처럼 공식 내비게이션 업데이터(NaU)로 SD카드에 최신 지도/펌웨어를 받습니다.
   (펌웨어 변경이 포함된 업데이트라면, 먼저 순정 SD카드 상태로 차량 업데이트를 1회 완료하세요.)
2) SD카드를 PC에 꽂고 DH-Patcher.cmd 를 더블클릭합니다.
3) 자동 감지된 내비 SD카드(예: E:\)를 확인하고 [1] 패치 적용을 선택합니다.
   - MBR 파티션(Offset > 0, MbrType 11/12) 및 여유 공간을 자동 검사합니다.
   - 새 업데이트의 순정 AppUpgrade(ELF)는 AppUpgrade.stock.bak 으로 자동 백업됩니다.
   - AppUpgrade, CP_INSTALL, AA_INSTALL, IM_INSTALL 복사 후 전체 MD5를 자동 검증합니다.
   - AA_INSTALL\aahu.conf, CP_INSTALL\dhcp.conf, disable-*, enable-*, show-volpill 등 payload에 없는
     업데이트 시 배포 파일만 갱신하고 사용자 설정 파일은 SD에 그대로 보존합니다.
   - 기존 AppUpgrade가 패치 스크립트인데 AppUpgrade.stock.bak(순정 ELF)이 없으면 복원 불가 상태를
     막기 위해 패치 적용을 중단합니다.
   ※ 만약 "Superfloppy (Offset=0)" 또는 "MbrType/GPT 오류" 경고가 뜨면:
      차량이 SD카드 자체를 마운트하지 못합니다.
      정상 SD카드(또는 PC 다운로드 폴더)와 함께 legacy\Compare-Fix-SD.cmd 를 실행해
      정식 MBR + Partition 1 (Offset 4MB) + FAT32(16KB 클러스터)로 재구성하세요.
4) Windows 작업 표시줄에서 '하드웨어 안전하게 제거' 후 SD카드를 분리합니다.
5) 차량 내비 슬롯 삽입 -> 홈 > 설정 > 시스템 정보 > 업데이트 (1회 실행) -> 재시동.

---------------------------------------------------------------------------------
[2] 차량 내 사용 방법
---------------------------------------------------------------------------------
- 전환 버튼: 폰(Android Auto) 또는 CarLinkit 동글(CarPlay)이 연결되면
  상단 상태바 왼쪽(순정 홈 버튼 오른쪽 옆)에 은색 AA 아이콘(대체 표시 Android Auto) 또는 CarPlay 아이콘 버튼이
  나타납니다 (동글 없는 아이폰 USB 직결 시에는 미러링 아이콘 버튼도 함께 사용 가능).
  * 홈/내비/통화/문자/미디어 화면에서 AA 아이콘을 한 번 누르면 복귀합니다. 후방카메라와 대기 화면에서는 숨깁니다.
  * 핸들 VR은 AA 복귀, DIS BACK 0.65초 길게 누르기는 Gemini 호출입니다.
  * SD AA_INSTALL 안에 disable-return-bar 또는 disable-vr-return 빈 파일을 두면 각 복귀 기능이 꺼집니다.
  * R1.1.7-car-test.6에서 AA 상세 진단이 필요하면 SD AA_INSTALL 안에 enable-debug-log 빈 파일을 두고 AA를 재시작하세요. 진단 후 파일을 지우고 재시작하세요.
  * 기존처럼 미디어 -> 블루투스 오디오 / 자연의 소리 진입도 함께 동작합니다.
- 순정 화면 복귀:
  * 콘솔 물리 버튼(HOME, NAVI, RADIO, MAP 등) 누르기
  * 후진 기어(AppCamera 후방카메라) 진입 시 최우선으로 자동 양보
  * AA / CarPlay 화면 내 '나가기(차량 아이콘)' 터치
- Android Auto (유선, 동글 미사용):
  * CarLinkit 동글을 빼고 안드로이드 폰을 콘솔 USB에 직접 연결
  * 폰 Android Auto 앱 -> 설정 -> 맨 아래 '버전' 10회 탭 -> 개발자 설정 -> '알 수 없는 출처' 체크
  * 음악 소리는 차량 순정 블루투스로 연결 (안내 음성은 AA 경유)
- CarPlay (무선, CarLinkit CPC200-CCPA 동글 전용):
  * 콘솔 USB에 CarLinkit 동글 연결 -> iPhone 설정 > 일반 > CarPlay 페어링
  * 주의: 안드로이드 폰은 CarLinkit 동글 블루투스에 페어링하지 마세요 (카링킷은 카플레이 전용).
  * 동글 탈착 시 약 12초 내 자동 전환되어 재시동 없이 AA <-> CarPlay 전환 가능.

---------------------------------------------------------------------------------
[3] 진단 로그 / 끄기 / 순정 복원
---------------------------------------------------------------------------------
- 차량 진단 로그(SD카드 루트 자동 생성 — 공개 전 내용 확인 주의: 목적지·도로명·곡명·myip.sh 내용 등 포함):
  * cp-appupgrade.log : 설치 성공/실패 기록 ("install.sh OK" 확인)
  * dh-hwinfo.log     : 실차 커널·터치스크린(event0)·사운드·GStreamer 목록
  * diag-logs.txt     : 업데이트 재실행 시 설치 전 AA·HUD·UI 등 파일별 최근 160줄을 누적합니다. 이전 파일은 diag-logs.txt.old입니다.
  * DH_LOGS\op-latest.log : AA·HUD 각 150줄, 마이크 진단 80줄, 마이크·안내음 오류 각 40줄과 직전 안내음 오류 묶음 최대 40줄
  * DH_LOGS\dh-recover.log 및 *.pre-recover : 복구 시 기록과 복구 전 보존본입니다. 복구 전용 SD에는 일반 실행 로그가 없을 수 있습니다.
- Windows 점검 도구는 이 폴더의 CMD와 PS1 파일을 함께 두고 사용하세요. 차량에 별도 분석 프로그램을 설치하지 않습니다.
  * DH-Patcher.cmd [3] : SD 수집 후 PC에서 자동 분석합니다. 결과는 ZIP의 diagnostics.txt에 저장합니다.
  * legacy\Check-Logs.cmd : 기존 DH 로그 ZIP을 끌어 놓거나 더블클릭 후 선택합니다. 원본 변경 없이 창에서 결과를 확인합니다.
    로그에 근거가 있으면 B1(디코더 복구 grace/긴급 IDR 펄스), B2(네이티브 TTL 재시도·legacy 폴백), B4(OEM 음성 양보·가드 TTL), B5(AAHU_MIX_TAIL_MS·믹스 on/off 구간)도 함께 판정합니다.
  * WARN은 오류·불완전한 기록, SEEN은 동작이 기록된 경우, UNKNOWN은 근거 부족입니다. 실제 HUD 표시나 스피커 음질을 보증하지 않습니다.
  * 점검 대상은 파일당 최대 8MB입니다. 크기 초과 파일은 UNKNOWN으로 표시합니다.
- Windows DH-Patcher.cmd [3] 실행 후 ZIP의 coverage.txt에서 파일별 수집 상태와 각 파일 마지막 스냅샷의 AA 관련 항목을 확인하세요.
  OK는 파일 복사 성공입니다. MISSING, EMPTY, ERROR는 각각 파일 없음, 빈 파일, 읽기·저장 오류입니다. 선택 항목은 없을 수 있습니다.
  SD 파일 수정 시각은 실제 운행 시각과 다를 수 있습니다. 이전 파일과 복구 전 보존본은 중복될 수 있으니 스냅샷 시각을 확인하세요.
  로그는 최근 일부만 담습니다. 원본 SD와 ZIP에 개인 정보가 남을 수 있으니 공유 전에 확인하세요.
- 개별 임시 비활성화: SD카드의 CP_INSTALL\disable 또는 AA_INSTALL\disable 빈 파일 생성
- 완전 순정 복원 (SD + 차량 내부): DH-Patcher.cmd -> [4] 완전 순정 복원 -> 차량에서 [홈 > 설정 > 시스템 정보 > 업데이트] 1회
  * [4]는 recover\AppUpgrade 를 SD 루트에 배치하고 패치 폴더/로그를 SD에서 정리합니다. (DH_LOGS\, AppUpgrade.stock.bak 보존)
  * 복원 파일이 없으면 런처가 중단됩니다. 전체 ZIP을 다시 풀어 주세요.

  * 차량 업데이트 후 초록 "DH FACTORY STOCK RESTORED OK!" 배너면 완료. 차량 내부 또는 SD 정리 실패 시 빨간 "STOCK RESTORE PARTIAL" 배너가 뜹니다.
- 차량 내부만 제거(참고): 엔지니어링 콘솔에서 sh /rw_data/dhcp/uninstall.sh / sh /rw_data/aahu/uninstall.sh
- 부팅 직후 자동 로그 복사: 기본 꺼짐(주행 중 SD RW 방지). 필요할 때만 AA_INSTALL\boot-log-copy 빈 파일
  (또는 차량 /rw_data/aahu/boot-log-copy)을 두세요. 평소에는 정차 후 차량 [업데이트]가 로그를 SD로 복사합니다.

[CLI 직접 실행 예시]
  legacy\Patch-SD.cmd -Target E -Action apply
  legacy\Patch-SD.cmd -Target E -Action verify
  legacy\Patch-SD.cmd -Target E -Action restore
  legacy\Compare-Fix-SD.cmd -Good F -Target E -Action compare
  legacy\Compare-Fix-SD.cmd -Good F -Target E -Action rebuild
