// Interface language of the web app (English / Korean).
//
// Every interface string has one entry here. The modules keep writing English; in Korean
// mode this file translates text nodes and the placeholder, aria-label and title attributes
// whose whole text matches an entry (and the label of option groups). Switching back restores the exact English.
// Numbers, units, file names, port names and engine identifiers are kept as written:
// patterns copy them unchanged. An engine error that has no entry is shown in its original
// words followed by a Korean note (localizeError).
//
// The language is the stored choice (localStorage "sipi-lang"), else the browser language.

export const LANGUAGES = ['en', 'ko'];
export const STORAGE_KEY = 'sipi-lang';

// [English, Korean]. The English text is the key, exactly as the modules write it.
export const STRINGS = [
  // Application shell
  ['SIPI · FieldAlgo', 'SIPI · FieldAlgo'],
  ['by FieldAlgo', 'by FieldAlgo'],
  ['Engine', '엔진'],
  ['DEVELOPMENT PREVIEW', '개발 미리보기'],
  ['Modules', '모듈'],
  ['Impedance & stackup', '임피던스 & 적층'],
  ['Impedance and stackup', '임피던스와 적층'],
  ['Loss & channel', '손실 & 채널'],
  ['Eye & signal quality', '아이 & 신호 품질'],
  ['Power delivery', '전원 공급'],
  ['Project', '프로젝트'],
  ['Design', '설계'],
  ['Design name', '설계 이름'],
  ['Copy as new design', '새 설계로 복사'],
  ['Add any cross-section', '다른 단면 추가'],
  ['Delete design', '설계 삭제'],
  ['Open file…', '파일 열기…'],
  ['Export project', '프로젝트 내보내기'],
  ['New project', '새 프로젝트'],
  ['Calculation engine', '계산 엔진'],
  ['Load the engine now', '지금 엔진 불러오기'],
  ['Run this on a computer.', '컴퓨터에서 실행하세요.'],
  ['Width searches and studies are limited to a computer on this device. Save the input, then open it in the SIPI desktop application or run',
    '이 기기에서는 선폭 찾기와 공차 분석을 실행하지 않습니다. 입력을 저장한 뒤 SIPI 데스크톱 앱에서 열거나 다음 명령으로 실행하세요:'],
  ['Save input for a computer', '컴퓨터용 입력 저장'],
  ['Dismiss', '닫기'],
  ['Loading the cross-section workspace…', '단면 작업 공간을 불러오는 중…'],
  ['Not available yet. RLGC, S-parameters, crosstalk, Touchstone export and measurement comparison are planned for this module.',
    '아직 제공되지 않습니다. 이 모듈에는 RLGC, S-파라미터, 누화, Touchstone 내보내기와 측정 비교가 예정되어 있습니다.'],
  ['Per-metre conductor loss of a differential pair is available in', '차동 쌍의 미터당 도체 손실은 다음에서 계산할 수 있습니다:'],
  ['Not available yet. The formulation of this module is being specified.', '아직 제공되지 않습니다. 이 모듈의 계산식을 정의하고 있습니다.'],
  ['Not available yet. IR drop and PDN impedance are planned for this module.', '아직 제공되지 않습니다. 이 모듈에는 IR 강하와 PDN 임피던스가 예정되어 있습니다.'],
  ['Ready.', '준비됨.'],
  ['Calculating…', '계산 중…'],
  ['Calculation cancelled.', '계산을 취소했습니다.'],
  ['Engine: loads with the first calculation', '엔진: 첫 계산 때 불러옵니다'],
  ['Engine: on this computer', '엔진: 이 컴퓨터'],
  ['Engine commit', '엔진 커밋'],
  ['Shared commit', '공유 커밋'],
  ['Pyodide', 'Pyodide'],
  ['Asset manifest SHA-256', '자산 목록 SHA-256'],
  ['WebAssembly heap', 'WebAssembly 힙'],
  ['Build', '빌드'],
  ['Calculations run in this browser with the same engine as the installed package. Files stay on this device.',
    '계산은 설치형 패키지와 같은 엔진으로 이 브라우저에서 실행됩니다. 파일은 이 기기 밖으로 나가지 않습니다.'],
  ['Calculations run on this computer through the local SIPI engine. Files stay on this device.',
    '계산은 로컬 SIPI 엔진으로 이 컴퓨터에서 실행됩니다. 파일은 이 기기 밖으로 나가지 않습니다.'],
  ['Preparing the saved input…', '저장할 입력을 준비하는 중…'],
  ['Preparing the project file…', '프로젝트 파일을 준비하는 중…'],
  ['Checking the project…', '프로젝트를 확인하는 중…'],
  ['Checking the design…', '설계를 확인하는 중…'],
  ['Reading design…', '설계를 읽는 중…'],
  ['Stored in this browser only.', '이 브라우저에만 저장되어 있습니다.'],
  ['Stored in this browser only. Export the project to keep a file you can open in the desktop application.',
    '이 브라우저에만 저장되어 있습니다. 데스크톱 앱에서 열 수 있는 파일로 보관하려면 프로젝트를 내보내세요.'],
  ['Browser storage is unavailable.', '브라우저 저장소를 사용할 수 없습니다.'],
  ['The title is fixed once the project file exists.', '프로젝트 파일이 만들어진 뒤에는 제목을 바꿀 수 없습니다.'],
  ['This design is in the project file with its history and cannot be removed.', '이 설계는 이력과 함께 프로젝트 파일에 들어 있어 삭제할 수 없습니다.'],
  ['Open another project', '다른 프로젝트 열기'],
  ['Start a new project', '새 프로젝트 시작'],
  ['Open a sipi.project/1 project or a sipi.template-section/1 or /2 design. Other inputs open in the full workbench.',
    'sipi.project/1 프로젝트 또는 sipi.template-section/1, /2 설계를 여세요. 다른 입력은 전체 워크벤치에서 엽니다.'],
  ['Design files must be at most 200 KiB.', '설계 파일은 200 KiB 이하여야 합니다.'],
  ['Files must be at most 200 KiB.', '파일은 200 KiB 이하여야 합니다.'],
  ['This file is not JSON.', '이 파일은 JSON이 아닙니다.'],
  ['New designs are sipi.template-section/1 or /2.', '새 설계는 sipi.template-section/1 또는 /2입니다.'],
  ['Wait for the calculation to finish first.', '먼저 계산이 끝나기를 기다리세요.'],
  ['Wait for the calculation to finish or cancel it first.', '계산이 끝나기를 기다리거나 먼저 취소하세요.'],
  ['This calculation is limited to a computer on this device. Save it below and run it in the SIPI desktop application or with “sipi run”.',
    '이 기기에서는 이 계산을 실행하지 않습니다. 아래에서 저장한 뒤 SIPI 데스크톱 앱이나 “sipi run”으로 실행하세요.'],
  ['The cross-section workspace could not be loaded.', '단면 작업 공간을 불러오지 못했습니다.'],
  ['A project keeps at least one design.', '프로젝트에는 설계가 하나 이상 있어야 합니다.'],
  ['This design is in the saved project file and keeps its history there; it cannot be removed.', '이 설계는 저장된 프로젝트 파일에 이력과 함께 들어 있어 삭제할 수 없습니다.'],
  ['This browser does not provide storage for this page.', '이 브라우저는 이 페이지에 저장소를 제공하지 않습니다.'],
  ['Storage is blocked by another open SIPI page.', '열려 있는 다른 SIPI 페이지가 저장소를 막고 있습니다.'],

  // Module 1: guided pair form
  ['SIPI', 'SIPI'],
  ['Calculations run in this browser. Design files are not uploaded. The first calculation loads the local engine assets.',
    '계산은 이 브라우저에서 실행됩니다. 설계 파일은 업로드되지 않습니다. 첫 계산 때 로컬 엔진 파일을 불러옵니다.'],
  ['Local review build: calculations run on this computer through the SIPI engine. Design files are not uploaded.',
    '로컬 검토용 빌드: 계산은 SIPI 엔진으로 이 컴퓨터에서 실행됩니다. 설계 파일은 업로드되지 않습니다.'],
  ['Start with a cross-section.', '단면을 골라 시작하세요.'],
  ['Air', '공기'],
  ['SIPI · PCB cross-section workbench', 'SIPI · PCB 단면 워크벤치'],
  ['FieldAlgo / SIPI', 'FieldAlgo / SIPI'],
  ['Local engineering preview ·', '로컬 엔지니어링 미리보기 ·'],
  ['Full workbench', '전체 워크벤치'],
  ['Third-party notices', '제3자 고지'],
  ['PCB TRANSMISSION LINES', 'PCB 전송선'],
  ['Differential pair', '차동 쌍'],
  ['Differential microstrip', '차동 마이크로스트립'],
  ['Differential stripline', '차동 스트립라인'],
  ['Structure', '구조'],
  ['Structure presets', '구조 예시'],
  ['Example structure presets', '구조 예시'],
  ['Surface pair', '표층 쌍'],
  ['Buried pair', '내층 쌍'],
  ['Compact surface', '좁은 표층'],
  ['Thin core pair', '얇은 코어 쌍'],
  ['Custom dimensions', '사용자 치수'],
  ['Surface routing', '표층 배선'],
  ['Internal routing', '내층 배선'],
  ['Dimensions & material', '치수 & 재료'],
  ['Dimensions in mm', '치수 단위 mm'],
  ['Trace width', '선폭'],
  ['Trace width · mm', '선폭 · mm'],
  ['Trace gap', '트레이스 간격'],
  ['Edge-to-edge gap', '가장자리 간 간격'],
  ['Substrate height', '유전체 높이'],
  ['Substrate height · mm', '유전체 높이 · mm'],
  ['Substrate height / plane spacing', '유전체 높이 / 평면 간격'],
  ['Plane spacing', '평면 간격'],
  ['Copper thickness', '동박 두께'],
  ['Copper thickness · mm', '동박 두께 · mm'],
  ['Trace gap · mm', '트레이스 간격 · mm'],
  ['Plane spacing · mm', '평면 간격 · mm'],
  ['Relative permittivity · Dk', '비유전율 · Dk'],
  ['Relative permittivity', '비유전율'],
  ['Box width', '계산 박스 폭'],
  ['Box width · mm', '계산 박스 폭 · mm'],
  ['Air height', '공기층 높이'],
  ['Air height · mm', '공기층 높이 · mm'],
  ['Calculation boundaries', '계산 경계'],
  ['Finite insulating side boundaries. Change these separately to assess boundary sensitivity.',
    '유한한 절연 측면 경계입니다. 경계 민감도를 보려면 이 값만 따로 바꿔 보세요.'],
  ['Finite calculation boundaries extend beyond this drawing.', '유한한 계산 경계는 이 그림 바깥까지 이어집니다.'],
  ['Use measured Dk for your material. Example values are not a verified CCL grade.', '사용하는 재료의 측정 Dk를 쓰세요. 예시 값은 검증된 CCL 등급이 아닙니다.'],
  ['Use your board’s actual values.', '실제 보드 값을 쓰세요.'],
  ['Example dimensions and Dk.', '예시 치수와 Dk입니다.'],
  ['Material / condition label', '재료 / 조건 이름'],
  ['Material / condition', '재료 / 조건'],
  ['Material source & notes', '재료 출처 & 메모'],
  ['Source / measurement conditions', '출처 / 측정 조건'],
  ['Source / measurement notes', '출처 / 측정 메모'],
  ['Frequency, method, temperature…', '주파수, 측정 방법, 온도…'],
  ['Example dielectric — not a supplier grade', '예시 유전체 — 공급사 등급 아님'],
  ['Example values — use your board’s data', '예시 값 — 실제 보드 자료를 쓰세요'],
  ['Imported design — material not identified', '가져온 설계 — 재료 미확인'],
  ['Not specified', '지정 안 됨'],
  ['Not applicable', '해당 없음'],
  ['None', '없음'],
  ['Calculate impedance', '임피던스 계산'],
  ['Cancel calculation', '계산 취소'],
  ['Check geometry', '형상 확인'],
  ['Save design', '설계 저장'],
  ['Open design', '설계 열기'],
  ['Export calculation record', '계산 기록 내보내기'],
  ['Impedance result', '임피던스 결과'],
  ['Differential impedance', '차동 임피던스'],
  ['Differential impedance · Ω', '차동 임피던스 · Ω'],
  ['Differential impedance (symmetric pair)', '차동 임피던스(대칭 쌍)'],
  ['Common impedance', '공통 모드 임피던스'],
  ['Characteristic impedance', '특성 임피던스'],
  ['Effective permittivity', '유효 유전율'],
  ['Forward differential (Ic = 0)', '순방향 차동(Ic = 0)'],
  ['Forward differential impedance (Ic = 0)', '순방향 차동 임피던스(Ic = 0)'],
  ['Lossless symmetric-mode impedance; not a broadband loss or signal-integrity certification.',
    '무손실 대칭 모드 임피던스입니다. 광대역 손실이나 신호 무결성 인증이 아닙니다.'],
  ['Calculate impedance to check the current dimensions.', '현재 치수를 확인하려면 임피던스를 계산하세요.'],
  ['Impedance calculated for the current dimensions.', '현재 치수의 임피던스를 계산했습니다.'],
  ['Impedance calculated for the current inputs.', '현재 입력의 임피던스를 계산했습니다.'],
  ['Inputs changed. Calculate to update the result.', '입력이 바뀌었습니다. 결과를 갱신하려면 다시 계산하세요.'],
  ['Structure changed. Calculate to update the result.', '구조가 바뀌었습니다. 결과를 갱신하려면 다시 계산하세요.'],
  ['Out of date: this result does not match the current inputs. Calculate again to update it; it cannot be exported.',
    '최신 결과 아님: 이 결과는 현재 입력과 맞지 않습니다. 다시 계산해 갱신하세요. 내보낼 수 없습니다.'],
  ['Calculation details & resolved mesh', '계산 상세 & 확정된 메시'],
  ['Single mesh result. Mesh and outer-boundary convergence have not been checked by this calculation.',
    '단일 메시 결과입니다. 이 계산은 메시와 외곽 경계 수렴을 확인하지 않았습니다.'],
  ['Single mesh; convergence not checked', '단일 메시, 수렴 미확인'],
  ['Single calculation', '단일 계산'],
  ['Separate refined target check passed; outer convergence not checked', '별도의 세밀한 메시에서 목표 확인 통과, 외곽 수렴 미확인'],
  ['Model scope & calculation notes', '모델 범위 & 계산 메모'],
  ['Equal rectangular traces, one uniform substrate, ideal ground planes and lossless quasi-static impedances. Conductor loss uses one surface metal for traces and ground with an optional empirical Hammerstad roughness correction. Stripline traces are centred between the planes. Solder mask, vias, connectors, manufacturing yield and compliance assessment are outside this preview.',
    '같은 크기의 직사각형 트레이스, 균일한 단일 기판, 이상적인 접지면과 무손실 준정적 임피던스를 다룹니다. 도체 손실은 트레이스와 접지에 같은 표면 금속을 쓰고, 선택적으로 경험식인 Hammerstad 거칠기 보정을 적용합니다. 스트립라인 트레이스는 두 평면 사이 가운데에 놓입니다. 솔더 마스크, 비아, 커넥터, 제조 수율과 규격 적합성 평가는 이 미리보기 범위 밖입니다.'],
  ['Check mesh and boundary sensitivity and independently validate results before manufacturing. This development build has not been qualified for public browser use.',
    '제조 전에 메시와 경계 민감도를 확인하고 결과를 독립적으로 검증하세요. 이 개발 빌드는 공개 브라우저 사용을 위한 검증을 받지 않았습니다.'],
  ['Schematic · not to scale', '개략도 · 축척 아님'],
  ['Schematic · not to scale · calculation box extends further', '개략도 · 축척 아님 · 계산 박스는 더 넓습니다'],
  ['Cross-section schematic', '단면 개략도'],
  ['Interactive PCB cross-section', '대화형 PCB 단면'],
  ['XY section', 'XY 단면'],
  ['CROSS-SECTION', '단면'],
  ['Cross-section', '단면'],
  ['Ground', '접지'],
  ['Ground plane', '접지면'],
  ['Dielectric', '유전체'],
  ['Copper', '동박'],
  ['Signal +', '신호 +'],
  ['Signal −', '신호 −'],
  ['Select a dimension to edit its value', '값을 바꿀 치수를 선택하세요'],
  ['Enter valid dimensions to draw the cross-section.', '단면을 그리려면 올바른 치수를 입력하세요.'],
  ['Increase', '증가'],
  ['Decrease', '감소'],
  ['Find trace width', '선폭 찾기'],
  ['Differential target · Ω', '차동 목표 · Ω'],
  ['Target · Ω', '목표 · Ω'],
  ['Target tolerance · Ω', '목표 허용 오차 · Ω'],
  ['Tolerance · Ω', '허용 오차 · Ω'],
  ['Minimum width · mm', '최소 선폭 · mm'],
  ['Maximum width · mm', '최대 선폭 · mm'],
  ['Find width', '선폭 찾기'],
  ['Selected trace width', '선택된 선폭'],
  ['Use this value', '이 값 사용'],
  ['Calculated at the search boundaries', '탐색 경계에서 계산한 값'],
  ['Search history', '탐색 이력'],
  ['Set the differential target. Both widths change together; the gap stays fixed.', '차동 목표를 정하세요. 두 선폭은 함께 바뀌고 간격은 그대로입니다.'],
  ['Set a target and width range, then find width.', '목표와 선폭 범위를 정한 뒤 선폭을 찾으세요.'],
  ['The initial and separately refined result must both meet the target tolerance. This does not establish outer-boundary convergence.',
    '처음 결과와 별도로 세밀하게 계산한 결과가 모두 목표 허용 오차를 만족해야 합니다. 외곽 경계 수렴을 보장하지는 않습니다.'],
  ['Minimum width must be below maximum width.', '최소 선폭은 최대 선폭보다 작아야 합니다.'],
  ['Check target and width bounds.', '목표와 선폭 범위를 확인하세요.'],
  ['Enter a target, increasing bounds and a tolerance.', '목표, 증가하는 범위와 허용 오차를 입력하세요.'],
  ['Searching widths, then checking a separate refined mesh…', '선폭을 탐색한 뒤 별도의 세밀한 메시로 확인하는 중…'],
  ['Searching, then checking a separate refined mesh…', '탐색한 뒤 별도의 세밀한 메시로 확인하는 중…'],
  ['Width found. Initial and refined target checks passed.', '선폭을 찾았습니다. 처음 확인과 세밀한 확인을 모두 통과했습니다.'],
  ['Selected width applied. See the result in Find trace width.', '선택한 선폭을 적용했습니다. 결과는 선폭 찾기에서 보세요.'],
  ['Inputs changed. Find width to update the search result.', '입력이 바뀌었습니다. 탐색 결과를 갱신하려면 선폭을 다시 찾으세요.'],
  ['Try a different width range or review the target and stackup.', '다른 선폭 범위를 쓰거나 목표와 적층을 검토하세요.'],
  ['Try a larger maximum width, or review the target and stackup.', '최대 선폭을 늘리거나 목표와 적층을 검토하세요.'],
  ['Try a smaller minimum width, or review the target and stackup.', '최소 선폭을 줄이거나 목표와 적층을 검토하세요.'],
  ['Searches are not validated for this cross-section or input.', '이 단면이나 입력에서는 탐색이 검증되지 않았습니다.'],
  ['Conductor loss', '도체 손실'],
  ['Calculate conductor loss', '도체 손실 계산'],
  ['Export loss record', '손실 기록 내보내기'],
  ['Resistance and conductor attenuation of the current cross-section, from a saved transmission line with the default panel conductor currents. Dielectric attenuation is listed separately.',
    '현재 단면의 저항과 도체 감쇠입니다. 기본 패널 도체 전류로 저장된 전송선에서 계산합니다. 유전체 감쇠는 따로 표시합니다.'],
  ['Conductivity · MS/m', '전도도 · MS/m'],
  ['Frequencies · GHz', '주파수 · GHz'],
  ['Frequency · GHz', '주파수 · GHz'],
  ['Surface roughness', '표면 거칠기'],
  ['Roughness', '거칠기'],
  ['Smooth', '매끄러움'],
  ['Hammerstad · RMS', 'Hammerstad · RMS'],
  ['RMS roughness · µm', 'RMS 거칠기 · µm'],
  ['Up to 16 frequencies, separated by commas. The ground plane uses the trace copper and thickness T. Each calculation usually takes a few seconds; some cross-sections take tens of seconds, and the first browser calculation also loads the engine.',
    '주파수는 쉼표로 구분해 16개까지 입력합니다. 접지면은 트레이스와 같은 동박과 두께 T를 씁니다. 계산은 보통 몇 초 걸리고 일부 단면은 수십 초 걸립니다. 브라우저의 첫 계산은 엔진도 함께 불러옵니다.'],
  ['PANEL CURRENTS', '패널 전류'],
  ['Differential conductor · dB/m', '차동 도체 · dB/m'],
  ['Common conductor · dB/m', '공통 모드 도체 · dB/m'],
  ['Dielectric · dB/m', '유전체 · dB/m'],
  ['R self · Ω/m', 'R 자기 · Ω/m'],
  ['R mutual · Ω/m', 'R 상호 · Ω/m'],
  ['Conductor attenuation is each mode’s single-mode contribution from the engine’s modes diagnostic (Np/m × 20/ln 10). Dielectric attenuation is reported separately; this preview keeps tan δ = 0, so it is zero. These are per-metre line values, not insertion loss of a terminated channel or a compliance result.',
    '도체 감쇠는 엔진의 모드 진단에서 얻은 모드별 단일 모드 기여분입니다(Np/m × 20/ln 10). 유전체 감쇠는 따로 보고하며, 이 미리보기는 tan δ = 0이므로 0입니다. 미터당 선로 값이며 종단된 채널의 삽입 손실이나 규격 적합성 결과가 아닙니다.'],
  ['Set the copper and frequencies, then calculate conductor loss.', '동박과 주파수를 정한 뒤 도체 손실을 계산하세요.'],
  ['Out of date: these values do not match the current inputs. Calculate conductor loss again; they cannot be exported.',
    '최신 결과 아님: 이 값은 현재 입력과 맞지 않습니다. 도체 손실을 다시 계산하세요. 내보낼 수 없습니다.'],
  ['Loss inputs changed. Calculate conductor loss to update the result.', '손실 입력이 바뀌었습니다. 결과를 갱신하려면 도체 손실을 다시 계산하세요.'],
  ['Check the highlighted conductor-loss input.', '강조된 도체 손실 입력을 확인하세요.'],
  ['Check the highlighted cross-section input.', '강조된 단면 입력을 확인하세요.'],
  ['Enter one or more positive frequencies in GHz, separated by commas.', '양수 주파수를 GHz 단위로 하나 이상, 쉼표로 구분해 입력하세요.'],
  ['Enter at most 16 frequencies.', '주파수는 16개까지 입력하세요.'],
  ['Each frequency can be entered only once.', '같은 주파수는 한 번만 입력할 수 있습니다.'],
  ['Copper thickness must be less than plane spacing.', '동박 두께는 평면 간격보다 작아야 합니다.'],
  ['The engine did not complete the line and its modes diagnostic.', '엔진이 선로와 모드 진단을 끝내지 못했습니다.'],
  ['The engine did not return finite conductor-loss values.', '엔진이 유한한 도체 손실 값을 돌려주지 않았습니다.'],
  ['The engine did not return finite symmetric-mode impedances.', '엔진이 유한한 대칭 모드 임피던스를 돌려주지 않았습니다.'],
  ['The engine did not return the scalar impedance for this cross-section.', '엔진이 이 단면의 스칼라 임피던스를 돌려주지 않았습니다.'],
  ['The engine modes could not be identified as differential and common.', '엔진 모드를 차동과 공통 모드로 구분하지 못했습니다.'],
  ['This preview opens only symmetric microstrip or stripline pairs.', '이 미리보기는 대칭 마이크로스트립 또는 스트립라인 쌍만 엽니다.'],
  ['This preview requires explicit dimensions and calculation boundaries.', '이 미리보기에는 명시적인 치수와 계산 경계가 필요합니다.'],
  ['This design has settings outside the preview. Open it in the full workbench.', '이 설계에는 미리보기 범위 밖의 설정이 있습니다. 전체 워크벤치에서 여세요.'],
  ['Design opened. Calculate to produce a result for it.', '설계를 열었습니다. 결과를 얻으려면 계산하세요.'],
  ['Design opened. Add material context and calculate to produce a fresh result.', '설계를 열었습니다. 재료 정보를 더하고 계산해 새 결과를 얻으세요.'],
  ['Editable design saved. Target-search settings are not part of this input file.', '편집 가능한 설계를 저장했습니다. 목표 탐색 설정은 이 입력 파일에 들어가지 않습니다.'],
  ['Geometry checked by the engine; no field solve.', '엔진이 형상을 확인했습니다. 전자기장 계산은 하지 않았습니다.'],
  ['Calculation cancelled. No result retained.', '계산을 취소했습니다. 결과는 남기지 않았습니다.'],
  ['Working…', '작업 중…'],
  ['Awaiting calculation', '계산 대기 중'],
  ['Calculation', '계산'],
  ['Checks', '확인'],
  ['Status', '상태'],
  ['Compare conditions', '조건 비교'],
  ['Condition', '조건'],
  ['A · saved baseline', 'A · 저장된 기준'],
  ['B · latest calculation', 'B · 최근 계산'],
  ['Keep result as A · start B', '결과를 A로 유지 · B 시작'],
  ['Clear A', 'A 지우기'],
  ['Export A/B records', 'A/B 기록 내보내기'],
  ['Calculate a condition to start a comparison.', '비교를 시작하려면 한 조건을 계산하세요.'],
  ['Calculate a condition, keep it as A, then edit the copied inputs and calculate B. Both columns retain their own material labels, dimensions and calculation records.',
    '한 조건을 계산해 A로 유지한 뒤, 복사된 입력을 고쳐 B를 계산하세요. 두 열은 각자의 재료 이름, 치수와 계산 기록을 유지합니다.'],
  ['A and B are completed calculations. Changed values are highlighted.', 'A와 B는 완료된 계산입니다. 바뀐 값은 강조됩니다.'],
  ['A is retained. Edit the copied inputs and calculate to produce B.', 'A를 유지했습니다. 복사된 입력을 고쳐 계산하면 B가 만들어집니다.'],
  ['A retained. Inputs are copied for B. Change material or stackup conditions, then calculate.', 'A를 유지했습니다. B용으로 입력을 복사했습니다. 재료나 적층 조건을 바꾼 뒤 계산하세요.'],
  ['Target settings and baseline A stay.', '목표 설정과 기준 A는 그대로 남습니다.'],
  ['Applied to the cross-section inputs.', '단면 입력에 적용했습니다.'],
  ['Differences reflect all listed input and calculation changes, not only the material. Each record retains its own resolved mesh and search settings. A comparison does not establish convergence, manufacturing tolerance or material qualification.',
    '차이는 재료만이 아니라 나열된 모든 입력과 계산 변경을 반영합니다. 각 기록은 자신의 확정 메시와 탐색 설정을 유지합니다. 비교는 수렴, 제조 공차나 재료 적격성을 보장하지 않습니다.'],
  ['Quasi-static, lossless line quantities of this cross-section; not a channel, loss or compliance result. Check mesh and box sensitivity separately.',
    '이 단면의 준정적 무손실 선로 값입니다. 채널, 손실이나 규격 적합성 결과가 아닙니다. 메시와 계산 박스 민감도는 따로 확인하세요.'],
  ['QUASI-STATIC', '준정적'],
  ['diff / common', '차동 / 공통'],
  ['mm', 'mm'],
  ['Show', '표시'],
  ['Change', '변경'],
  ['Clear', '지우기'],

  // Module 1: any registered cross-section (catalog)
  ['ANY REGISTERED CROSS-SECTION', '등록된 모든 단면'],
  ['Cross-section from the engine catalog', '엔진 목록의 단면'],
  ['Loading the template catalog from the engine…', '엔진에서 템플릿 목록을 불러오는 중…'],
  ['Choose a cross-section, enter its dimensions, then calculate.', '단면을 고르고 치수를 입력한 뒤 계산하세요.'],
  ["Lengths in mm. “Automatic” leaves the engine's own default (for boxes, the version-2 rule recorded in the saved design). Starting values are examples, not a supplier stack-up.",
    '길이 단위는 mm입니다. “자동”은 엔진 기본값을 씁니다(계산 박스는 저장된 설계에 기록되는 버전 2 규칙). 시작 값은 예시이며 공급사 적층이 아닙니다.'],
  ['Automatic', '자동'],
  ['ENGINE RESULTS', '엔진 결과'],
  ['Find a value', '값 찾기'],
  ['Find value', '값 찾기'],
  ['Value found. Use it to update the design, then calculate.', '값을 찾았습니다. 이 값으로 설계를 갱신한 뒤 계산하세요.'],
  ["The engine searches with this template's reviewed mesh policy; the initial and a separately refined result must both meet the tolerance. Bounds must bracket the target.",
    '엔진은 이 템플릿의 검토된 메시 규칙으로 탐색합니다. 처음 결과와 별도로 세밀하게 계산한 결과가 모두 허용 오차를 만족해야 합니다. 범위 안에 목표가 있어야 합니다.'],
  ['Minimum', '최솟값'],
  ['Maximum', '최댓값'],
  ['Tolerance study', '공차 분석'],
  ['Run study', '분석 실행'],
  ['Export study', '분석 내보내기'],
  ['Input 1', '입력 1'],
  ['Input 2', '입력 2'],
  ['Low', '하한'],
  ['High', '상한'],
  ['Mode', '방식'],
  ['Corners of the bounds', '범위의 모서리 점'],
  ['Independent uniform samples', '독립 균등 샘플'],
  ['Sweep one input', '입력 하나 스윕'],
  ['Samples', '샘플 수'],
  ['Seed', '시드'],
  ['All samples use the nominal resolved mesh. Failed samples stay in the table and withhold the summary. Independent uniform samples do not certify manufacturing yield.',
    '모든 샘플은 공칭 확정 메시를 씁니다. 실패한 샘플은 표에 남고 요약은 표시하지 않습니다. 독립 균등 샘플은 제조 수율을 보증하지 않습니다.'],
  ['Running the study…', '분석을 실행하는 중…'],
  ['Study complete.', '분석을 마쳤습니다.'],
  ['Study incomplete: failed samples are kept and the summary is withheld.', '분석 미완료: 실패한 샘플은 남기고 요약은 표시하지 않습니다.'],
  ['Choose one or two inputs.', '입력을 하나 또는 두 개 고르세요.'],
  ['A sweep varies one input.', '스윕은 입력 하나만 바꿉니다.'],
  ['Each input needs increasing finite bounds.', '각 입력에는 증가하는 유한 범위가 필요합니다.'],
  ['Find a value and tolerance studies are not validated for this cross-section yet: only Calculate is available. They run for the 48 cross-sections that have a guided form.',
    '이 단면에서는 값 찾기와 공차 분석이 아직 검증되지 않아 계산만 할 수 있습니다. 이 기능은 안내 양식이 있는 48개 단면에서 실행됩니다.'],
  ['Open result…', '결과 열기…'],
  ['Result from a computer', '컴퓨터에서 낸 결과'],
  ['Open the receipt that “sipi run FILE --output result.json” wrote for a saved search or study. It is checked against its own input, not run again.',
    '저장된 탐색이나 분석에 대해 “sipi run FILE --output result.json”이 만든 영수증을 여세요. 다시 실행하지 않고 그 기록의 입력과 대조합니다.'],
  ['Receipt details', '영수증 상세'],
  ['Checking the receipt…', '영수증을 확인하는 중…'],
  ['Receipt consistent with its own input.', '영수증이 자신의 입력과 일치합니다.'],
  ['Warning: the receipt does not match its own input or identity; do not rely on it.', '경고: 영수증이 자신의 입력이나 식별 정보와 맞지 않습니다. 믿지 마세요.'],
  ['Calculation failure details', '계산 실패 상세'],
  ['Pairs', '쌍'],
  ['Single lines', '단일 선로'],
  ['Unequal pairs', '비대칭 쌍'],
  ['microstrip', '마이크로스트립'],
  ['broadside', '상하 결합(broadside)'],
  ['between two planes', '두 평면 사이'],
  ['unbacked coplanar', '접지 없는 코플래너'],
  ['grounded coplanar', '접지 코플래너'],

  // Module 2: loss & channel
  ['LOSS & CHANNEL', '손실 & 채널'],
  ['Networks and S-parameters', '네트워크와 S-파라미터'],
  ['Model line from the current design', '현재 설계로 만든 모델 선로'],
  ['The engine extracts R, L, G, C at each frequency with one surface metal for traces and ground, then forms the line S-parameters. Quasi-TEM cross-section model; check validity at the highest frequency.',
    '엔진은 트레이스와 접지에 같은 표면 금속을 써서 각 주파수의 R, L, G, C를 구하고 선로 S-파라미터를 만듭니다. 준 TEM 단면 모델이므로 최고 주파수에서 유효한지 확인하세요.'],
  ['Line input & panel controls', '선로 입력 & 패널 설정'],
  ['Length · mm', '길이 · mm'],
  ['Reference · Ω', '기준 임피던스 · Ω'],
  ['Ground thickness · mm', '접지 두께 · mm'],
  ['Frequencies from', '주파수 기준'],
  ['This grid', '이 격자'],
  ['Start · GHz', '시작 · GHz'],
  ['Stop · GHz', '끝 · GHz'],
  ['Points', '점 수'],
  ['Calculate line', '선로 계산'],
  ['Touchstone file', 'Touchstone 파일'],
  ['Open .sNp…', '.sNp 열기…'],
  ['Port names', '포트 이름'],
  ['p1, p2, …', 'p1, p2, …'],
  ["Name the ports in the file's own order; naming does not rewire a fixture. The engine reads Touchstone 1.x/2.0 single-ended S data without interpolation or renormalisation.",
    '포트 이름은 파일의 순서대로 붙이세요. 이름을 붙여도 결선은 바뀌지 않습니다. 엔진은 Touchstone 1.x/2.0 단일 종단 S 데이터를 보간이나 기준 변경 없이 읽습니다.'],
  ['Networks', '네트워크'],
  ['Network', '네트워크'],
  ['Add a model line from the current design or open a Touchstone file.', '현재 설계로 모델 선로를 추가하거나 Touchstone 파일을 여세요.'],
  ['Cascade', '캐스케이드'],
  ['Add to cascade', '캐스케이드에 추가'],
  ['Calculate cascade', '캐스케이드 계산'],
  ['Add pair', '쌍 추가'],
  ['Networks are joined in order through explicit port pairs. Frequencies must match exactly and joined ports need identical references; nothing is interpolated or renormalised.',
    '네트워크는 명시한 포트 쌍으로 차례로 연결됩니다. 주파수는 정확히 같아야 하고 연결된 포트의 기준 임피던스도 같아야 합니다. 보간이나 기준 변경은 하지 않습니다.'],
  ['S-parameters shown', '표시할 S-파라미터'],
  ['Single-ended S', '단일 종단 S'],
  ['Mixed-mode S', '혼합 모드 S'],
  ['NEXT / FEXT', 'NEXT / FEXT'],
  ['Near +', '근단 +'],
  ['Near −', '근단 −'],
  ['Far +', '원단 +'],
  ['Far −', '원단 −'],
  ['Mixed-mode and crosstalk need four ports with equal references, in the order near +, near −, far +, far −.',
    '혼합 모드와 누화에는 기준 임피던스가 같은 4개 포트가 근단 +, 근단 −, 원단 +, 원단 − 순서로 필요합니다.'],
  ['Change reference to · Ω', '기준 임피던스 변경 · Ω'],
  ['Export .sNp', '.sNp 내보내기'],
  ['R, L, G, C per metre', '미터당 R, L, G, C'],
  ['Magnitude in dB', '크기(dB)'],
  ['Phase in degrees', '위상(도)'],
  ['Phase · degrees', '위상 · 도'],
  ['Magnitudes below −300 dB are drawn at the display floor; exported S is never clipped. Group delay is not shown: the engine has no group-delay function yet.',
    '−300 dB보다 작은 크기는 표시 하한에 그립니다. 내보내는 S는 잘라내지 않습니다. 엔진에 군지연 함수가 아직 없어 군지연은 표시하지 않습니다.'],
  ['Extracting the line from the current design…', '현재 설계에서 선로를 구하는 중…'],
  ['Calculating the cascade…', '캐스케이드를 계산하는 중…'],
  ['Updating the view…', '보기를 갱신하는 중…'],
  ['View updated.', '보기를 갱신했습니다.'],
  ['A cascade needs at least two networks and one join per added network.', '캐스케이드에는 네트워크가 둘 이상, 추가한 네트워크마다 연결이 하나 이상 필요합니다.'],
  ['A port can be joined only once.', '포트는 한 번만 연결할 수 있습니다.'],
  ['At least one external port must remain.', '외부 포트가 하나 이상 남아야 합니다.'],
  ['Join at least one pair of ports.', '포트 쌍을 하나 이상 연결하세요.'],
  ['Each pair joins a current port to a port of the added network.', '각 쌍은 현재 포트와 추가한 네트워크의 포트를 연결합니다.'],
  ['Remaining port names collide; rename the ports of the added network.', '남는 포트 이름이 겹칩니다. 추가한 네트워크의 포트 이름을 바꾸세요.'],
  ['Port names must be unique.', '포트 이름은 서로 달라야 합니다.'],
  ['Name the file .sNp (for example .s4p) so the port count is explicit.', '포트 수가 드러나도록 파일 이름을 .sNp(예: .s4p)로 하세요.'],
  ['Touchstone files must be at most 4 MiB.', 'Touchstone 파일은 4 MiB 이하여야 합니다.'],
  ['Enter a positive length, reference, conductivity and a ground thickness ≥ 0.', '양수인 길이, 기준 임피던스, 전도도와 0 이상인 접지 두께를 입력하세요.'],
  ['Use increasing frequencies from 0 Hz.', '0 Hz부터 증가하는 주파수를 쓰세요.'],
  ['The engine returned no cascade network.', '엔진이 캐스케이드 네트워크를 돌려주지 않았습니다.'],
  ['The engine returned no line network.', '엔진이 선로 네트워크를 돌려주지 않았습니다.'],

  // Catalog parameter names as the catalog view shows them (humanize() of the engine name).
  ['Coating εr', '코팅 εr'],
  ['Coating height', '코팅 높이'],
  ['Coating tan δ', '코팅 tan δ'],
  ['Coating thickness', '코팅 두께'],
  ['εr', 'εr'],
  ['Gap', '간격'],
  ['Gap εr', '간격 εr'],
  ['Gap lower εr', '간격 아래층 εr'],
  ['Gap lower height', '간격 아래층 높이'],
  ['Gap lower tan δ', '간격 아래층 tan δ'],
  ['Gap tan δ', '간격 tan δ'],
  ['Gap upper εr', '간격 위층 εr'],
  ['Gap upper tan δ', '간격 위층 tan δ'],
  ['Ground gap', '접지 간격'],
  ['Ground thickness', '접지 두께'],
  ['Ground width', '접지 폭'],
  ['Left thickness', '왼쪽 두께'],
  ['Left top width', '왼쪽 윗면 폭'],
  ['Left width', '왼쪽 폭'],
  ['Lower air height', '아래 공기층 높이'],
  ['Lower εr', '아래층 εr'],
  ['Lower height', '아래층 높이'],
  ['Lower tan δ', '아래층 tan δ'],
  ['Lower thickness', '아래쪽 두께'],
  ['Lower top width', '아래쪽 윗면 폭'],
  ['Lower width', '아래쪽 폭'],
  ['Offset', '오프셋'],
  ['Right thickness', '오른쪽 두께'],
  ['Right top width', '오른쪽 윗면 폭'],
  ['Right width', '오른쪽 폭'],
  ['tan δ', 'tan δ'],
  ['Thickness', '두께'],
  ['Top width', '윗면 폭'],
  ['Trace height', '트레이스 높이'],
  ['Upper εr', '위층 εr'],
  ['Upper height', '위층 높이'],
  ['Upper tan δ', '위층 tan δ'],
  ['Upper thickness', '위쪽 두께'],
  ['Upper top width', '위쪽 윗면 폭'],
  ['Upper width', '위쪽 폭'],
  ['Width', '폭'],
  ['single-ended', '단일 종단'],
  ['mixed-mode', '혼합 모드'],
];

// Parameterised messages. Captured numbers, units, names and engine text are copied
// unchanged; `tr` translates a captured English fragment that is itself a key.
// Each entry carries a sample used by the tests.
export const PATTERNS = [
  [/^Loading the calculation engine: (reading the asset list|verifying files|starting Python|loading numerical packages|loading the SIPI engine|starting)(.*?)… (\d+) s$/,
    (m, tr) => `계산 엔진을 불러오는 중: ${tr(m[1])}${m[2]}… ${m[3]}초`, 'Loading the calculation engine: verifying files 1.0 / 30.5 MB… 3 s'],
  [/^Calculating… (\d+) s$/, m => `계산 중… ${m[1]}초`, 'Calculating… 4 s'],
  [/^Last calculation (finished|failed) in ([\d.]+) s\.$/, m => `마지막 계산이 ${m[2]}초 만에 ${m[1] === 'finished' ? '끝났습니다' : '실패했습니다'}.`, 'Last calculation finished in 2.1 s.'],
  [/^(.+) · (in this browser|on this computer)$/, m => `${m[1]} · ${m[2] === 'in this browser' ? '이 브라우저' : '이 컴퓨터'}`, 'SIPI 0.1 · engine abc1234 · in this browser'],
  [/^Results from (.+), calculated (in this browser|on this computer)\.$/, m => `${m[1]} 결과, ${m[2] === 'in this browser' ? '이 브라우저' : '이 컴퓨터'}에서 계산.`, 'Results from SIPI 0.1, engine abc1234, calculated in this browser.'],
  [/^SIPI · (.+)$/, (m, tr) => `SIPI · ${tr(m[1])}`, 'SIPI · Loss & channel'],
  [/^Saved (.+)\. It holds the inputs and search settings, not a result\.$/, m => `${m[1]}을(를) 저장했습니다. 결과가 아니라 입력과 탐색 설정을 담고 있습니다.`, 'Saved sipi-width-search.json. It holds the inputs and search settings, not a result.'],
  [/^The current project has changes that are stored only in this browser and not exported\. (.+) anyway\?$/,
    (m, tr) => `현재 프로젝트에는 이 브라우저에만 저장되고 내보내지 않은 변경이 있습니다. 그래도 ${tr(m[1])}할까요?`, 'The current project has changes that are stored only in this browser and not exported. Open another project anyway?'],
  [/^Delete “(.*)” from this browser\? It is not in an exported file\.$/, m => `이 브라우저에서 “${m[1]}”을(를) 삭제할까요? 내보낸 파일에는 없는 설계입니다.`, 'Delete “B” from this browser? It is not in an exported file.'],
  [/^Exported at (.+)\. Later edits stay in this browser until you export again\.$/, m => `${m[1]}에 내보냈습니다. 이후 변경은 다시 내보낼 때까지 이 브라우저에만 남습니다.`, 'Exported at 10:00:00. Later edits stay in this browser until you export again.'],
  [/^Opened from (.+)\.$/, m => `${m[1]}에서 열었습니다.`, 'Opened from board.json.'],
  [/^Opened (.+) \((sipi\.[\w.-]+\/\d+)\)\. Calculate to produce a result\.$/, m => `${m[1]}(${m[2]})을(를) 열었습니다. 결과를 얻으려면 계산하세요.`, 'Opened a.json (sipi.template-section/2). Calculate to produce a result.'],
  [/^Opened (.+): (\d+) ports, (\d+) frequencies\.$/, m => `${m[1]}을(를) 열었습니다: 포트 ${m[2]}개, 주파수 ${m[3]}개.`, 'Opened thru.s4p: 4 ports, 11 frequencies.'],
  [/^Opened (.+)\.$/, m => `${m[1]}을(를) 열었습니다.`, 'Opened receipt.json.'],
  [/^Reading (.+)…$/, m => `${m[1]}을(를) 읽는 중…`, 'Reading board.json…'],
  [/^Design saved as (sipi\.[\w.-]+\/\d+)\. It holds inputs and the resolved mesh, not a result\.$/, m => `설계를 ${m[1]}(으)로 저장했습니다. 결과가 아니라 입력과 확정된 메시를 담고 있습니다.`, 'Design saved as sipi.template-section/2. It holds inputs and the resolved mesh, not a result.'],
  [/^Not (opened|exported|found|stored): ([\s\S]*?)( The current (design|project) is unchanged\.)?$/,
    m => `${{opened: '열지 못했습니다', exported: '내보내지 못했습니다', found: '찾지 못했습니다', stored: '저장하지 못했습니다'}[m[1]]}${m[3] ? ` (현재 ${m[4] === 'design' ? '설계' : '프로젝트'}는 바뀌지 않았습니다)` : ''}. ${engineNote(m[2])}`,
    'Not opened: unsupported schema The current project is unchanged.'],
  [/^Design “(.*)” is not an editable cross-section \(([\s\S]*)\)\. Open this project in the full workbench\.$/,
    m => `설계 “${m[1]}”은(는) 편집할 수 있는 단면이 아닙니다. 이 프로젝트는 전체 워크벤치에서 여세요. ${engineNote(m[2])}`, 'Design “A” is not an editable cross-section (unknown template). Open this project in the full workbench.'],
  [/^Browser storage is unavailable: ([\s\S]+)$/, m => `브라우저 저장소를 사용할 수 없습니다. ${engineNote(m[1])}`, 'Browser storage is unavailable: denied'],
  [/^Error: ([\s\S]+)$/, m => `오류. ${engineNote(m[1])}`, 'Error: invalid input'],
  [/^Calculating conductor loss with panel currents at (\d+) frequenc(?:y|ies)… (\d+) s(\..*)?$/,
    m => `패널 전류로 주파수 ${m[1]}개에서 도체 손실을 계산하는 중… ${m[2]}초${m[3] ? ' ' + (m[3].includes('Loading') ? '먼저 계산 엔진을 불러옵니다(약 10초).' : m[3].slice(1)) : ''}`, 'Calculating conductor loss with panel currents at 3 frequencies… 2 s'],
  [/^Conductor loss calculated at (\d+) frequenc(?:y|ies) in ([\d.]+) s\.(.*)$/,
    m => `주파수 ${m[1]}개에서 도체 손실을 ${m[2]}초 만에 계산했습니다.${m[3].includes('Engine memory released') ? ' 엔진 메모리를 해제했습니다. 다음 계산은 엔진을 다시 불러옵니다(약 10초).' : ''}`, 'Conductor loss calculated at 3 frequencies in 4.2 s.'],
  [/^(.*?) ?Loading the calculation engine first \(about 10 s\)\.$/, (m, tr) => `${m[1] ? tr(m[1]) + ' ' : ''}먼저 계산 엔진을 불러옵니다(약 10초).`, 'Calculating… Loading the calculation engine first (about 10 s).'],
  [/^(.*?) ?Engine memory released; the next calculation reloads the engine \(about 10 s\)\.$/, (m, tr) => `${m[1] ? tr(m[1]) + ' ' : ''}엔진 메모리를 해제했습니다. 다음 계산은 엔진을 다시 불러옵니다(약 10초).`, 'Impedance calculated for the current dimensions. Engine memory released; the next calculation reloads the engine (about 10 s).'],
  [/^Selected width ([\d.e+-]+) mm\. Initial ([\d.e+-]+) Ω; refined ([\d.e+-]+) Ω\. Both meet the requested target tolerance\.$/,
    m => `선택된 선폭 ${m[1]} mm. 처음 ${m[2]} Ω, 세밀한 확인 ${m[3]} Ω. 둘 다 요청한 목표 허용 오차를 만족합니다.`, 'Selected width 0.1234567 mm. Initial 100.01234 Ω; refined 100.02345 Ω. Both meet the requested target tolerance.'],
  [/^Target ([\d.e+-]+) Ω is outside the boundary results \(([\d.e+-]+)–([\d.e+-]+) Ω\)\. No width was selected\.$/,
    m => `목표 ${m[1]} Ω이 경계 결과(${m[2]}–${m[3]} Ω) 밖에 있습니다. 선폭을 선택하지 않았습니다.`, 'Target 100 Ω is outside the boundary results (80.000–95.000 Ω). No width was selected.'],
  [/^Width search: ([\d.e+-]+) Ω ± ([\d.e+-]+) Ω$/, m => `선폭 찾기: ${m[1]} Ω ± ${m[2]} Ω`, 'Width search: 100 Ω ± 0.1 Ω'],
  [/^Edit (relative permittivity|plane spacing|substrate height|trace gap|copper thickness|trace width)$/,
    m => `${{'relative permittivity': '비유전율', 'plane spacing': '평면 간격', 'substrate height': '유전체 높이', 'trace gap': '트레이스 간격', 'copper thickness': '동박 두께', 'trace width': '선폭'}[m[1]]} 편집`, 'Edit trace width'],
  [/^Load (.+) preset$/, (m, tr) => `${tr(m[1])} 예시 불러오기`, 'Load Surface pair preset'],
  [/^Design “(.*)” has an invalid (.+)\.$/, m => `설계 “${m[1]}”의 ${m[2]} 값이 잘못되었습니다.`, 'Design “A” has an invalid trace width.'],
  [/^Result: (.+)\.$/, (m, tr) => `결과: ${tr(m[1])}.`, 'Result: Differential impedance.'],
  [/^Enter (.+)\.$/, (m, tr) => `${tr(capital(m[1]))} 값을 입력하세요.`, 'Enter width.'],
  [/^(.+) needs a value\.$/, (m, tr) => `${tr(m[1])}에 값이 필요합니다.`, 'Width needs a value.'],
  [/^(.+) must be a number\.$/, (m, tr) => `${tr(m[1])}은(는) 숫자여야 합니다.`, 'Width must be a number.'],
  [/^Studies are not validated for (.+) here\.$/, (m, tr) => `여기서는 ${tr(capital(m[1]))}에 대한 분석이 검증되지 않았습니다.`, 'Studies are not validated for gap here.'],
  [/^Study: (\d+) samples, (\S+) to (\S+) ?(.*)\.$/, m => `분석: 샘플 ${m[1]}개, ${m[2]} ~ ${m[3]}${m[4] ? ' ' + m[4] : ''}.`, 'Study: 4 samples, 99.000 to 101.000 ohm.'],
  [/^Incomplete: (\d+) of (\d+) samples failed, so no summary is given\.$/, m => `미완료: 샘플 ${m[2]}개 중 ${m[1]}개가 실패해 요약을 표시하지 않습니다.`, 'Incomplete: 1 of 4 samples failed, so no summary is given.'],
  [/^A receipt does not record the engine that ran it; this page uses SIPI (.+)\.$/, m => `영수증에는 그것을 실행한 엔진이 기록되지 않습니다. 이 페이지는 SIPI ${m[1]}을(를) 씁니다.`, 'A receipt does not record the engine that ran it; this page uses SIPI 0.1.'],
  [/^Status (\w+)\. Input (sipi\.[\w.-]+\/\d+)(.*)$/, m => `상태 ${m[1]}. 입력 ${m[2]}${m[3]}`, 'Status complete. Input sipi.design/1.'],
  [/^This engine has no template “(.+)”\.$/, m => `이 엔진에는 “${m[1]}” 템플릿이 없습니다.`, 'This engine has no template “x”.'],
  [/^The template catalog could not be loaded: ([\s\S]+)$/, m => `템플릿 목록을 불러오지 못했습니다. ${engineNote(m[1])}`, 'The template catalog could not be loaded: network'],
  [/^(Pairs|Single lines|Unequal pairs) · (.+)$/, (m, tr) => `${tr(m[1])} · ${tr(m[2])}`, 'Pairs · microstrip'],
  [/^At most (\d+) frequencies\.$/, m => `주파수는 ${m[1]}개까지입니다.`, 'At most 64 frequencies.'],
  [/^Use 2 to (\d+) frequency points\.$/, m => `주파수 점은 2–${m[1]}개로 하세요.`, 'Use 2 to 64 frequency points.'],
  [/^The matched grid has (\d+) points; at most (\d+) are extracted\.$/, m => `파일 격자의 점이 ${m[1]}개입니다. 최대 ${m[2]}개까지만 계산합니다.`, 'The matched grid has 200 points; at most 64 are extracted.'],
  [/^Enter (\d+) port names, separated by commas\.$/, m => `포트 이름 ${m[1]}개를 쉼표로 구분해 입력하세요.`, 'Enter 4 port names, separated by commas.'],
  [/^Line calculated at (\d+) frequencies\.$/, m => `주파수 ${m[1]}개에서 선로를 계산했습니다.`, 'Line calculated at 11 frequencies.'],
  [/^Cascade calculated: (\d+) ports\.$/, m => `캐스케이드를 계산했습니다: 포트 ${m[1]}개.`, 'Cascade calculated: 4 ports.'],
  [/^Cascade of (\d+)$/, m => `${m[1]}개 캐스케이드`, 'Cascade of 2'],
  [/^Line (.+) · ([\d.e+-]+) mm$/, m => `선로 ${m[1]} · ${m[2]} mm`, 'Line A · 100.0 mm'],
  [/^(.+) · mm$/, (m, tr) => tr(m[1]) === m[1] ? null : `${tr(m[1])} · mm`, 'Left top width · mm'],
  [/^(\d+) templates$/, m => `템플릿 ${m[1]}개`, '72 templates'],
  [/^(.+) — (\d+) ports, (\S+) GHz, (\d+) points, reference (.+) Ω$/, (m, tr) => `${tr(m[1])} — 포트 ${m[2]}개, ${m[3]} GHz, 점 ${m[4]}개, 기준 임피던스 ${m[5]} Ω`, 'Line Design 1 · 100.0 mm — 4 ports, 0.1000–20.00 GHz, 5 points, reference 50 Ω'],
  [/^([\s\S]+?) Showing single-ended S only\.$/, m => `단일 종단 S만 표시합니다. ${engineNote(m[1])}`, 'Port map is not valid. Showing single-ended S only.'],
  [/^(\d+) ports: (.+?)\. Reference (.+?) Ω(?: \(changed to (.+?) Ω on request\))?(?:\. Engine (.*?))?\.?$/,
    m => `포트 ${m[1]}개: ${m[2]}. 기준 임피던스 ${m[3]} Ω${m[4] ? ` (요청에 따라 ${m[4]} Ω로 변경)` : ''}${m[5] !== undefined ? `. 엔진 ${m[5]}` : ''}.`,
    '4 ports: near:positive, near:negative, far:positive, far:negative. Reference 45, 45, 45, 45 Ω (changed to 45 Ω on request). Engine 0.1.0.'],
  [/^([\s\S]+?) Export the project to keep it\.$/, (m, tr) => `${tr(m[1])} 보관하려면 프로젝트를 내보내세요.`, 'Browser storage is unavailable. Export the project to keep it.'],
  [/^(.+) loaded\. Calculate to check these example dimensions\.$/, (m, tr) => `${tr(m[1])} 예시를 불러왔습니다. 계산해서 예시 치수를 확인하세요.`, 'Surface pair loaded. Calculate to check these example dimensions.'],
  [/^(.+?) These are the two boundary samples, not a guarantee that another range can reach the target\. Your inputs have not been changed\.$/,
    (m, tr) => `${tr(m[1])} 이 값은 두 경계에서 계산한 것일 뿐, 다른 범위에서 목표에 닿는다는 보장은 아닙니다. 입력은 바뀌지 않았습니다.`, 'Try a larger maximum width, or review the target and stackup. These are the two boundary samples, not a guarantee that another range can reach the target. Your inputs have not been changed.'],
  [/^(.+?) (\S+)( mm)?: initial (\S+) Ω, refined (\S+) Ω \(target (\S+) Ω\)\. Both meet the requested tolerance\.$/,
    (m, tr) => `${tr(m[1])} ${m[2]}${m[3] ?? ''}: 처음 ${m[4]} Ω, 세밀한 확인 ${m[5]} Ω (목표 ${m[6]} Ω). 둘 다 요청한 허용 오차를 만족합니다.`, 'Left width 0.2345 mm: initial 99.9800 Ω, refined 100.0100 Ω (target 100 Ω). Both meet the requested tolerance.'],
  [/^(.+) set to the found value\. Calculate to produce a result for it\.$/, (m, tr) => `${tr(m[1])}을(를) 찾은 값으로 바꿨습니다. 결과를 얻으려면 계산하세요.`, 'Left width set to the found value. Calculate to produce a result for it.'],
  [/^(.+) set from the computer's result\. Calculate to produce a result here\.$/, (m, tr) => `${tr(m[1])}을(를) 컴퓨터 결과 값으로 바꿨습니다. 여기서 결과를 얻으려면 계산하세요.`, "Gap set from the computer's result. Calculate to produce a result here."],
  [/^(\d+) samples: (\S+) to (\S+) Ω, mean (\S+) Ω, sample standard deviation (\S+) Ω\.$/,
    m => `샘플 ${m[1]}개: ${m[2]} ~ ${m[3]} Ω, 평균 ${m[4]} Ω, 표본 표준편차 ${m[5]} Ω.`, '4 samples: 99.000 to 101.000 Ω, mean 100.000 Ω, sample standard deviation 0.816 Ω.'],
  [/^(.+?) (\S+): (\S+) (.*), refined (\S+) \(target (\S+)\)\.$/, (m, tr) => `${tr(m[1])} ${m[2]}: ${m[3]} ${m[4]}, 세밀한 확인 ${m[5]} (목표 ${m[6]}).`, 'Left width 0.2345: 99.9800 ohm, refined 100.0100 (target 100).'],
  [/^(.+) added to the cascade as network (\d+)\.$/, m => `${m[1]}을(를) 캐스케이드의 ${m[2]}번째 네트워크로 추가했습니다.`, 'thru.s4p added to the cascade as network 2.'],
];

// An engine message the dictionary does not know: the original words, then a Korean note.
export function engineNote(message) {
  const text = String(message ?? '').trim();
  const known = lookup(text);
  return known ?? `${text} (엔진 원문 메시지입니다. 입력값과 단위를 확인한 뒤 다시 시도하세요.)`;
}
export function localizeError(message, lang = current) {
  return lang === 'ko' ? engineNote(message) : String(message);
}
const capital = s => s.charAt(0).toUpperCase() + s.slice(1);

const KO = new Map(STRINGS);
function lookup(text) {
  if (KO.has(text)) return KO.get(text);
  for (const [pattern, render] of PATTERNS) {
    const m = pattern.exec(text);
    const result = m && render(m, s => lookup(s) ?? s);
    if (result) return result;
  }
  return null;
}
// The Korean text for an English interface string, or null when it has no entry.
export function translate(text) {
  const trimmed = String(text).trim();
  if (!trimmed || !/[A-Za-z]/.test(trimmed)) return null;
  const result = lookup(trimmed);
  return result === null ? null : String(text).replace(trimmed, () => result);
}
// For strings the modules pass to browser dialogs (confirm).
export function t(text) { return current === 'ko' ? translate(text) ?? text : text; }

// ---- Language choice ----
export function preferredLanguage(stored, browserLanguages = []) {
  if (LANGUAGES.includes(stored)) return stored;
  for (const tag of browserLanguages) {
    const base = String(tag).toLowerCase().split('-')[0];
    if (LANGUAGES.includes(base)) return base;
  }
  return 'en';
}
function storedLanguage() { try { return localStorage.getItem(STORAGE_KEY); } catch { return null; } }
function storeLanguage(lang) { try { localStorage.setItem(STORAGE_KEY, lang); } catch { /* the choice lasts for this page */ } }
let current = 'en';
export const language = () => current;

// ---- DOM translation (Korean mode only) ----
const ATTRIBUTES = ['placeholder', 'aria-label', 'title', 'label'];
const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'CODE', 'PRE']);
const texts = new WeakMap();   // Text node -> {en, ko}
const attrs = new WeakMap();   // Element -> {name: {en, ko}}
let observer = null;

const skipped = node => {
  for (let el = node.nodeType === 1 ? node : node.parentElement; el; el = el.parentElement) {
    if (SKIP.has(el.tagName) || el.hasAttribute?.('data-i18n-skip')) return true;
  }
  return false;
};
const errorArea = el => Boolean(el?.closest?.('.error, [role="alert"]'));
function translateText(node) {
  if (skipped(node)) return;
  const seen = texts.get(node);
  if (seen && node.data === seen.ko) return;
  const en = node.data;
  let ko = translate(en);
  if (ko === null && errorArea(node.parentElement) && /[A-Za-z]{3}/.test(en)) ko = en.replace(en.trim(), engineNote(en));
  if (ko === null) { texts.delete(node); return; }
  texts.set(node, {en, ko});
  if (node.data !== ko) node.data = ko;
}
function translateAttribute(el, name) {
  if (skipped(el)) return;
  const value = el.getAttribute(name); if (value === null) return;
  const saved = attrs.get(el) ?? {};
  if (saved[name] && value === saved[name].ko) return;
  const ko = translate(value);
  if (ko === null) { delete saved[name]; return; }
  saved[name] = {en: value, ko}; attrs.set(el, saved);
  if (value !== ko) el.setAttribute(name, ko);
}
function walk(root, visit) {
  if (root.nodeType === 3) return visit.text(root);
  if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
  if (root.nodeType === 1) visit.element(root);
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) n.nodeType === 3 ? visit.text(n) : visit.element(n);
}
const toKorean = {text: translateText, element: el => { for (const a of ATTRIBUTES) if (el.hasAttribute(a)) translateAttribute(el, a); }};
const toEnglish = {
  text: n => { const s = texts.get(n); if (s && n.data === s.ko) n.data = s.en; texts.delete(n); },
  element: el => { const s = attrs.get(el); if (!s) return; for (const [a, v] of Object.entries(s)) if (el.getAttribute(a) === v.ko) el.setAttribute(a, v.en); attrs.delete(el); },
};
export function translateTree(root) { walk(root, toKorean); }
function observe() {
  observer ??= new MutationObserver(records => {
    for (const r of records) {
      if (r.type === 'characterData') translateText(r.target);
      else if (r.type === 'attributes') r.attributeName === 'class' ? r.target.childNodes.forEach(n => n.nodeType === 3 && translateText(n)) : translateAttribute(r.target, r.attributeName);
      else r.addedNodes.forEach(n => walk(n, toKorean));
    }
  });
  observer.observe(document.documentElement, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: [...ATTRIBUTES, 'class']});
}

export function setLanguage(lang, {store = true} = {}) {
  current = LANGUAGES.includes(lang) ? lang : 'en';
  if (store) storeLanguage(current);
  document.documentElement.lang = current;
  if (current === 'ko') { translateTree(document.documentElement); observe(); }
  else { observer?.disconnect(); observer = null; walk(document.documentElement, toEnglish); }
  const toggle = document.getElementById('lang-toggle');
  if (toggle) {
    toggle.textContent = current === 'ko' ? 'English' : '한국어';
    toggle.setAttribute('lang', current === 'ko' ? 'en' : 'ko');
    toggle.setAttribute('aria-label', current === 'ko' ? 'Switch to English' : '한국어로 전환');
  }
  document.dispatchEvent(new CustomEvent('sipi-language', {detail: current}));
  return current;
}
// Called once by the application shell.
export function startLanguage() {
  const lang = preferredLanguage(storedLanguage(), navigator.languages?.length ? navigator.languages : [navigator.language]);
  setLanguage(lang, {store: false});
  document.getElementById('lang-toggle')?.addEventListener('click', () => setLanguage(current === 'ko' ? 'en' : 'ko'));
  return lang;
}
