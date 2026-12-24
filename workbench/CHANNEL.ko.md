# 손실·채널 모듈

[English](CHANNEL.md)

앱 껍데기의 탭 2(`#/channel`)는 엔진이 계산하거나 읽은 네트워크를 보여 준다. 모든 수는
엔진에서 오며, 페이지는 돌려받은 배열을 그리기만 한다.

- **Model line from the current design**은 현재 설계의 단면(엔진이 확정한 단면이므로 자동
  상자는 설계 버전을 따름)으로 `sipi.transmission-line/8` 문서를 만든다. 주파수 격자는 2–201점
  또는 연 네트워크의 정확한 격자, 길이, 기준 임피던스, 표면 금속 하나(전도도, 매끈함 또는
  Hammerstad 거칠기, 접지 두께)를 쓴다. 주파수마다 미터당 R, L, G, C와 선로 S-파라미터를
  보여 준다. 단면 모델은 준 TEM이므로 가장 높은 주파수에서 유효성을 따로 확인한다. 기판 높이보다
  훨씬 넓은 선로는 빠른 손실 경로를 쓸 수 없다([넓은 선로](COST.ko.md#넓은-선로)): 엔진의 거절을
  원문으로 보이고 안내 한 줄을 붙인다.
- **Layer materials**(선로 모델 양식 아래)는 현재 설계의 층과 국소 영역을 엔진이 붙인 이름대로
  보여 준다. `sipi.dielectric` 재료를 고르지 않은 층은 단면 값(일정한 εr과 tan δ)을 쓴다. 고를
  수 있는 재료는 일정한 tan δ, 광대역(Djordjevic–Sarkar), 다항 Debye, 보간 표이며 양식에서
  고친다. 저장된 주축(`/2`)·텐서(`/3`) 모델은 연 그대로 유지한다. **Open material…**과
  **Save material…**은 재료 파일 하나(`<층>.sipi-dielectric.json`)를 엔진의 정규 형식으로 읽고
  쓴다. 양식이 12자리로 보여 주는 연 수치는 바뀌지 않고 저장된다. **Show values**는 격자 양 끝의
  엔진 εr과 tan δ를 보여 준다. 고른 재료는 선로 문서의 `materials`가 되고, 선로 이름에 적히며,
  TDR·아이·비교는 전처럼 그 선로를 쓴다. 목록을 한 번도 열지 않은 양식은 전처럼
  `materials: {}`를 만든다. 엔진은 표의 주파수 밖에서 계산되는 표와 그 밖의 잘못된 재료를 거부한다.
- **Touchstone file**은 엔진의 엄격한 파서로 `.sNp` 파일을 읽는다. 포트 수는 파일 이름에서,
  포트 이름은 파일의 순서대로 입력한다. 이름을 붙여도 지그 배선이 바뀌지 않는다. 보간이나
  재정규화는 하지 않는다.
- **보기**: 고른 항목의 |S|(dB)와 위상. 포트 네 개를 near +, near −, far +, far − 순서로
  명시하고 기준이 같으면 엔진의 혼합 모드 S(`d_near`, `d_far`, `c_near`, `c_far`)와 near +
  포트 기준 NEXT/FEXT. **Change reference**는 요청할 때만 재정규화한다. −300 dB 아래는 그
  하한에 그리며, 내보내는 S는 자르지 않는다.
- **Export .sNp**는 보이는 단일 종단 네트워크(요청한 기준 변경 후)의 엔진 Touchstone 2.0
  텍스트를 쓴다. 제안 파일 이름은 네트워크 이름에 내보내는 포트 수의 확장자를 한 번 붙인
  것이다. `원본.s2p`와 `측정.s2p`는 이름이 그대로이고 `coupon.S4P`는 `coupon.s4p`가 된다.
  모든 문자 체계의 글자와 숫자는 남고, 경로 구분자와 제어 문자를 포함한 다른 문자는 `_`가
  되며, 글자나 숫자가 없는 이름은 `network`가 된다. 실제 저장 경로는 브라우저가 바꿀 수 있다.
- **Cascade**는 명시한 포트 쌍으로 네트워크를 차례로 이어 `sipi.network-assembly/2` 문서를
  만든다. 주파수가 정확히 같아야 하고 이은 포트의 기준도 같아야 하며, 아니면 엔진이 거부한다.
  남는 포트에는 명시적인 고유 이름을 붙인다.

- **군지연**: 고른 항목(단일 종단 또는 혼합 모드)의 군지연은 엔진의 `sipi.group_delay`다.
  저장된 표본에서 2차 차분으로 τg = −dφ/dω를 구하며 평활화나 보간은 하지 않는다. |S|가
  입력한 하한(기본 0: 정확한 0만) 이하인 표본은 정의되지 않아 그리지 않는다. 표본 사이 위상
  변화는 π보다 작아야 한다.
- **측정 대 모델**은 연 Touchstone 파일(측정; 이름, 선택적 장비·날짜·메모, 텍스트의 SHA-256)과
  이 모듈의 아무 네트워크(모델 선로, Touchstone 파일, 캐스케이드)로 `sipi.network-comparison/1`
  문서를 만든다. 모든 포트를 명시적으로 짝짓고, 기준 임피던스는 같아야 하거나 요청하면 양쪽을
  함께 바꾼다. 포트별 지연은 포트 연장처럼 제거할 수 있다. 주파수 격자(모델 또는 측정 표본),
  보간(없음 또는 데이터 범위 안 선형), 데이터가 없는 격자점 처리(거부 또는 제외)를 명시하며
  외삽은 하지 않는다. 비교 항목(크기 dB, 위상, 복소 |ΔS|, 자체 하한이 있는 군지연)에는
  |모델 − 측정| 한계를 둘 수 있고, 이름 붙인 대역마다 최대·RMS 요약이 나온다. 결과에는 표,
  대역 요약, 측정/모델 값과 차이 그래프, 엔진의 수동성·상반성 원시 진단(허용 기준 없음)이
  나온다. **Compare**는 `sipi run`과 같은 방식으로 문서를 실행하며, **Export result**는
  `sipi.execution-receipt/1` 영수증을, **Save comparison**은 문서를 쓴다. 영수증의 request 부분은 같은 파일로 `sipi run`이 만드는 것과 바이트 단위로 같다. 같은 플랫폼에서는
  결과도 바이트 단위로 같고, 이 브라우저(WebAssembly)와 네이티브 `sipi run` 사이에서는 수치가 상대 약
  1e-11 수준에서 일치한다(수치 라이브러리의 마지막 자리 차이, 실측 최대 1.4e-11). 그래서 두 파일은 그
  자리에서 다를 수 있다. **Open comparison
  or result…**는 둘 다 다시 연다. 영수증은 다시 실행하지 않고 자기 입력과 대조하며, 고친
  영수증은 그렇다고 알린다. 입력이 바뀌면 결과는 최신이 아님으로 표시된다.
  비교가 도는 동안 입력을 바꾸면 도착한 결과도 처음부터 최신이 아님으로 표시된다.

비교는 맞춤(fitting), 지그 디임베딩, 측정 불확도 추정, 수동성 판정을 하지 않는다(엔진 비교
문서 참조). 256 KiB보다 큰 비교(큰 측정 파일)는 8 MiB 입력 한계를 기록하므로
`sipi run FILE --max-input-bytes 8388608 --output result.json`으로 실행한다. 비교 아래의
[TDR과 TDT](TDR.ko.md) 패널은 이 네트워크로 `sipi.tdr/1`을 실행한다. 없는 것: 채널
네트워크의 프로젝트 저장.

어댑터 동작: `network-view`(표시 배열), `network-group-delay`(고른 항목의 엔진 군지연),
`comparison-document`(정규 문서 텍스트), `comparison-run`(`sipi run` 영수증),
`comparison-open`(문서 또는 영수증), 재료용 `material-names`(설계의 층 재료),
`material-document`(정규 문서와 텍스트, 선택한 주파수의 값), `material-open`(저장된 재료 파일을
엄격하게 확인). `node --test workbench/tests/channel.test.mjs
workbench/tests/network-comparison.test.mjs workbench/tests/materials.test.mjs`, `node workbench/tests/channel-browser.mjs STAGED_DIR`,
`node workbench/tests/network-comparison-browser.mjs STAGED_DIR`(약 1분),
`python -m pytest -q workbench/tests/test_network_view.py
workbench/tests/test_network_comparison_adapter.py workbench/tests/test_material_adapter.py`(전계 풀이 없음, 약 4 s)로 확인한다.
