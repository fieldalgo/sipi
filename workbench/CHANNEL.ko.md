# 손실·채널 모듈

[English](CHANNEL.md)

앱 껍데기의 탭 2(`#/channel`)는 엔진이 계산하거나 읽은 네트워크를 보여 준다. 모든 수는
엔진에서 오며, 페이지는 돌려받은 배열을 그리기만 한다.

- **Model line from the current design**은 현재 설계의 단면(엔진이 확정한 단면이므로 자동
  상자는 설계 버전을 따름)으로 `sipi.transmission-line/8` 문서를 만든다. 주파수 격자는 2–201점
  또는 연 네트워크의 정확한 격자, 길이, 기준 임피던스, 표면 금속 하나(전도율, 매끈함 또는
  Hammerstad 거칠기, 접지 두께)를 쓴다. 주파수마다 미터당 R, L, G, C와 선로 S-파라미터를
  보여 준다. 단면 모델은 준 TEM이므로 가장 높은 주파수에서 유효성을 따로 확인한다.
- **Touchstone file**은 엔진의 엄격한 파서로 `.sNp` 파일을 읽는다. 포트 수는 파일 이름에서,
  포트 이름은 파일의 순서대로 입력한다. 이름을 붙여도 지그 배선이 바뀌지 않는다. 보간이나
  재정규화는 하지 않는다.
- **보기**: 고른 항목의 |S|(dB)와 위상. 포트 네 개를 near +, near −, far +, far − 순서로
  명시하고 기준이 같으면 엔진의 혼합 모드 S(`d_near`, `d_far`, `c_near`, `c_far`)와 near +
  포트 기준 NEXT/FEXT. **Change reference**는 요청할 때만 재정규화한다. −300 dB 아래는 그
  하한에 그리며, 내보내는 S는 자르지 않는다.
- **Export .sNp**는 보이는 단일 종단 네트워크(요청한 기준 변경 후)의 엔진 Touchstone 2.0
  텍스트를 쓴다.
- **Cascade**는 명시한 포트 쌍으로 네트워크를 차례로 이어 `sipi.network-assembly/2` 문서를
  만든다. 주파수가 정확히 같아야 하고 이은 포트의 기준도 같아야 하며, 아니면 엔진이 거부한다.
  남는 포트에는 명시적인 고유 이름을 붙인다.

없는 것: 군지연(엔진에 군지연 함수가 없고, 페이지에서 위상을 미분하면 새 수치 양이 됨),
측정-모델 비교 저장(엔진 비교 문서와 함께 예정), 채널 네트워크의 프로젝트 저장.

어댑터 동작 `network-view`는 Touchstone 소스나 엔진이 돌려준 네트워크의 표시 배열을 돌려준다.
`node --test workbench/tests/channel.test.mjs`,
`node workbench/tests/channel-browser.mjs STAGED_DIR`,
`python -m pytest -q workbench/tests/test_network_view.py`로 확인한다.
