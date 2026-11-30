// Guidance for a width search that failed its refined check, read from the engine's own
// history (no new calculation, the engine message stays as written). The search stops
// with |Z_search − target| ≤ search tolerance on its search mesh and then needs
// |Z_refined − target| ≤ tolerance on a separately refined mesh. With the drift
// d = Z_refined − Z_search at the found width, the check is certain to pass when
// |d| ≤ tolerance − search tolerance. So:
//  * search tolerance = tolerance / 2 (the adapter's choice for every template when the
//    request names none): a tolerance ≥ 2|d| guarantees a pass at this drift;
//  * an explicit search tolerance below the tolerance (a reopened design): tolerance ≥
//    search tolerance + |d|;
//  * an explicit search tolerance equal to the tolerance (a design saved before the
//    half-tolerance rule): no tolerance guarantees a pass, so residual + |d| is shown as
//    a reference value only.
// The drift at another width can differ. Settings are not changed here.

// The tolerance and search tolerance of a design request, as the adapter resolves them
// (workbench/desktop/engine.py design_inputs; kept equal by tests/test_cost_table.py).
export function searchTolerances(request) {
  const design = request?.design ?? {};
  const tolerance = Number.isFinite(design.tolerance) ? design.tolerance : 0.1;
  const explicit = Number.isFinite(design.search_tolerance);
  return {tolerance, search_tolerance: explicit ? design.search_tolerance : tolerance / 2, explicit};
}

export function refinementAdvice(history, request) {
  const target = request?.design?.target;
  if (!Array.isArray(history) || !Number.isFinite(target)) return null;
  const refined = [...history].reverse().find(r => r.stage === 'refinement' && Number.isFinite(r.impedance) && Number.isFinite(r.parameter));
  if (!refined) return null;
  const searched = history.filter(r => r.stage === 'search' && Number.isFinite(r.impedance) && Number.isFinite(r.parameter));
  if (!searched.length) return null;
  // The refined check runs at the found width; take the search row there (or the nearest).
  const search = searched.reduce((best, r) => Math.abs(r.parameter - refined.parameter) < Math.abs(best.parameter - refined.parameter) ? r : best);
  const drift = refined.impedance - search.impedance, residual = Math.abs(search.impedance - target);
  const {tolerance, search_tolerance, explicit} = searchTolerances(request);
  const half = !explicit && search_tolerance < tolerance;
  const mode = search_tolerance >= tolerance ? 'reference' : half ? 'half' : 'fixed';
  const needed = mode === 'half' ? 2 * Math.abs(drift) : mode === 'fixed' ? search_tolerance + Math.abs(drift) : residual + Math.abs(drift);
  return {parameter: refined.parameter, search_ohm: search.impedance, refined_ohm: refined.impedance, shift_ohm: drift,
    residual_ohm: residual, miss_ohm: Math.abs(refined.impedance - target), needed_ohm: needed, mode,
    tolerance_ohm: tolerance, search_tolerance_ohm: search_tolerance, same_width: search.parameter === refined.parameter};
}

export function adviceText(a, unit = 'mm') {
  const x = unit === 'mm' ? `${(a.parameter * 1e3).toPrecision(4)} mm` : a.parameter.toPrecision(4);
  const head = `Refinement shift ${a.shift_ohm.toFixed(3)} Ω at ${x} (refined minus search mesh); search residual ${a.residual_ohm.toFixed(3)} Ω.`;
  const rule = a.mode === 'half'
    ? `The search stops at half the tolerance, so a tolerance of at least 2 × shift ≈ ${a.needed_ohm.toFixed(2)} Ω guarantees the refined check at this shift.`
    : a.mode === 'fixed'
      ? `With search tolerance ${a.search_tolerance_ohm.toFixed(3)} Ω, a tolerance of at least search tolerance + shift ≈ ${a.needed_ohm.toFixed(2)} Ω guarantees the refined check at this shift.`
      : `The saved search tolerance of this design equals its tolerance, so no tolerance guarantees the refined check; for reference, residual + shift ≈ ${a.needed_ohm.toFixed(2)} Ω would have accepted this width.`;
  return `${head} ${rule} The shift can differ at another width. The tolerance setting is not changed here.`;
}

// The adapter searches coupled_coated_unbacked_coplanar on its finer automatic mesh and runs
// the search once more on the coarser mesh only when the refined check stopped at the
// point limit; the reply then carries mesh_retry. One line says so on the page.
export const RETRY_NOTE = 'The first search stopped at the mesh point limit in its refined check, so it ran again on the coarser search mesh; this took longer.';
export const retryNote = design => design?.mesh_retry ? RETRY_NOTE : '';
