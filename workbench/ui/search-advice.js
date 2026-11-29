// Guidance for a width search that failed its refined check, read from the engine's own
// history (no new calculation, the engine message stays as written). The search finds
// the root on the search mesh and checks it on a separate refined mesh; it fails when
// |Z_refined − target| > tolerance. The shift between the two meshes at the same width
// tells how large a tolerance would have accepted the result.
export function refinementAdvice(history, target) {
  if (!Array.isArray(history) || !Number.isFinite(target)) return null;
  const refined = [...history].reverse().find(r => r.stage === 'refinement' && Number.isFinite(r.impedance) && Number.isFinite(r.parameter));
  if (!refined) return null;
  const searched = history.filter(r => r.stage === 'search' && Number.isFinite(r.impedance) && Number.isFinite(r.parameter));
  if (!searched.length) return null;
  // The refined check runs at the found width; take the search row there (or the nearest).
  const search = searched.reduce((best, r) => Math.abs(r.parameter - refined.parameter) < Math.abs(best.parameter - refined.parameter) ? r : best);
  const shift = refined.impedance - search.impedance, residual = Math.abs(search.impedance - target);
  return {parameter: refined.parameter, search_ohm: search.impedance, refined_ohm: refined.impedance, shift_ohm: shift,
    residual_ohm: residual, miss_ohm: Math.abs(refined.impedance - target), needed_ohm: residual + Math.abs(shift), same_width: search.parameter === refined.parameter};
}
export function adviceText(a, unit = 'mm') {
  const x = unit === 'mm' ? `${(a.parameter * 1e3).toPrecision(4)} mm` : a.parameter.toPrecision(4);
  return `Refinement shift ${a.shift_ohm.toFixed(3)} Ω at ${x} (refined minus search mesh); search residual ${a.residual_ohm.toFixed(3)} Ω. A tolerance of at least residual + shift ≈ ${a.needed_ohm.toFixed(2)} Ω would accept this width. The tolerance setting is not changed here.`;
}
