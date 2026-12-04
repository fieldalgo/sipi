# Glossary of terms (English and Korean)

[한국어](../../locales/ko/pages/packages/sipi/glossary.md)

The terms of the SIPI documentation with their standard Korean translation.
Korean pages use the standard term; the variants in the third column are not
used in Korean prose (code, identifiers and quoted output are exempt).
`python tools/doc_terms.py --check` reports any that appear, and `--fix`
replaces them. Add a row here and on the Korean page together: the tool
requires both tables to list the same terms.

| English | Korean standard | Not used in Korean | Meaning | See |
|---|---|---|---|---|
| box (computational box) | `상자` | `박스` | The finite rectangle around a cross-section in which the field is solved; its walls are open or grounded. | [design](design.md) |
| box rule | `상자 규칙` | — | The rule (`v1` or `v2`) that sets a template's default box size. | [design](design.md) |
| open wall | `열린 벽` | `개방 벽` | A box wall with zero normal electric displacement (an insulator). | [overview](overview.md) |
| mesh | `메시` | `메쉬` | The triangulation of the cross-section on which the field is solved. | [default mesh](default-mesh.md) |
| mesh node | `절점` | — | A vertex of the mesh. A circuit or network node is 노드. | [default mesh](default-mesh.md) |
| refinement, refine | `세분` | `세분화`, `정밀화` | Making the mesh (or panels) finer to check how much a result changes. | [default mesh](default-mesh.md) |
| relative permittivity (εr) | `상대 유전율` | `상대유전율` | Permittivity divided by that of vacuum; 유전율 alone is used when the meaning is clear. | [dielectrics](dielectrics.md) |
| effective permittivity (εeff) | `유효 유전율` | `실효 유전율`, `유효유전율` | The permittivity of a uniform medium that would give the line's propagation speed. | [overview](overview.md) |
| loss tangent (tan δ) | `손실 탄젠트` | `손실탄젠트` | Ratio of the imaginary to the real part of the permittivity. | [dielectrics](dielectrics.md) |
| causal (model) | `인과` | — | A material model whose response cannot precede its cause; its real and imaginary parts are linked. | [dielectrics](dielectrics.md) |
| conductivity (σ) | `전도도` | `전도율`, `도전율` | Electrical conductivity of a metal, in S/m. | [conductor](conductor.md) |
| skin depth | `표피 깊이` | `표피깊이`, `스킨 깊이`, `침투 깊이` | Depth at which an AC current density in a good conductor falls by 1/e. | [conductor](conductor.md) |
| capacitance | `정전용량` | `커패시턴스`, `캐패시턴스` | Charge per volt; per metre for a line (C, C0), in farads for a lumped part. | [overview](overview.md) |
| conductance (G) | `컨덕턴스` | — | Per-metre shunt conductance of a line from dielectric loss. | [network](network.md) |
| characteristic impedance | `특성 임피던스` | `특성임피던스` | Ratio of voltage to current of a wave travelling on a line (Z0). | [overview](overview.md) |
| reference impedance | `기준 임피던스` | `참조 임피던스` | The port impedance to which S-parameters are referred. | [network](network.md) |
| renormalize | `재정규화` | `재규격화` | Re-express S-parameters for other reference impedances. | [network](network.md) |
| propagation constant | `전파 상수` | `전파상수` | γ = α + jβ of a line mode. | [line model](line_model.md) |
| insertion loss | `삽입 손실` | `삽입손실` | `−20 log10(abs(S21))` in dB. | [network](network.md) |
| return loss | `반사 손실` | `반사손실`, `리턴 로스` | `−20 log10(abs(S11))` in dB. | [network](network.md) |
| mixed mode | `혼합 모드` | `혼합모드` | Differential and common ports formed from pairs of single-ended ports. | [network](network.md) |
| differential | `차동` | `디퍼렌셜` | The mode in which the two conductors of a pair carry opposite voltages. | [network](network.md) |
| common mode | `공통 모드` | `공통모드` | The mode in which the two conductors of a pair carry the same voltage. | [network](network.md) |
| even/odd modes | `even/odd 모드` | `짝/홀 모드` | The two modes of a symmetric pair, as returned by `even_odd()`. | [overview](overview.md) |
| odd mode | `odd 모드` | `홀 모드` | The antisymmetric mode of a symmetric pair; Zdiff = 2 Zodd. | [overview](overview.md) |
| even mode | `even 모드` | `짝 모드` | The symmetric mode of a symmetric pair; Zcommon = Zeven / 2. | [overview](overview.md) |
| crosstalk (NEXT, FEXT) | `누화` | `크로스토크` | Coupling from an aggressor into a victim at the near or far end. | [termination](termination.md) |
| termination | `종단` | `터미네이션` | The source or load impedance connected at a port. | [termination](termination.md) |
| harmonic | `고조파` | `하모닉` | An integer multiple of the fundamental frequency of a periodic signal. | [periodic](periodic.md) |
| coplanar | `코플래너` | `공면` | With ground conductors beside the signal on the same layer. | [design](design.md) |
| ground | `접지` | `그라운드` | A reference conductor at zero potential. | [overview](overview.md) |
| trace | `트레이스` | — | A conductor drawn on a layer; a signal line (신호선) is a trace that carries a signal. | [overview](overview.md) |
| stackup | `적층` | `스택업` | The sequence of dielectric layers and their thicknesses. | [overview](overview.md) |
| sample (statistics) | `표본` | `샘플` | One drawn set of parameter values in a study, or one value of a sampled time or frequency grid. | [study](study.md) |
| sampling | `표집` | `샘플링` | Drawing samples from a stated distribution. | [study](study.md) |
| tolerance (manufacturing) | `공차` | — | The allowed variation of a manufactured dimension or material value. | [study](study.md) |
| tolerance (numerical) | `허용오차` | `허용 오차` | The allowed difference of a computed value, e.g. of a search or a comparison. | [design](design.md) |
| yield | `수율` | — | The fraction of manufactured parts within limits, with a confidence bound. | [yield](yield.md) |
| receipt | `영수증` | — | The saved record of one run: canonical input, controls, request identity and result. | [cli](cli.md) |
| partition (CI) | `묶음` | `샤드` | One of the parts into which the test suite is divided for continuous validation. | [development](../../development.md) |
| eye (eye diagram) | `아이` | `아이패턴` | The overlay of received bits at one sampling phase; its opening is the margin for a decision. | [eye diagram](eye_diagram.md) |
| unit interval (UI) | `단위 간격` | — | The duration of one symbol, 1/(symbol rate). | [eye engine](eye_engine.md) |
| pulse response | `펄스 응답` | `펄스응답` | The received voltage per volt for one isolated one-UI bit. | [eye engine](eye_engine.md) |
| precursor | `선행 응답` | `프리커서` | Response before t = 0; a warning sign of a non-causal model or a wrapped tail. | [eye engine](eye_engine.md) |
| main cursor | `주 커서` | `메인 커서` | The largest sample of the pulse response, where a bit is decided. | [eye diagram](eye_diagram.md) |
| post-cursor | `후행 커서` | `포스트커서`, `포스트 커서` | Samples of the pulse one or more UI after the main cursor; they cause intersymbol interference. | [eye diagram](eye_diagram.md) |
| bit eye | `비트 아이` | — | The eye of one repeating bit pattern, without noise. | [eye diagram](eye_diagram.md) |
| peak distortion | `피크 왜곡` | — | The worst case over all bit sequences: the noiseless eye at BER 0. | [eye diagram](eye_diagram.md) |
| statistical eye | `통계 아이` | `통계적 아이` | The eye of random bits with noise and jitter, as a BER map over phase and threshold. | [eye diagram](eye_diagram.md) |
| bit error rate (BER) | `비트 오류율` | `비트 에러율`, `비트오류율` | The probability that a decided bit is wrong. | [eye diagram](eye_diagram.md) |
| jitter | `지터` | — | Timing error of a sampling clock or of transmitted edges, in UI. | [eye diagram](eye_diagram.md) |
| sampling (of a signal) | `표본화` | — | Taking a signal's value at sample times; statistical sampling is 표집. | [eye engine](eye_engine.md) |
| equalization (FFE, CTLE, DFE) | `등화` | `이퀄라이제이션`, `이퀄라이징` | Shaping the transmitted or received signal to undo channel loss and intersymbol interference. | [eye diagram](eye_diagram.md) |
| aggressor | `공격자` | `어그레서` | An interfering signal and its pulse at the victim's receiver; the line that carries it is 공격선. | [eye diagram](eye_diagram.md) |
| victim | `피해선` | `빅팀` | The line whose eye is evaluated in the presence of aggressors. | [eye diagram](eye_diagram.md) |
| level mismatch (RLM) | `준위 불일치` | `레벨 불일치` | Unequal spacing of PAM4 levels; RLM = 3e for inner levels at ±e. | [eye diagram](eye_diagram.md) |
