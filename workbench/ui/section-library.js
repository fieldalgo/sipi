// Illustrations represent topology, not a set of input dimensions. The catalog
// remains authoritative for membership, allowed parameters and calculations.
const families = [
  ['microstrip', 'Microstrip'],
  ['stripline', 'Stripline'],
  ['grounded_coplanar', 'Grounded coplanar'],
  ['unbacked_coplanar', 'Unbacked coplanar'],
  ['coplanar_stripline', 'Coplanar stripline'],
  ['broadside_stripline', 'Broadside stripline'],
];
const arrangements = ['Single trace', 'Equal-width pair', 'Independent widths'];
const variants = [
  'Uniform dielectric', 'Two dielectric layers', 'Three dielectric layers',
  'Flat coating', 'Conformal coating', 'Two layers + flat coating', 'Two layers + conformal coating',
  'Offset trace', 'Single side ground', 'Reference cutout', 'Tapered conductors', 'Split gap dielectric',
];

export function describeSection(id) {
  // Most specific suffix first: both coplanar stripline and broadside stripline end in stripline.
  const family = families.findLast(([key]) => id === key || id.endsWith('_' + key))?.[0] ?? 'other';
  const broadside = family === 'broadside_stripline';
  const independent = id.startsWith('asymmetric_') || (broadside && /tapered|split_gap/.test(id));
  const arrangement = independent ? arrangements[2] : broadside || id.startsWith('coupled_') ? arrangements[1] : arrangements[0];
  let variant;
  if (family === 'other') variant = id.replaceAll('_', ' ');
  else if (id.includes('split_gap')) variant = 'Split gap dielectric';
  else if (id.includes('tapered')) variant = 'Tapered conductors';
  else if (id.includes('cutout')) variant = 'Reference cutout';
  else if (id.includes('one_sided')) variant = 'Single side ground';
  else if (id.startsWith('offset_')) variant = 'Offset trace';
  else if (id.includes('coated')) {
    const conformal = id.includes('conformal');
    variant = id.includes('layered') ? (conformal ? 'Two layers + conformal coating' : 'Two layers + flat coating')
      : (conformal ? 'Conformal coating' : 'Flat coating');
  } else if (id.includes('dual_') || (broadside && id.includes('layered'))) variant = 'Three dielectric layers';
  else variant = id.includes('layered') ? 'Two dielectric layers' : 'Uniform dielectric';
  return {id, family, arrangement, variant};
}

export function sectionIllustration({id, family, arrangement}, annotated = false) {
  if (family === 'other') return ''; // Unknown topology: keep selectable without an invented drawing.
  const strip = family.endsWith('stripline'), broadside = family === 'broadside_stripline';
  const unbacked = family === 'unbacked_coplanar', coplanar = family.includes('coplanar');
  const cutout = id.includes('cutout'), dual = id.includes('dual_'), split = id.includes('split_gap');
  const layered = id.includes('layered') || dual || cutout || split;
  const paired = arrangement !== arrangements[0], unequal = arrangement === arrangements[2];
  const top = strip ? 12 : 38, base = unbacked ? 57 : 66;
  const conductorBase = strip ? (id.startsWith('offset_') || dual ? 49 : 42) : top;
  const shapes = [];
  const rect = (x, y, w, h, kind) => shapes.push(`<rect class="xs-${kind}" x="${x}" y="${y}" width="${w}" height="${h}"/>`);
  const layer = (y, bottom, kind) => rect(9, y, 142, bottom - y, kind);
  layer(top, base, 'core');
  if (broadside && layered) {
    layer(31, 46, 'bond'); layer(46, base, 'lower');
    if (split) layer(38, 46, 'core');
  } else if (layered) {
    const boundary = strip ? conductorBase : Math.round((top + base) / 2);
    layer(boundary, base, 'lower');
    if (dual) layer(28, boundary, 'bond');
  }
  if (strip) layer(9, 12, 'ground');
  if (!unbacked) layer(base, base + 3, 'ground');

  const traces = []; // left, bottom, width, role
  if (broadside) {
    traces.push([unequal ? 62 : 58, 31, unequal ? 36 : 44, 'trace'], [58, 52, 44, 'trace']);
  } else if (paired) {
    traces.push([49, conductorBase, unequal ? 30 : 24, 'trace'], [87, conductorBase, unequal ? 17 : 24, 'trace']);
  } else traces.push([63, conductorBase, 34, 'trace']);
  if (coplanar) {
    if (!id.includes('one_sided')) traces.push([9, conductorBase, 30, 'ground']);
    traces.push([121, conductorBase, 30, 'ground']);
  }
  if (cutout) { rect(9, 50, 45, 3, 'ground'); rect(106, 50, 45, 3, 'ground'); }
  if (id.includes('coated')) {
    if (id.includes('conformal')) {
      layer(top - 3, top, 'mask');
      for (const [x, y, w] of traces) rect(Math.max(9, x - 3), y - 9, Math.min(151, x + w + 3) - Math.max(9, x - 3), 9, 'mask');
    } else layer(top - 13, top, 'mask');
  }
  for (const [x, y, w, kind] of traces) {
    if (broadside && (id.includes('tapered') || split))
      shapes.push(`<polygon class="xs-trace" points="${x},${y} ${x+w},${y} ${x+w-5},${y-6} ${x+5},${y-6}"/>`);
    else rect(x, y - 6, w, 6, kind);
  }
  if (annotated) {
    const measure = (left, right, y, symbol) => {
      shapes.push(`<g class="xs-dimension"><path d="M${left} ${y - 1.5}v4 M${left} ${y}H${right} M${right} ${y - 1.5}v4"/><text x="${(left + right) / 2}" y="${y - 2}">${symbol}</text></g>`);
    };
    const [left, y, width] = traces[0];
    measure(left, left + width, y - 12, unequal ? 'W₁' : 'W');
    if (paired && !broadside) measure(left + width, traces[1][0], y - 12, 'S');
  }
  return `<svg viewBox="0 0 160 78" aria-hidden="true" focusable="false">${shapes.join('')}</svg>`;
}

function button(label, key, value) {
  const el = document.createElement('button');
  el.type = 'button'; el.dataset[key] = value;
  const name = document.createElement('span'); name.textContent = label;
  el.append(name);
  return el;
}

export function mountSectionLibrary(root, choose) {
  const panel = root.querySelector('.section-library');
  const familyList = panel.querySelector('.xs-families'), signals = panel.querySelector('.xs-signals');
  const cards = panel.querySelector('.xs-cards');
  const familyTitle = panel.querySelector('.xs-family-title');
  let sections = [], active = '', family, arrangement;

  function showFamily(key, preference) {
    family = key;
    const members = sections.filter(item => item.family === key);
    const modes = arrangements.filter(mode => members.some(item => item.arrangement === mode));
    arrangement = modes.includes(preference) ? preference : modes[0];
    for (const b of familyList.children) b.setAttribute('aria-pressed', String(b.dataset.family === key));
    familyTitle.textContent = families.find(([value]) => value === key)?.[1] ?? 'Other structures';
    signals.replaceChildren(...modes.map(mode => button(mode, 'arrangement', mode)));
    showCards();
  }
  function showCards() {
    for (const b of signals.children) b.setAttribute('aria-pressed', String(b.dataset.arrangement === arrangement));
    const members = sections.filter(s => s.family === family && s.arrangement === arrangement);
    cards.replaceChildren(...members.map(s => {
      const card = button(s.variant, 'template', s.id);
      card.className = 'xs-card';
      card.insertAdjacentHTML('afterbegin', sectionIllustration(s));
      card.setAttribute('aria-pressed', String(s.id === active));
      return card;
    }));
  }
  familyList.addEventListener('click', event => {
    const b = event.target.closest('button');
    if (b) showFamily(b.dataset.family, arrangement);
  });
  signals.addEventListener('click', event => {
    const b = event.target.closest('button');
    if (b) { arrangement = b.dataset.arrangement; showCards(); }
  });
  cards.addEventListener('click', event => {
    const b = event.target.closest('button');
    if (!b) return;
    if (b.dataset.template !== active) choose(b.dataset.template);
  });
  return {
    populate(entries) {
      sections = entries.map(e => describeSection(e.template)).sort((a,b) =>
        variants.indexOf(a.variant) - variants.indexOf(b.variant) || a.id.localeCompare(b.id));
      familyList.replaceChildren(...[...families, ['other', 'Other structures']].flatMap(([key, label]) => {
        const count = sections.filter(s => s.family === key).length;
        if (!count) return [];
        const b = button(label, 'family', key);
        const total = document.createElement('small'); total.textContent = count; b.append(total);
        return [b];
      }));
    },
    select(id, label) {
      const section = sections.find(s => s.id === id);
      if (!section) return;
      active = id;
      root.querySelector('.xs-current').textContent = label;
      root.querySelector('#cat-arrangement').textContent = section.arrangement;
      root.querySelector('#cat-variant').textContent = section.variant;
      root.querySelector('#cat-topology').innerHTML = sectionIllustration(section, true);
      root.querySelector('.key-mask').hidden = !id.includes('coated');
      if (family !== section.family || arrangement !== section.arrangement) {
        showFamily(section.family, section.arrangement);
      } else {
        for (const card of cards.children) card.setAttribute('aria-pressed', String(card.dataset.template === id));
      }
    },
    open() { panel.open = true; },
  };
}
