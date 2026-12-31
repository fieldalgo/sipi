// Interface language table: every English key has Korean text, and every interface string
// of the web app (sipi.html, the impedance form page and the module scripts) has an entry.
//   node --test workbench/tests/i18n.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {STRINGS, PATTERNS, translate, preferredLanguage, engineNote, LANGUAGES} from '../ui/i18n.js';

const ui = name => readFile(new URL(`../ui/${name}`, import.meta.url), 'utf8');
const HANGUL = /[가-힣]/;
// Identifiers, units and names that read the same in both languages.
const SAME = new Set(['x · mm', 'y · mm', 'ESR · mΩ', 'ESL · nH', 'L · nH', 'SIPI', 'SIPI · FieldAlgo', 'by FieldAlgo', 'FieldAlgo / SIPI', 'Pyodide', 'mm', 'Hammerstad · RMS', 'NEXT / FEXT', 'p1, p2, …', 'εr', 'tan δ', 'RMS Δ', 'GHz', 'PRBS', 'V/V', 'log10 BER', 'ρ', 'ρ(t)']);

test('both languages have every key', () => {
  assert.deepEqual(LANGUAGES, ['en', 'ko']);
  const seen = new Set();
  for (const entry of STRINGS) {
    assert.equal(entry.length, 2, JSON.stringify(entry));
    const [en, ko] = entry;
    assert.ok(typeof en === 'string' && en.trim() === en && en.length > 0, `English key: ${JSON.stringify(en)}`);
    assert.ok(typeof ko === 'string' && ko.trim().length > 0, `Korean text for ${JSON.stringify(en)}`);
    assert.ok(!seen.has(en), `duplicate key ${JSON.stringify(en)}`); seen.add(en);
    if (!SAME.has(en)) assert.match(ko, HANGUL, `Korean text for ${JSON.stringify(en)}`);
  }
});

test('every parameterised message has Korean text and keeps its numbers and names', () => {
  for (const [pattern, render, sample] of PATTERNS) {
    assert.ok(pattern instanceof RegExp && typeof render === 'function' && typeof sample === 'string', String(pattern));
    assert.ok(pattern.test(sample), `${pattern} matches its sample`);
    const ko = translate(sample);
    assert.ok(ko && HANGUL.test(ko), `${sample} → ${ko}`);
    for (const number of sample.match(/\d+(?:\.\d+)?/g) ?? []) assert.ok(ko.includes(number), `${sample}: ${number} kept in ${ko}`);
    for (const token of sample.match(/\b[\w-]+\.(?:json|s\d+p)\b|sipi\.[\w.-]+\/\d+/g) ?? []) assert.ok(ko.includes(token), `${sample}: ${token} kept in ${ko}`);
  }
});

test('numbers, units and unknown text are left as written', () => {
  assert.equal(translate('100.12 Ω'), null);
  assert.equal(translate('  Ready.  '), '  준비됨.  ', 'surrounding spaces are kept');
  assert.equal(translate('0.2'), null);
  assert.equal(translate('something the table does not know'), null);
  assert.equal(translate('Line calculated at 11 frequencies.'), '주파수 11개에서 선로를 계산했습니다.');
  assert.equal(translate('Reference 45, 45, 45, 45 Ω'), null);
});

test('engine messages keep their original words with a Korean note', () => {
  const note = engineNote('Joined ports must have equal reference impedances (port 3: 45 != 50).');
  assert.ok(note.startsWith('Joined ports must have equal reference impedances (port 3: 45 != 50).'), note);
  assert.match(note, HANGUL);
  const opened = translate('Not opened: unsupported schema sipi.foo/9 The current design is unchanged.');
  assert.ok(opened.includes('unsupported schema sipi.foo/9') && HANGUL.test(opened), opened);
  assert.equal(engineNote('Enter at most 16 frequencies.'), '주파수는 16개까지 입력하세요.', 'known messages are translated');
});

test('language choice: stored choice, then the browser language, else English', () => {
  assert.equal(preferredLanguage(null, ['ko-KR', 'en-US']), 'ko');
  assert.equal(preferredLanguage(null, ['en-GB', 'ko']), 'en');
  assert.equal(preferredLanguage(null, ['fr-FR', 'ko']), 'ko');
  assert.equal(preferredLanguage(null, ['fr-FR']), 'en');
  assert.equal(preferredLanguage('en', ['ko-KR']), 'en');
  assert.equal(preferredLanguage('ko', ['en-US']), 'ko');
  assert.equal(preferredLanguage('xx', []), 'en');
});

// ---- Coverage of the interface strings in the sources ----
// '&amp;' is decoded last, so '&amp;lt;' stays the text '&lt;' instead of being decoded twice.
const decode = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&');
// Text between tags and the translated attributes of an HTML fragment.
function htmlTexts(html) {
  const out = [];
  // Tag names in any case, end tags with attributes or spaces ('</script >') and comments
  // closed by '--!>' are removed as well. This only extracts the repository's own page text.
  const body = html.replace(/<script\b[^>]*>[\s\S]*?<\/script\b[^>]*>|<style\b[^>]*>[\s\S]*?<\/style\b[^>]*>|<code\b[^>]*>[\s\S]*?<\/code\b[^>]*>|<!--[\s\S]*?--!?>/gi, '<x>');
  for (const m of body.matchAll(/>([^<>]+)</g)) out.push(decode(m[1]).trim());
  for (const m of body.matchAll(/\s(?:placeholder|aria-label|title|label)="([^"]*)"/g)) out.push(decode(m[1]).trim());
  return out.filter(s => /[A-Za-z]/.test(s) && !s.includes('${'));
}
// String and template literals of a script (template expressions become a wildcard).
function literals(source) {
  const out = []; let i = 0;
  const skipString = quote => { let s = ''; i++; while (i < source.length && source[i] !== quote) { if (source[i] === '\\') { s += source[i + 1]; i += 2; } else s += source[i++]; } i++; return s; };
  function template() {
    let s = ''; i++;
    while (i < source.length && source[i] !== '`') {
      if (source[i] === '\\') { s += source[i + 1]; i += 2; }
      else if (source[i] === '$' && source[i + 1] === '{') { i += 2; let depth = 1; s += '\u0000';
        while (i < source.length && depth) { const c = source[i]; if (c === '{') depth++; else if (c === '}') depth--; if (c === '`') template(); else if (c === "'" || c === '"') out.push(skipString(c)); else i++; } }
      else s += source[i++];
    }
    i++; out.push(s);
  }
  while (i < source.length) {
    const c = source[i];
    if (c === '/' && source[i + 1] === '/') { while (i < source.length && source[i] !== '\n') i++; }
    else if (c === '/' && source[i + 1] === '*') { i = source.indexOf('*/', i) + 2; }
    else if (c === '/' && /[(,=:!&|?{};]\s*$/.test(source.slice(Math.max(0, i - 20), i))) { i++; while (i < source.length && source[i] !== '/') { if (source[i] === '\\') i++; if (source[i] === '[') { while (source[i] !== ']') { if (source[i] === '\\') i++; i++; } } i++; } i++; }
    else if (c === "'" || c === '"') out.push(skipString(c));
    else if (c === '`') template();
    else i++;
  }
  return out;
}
// A message is a literal with words that starts with a capital letter (identifiers,
// CSS classes, actions, schema names and SVG paths do not).
// Dimension symbols with their drawn values (W, S, H, T) are kept as written.
const message = s => !/^[WSHT](?:\s|$)/.test(s) && /^[A-Z][a-z]*[ ,.:…?·’]|^[A-Z][a-z]+$/.test(s) && /[a-z]{2}/.test(s) && !/^(?:M\d|[A-Z][a-z]+[A-Z])/.test(s);
// Literals that never reach the page as text: error names, keys and engine field names.
// 'Last calculation finished/failed' are parts of one message translated as a whole;
// 'Design 1' is the default design label (saved data, like a title the user types).
// '(changed to … Ω on request)' is part of the port summary, also translated as a whole.
// The comparison summary and diagnostics sentences are also translated as wholes.
// 'the termination of …' is part of an 'Enter a number for …' message.
// ' · expected about …' (with its five-minute limit note) is part of the status-bar messages, translated with them.
// The refined-check advice is composed of a head and one tolerance rule, translated as a whole
// (each variant is checked in cost.test.mjs).
const ADVICE_PARTS = ['Refinement shift \u0000 Ω at \u0000 (refined minus search mesh); search residual \u0000 Ω.',
  'The search stops at half the tolerance, so a tolerance of at least 2 × shift ≈ \u0000 Ω guarantees the refined check at this shift.',
  'With search tolerance \u0000 Ω, a tolerance of at least search tolerance + shift ≈ \u0000 Ω guarantees the refined check at this shift.',
  'The saved search tolerance of this design equals its tolerance, so no tolerance guarantees the refined check; for reference, residual + shift ≈ \u0000 Ω would have accepted this width.'];
// Power delivery: parts of the input, cost and summary messages, translated as wholes.
const PDN_PARTS = ['port \u0000 size', 'port \u0000 segments', ', judged from \u0000 to \u0000', 'Heavy: saved for a computer on phones and small devices.',
  '\u0000 mesh nodes', '--max-input-bytes \u0000', '--max-evaluations \u0000'];
// DC voltage drop: parts of the input and summary messages, translated as wholes.
const IR_DROP_PARTS = ['the voltage of \u0000', 'the current of \u0000', 'copper loss \u0000 W'];
// Decoupling capacitor selection: parts of the input and summary messages, translated as wholes.
// DC voltage drop on several layers: parts of the input and summary messages, translated as wholes.
const STACK_PARTS = ['the thickness of layer \u0000', 'the conductivity of layer \u0000', 'the height of layer \u0000', 'the drill of via \u0000', 'the plating of via \u0000',
  'the barrel conductivity of via \u0000', 'resistance \u0000 of via \u0000', 'outline of layer \u0000', 'hole \u0000 of layer \u0000', 'copper and barrel loss \u0000 W', '\u0000 layers, \u0000 via segments'];
const DECAP_PARTS = ['the capacitance of \u0000', 'the ESR of \u0000', 'the ESL of \u0000', 'the mounting inductance of \u0000', 'board part \u0000',
  'the count of board part \u0000', 'the most of part \u0000', 'the cost of part \u0000', 'target table line \u0000', ' · cost \u0000', 'margin \u0000 at \u0000', 'margin infinite',
  '\u0000 of \u0000 \u0000', 'Remove \u0000 \u0000'];
// IBIS model summary: parts of one line, translated as a whole (ibis.js modelSummary).
const IBIS_PARTS = ['ramp rise \u0000, fall \u0000'];
const NOT_TEXT = new Set([...ADVICE_PARTS, ...PDN_PARTS, ...IBIS_PARTS, ...IR_DROP_PARTS, ...DECAP_PARTS, ...STACK_PARTS, '· expected about \u0000 s, up to \u0000 s\u0000\u0000', 'the termination of \u0000', 'the PRBS order of aggressor \u0000', 'the bit rate of aggressor \u0000', 'the drive of aggressor \u0000',
  'the offset of aggressor \u0000', 'the pattern length of aggressor \u0000', 'the swing of aggressor \u0000',
  'the edge RJ of aggressor \u0000', 'the edge DJ of aggressor \u0000', 'the edge SJ of aggressor \u0000', 'the edge SJ frequency of aggressor \u0000',
  'the edge-jitter seed of aggressor \u0000', 'the timing RJ of aggressor \u0000', 'the timing DJ of aggressor \u0000', 'the timing SJ of aggressor \u0000', 'No limits set', 'All \u0000 limits met', 'Limits not met', 'result from \u0000',
  'largest singular value \u0000 at \u0000 GHz, \u0000 samples above one, largest |S − Sᵀ| \u0000', 'Last calculation finished', 'Last calculation failed', '(changed to \u0000 Ω on request)', 'Design 1', 'AbortError', 'HandoffRequired', 'ArrowUp', 'ArrowDown', 'Enter', 'Content-Type', 'Escape']);
const wildcard = s => new RegExp('^' + s.split('\u0000').map(p => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('[\\s\\S]*?') + '$');
const KEYS = STRINGS.map(([en]) => en);
const SAMPLES = PATTERNS.map(p => p[2]);
const covered = text => {
  if (!text.includes('\u0000')) return translate(text) !== null;
  for (const fill of ['7', 'x']) if (translate(text.split('\u0000').join(fill)) !== null) return true;
  const re = wildcard(text.trim());
  return KEYS.some(k => re.test(k)) || SAMPLES.some(s => re.test(s));
};

test('every text of sipi.html and the impedance form page has an entry', async () => {
  const missing = [];
  for (const page of ['sipi.html', 'pair-preview.html']) {
    const html = await ui(page);
    const main = page === 'pair-preview.html' ? html.slice(html.indexOf('<main')) : html;
    for (const text of htmlTexts(main)) if (translate(text) === null && !/^sipi run FILE/.test(text) && !/^[WSHT]$/.test(text)) missing.push(`${page}: ${text}`);
  }
  assert.deepEqual(missing, []);
});

test('every interface message of the module scripts has an entry', async () => {
  const missing = [];
  for (const file of ['shell.js', 'pair-preview.js', 'catalog.js', 'section-library.js', 'channel.js', 'materials.js', 'ibis.js', 'ami.js', 'comparison.js', 'eye.js', 'tdr.js', 'power.js', 'irdrop.js', 'decap.js', 'com.js', 'dc.js', 'search-advice.js', 'jobs.js', 'workspace.js']) {
    for (const literal of literals(await ui(file))) {
      const texts = literal.includes('<') && /<\/?[a-z]/.test(literal) ? htmlTexts(literal.replace(/\u0000/g, '')) : [literal];
      for (const text of texts) {
        const trimmed = text.trim();
        const words = trimmed.replace(/\u0000/g, ' ').trim();
        const composed = trimmed.includes('\u0000') && (words.match(/\b[a-z]{3,}\b/g) ?? []).length >= 2 && !/[=;{}<>\/\\]|^\.|\(\s*$/.test(words);
        if (!(message(words) || composed) || NOT_TEXT.has(trimmed) || /^[a-z]+(?:-[a-z]+)+\u0000$/.test(trimmed)) continue;
        if (!covered(trimmed)) missing.push(`${file}: ${trimmed.replace(/\u0000/g, '${…}')}`);
      }
    }
  }
  assert.deepEqual(missing, []);
});

test('the engine loading stages of the status line read in Korean', () => {
  assert.equal(translate('Loading the calculation engine: verifying files 1.0 / 30.5 MB… 3 s'), '계산 엔진을 불러오는 중: 파일을 확인하는 중 1.0 / 30.5 MB… 3초');
  for (const stage of ['reading the asset list', 'verifying files', 'starting Python', 'loading numerical packages', 'loading the SIPI engine', 'starting'])
    assert.ok(!translate(`Loading the calculation engine: ${stage}… 4 s`).includes(stage), stage);
});
