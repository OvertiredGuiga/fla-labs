'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const docs = path.join(__dirname, '..', 'docs');
const reader = require(path.join(docs, 'source-reader.js'));

function fixture(overrides = {}) {
  return {
    player: 'Atleta fictício',
    provider: 'Fonte teste',
    competition: 'Copa de ensaio',
    season: '2030',
    club: 'Clube de ensaio',
    scope: 'Partida fictícia',
    metric: 'Certos / tentados',
    value_display: '0011/0019',
    source_url: 'https://example.test/observacao#secao',
    status: 'observed',
    notes: '',
    ...overrides,
  };
}

function parse(row) {
  return reader.parseJSONL(JSON.stringify(row))[0];
}

test('parse preserves string ratios, precision, zero and line order; no rounding or inference', () => {
  const raw = ['0011/0019', '4,50', '0%', '0.00', 0].map(value_display => fixture({ value_display }));
  const jsonl = '\ufeff' + raw.map(row => JSON.stringify(row)).join('\r\n\r\n') + '\r\n';
  assert.deepEqual(reader.parseJSONL(jsonl).map(row => row.value_display),
    ['0011/0019', '4,50', '0%', '0.00', '0']);
  assert.equal(reader.parseJSONL(JSON.stringify(fixture()).replace('"0011/0019"', '-0'))[0].value_display, '-0');
});

test('statuses are exact, with observed zero distinct from an unavailable dash or blank', () => {
  assert.equal(parse(fixture({ value_display: '0' })).status, 'observed');
  for (const status of ['not_displayed', 'not_read', 'restricted']) {
    for (const value_display of ['', '-']) {
      const row = parse(fixture({ status, value_display }));
      assert.equal(row.status, status);
      assert.equal(row.value_display, value_display);
    }
  }
  for (const status of ['Observed', 'observed ', 'missing', 'observed-with-data']) {
    assert.throws(() => parse(fixture({ status })), /status desconhecido/);
  }
  for (const value_display of ['', '-', 'sem dado']) {
    assert.throws(() => parse(fixture({ status: 'observed', value_display })), /valor numérico/);
  }
});

test('does not fall back to examples or silently retain good lines when the import is invalid', () => {
  const good = JSON.stringify(fixture());
  for (const parser of [reader.parseJSONL, reader.parseDemo]) {
    assert.throws(() => parser(''), /Nenhuma observação/);
    assert.throws(() => parser(good + '\n{entrada-ficticia-privada'), error => {
      assert.match(error.message, /^Linha 2: JSON inválido/);
      assert.doesNotMatch(error.message, /entrada-ficticia-privada/);
      return true;
    });
  }
});

test('rejects invalid URLs without opening or echoing them', () => {
  const urls = [
    'javascript:',
    'data:text/plain,not-a-source',
    'file:///tmp/not-a-source',
    '//example.test',
    '/notes/example',
    'https://canary@www.example.test/',
    'https://canary:canary@example.test/',
    'https://example.test/a b',
    'https://example.test/a\\b',
    'https://',
    'https://exa\tmple.test/',
  ];
  for (const source_url of urls) {
    assert.throws(() => parse(fixture({ source_url })), error => {
      assert.match(error.message, /link http\(s\) absoluto/);
      assert.doesNotMatch(error.message, /canary|not-a-source/);
      return true;
    });
  }
  for (const source_url of ['http://example.test/path#section', 'https://example.test/%20allowed?part=1']) {
    assert.equal(parse(fixture({ source_url })).source_url, source_url);
  }
});

test('rejects odd structures and controls; unknown object properties cannot escape the allowed shape', () => {
  for (const raw of [null, true, 341, ['fake'], 'fake']) {
    assert.throws(() => parse(raw), /use um objeto JSON por linha/);
  }
  assert.throws(() => reader.parseJSONL([]), /em texto/);
  const missing = fixture();
  delete missing.provider;
  assert.throws(() => parse(missing), /campo obrigatório ausente: provider/);
  assert.throws(() => parse(fixture({ player: '  ' })), /campo vazio: player/);
  const unknownContext = parse(fixture({ club: '', season: '', competition: '' }));
  assert.equal(unknownContext.club, '');
  assert.equal(unknownContext.season, '');
  assert.equal(unknownContext.competition, '');
  assert.throws(() => parse(fixture({ notes: 'fake\u0000control' })), /campo inválido: notes/);
  assert.throws(() => parse(fixture({ player: { text: 'fake' } })), /campo inválido: player/);
  assert.throws(() => parse(fixture({ value_display: [123] })), /campo inválido: value_display/);
  assert.throws(() => parse(fixture({ player_key: '' })), /campo inválido: player_key/);
  assert.throws(() => parse(fixture({ audit_group: -1 })), /campo inválido: audit_group/);
  const object = Object.create(null);
  Object.assign(object, fixture({ audit_group: 0, player_key: 'ficticio', extra: 'drop' }));
  object.__proto__ = { injected: true };
  const parsed = parse(object);
  assert.equal(parsed.audit_group, 0);
  assert.equal(parsed.player_key, 'ficticio');
  assert.equal(Object.hasOwn(parsed, 'extra'), false);
  assert.equal(Object.hasOwn(parsed, '__proto__'), false);
  assert.equal(Object.hasOwn(parsed, 'injected'), false);
  // Text labels may be preserved literally. The renderer is responsible for textContent.
  assert.equal(parse(fixture({ notes: '<b>texto de teste</b>' })).notes, '<b>texto de teste</b>');
});

test('rejects an oversized import, line and field before rendering', () => {
  assert.throws(() => reader.parseJSONL('x'.repeat(8 * 1024 * 1024 + 1)), /Arquivo muito grande/);
  assert.throws(() => reader.parseJSONL('x'.repeat(16 * 1024 + 1)), /linha acima do limite/);
  assert.throws(() => parse(fixture({ notes: 'a'.repeat(4097) })), /campo inválido: notes/);
});

test('browser modules load locally without reading a network, storage or an external dataset', () => {
  const blocked = (what) => () => assert.fail(what + ' must not run for a local reader or sample');
  const ctx = vm.createContext({
    URL,
    fetch: blocked('fetch'),
    XMLHttpRequest: blocked('XMLHttpRequest'),
    WebSocket: blocked('WebSocket'),
    EventSource: blocked('EventSource'),
    navigator: { sendBeacon: blocked('sendBeacon') },
    localStorage: { getItem: blocked('localStorage'), setItem: blocked('localStorage') },
    sessionStorage: { getItem: blocked('sessionStorage'), setItem: blocked('sessionStorage') },
  });
  for (const file of ['source-reader.js', 'source-examples.js']) {
    vm.runInContext(fs.readFileSync(path.join(docs, file), 'utf8'), ctx, { filename: file, timeout: 1000 });
  }
  const api = ctx.FlaSourceReader;
  assert.equal(api.parseJSONL(JSON.stringify(fixture()))[0].value_display, '0011/0019');
  assert.throws(() => api.parseJSONL(''), /Nenhuma observação/);
  assert.ok(Array.isArray(ctx.FlaSourceExamples));
  assert.ok(ctx.FlaSourceExamples.length > 0 && ctx.FlaSourceExamples.length <= 8, 'only a tiny explicit sample');
  for (const demo of ctx.FlaSourceExamples) {
    assert.equal(api.parseDemo(JSON.stringify(demo)).length, 1);
  }
});

test('keeps safe match and methodology metadata needed for visual comparisons', () => {
  const kept = parse(fixture({
    match_id: 'jogo-privado-ficticio', basis: 'Jogo inteiro', grain: 'partida', unit: 'contagem',
    license: 'CC0-1.0', license_url: 'https://example.test/license', attribution: 'Autoria fictícia',
  }));
  assert.deepEqual(
    [kept.match_id, kept.basis, kept.grain, kept.unit, kept.license, kept.attribution],
    ['jogo-privado-ficticio', 'Jogo inteiro', 'partida', 'contagem', 'CC0-1.0', 'Autoria fictícia'],
  );
  assert.throws(() => parse(fixture({ match_id: [] })), /match_id/);
  assert.throws(() => parse(fixture({ unit: 'x'.repeat(121) })), /unit/);
  assert.throws(() => parse(fixture({ license_url: 'data:text/plain,fake' })), /link http\(s\)|license_url/);
});

test('standalone public UI compares valid local data, never uploads it, and preserves state on bad import', async () => {
  class Element {
    constructor(tag = '') {
      Object.assign(this, { tag, value: '', hidden: false, children: [], listeners: new Map(), text: '', attrs: {} });
    }
    get textContent() { return this.text + this.children.map(node => node.textContent).join(''); }
    set textContent(value) { this.children = []; this.text = String(value); }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this.children = children; this.text = ''; }
    setAttribute(name, value) { this.attrs[name] = String(value); }
    addEventListener(type, callback) { this.listeners.set(type, callback); }
    async emit(type) { return this.listeners.get(type)?.({ target: this }); }
    click() { return this.emit('click'); }
    findClass(name) {
      return [
        ...(this.className === name ? [this] : []),
        ...this.children.flatMap(node => node.findClass(name)),
      ];
    }
  }

  const page = fs.readFileSync(path.join(docs, 'fontes.html'), 'utf8');
  assert.match(page, /connect-src 'none'/);
  assert.doesNotMatch(page, /<iframe\b|<script[^>]+src=["']https?:|\.innerHTML\s*=|document\.write\s*\(/i);
  const elements = Object.fromEntries([...page.matchAll(/<([a-z-]+)\b[^>]*?\bid="([^"]+)"[^>]*>/g)]
    .map(([, tag, id]) => [id, new Element(tag)]));
  const closed = operation => () => assert.fail(operation + ' is not allowed for a local import');
  const context = vm.createContext({
    URL, fetch: closed('network request'), XMLHttpRequest: closed('XMLHttpRequest'), WebSocket: closed('WebSocket'),
    navigator: { sendBeacon: closed('beacon') },
    localStorage: { setItem: closed('persistent storage') },
    document: {
      getElementById: id => elements[id],
      createElement: tag => new Element(tag),
    },
  });
  const modules = [];
  for (const [_, src, inline] of page.matchAll(/<script(?:\s+src="([^"]+)")?\s*>([\s\S]*?)<\/script>/g)) {
    if (src) {
      assert.match(src, /^source-[a-z-]+\.js$/, 'only bundled local JavaScript is loaded');
      modules.push(src);
    }
    let code = src ? fs.readFileSync(path.join(docs, src), 'utf8') : inline;
    // Load both the public renderer and synthetic stand-ins, never a private or copied dataset.
    if (src === 'source-examples.js') {
      const a = fixture({ provider: 'Fonte de demonstração 1', match_id: 'amostra-ficticia', value_display: '8/15' });
      const b = fixture({ provider: 'Fonte de demonstração 2', match_id: 'amostra-ficticia', value_display: '9/15' });
      code = 'globalThis.FlaSourceExamples=' + JSON.stringify([a, b]);
    }
    if (src === 'source-open-data.js') {
      const only = fixture({ provider: 'Fonte aberta de teste', scope: 'Escopo aberto fictício' });
      code = 'globalThis.FlaOpenObservations=' + JSON.stringify([only]);
    }
    vm.runInContext(code, context, { filename: src || 'fontes-inline.js', timeout: 1000 });
  }
  assert.ok(modules.includes('source-reader.js'));
  assert.ok(modules.includes('source-examples.js'));
  assert.ok(modules.includes('source-open-data.js'));
  assert.equal(elements['total-records'].textContent, '1', 'licensed public fixtures, not the two examples, start the page');

  const importFile = async (name, text) => {
    elements.file.files = [{ name, size: Buffer.byteLength(text), text: async () => text }];
    await elements.file.emit('change');
  };
  const first = fixture({
    provider: 'Fonte autorizada A', match_id: 'jogo-ficticio-local', value_display: '0011/0019',
    notes: '<b>marcador-literal</b>',
  });
  const second = fixture({
    provider: 'Fonte autorizada B', match_id: 'jogo-ficticio-local', value_display: '0012/0019',
  });
  const outsider = fixture({
    provider: 'Fonte autorizada C', match_id: 'outro-jogo', value_display: '99/99',
  });
  const pending = fixture({
    provider: 'Fonte autorizada D', match_id: 'jogo-ficticio-local', status: 'not_read', value_display: '-',
  });
  await importFile('local-test.jsonl', [first, second, outsider, pending].map(item => JSON.stringify(item)).join('\n'));
  assert.equal(elements['total-records'].textContent, '4');
  assert.match(elements.mode.textContent, /local/i);
  assert.deepEqual(elements['match-content'].findClass('lane-value').map(node => node.textContent),
    ['0011/0019', '0012/0019']);
  assert.match(elements.observations.textContent, /<b>marcador-literal<\/b>/);
  assert.match(elements.observations.textContent, /Não verificado/);
  assert.doesNotMatch(elements['match-content'].textContent, /99\/99|Fonte autorizada D/);
  const lastValid = elements.observations.textContent;

  await importFile('bad-local.jsonl', [first, { ...second, source_url: 'data:text/plain,fake' }]
    .map(item => JSON.stringify(item)).join('\n'));
  assert.equal(elements['total-records'].textContent, '4');
  assert.equal(elements.observations.textContent, lastValid, 'invalid data never becomes the demo or a partial import');
  assert.match(elements['file-error'].textContent, /Linha 2|não foi alterada|não foram alterados/i);

  await elements['reset-file'].emit('click');
  // The reset's intentionally labeled public state may be the open base or the separate examples.
  assert.doesNotMatch(elements.observations.textContent, /Fonte autorizada|marcador-literal/);
  assert.equal(elements['file-error'].hidden, true);
});
