/* Fla Labs: local observations parser. No network, storage, or HTML handling. */
(function (root) {
  'use strict';

  const LIMITS = Object.freeze({ fileChars: 8 * 1024 * 1024, lineChars: 16 * 1024, rows: 15000 });
  const REQUIRED_STRINGS = Object.freeze({
    player: 240,
    provider: 120,
    competition: 240,
    season: 120,
    club: 240,
    scope: 240,
    metric: 240,
    value_display: 240,
    source_url: 2048,
    status: 24,
    notes: 4096
  });
  const OPTIONAL_STRINGS = Object.freeze({
    player_key: 240,
    match_id: 200,
    basis: 240,
    grain: 240,
    unit: 120,
    license: 120,
    license_url: 2048,
    attribution: 800
  });
  const ALLOW_EMPTY = new Set(['competition', 'season', 'club', 'notes', 'value_display']);
  const ALLOWED_STATUS = new Set(['observed', 'not_displayed', 'not_read', 'restricted']);
  const HAS_OWN = Function.call.bind(Object.prototype.hasOwnProperty);
  const SAFE_LINK = /^https?:\/\//i;
  const INVALID_LINK_CHARS = /[\u0000-\u0020\u007f\\]/;
  const OPTIONAL_TEXT_CONTROLS = /[\u0000-\u001f\u007f]/;
  const UNSAFE_TEXT_CONTROLS = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/;

  function validSourceUrl(value) {
    if (!SAFE_LINK.test(value) || INVALID_LINK_CHARS.test(value)) return false;
    try {
      const url = new URL(value);
      return (url.protocol === 'https:' || url.protocol === 'http:')
        && url.hostname !== '' && url.username === '' && url.password === '';
    } catch (_) {
      return false;
    }
  }

  function rowError(line, problem) {
    // Error messages never echo input, including the original JSON parse error.
    return new Error('Linha ' + line + ': ' + problem);
  }

  function validateRow(raw, line) {
    if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) {
      throw rowError(line, 'use um objeto JSON por linha.');
    }
    const row = {};
    for (const [field, max] of Object.entries(REQUIRED_STRINGS)) {
      if (!HAS_OWN(raw, field)) throw rowError(line, 'campo obrigatório ausente: ' + field + '.');
      let value = raw[field];
      if (field === 'value_display' && typeof value === 'number' && Number.isFinite(value)) {
        value = Object.is(value, -0) ? '-0' : String(value);
      }
      if (typeof value !== 'string' || value.length > max || UNSAFE_TEXT_CONTROLS.test(value)) {
        throw rowError(line, 'campo inválido: ' + field + '.');
      }
      if (!ALLOW_EMPTY.has(field) && value.trim() === '') {
        throw rowError(line, 'campo vazio: ' + field + '.');
      }
      row[field] = value;
    }
    if (!ALLOWED_STATUS.has(row.status)) throw rowError(line, 'status desconhecido.');
    if (row.status === 'observed' && !/\d/u.test(row.value_display)) {
      throw rowError(line, 'valor numérico exibido obrigatório para status observed.');
    }
    if (!validSourceUrl(row.source_url)) throw rowError(line, 'use um link http(s) absoluto, sem credenciais.');
    for (const [field, max] of Object.entries(OPTIONAL_STRINGS)) {
      if (!HAS_OWN(raw, field)) continue;
      const value = raw[field];
      if (typeof value !== 'string' || value.trim() === '' || value.length > max
          || OPTIONAL_TEXT_CONTROLS.test(value)) {
        throw rowError(line, 'campo inválido: ' + field + '.');
      }
      if (field === 'license_url' && !validSourceUrl(value)) {
        throw rowError(line, 'license_url deve ser um link http(s) absoluto, sem credenciais.');
      }
      row[field] = value;
    }
    if (HAS_OWN(raw, 'audit_group')) {
      if (!Number.isSafeInteger(raw.audit_group) || raw.audit_group < 0 || raw.audit_group > 1000) {
        throw rowError(line, 'campo inválido: audit_group.');
      }
      row.audit_group = raw.audit_group;
    }
    // Unknown optional fields are not copied. The renderer must use textContent.
    return row;
  }

  function parseJSONL(text) {
    if (typeof text !== 'string') throw new Error('Informe um arquivo JSONL em texto.');
    if (text.length > LIMITS.fileChars) throw new Error('Arquivo muito grande. Limite: 8 Mi de caracteres.');
    const rows = [];
    let from = text.charCodeAt(0) === 0xFEFF ? 1 : 0;
    for (let line = 1; from <= text.length; line++) {
      const newline = text.indexOf('\n', from);
      const end = newline === -1 ? text.length : newline;
      if (end - from > LIMITS.lineChars) throw rowError(line, 'linha acima do limite.');
      const entry = text.slice(from, end);
      from = end + 1;
      if (!entry.trim()) continue;
      if (rows.length >= LIMITS.rows) throw new Error('Arquivo acima do limite de 15 mil observações.');
      let raw;
      try { raw = JSON.parse(entry); }
      catch (_) { throw rowError(line, 'JSON inválido.'); }
      rows.push(validateRow(raw, line));
    }
    if (!rows.length) throw new Error('Nenhuma observação encontrada no arquivo JSONL.');
    return rows;
  }

  function parseDemo(text) {
    return parseJSONL(text);
  }

  const api = Object.freeze({ parseJSONL, parseDemo });
  root.FlaSourceReader = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})(globalThis);
