/**
 * OCR Noise Cleaner Module
 * Filters stray border/UI artifacts and gibberish tokens from raw Tesseract OCR output.
 */

const COMMON_SHORT_WORDS = new Set([
  'a', 'i', 'am', 'an', 'as', 'at', 'be', 'by', 'do', 'go', 'he', 'hi',
  'id', 'if', 'in', 'is', 'it', 'me', 'my', 'no', 'of', 'oh', 'ok', 'on',
  'or', 'ox', 'so', 'to', 'up', 'us', 'we',
]);

const EDGE_NOISE_RE = /^[>=<!\\/|~`^#*_\[\]{}()\s]+|[>=<!\\/|~`^#*_\[\]{}()\s]+$/g;

/**
 * Check if a line represents meaningful human-readable text rather than OCR border/UI noise.
 */
export function isMeaningfulLine(line) {
  if (!line || typeof line !== 'string') return false;
  const trimmed = line.trim();
  if (!trimmed) return false;

  // Discard lines with no letters
  const letters = trimmed.match(/[a-zA-Z]/g) || [];
  if (letters.length === 0) return false;

  // Discard lines where symbols outnumber letters
  const symbols = trimmed.match(/[^a-zA-Z0-9\s]/g) || [];
  if (symbols.length > letters.length) return false;

  const tokens = trimmed.split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return false;

  // Discard spaced single-character border artifacts (>40% single-char tokens when >= 2 tokens)
  const singleCharCount = tokens.filter((t) => t.length === 1).length;
  if (tokens.length >= 2 && singleCharCount / tokens.length > 0.4) {
    return false;
  }

  // Discard short non-dictionary gibberish tokens
  const meaningfulTokens = tokens.filter((tok) => {
    const alphaOnly = tok.replace(/[^a-zA-Z]/g, '');
    if (!alphaOnly) return /\d{2,}/.test(tok);
    if (alphaOnly.length <= 2) {
      return COMMON_SHORT_WORDS.has(alphaOnly.toLowerCase());
    }
    // Discard 3+ letter words with no vowels
    if (alphaOnly.length >= 3 && !/[aeiouy]/i.test(alphaOnly)) {
      return false;
    }
    return true;
  });

  if (meaningfulTokens.length === 0) return false;

  // Also reject lines where 3+ letter vowelless gibberish tokens dominate
  const longAlphaTokens = tokens
    .map((t) => t.replace(/[^a-zA-Z]/g, ''))
    .filter((w) => w.length >= 3);
  if (longAlphaTokens.length > 0) {
    const vowellessCount = longAlphaTokens.filter((w) => !/[aeiouy]/i.test(w)).length;
    if (vowellessCount === longAlphaTokens.length) return false;
  }

  return true;
}

/**
 * Strip leading/trailing stray symbols, isolated single-char/digit noise inside
 * sentences, and collapse extra whitespace.
 */
export function cleanLineArtifacts(line) {
  if (!line || typeof line !== 'string') return '';
  let cleaned = line.replace(EDGE_NOISE_RE, '').trim();
  if (!cleaned) return '';

  // Remove isolated single-character/digit noise inside sentences (keep 'a' and 'I')
  const tokens = cleaned.split(/\s+/);
  if (tokens.length > 1) {
    cleaned = tokens
      .filter((tok, idx) => {
        if (tok.length !== 1) return true;
        if (tok === 'a' || tok === 'A' || tok === 'I') return true;
        // Keep trailing punctuation attached? Single char punctuation alone is noise
        if (idx === 0 || idx === tokens.length - 1) return false;
        return false;
      })
      .join(' ');
  }

  cleaned = cleaned.replace(EDGE_NOISE_RE, '').replace(/\s{2,}/g, ' ').trim();
  return cleaned;
}

/**
 * Clean raw OCR output into readable, normalized text.
 */
export function cleanOcrText(rawText) {
  if (!rawText || typeof rawText !== 'string') return '';
  const rawLines = rawText.split(/\r?\n/);
  const result = [];
  let prevBlank = true;

  for (const rawLine of rawLines) {
    const edgeStripped = rawLine.replace(EDGE_NOISE_RE, '').trim();
    if (!edgeStripped) {
      if (!prevBlank && result.length > 0) {
        result.push('');
        prevBlank = true;
      }
      continue;
    }
    if (!isMeaningfulLine(edgeStripped)) {
      continue;
    }
    const cleaned = cleanLineArtifacts(edgeStripped);
    if (!cleaned) {
      continue;
    }
    result.push(cleaned);
    prevBlank = false;
  }

  while (result.length > 0 && result[result.length - 1] === '') {
    result.pop();
  }
  return result.join('\n');
}
