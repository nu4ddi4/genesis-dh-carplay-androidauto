Genesis DH CarPlay + Android Auto  R1.1.7-car-test.7

순정 화면에서 은색 AA 아이콘(대체 표시 Android Auto)을 누르면 AA로 복귀합니다.

ZIP 전체를 새 폴더에 풀고 루트의 DH-Patcher.cmd를 실행하세요.
[1] 패치 적용   [2] 상태·무결성 점검   [3] 로그 수집 + 즉시 판정   [4] 완전 순정 복원
SD를 먼저 백업하세요. [1]과 [4]는 SD 준비 후 차량에서 [업데이트]를 한 번 실행해야 합니다.
CAR LOGS SAVED는 로그 저장만 완료된 상태입니다. 최종 설치 또는 복원 결과를 기다리세요.
상세 절차는 sd_patch/설치설명서.html에 있습니다.

시작할 때 공개 GitHub Releases 목록을 한 번 확인합니다. 새 버전은 [9]로 직접 확인하세요.
확인을 끄려면 루트에 no-update-check 빈 파일을 만들거나 -NoUpdateCheck 옵션 또는 DH_NO_UPDATE_CHECK=1을 사용하세요.
오프라인 사용에는 전체 ZIP만 있으면 됩니다. 별도 DH-Patcher-Online.cmd는 프리릴리즈를 포함한 최신 공개 ZIP을 받아
SHA256SUMS.txt와 대조한 뒤 실행합니다. 같은 계정의 ZIP과 체크섬이 동시에 변조되면 검출하지 못합니다.
