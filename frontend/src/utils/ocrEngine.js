/**
 * Client-Side OCR Engine (Lazy-Loaded Tesseract.js v5)
 */

import { cleanOcrText } from './ocrCleaner';

const PRIMARY_CDN = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';
const FALLBACK_CDN = 'https://unpkg.com/tesseract.js@5/dist/tesseract.min.js';

let tesseractLoadPromise = null;
let isOcrProcessing = false;

export function getIsOcrProcessing() {
  return isOcrProcessing;
}

function injectScript(src) {
  return new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${src}"]`);
    if (existing) {
      if (window.Tesseract) {
        resolve(window.Tesseract);
        return;
      }
      existing.addEventListener('load', () => resolve(window.Tesseract));
      existing.addEventListener('error', () => reject(new Error(`Failed to load ${src}`)));
      return;
    }
    const script = document.createElement('script');
    script.src = src;
    script.async = true;
    script.crossOrigin = 'anonymous';
    script.onload = () => {
      if (window.Tesseract) resolve(window.Tesseract);
      else reject(new Error('Tesseract global not initialized'));
    };
    script.onerror = () => reject(new Error(`Failed to load OCR script from ${src}`));
    document.head.appendChild(script);
  });
}

export function loadTesseract() {
  if (typeof window !== 'undefined' && window.Tesseract) {
    return Promise.resolve(window.Tesseract);
  }
  if (!tesseractLoadPromise) {
    tesseractLoadPromise = injectScript(PRIMARY_CDN).catch(() => injectScript(FALLBACK_CDN)).catch((err) => {
      tesseractLoadPromise = null;
      throw err;
    });
  }
  return tesseractLoadPromise;
}

/**
 * Run client-side OCR on an image Blob/File/URL with live progress updates.
 */
export async function runClientOcr(imageSource, onProgress) {
  if (isOcrProcessing) {
    throw new Error('OCR is already processing another image. Please wait.');
  }

  isOcrProcessing = true;
  let worker = null;

  try {
    onProgress?.({ status: 'Loading OCR engine...', progress: 5 });
    const Tesseract = await loadTesseract();

    onProgress?.({ status: 'Initializing language model...', progress: 15 });
    worker = await Tesseract.createWorker('eng', 1, {
      logger: (msg) => {
        if (!msg) return;
        const pct = typeof msg.progress === 'number' ? Math.round(msg.progress * 100) : 0;
        const label = msg.status
          ? msg.status.charAt(0).toUpperCase() + msg.status.slice(1)
          : 'Processing';
        onProgress?.({
          status: `${label}...`,
          progress: Math.max(1, Math.min(99, pct || 15)),
        });
      },
    });

    const { data } = await worker.recognize(imageSource);
    const rawText = (data?.text || '').trim();
    const cleanedText = cleanOcrText(rawText);

    onProgress?.({ status: 'Done', progress: 100 });
    return {
      rawText,
      cleanedText,
      confidence: data?.confidence ?? null,
    };
  } finally {
    if (worker) {
      try {
        await worker.terminate();
      } catch {
        // ignore termination error
      }
    }
    isOcrProcessing = false;
  }
}
