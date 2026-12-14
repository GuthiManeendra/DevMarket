const KNOWLEDGE_SHEET_NAME = 'Knowledge';
const KNOWLEDGE_HEADERS = [
  'published',
  'category',
  'name',
  'question',
  'answer',
  'description',
  'price',
  'contact',
  'keywords',
];
const MAX_QUERY_LENGTH = 1000;
const MAX_POST_LENGTH = 8000;
const MAX_CLOCK_SKEW_SECONDS = 300;
const MAX_RESULTS = 6;
const MAX_KNOWLEDGE_ROWS = 5000;

function initializeKnowledgeSheet() {
  const properties = PropertiesService.getScriptProperties();
  let spreadsheetId = properties.getProperty('SPREADSHEET_ID');
  const spreadsheet = spreadsheetId
    ? SpreadsheetApp.openById(spreadsheetId)
    : SpreadsheetApp.create('Repohaus Support Knowledge');
  spreadsheetId = spreadsheet.getId();
  properties.setProperty('SPREADSHEET_ID', spreadsheetId);

  let sheet = spreadsheet.getSheetByName(KNOWLEDGE_SHEET_NAME);
  if (!sheet) sheet = spreadsheet.insertSheet(KNOWLEDGE_SHEET_NAME);
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, KNOWLEDGE_HEADERS.length).setValues([KNOWLEDGE_HEADERS]);
    sheet.setFrozenRows(1);
    sheet.getRange(1, 1, 1, KNOWLEDGE_HEADERS.length).setFontWeight('bold');
  }
  Logger.log('Knowledge sheet created or initialized: ' + spreadsheet.getUrl());
  return spreadsheet.getUrl();
}

function doPost(event) {
  try {
    const rawBody = event && event.postData && event.postData.contents;
    if (typeof rawBody !== 'string' || rawBody.length > MAX_POST_LENGTH) {
      return jsonResponse({ ok: false, error: 'invalid_request' });
    }

    const request = JSON.parse(rawBody);
    if (!request || typeof request !== 'object' || Array.isArray(request)) {
      return jsonResponse({ ok: false, error: 'invalid_request' });
    }
    const query = typeof request.query === 'string' ? request.query.trim() : '';
    const timestamp = String(request.timestamp || '');
    const nonce = typeof request.nonce === 'string' ? request.nonce : '';
    const signature = typeof request.signature === 'string' ? request.signature : '';
    if (
      !query
      || query.length > MAX_QUERY_LENGTH
      || !/^\d{10}$/.test(timestamp)
      || !/^[A-Za-z0-9_-]{20,64}$/.test(nonce)
      || !/^[a-f0-9]{64}$/.test(signature)
    ) {
      return jsonResponse({ ok: false, error: 'invalid_request' });
    }

    const now = Math.floor(Date.now() / 1000);
    if (Math.abs(now - Number(timestamp)) > MAX_CLOCK_SKEW_SECONDS) {
      return jsonResponse({ ok: false, error: 'expired_request' });
    }
    const properties = PropertiesService.getScriptProperties();
    const secret = properties.getProperty('API_SHARED_SECRET');
    const spreadsheetId = properties.getProperty('SPREADSHEET_ID');
    if (!secret || !spreadsheetId) {
      return jsonResponse({ ok: false, error: 'not_configured' });
    }

    const expected = toHex(Utilities.computeHmacSha256Signature(
      timestamp + '.' + nonce + '.' + query,
      secret,
    ));
    if (!constantTimeEquals(signature, expected)) {
      return jsonResponse({ ok: false, error: 'unauthorized' });
    }

    const cache = CacheService.getScriptCache();
    const nonceKey = 'request:' + nonce;
    const scriptLock = LockService.getScriptLock();
    if (!scriptLock.tryLock(5000)) {
      return jsonResponse({ ok: false, error: 'temporarily_busy' });
    }
    try {
      if (cache.get(nonceKey)) {
        return jsonResponse({ ok: false, error: 'replayed_request' });
      }
      cache.put(nonceKey, '1', MAX_CLOCK_SKEW_SECONDS);
    } finally {
      scriptLock.releaseLock();
    }

    const spreadsheet = SpreadsheetApp.openById(spreadsheetId);
    const sheet = spreadsheet.getSheetByName(KNOWLEDGE_SHEET_NAME);
    if (!sheet || sheet.getLastRow() < 2) {
      return jsonResponse({ ok: true, results: [] });
    }
    if (sheet.getLastRow() - 1 > MAX_KNOWLEDGE_ROWS) {
      return jsonResponse({ ok: false, error: 'knowledge_sheet_too_large' });
    }
    const values = sheet.getDataRange().getDisplayValues();
    const headers = values[0].map((header) => String(header).trim().toLowerCase());
    if (headers.indexOf('published') === -1) {
      return jsonResponse({ ok: false, error: 'invalid_sheet_schema' });
    }
    const rows = values.slice(1).map((row) => rowToRecord(headers, row));
    const limit = Math.max(1, Math.min(MAX_RESULTS, Number(request.limit) || MAX_RESULTS));
    return jsonResponse({
      ok: true,
      results: findRelevantRows(rows, query, limit),
    });
  } catch (error) {
    console.error('Knowledge lookup failed: ' + error.name);
    return jsonResponse({ ok: false, error: 'lookup_failed' });
  }
}

function doGet() {
  return jsonResponse({ ok: false, error: 'post_required' });
}

function rowToRecord(headers, row) {
  const record = {};
  headers.forEach((header, index) => {
    if (KNOWLEDGE_HEADERS.indexOf(header) !== -1) {
      record[header] = String(row[index] || '').trim().slice(0, 2000);
    }
  });
  return record;
}

function findRelevantRows(rows, query, limit) {
  const stopWords = new Set([
    'a', 'an', 'and', 'are', 'can', 'could', 'do', 'does', 'for', 'how',
    'i', 'is', 'it', 'me', 'my', 'of', 'on', 'or', 'please', 'the', 'to',
    'what', 'when', 'where', 'which', 'who', 'would', 'you', 'your',
  ]);
  const tokens = query.toLowerCase()
    .split(/[^\p{L}\p{N}+#.-]+/u)
    .filter((token) => token.length >= 2 && !stopWords.has(token));
  const uniqueTokens = Array.from(new Set(tokens)).slice(0, 20);
  if (uniqueTokens.length === 0) return [];

  return rows
    .filter((record) => (record.published || '').toLowerCase() === 'true')
    .map((record) => ({
      record: record,
      score: relevanceScore(record, query.toLowerCase(), uniqueTokens),
    }))
    .filter((match) => match.score > 0)
    .sort((left, right) => right.score - left.score)
    .slice(0, limit)
    .map((match) => {
      const { published, ...publicRecord } = match.record;
      return publicRecord;
    });
}

function relevanceScore(record, query, tokens) {
  const weights = {
    name: 5,
    question: 5,
    keywords: 4,
    category: 3,
    answer: 2,
    description: 2,
    price: 1,
    contact: 1,
  };
  let score = 0;
  Object.keys(weights).forEach((field) => {
    const text = (record[field] || '').toLowerCase();
    if (!text) return;
    if (text.indexOf(query) !== -1) score += weights[field] * 2;
    tokens.forEach((token) => {
      if (text.indexOf(token) !== -1) score += weights[field];
    });
  });
  return score;
}

function toHex(bytes) {
  return bytes.map((byte) => {
    const value = (byte + 256) % 256;
    return ('0' + value.toString(16)).slice(-2);
  }).join('');
}

function constantTimeEquals(left, right) {
  if (left.length !== right.length) return false;
  let difference = 0;
  for (let index = 0; index < left.length; index += 1) {
    difference |= left.charCodeAt(index) ^ right.charCodeAt(index);
  }
  return difference === 0;
}

function jsonResponse(payload) {
  return ContentService
    .createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}
