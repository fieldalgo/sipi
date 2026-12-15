// The drawing is a dimension guide. Coordinates are schematic and each dimension
// uses the face or layer specified by the template, independently of its scale.
export function dimensionDrawing(section, parameters) {
  const names = new Set(parameters.map(p => p.name));
  const {family, id} = section;
  if (family === 'other') return {shapes:'', guides:new Map()};
  const buried = family.endsWith('stripline');
  const broadside = family === 'broadside_stripline';
  const unbacked = family === 'unbacked_coplanar';
  const paired = section.arrangement !== 'Single trace';
  const coplanar = names.has('ground_width');
  const layered = names.has('lower_height');
  const middle = names.has('middle_height');
  const split = names.has('gap_lower_height');
  const conformal = names.has('coating_thickness');
  const coated = conformal || names.has('coating_height');
  const cutout = names.has('cutout_width');
  const captions = {width:'Signal width', thickness:'Signal copper thickness',
    gap:broadside?'Vertical trace gap':paired?'Signal-to-signal gap':'Signal-to-ground gap',
    ground_gap:'Signal-to-ground gap', ground_width:'Side ground width'};
  const left = 48, right = 510, top = buried ? 44 : 134, bottom = 244;
  const signalBase = buried ? (middle || id === 'offset_stripline' ? 162 : 143) : top;
  const metal = 15;
  const interfaceY = buried ? signalBase : (top + bottom) / 2;
  const shapes = [], guides = new Map();
  const rect = (x, y, w, h, cls) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" class="xs-${cls}"/>`;
  const h = (a, b, face, at) => ({axis:'h', a, b, face, at});
  const v = (a, b, face, at) => ({axis:'v', a, b, face, at});
  function guide(name, symbol, description, mark, overview = false) {
    if (names.has(name)) guides.set(name, {name, symbol, caption:captions[name], description, mark, overview});
  }
  function dielectric(key, index, y, end, cls) {
    const layer = key || 'substrate';
    shapes.push(`<g data-material="${layer}">${rect(left, y, right-left, end-y, cls)}</g>`);
    const prefix = key ? key + '_' : '';
    const mark = {axis:'area', layer, x:left, y, w:right-left, h:end-y};
    guide(prefix+'eps_r', 'εr'+index, 'Relative permittivity of the highlighted dielectric.', mark);
    guide(prefix+'tan_delta', 'tan δ'+index, 'Loss tangent of the highlighted dielectric.', mark);
  }
  // In a broadside pair the dielectric interfaces meet the two facing copper surfaces.
  const upperBase = 105, lowerBase = 183, gapBottom = lowerBase-metal;
  if (broadside && layered) {
    dielectric('upper','ᵤ',top,upperBase,'core');
    if (split) {
      dielectric('gap_upper','g₂',upperBase,135,'bond');
      dielectric('gap_lower','g₁',135,gapBottom,'lower');
    } else dielectric('gap','g',upperBase,gapBottom,'bond');
    dielectric('lower','ₗ',gapBottom,bottom,'lower');
  } else if (layered) {
    dielectric('upper',middle?'₃':'₂',top,middle?93:interfaceY,'core');
    if (middle) dielectric('middle','₂',93,interfaceY,'bond');
    dielectric('lower','₁',interfaceY,bottom,'lower');
  } else dielectric('','',top,bottom,'core');

  if (buried) shapes.push(rect(left,top-5,right-left,5,'ground'));
  if (!unbacked) shapes.push(rect(left,bottom,right-left,5,'ground'));

  const signals = broadside ? [[245,345,upperBase,'upper'],[202,312,lowerBase,'lower']]
    : paired ? [[196,266,signalBase,'left'],[314, names.has('right_width')?368:384,signalBase,'right']]
    : [[228,323,signalBase,'']];
  const grounds = coplanar ? [[left,149,signalBase],[426,right,signalBase]] : [];
  if (id.includes('one_sided')) grounds.shift();
  // Keep the drawing representative of a possible signed offset or taper. The
  // resolved drawing in the workbench uses the actual coordinates from the engine.
  if (broadside && !names.has('lower_width')) signals[0][1] = signals[0][0]+110;
  const coatingTop = conformal ? top-7 : top-33;
  if (coated) {
    const pieces = [rect(left,coatingTop,right-left,top-coatingTop,'mask')];
    if (conformal) {
      for (const [a,b,base] of [...signals,...grounds])
        pieces.push(rect(Math.max(left,a-7),base-metal-7,Math.min(right,b+7)-Math.max(left,a-7),metal+7,'mask'));
    }
    shapes.push(`<g class="dim-coating">${pieces.join('')}</g>`);
    const mark = {axis:'coating', y:coatingTop};
    guide('coating_eps_r','εrc','Relative permittivity of the coating around the copper.',mark);
    guide('coating_tan_delta','tan δc','Loss tangent of the coating around the copper.',mark);
    guide('coating_height','Hc','From the substrate surface to the flat top of the coating, including the copper.',v(coatingTop,top,119,119));
    guide('coating_thickness','Tc','Coating thickness measured normal to the copper surface.',v(top-metal-7,top-metal,signals[0][0]+18,signals[0][0]+18));
  }
  for (const [a,b,base] of grounds) shapes.push(rect(a,base-metal,b-a,metal,'ground'));
  if (cutout) {
    shapes.push(rect(left,interfaceY-6,140,6,'ground'), rect(370,interfaceY-6,right-370,6,'ground'));
    guide('cutout_width','Wc','Opening between the two inner reference-plane strips.',h(left+140,370,interfaceY,interfaceY+22),true);
    guide('plane_width','Wp','Width of one remaining inner reference-plane strip.',h(left,left+140,interfaceY,interfaceY+22));
    guide('plane_thickness','Tp','Copper thickness of the inner reference-plane strip.',v(interfaceY-6,interfaceY,left+140,left+152));
  }
  for (const [a,b,base,side] of signals) {
    const prefix = side && names.has(side+'_width') ? side+'_' : '';
    const suffix = {left:'ₗ',right:'ᵣ',lower:'ₗ',upper:'ᵤ'}[side] ?? '';
    const sub = prefix ? suffix : '';
    const inset = /tapered|split_gap/.test(id) ? 7 : 0;
    shapes.push(`<polygon class="xs-trace" points="${a},${base} ${b},${base} ${b-inset},${base-metal} ${a+inset},${base-metal}"/>`);
    if (guides.has(prefix+'width')) continue; // Both equal traces use the same inputs.
    const at = broadside && side==='lower' ? base+24 : base-metal-22;
    const inner = broadside && side==='lower' ? base+24 : base-metal-27;
    guide(prefix+'width','W'+sub,'Width across the bottom face of the indicated signal trace.',h(a,b,base,at),true);
    guide(prefix+'top_width','Wt'+sub,'Width across the top face of the indicated signal trace.',h(a+inset,b-inset,base-metal,inner));
    guide(prefix+'thickness','T'+sub,'From the bottom face to the top face of the signal copper.',v(base-metal,base,b,b+10),!broadside && !prefix);
  }
  const first = signals[0], last = signals[signals.length-1];
  if (coplanar) {
    const [a,b,base] = grounds[0];
    const oneSide = grounds.length === 1;
    const gapName = paired ? 'ground_gap' : 'gap';
    guide(gapName,'G','Clearance from the outer signal edge to the nearest side ground, at the bottom face.',oneSide?h(last[1],a,base,base-metal-22):h(b,first[0],base,base-metal-22),true);
    guide('ground_width','Wg','Width of one copper ground strip beside the signal.',h(a,b,base,base-metal-22),true);
    guide('ground_thickness','Tg','Thickness of the copper ground strip beside the signal.',v(base-metal,base,a+20,a+20));
  }
  if (broadside) {
    guide('gap','S','Vertical clearance between the facing copper surfaces.',v(upperBase,gapBottom,345,365),true);
    const lowerCenter=(last[0]+last[1])/2, upperCenter=(first[0]+first[1])/2;
    guide('offset','Δx','Horizontal displacement of the upper trace centre relative to the lower trace centre.',h(lowerCenter,upperCenter,upperBase,upperBase+24));
    guide('gap_lower_height','Hg₁','From the top of the lower trace to the interface inside the gap.',v(135,gapBottom,right,right+11),true);
  } else if (paired) {
    guide('gap','S','Clearance between the bottom edges of the two signal traces.',h(first[1],last[0],signalBase,signalBase-metal-22),true);
  }
  guide('substrate_height','H','Full thickness of the substrate below the signal.',v(top,bottom,right,right+11),true);
  guide('plane_spacing','B','Full distance between the two reference planes.',v(top,bottom,right,right+11),true);
  guide('trace_height','Ht','From the bottom reference plane to the bottom face of the trace.',v(signalBase,bottom,first[0],first[0]-15));
  guide('lower_height','H₁',broadside?'Clearance from the bottom reference plane to the lower copper face.':'Height of the lower dielectric layer.',v(broadside?lowerBase:interfaceY,bottom,right,right+11),true);
  guide('upper_height',middle?'H₃':'H₂',broadside?'Clearance from the top reference plane to the upper copper face.':'Height of the upper dielectric layer.',v(top,broadside?upperBase-metal:middle?93:interfaceY,right,right+11),true);
  guide('middle_height','H₂','From the trace bottom to the interface above the middle dielectric layer.',v(93,interfaceY,right,right+11),true);
  guide('air_height','Ha','Height of the air region up to the top calculation boundary.',v(17,conformal?top-metal-7:coated?coatingTop:top,right,right+11));
  guide('lower_air_height','Haₗ','Distance from the substrate underside to the lower air boundary.',v(bottom,275,right,right+11));
  guide('box_width','Wb','Full width between the two side boundaries of the calculation domain.',h(23,536,bottom+13,bottom+20));
  return {shapes:shapes.join(''), guides};
}

function drawMark(guide) {
  const {mark:m,symbol} = guide;
  if (m.axis === 'coating') return `<path class="dim-rule" d="M388 85L407 ${m.y}"/><text x="391" y="85" data-i18n-skip>${symbol}</text>`;
  if (m.axis === 'area') return `<rect class="dim-area" x="${m.x}" y="${m.y}" width="${m.w}" height="${m.h}"/><text x="${m.x+24}" y="${m.y+m.h/2+5}" data-i18n-skip>${symbol}</text>`;
  const {a,b,face,at} = m;
  const horizontal = m.axis === 'h';
  const d = horizontal ? `M${a} ${at}H${b} M${a} ${at-5}v10 M${b} ${at-5}v10`
    : `M${at} ${a}V${b} M${at-5} ${a}h10 M${at-5} ${b}h10`;
  const extensions = horizontal ? `M${a} ${face}V${at} M${b} ${face}V${at}`
    : `M${face} ${a}H${at} M${face} ${b}H${at}`;
  const x=horizontal?(a+b)/2:at+8, y=horizontal?at-8:(a+b)/2+4;
  let boundary = '';
  if (guide.name === 'box_width') boundary = `M${a} 17V${at} M${b} 17V${at}`;
  if (guide.name === 'air_height') boundary = `M23 ${a}H536`;
  if (guide.name === 'lower_air_height') boundary = `M23 ${b}H536`;
  return `<path class="dim-ext" d="${boundary} ${extensions}"/><path class="dim-rule" d="${d}"/><text x="${x}" y="${y}" text-anchor="${horizontal?'middle':'start'}" data-i18n-skip>${symbol}</text>`;
}

export function drawingSvg(drawing) {
  const marks = [...drawing.guides.values()].map(g =>
    `<g data-dimension="${g.name}" class="dim-mark${g.overview?' dim-overview':''}">${drawMark(g)}</g>`);
  return `<svg viewBox="0 0 575 287" focusable="false">${drawing.shapes}${marks.join('')}</svg>`;
}
