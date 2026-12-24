# 명시적 10점 Rz 표면 모델

[English](../../../../../packages/sipi/cannonball.md)

`CannonballHuray`는 양수 **10점 평균 거칠기 Rz(m)**를 기존
[인과 Huray 법칙](roughness.md)에 연결합니다. 해당 통계 정의와 근사가 맞는 경우 선택합니다.
여기서 10점 Rz는 명시된 표본 길이의 평균선 기준 최고 봉우리 5개의 평균에
가장 깊은 골 5개의 깊이 평균을 더한 값입니다.

```python
from sipi.roughness import CannonballHuray
from sipi.conductor import surface_impedance

model = CannonballHuray(rz_10point_m=3e-6)
print(model.radius_m, model.surface_ratio)
print(model.to_huray())
print(surface_impedance([1e9, 4e9, 10e9], conductivity=58e6, roughness=model))
```

불변 모델은 출판된 반올림 근사 `radius_m = 0.06*rz_10point_m`, 전체 구 면적비
`14*pi/9`를 사용합니다. 면적비를 4.9로 반올림하지 않습니다. 구 14개가
`36*r**2` 바닥을 차지하며 바닥 면적비는 1입니다. 삼각 높이 분포와 9/4/1 FCC
적층은 휴리스틱이며 실측 표면 기하가 아닙니다. Lambert (Bert) Simonovich,
*PCB Interconnect Modeling Demystified*, DesignCon 2019, pp. 12–13, 식 11–14의
[논문](https://swb.skku.edu/emc/infromation.do?articleNo=21942&attachNo=19820&mode=download)과
[저자 설명](https://blog.lamsimenterprises.com/2019/03/29/cannonball-huray-model-demystified/)을
참고했습니다. 원문 도판·코드·측정 데이터는 배포하지 않습니다.

`factor(skin_depth)`는 비어 있지 않은 양수 유한 1D 깊이를 받아 **복소 배수**를
반환하며 저항비가 아닙니다. 도체 어댑터는 안정적인 R/X 계수를 `CausalHuray`에
위임합니다. 고/저주파 배수 극한은 `1+7*pi/3`과 1입니다. 이 수학적 극한으로
DC 표면 추출을 허용하지 않습니다. `to_huray()`로 동일 불변 모집단을 확인합니다.

0·음수·비유한·bool·표현 불가능 반경을 거부합니다. 거칠기 0은
`roughness=None` 또는 저장 `kind="smooth"`를 사용합니다. Ra·Rq·다른 Rz
정의를 변환하지 않고 양면 평균·표면 처리·유전율 보정을 자동 적용하지 않습니다.
모든 표면에 한 모델을 사용합니다. 양도체·표피 깊이·두께·전류 수렴 조건은
유지되며 거칠기도 도체 치수·곡률·간격보다 물리적으로 작아야 합니다.
매끈한 유한 금속 확산은 바뀌지 않습니다. 인과 재료 법칙 하나로 전체 선로의
인과성이나 실측 동박과의 일치를 인증하지 않습니다.

## Rz 입력과 측정과 비교한 범위

출처는 이 대응이 맞는 Rz 범위를 밝히지 않습니다. SIPI는 공개된 스트립라인 손실 측정과 비교했고
(FieldAlgo 연구 기록, 2026-11-29·2026-12-23), 그 비교가 `CANNONBALL_COMPARED_RZ_M` 1.75–7.5 µm를 정합니다.

| 동박(출처) | 쓴 10점 Rz | 결과 |
|---|---|---|
| HVLP·VLP·표준 전해 동박(Hinaga et al., IPC APEX 2009; 동박 사이 손실 차이) | 1.75, 3.5, 7.5 µm(공개 범위의 중간값) | 맞음: 점의 83 %가 허용폭 안, 순위 상관 0.98 |
| VLP(Shlepnev·Nwachukwu, DesignCon 2012; 4인치 스트립라인) | Rq 0.68 µm × 2√3 = 2.36 µm | 맞음, 10–45 GHz 8개 주파수 중 8개 |
| 역처리 동박(Hinaga et al., IPC APEX 2013) | 촉침 4.2 µm | 측정 손실 증가의 약 1.75배 |
| 역처리 동박(Shlepnev·Nwachukwu, DesignCon 2012) | Rq 2.6 µm × 2√3 = 9.0 µm | 측정 손실의 약 2배, 8개 주파수 중 0개 |

- `CannonballHuray`는 Rz가 1.75 µm보다 작거나 7.5 µm보다 크면 `RoughnessRangeWarning`을 냅니다.
  저장 선로가 모델을 만들 때도 냅니다. 모델과 계산 값은 그대로이며, 경고는 그 입력을 뒷받침하는 비교가
  없다는 뜻일 뿐입니다.
- 범위 안에서도 4.2 µm 역처리 동박은 과대였습니다. Rz만으로 동박 종류를 가를 수 없어 이 경우는 경고하지 않습니다.
- 몇 개 기판의 결과이며 정확도를 증명하지 않습니다.

**Rq는 Rz가 아닙니다.** SIPI는 Ra·Rq를 바꾸지 않습니다. 둘 사이의 배수는 높이 분포에 따라 다릅니다.
높이가 봉우리와 골 사이에 고르게 퍼져 있으면 Rz = 2√3·Rq ≈ 3.46·Rq, 정현파면 2√2·Rq ≈ 2.83·Rq입니다.
실측 동박은 둘 다와 다릅니다. 동박 다섯 종의 접합면에서 Rz/Rq는 5.1–9.1이었습니다(레이저 현미경·백색광
간섭계; Liew et al., IPC APEX, E15&S25_02, 표 1·3). 그래서 바꾼 Rz는 1.5–2.5배까지 어긋날 수 있습니다.
동박 제조사가 처리면에서 잰 10점 Rz를 쓰고, 어느 면을 어떤 기기로 쟀는지 함께 적으세요.

## 저장 입력과 검증

`sipi.transmission-line/2`의 표면 도체에서 다음을 선택합니다.

```json
{"kind": "cannonball-huray", "rz_10point_m": 0.000003}
```

전도도·상대 투자율·접지 두께도 필요합니다. Rz는 명시적으로 저장합니다.
미지/누락 필드·중복 키·버전 1 혼합은 메시 전에 거부합니다. 공유 메시
RLGC/네트워크 계산에서 같은 모델을 사용합니다. smooth·Hammerstad·Groiss·명시
Huray의 정의/직렬화는 유지하며 양수 `roughness_rms`와 동시에 사용할 수 없습니다.

독립 구 중심 좌표와 삼각 높이 적분의 반경/Rz는 0.05978657793452507입니다.
출판된 0.06과 차이는 0.357%로 선등록 반올림 한계 0.5% 이내이며 **물리 정확도가
아닙니다**. 양의 relaxation 적분과 복소 법칙을 `1e-10`으로, 스케일·실수 손실
항등식을 `1e-12`로 확인합니다. radial 64/128/256·angular 256의 동축 해석
추출은 R/내부 L 오차 감소·최종 1% 미만을 요구합니다. microstrip 쌍의
edge/far/grade를 절반으로 줄여 변화 5% 미만·전류 오차 5% 미만을 요구합니다.
저장 재생/동일 구 모집단은 RLGC `1e-12`, S `1e-10`이 기준입니다.
극단/거부 입력·수동성·상반성도 별도 확인합니다. 원문의 실측 쿠폰 재현은
아닙니다. 독립 시험 적분은 SciPy를 쓰고 런타임 의존성은 추가하지 않습니다.
