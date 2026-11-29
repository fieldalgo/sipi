# Loss & channel module

[한국어](CHANNEL.ko.md)

Tab 2 of the application shell (`#/channel`) shows networks the engine
calculates or reads. Every number comes from the engine; the page draws the
returned arrays.

- **Model line from the current design** builds a `sipi.transmission-line/8`
  document from the active design's cross-section (as the engine resolves it, so
  automatic boxes follow the design's version), with a frequency grid of 2–201
  points or the exact grid of an opened network, a length, a reference impedance
  and one surface metal (conductivity, smooth or Hammerstad roughness, ground
  thickness). It shows R, L, G and C per metre at each frequency and the line's
  S-parameters. The cross-section model is quasi-TEM; check its validity at the
  highest frequency.
- **Touchstone file** reads an `.sNp` file with the engine's strict parser. The
  port count comes from the file name and the port names are entered in the
  file's own order; naming does not rewire a fixture. Nothing is interpolated or
  renormalised.
- **View**: |S| in dB and phase for chosen entries; with four ports in an
  explicit near +, near −, far +, far − order and equal references, the engine's
  mixed-mode S (`d_near`, `d_far`, `c_near`, `c_far`) and NEXT/FEXT from the
  near + port. **Change reference** renormalises only when asked. Magnitudes
  below −300 dB are drawn at that floor; exported S is not clipped.
- **Export .sNp** writes the engine's Touchstone 2.0 text of the single-ended
  network shown (after a requested reference change).
- **Cascade** joins networks in order through explicit port pairs as a
  `sipi.network-assembly/2` document. Frequencies must match exactly and joined
  ports need identical references; the engine refuses anything else. Remaining
  ports get explicit unique names.

Not included: group delay (the engine has no group-delay function; differentiating
phase in the page would be a new numerical quantity), saving a measurement-model
comparison (planned with the engine's comparison document), and saving channel
networks in projects.

The adapter action `network-view` returns these display arrays for a Touchstone
source or a network the engine returned. Check with
`node --test workbench/tests/channel.test.mjs`,
`node workbench/tests/channel-browser.mjs STAGED_DIR` and
`python -m pytest -q workbench/tests/test_network_view.py`.
