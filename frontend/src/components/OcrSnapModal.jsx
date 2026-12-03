import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import {
  AlertCircle,
  Camera,
  Check,
  Copy,
  ImagePlus,
  Loader2,
  Save,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { API_BASE, apiRequest, uploadImageFile } from '../api/client';
import { runClientOcr } from '../utils/ocrEngine';

export default function OcrSnapModal({ open, onClose, activeDocId, onInsertText }) {
  const dialogRef = useRef(null);
  const fileInputRef = useRef(null);
  const titleId = useId();
  const isCapturingRef = useRef(false);

  const [imageBlob, setImageBlob] = useState(null);
  const [imageName, setImageName] = useState('snap.png');
  const [previewUrl, setPreviewUrl] = useState('');
  const [isDragging, setIsDragging] = useState(false);

  const [statusText, setStatusText] = useState('');
  const [progress, setProgress] = useState(0);
  const [rawText, setRawText] = useState('');
  const [cleanedText, setCleanedText] = useState('');
  const [cleanEnabled, setCleanEnabled] = useState(true);
  const [editableText, setEditableText] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [copied, setCopied] = useState(false);
  const [savingImage, setSavingImage] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  const [savedImages, setSavedImages] = useState([]);
  const [deletingId, setDeletingId] = useState('');

  const loadSavedImages = useCallback(async () => {
    try {
      const res = await apiRequest('/api/images');
      setSavedImages(res.images || []);
    } catch {
      // ignore if offline/unauth
    }
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || isCapturingRef.current) return;
    if (open) {
      if (!dialog.open) dialog.showModal();
      loadSavedImages();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open, loadSavedImages]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || 'closedBy' in HTMLDialogElement.prototype) return undefined;
    let pressedOutside = false;
    const outside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const onDown = (e) => {
      pressedOutside = outside(e);
    };
    const onUp = (e) => {
      if (pressedOutside && outside(e) && !isCapturingRef.current) onClose();
    };
    dialog.addEventListener('pointerdown', onDown);
    dialog.addEventListener('pointerup', onUp);
    return () => {
      dialog.removeEventListener('pointerdown', onDown);
      dialog.removeEventListener('pointerup', onUp);
    };
  }, [onClose]);

  useEffect(() => {
    if (!imageBlob) {
      setPreviewUrl('');
      return undefined;
    }
    const url = URL.createObjectURL(imageBlob);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [imageBlob]);

  useEffect(() => {
    if (!rawText && !cleanedText) return;
    setEditableText(cleanEnabled ? cleanedText : rawText);
  }, [cleanEnabled, rawText, cleanedText]);

  const handleClearImage = () => {
    setImageBlob(null);
    setImageName('snap.png');
    setRawText('');
    setCleanedText('');
    setEditableText('');
    setProgress(0);
    setStatusText('');
    setErrorMsg('');
  };

  const processImageBlob = async (blob, name = 'snap.png') => {
    if (!blob) return;
    setErrorMsg('');
    setImageBlob(blob);
    setImageName(name);
    setIsProcessing(true);
    setProgress(5);
    setStatusText('Starting OCR...');

    try {
      const result = await runClientOcr(blob, ({ status, progress: pct }) => {
        setStatusText(status);
        setProgress(pct);
      });
      setRawText(result.rawText);
      setCleanedText(result.cleanedText);
      setEditableText(cleanEnabled ? result.cleanedText : result.rawText);
      setStatusText(result.rawText ? 'Text extracted' : 'No text detected in image.');
      setProgress(100);
    } catch (err) {
      setErrorMsg(err.message || 'OCR extraction failed.');
      setProgress(0);
      setStatusText('');
    } finally {
      setIsProcessing(false);
    }
  };

  // Snap Screen
  const handleSnapScreen = async () => {
    if (!navigator.mediaDevices?.getDisplayMedia) {
      setErrorMsg('Screen capture is not supported in this browser.');
      return;
    }
    setErrorMsg('');
    const dialog = dialogRef.current;
    isCapturingRef.current = true;
    if (dialog?.open) dialog.close();

    let stream = null;
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({
        video: { cursor: 'never' },
        audio: false,
      });
      const video = document.createElement('video');
      video.srcObject = stream;
      video.muted = true;
      await new Promise((resolve, reject) => {
        video.onloadedmetadata = () => resolve();
        video.onerror = () => reject(new Error('Failed to load captured video stream.'));
      });
      await video.play();
      await new Promise((resolve) => setTimeout(resolve, 150));

      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth || 1280;
      canvas.height = video.videoHeight || 720;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
      if (dialog && open && !dialog.open) dialog.showModal();
      isCapturingRef.current = false;

      if (blob) {
        await processImageBlob(blob, `screen-snap-${Date.now()}.png`);
      }
    } catch (err) {
      if (dialog && open && !dialog.open) dialog.showModal();
      isCapturingRef.current = false;
      if (err?.name === 'NotAllowedError' || err?.name === 'AbortError') {
        setStatusText('Screen capture cancelled.');
      } else {
        setErrorMsg(err?.message || 'Unable to capture screen.');
      }
    } finally {
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }
      isCapturingRef.current = false;
      if (dialog && open && !dialog.open) dialog.showModal();
    }
  };

  const handleModalPaste = async (e) => {
    const items = e.clipboardData?.items;
    if (!items) return;
    for (const item of items) {
      if (item.type.startsWith('image/')) {
        e.preventDefault();
        const file = item.getAsFile();
        if (file) {
          await processImageBlob(file, file.name || 'pasted-image.png');
        }
        return;
      }
    }
  };

  const handleFileSelected = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    await processImageBlob(file, file.name || 'uploaded-image.png');
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = Array.from(e.dataTransfer?.files || []).find((f) => f.type.startsWith('image/'));
    if (!file) {
      setErrorMsg('Please drop a valid image file (PNG, JPEG, WEBP, GIF, BMP).');
      return;
    }
    await processImageBlob(file, file.name);
  };

  const handleCopyText = async () => {
    if (!editableText) return;
    try {
      await navigator.clipboard.writeText(editableText);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = editableText;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleInsert = () => {
    if (!editableText.trim()) return;
    onInsertText(editableText);
    onClose();
  };

  const handleSaveImage = async () => {
    if (!imageBlob) return;
    setErrorMsg('');
    setSavingImage(true);
    try {
      const uploaded = await uploadImageFile(imageBlob, imageName, activeDocId);
      onInsertText(`![${uploaded.name}](${uploaded.url})`);
      await loadSavedImages();
      setStatusText('Image saved to Supabase');
    } catch (err) {
      setErrorMsg(err.message || 'Failed to save image.');
    } finally {
      setSavingImage(false);
    }
  };

  const handleDeleteSavedImage = async (imageId) => {
    setErrorMsg('');
    setDeletingId(imageId);
    try {
      await apiRequest(`/api/images/${imageId}`, { method: 'DELETE' });
      setSavedImages((prev) => prev.filter((img) => img.id !== imageId));
    } catch (err) {
      setErrorMsg(err.message || 'Failed to delete image.');
    } finally {
      setDeletingId('');
    }
  };

  const showProgressBar = progress >= 1 && progress <= 99;

  return (
    <dialog
      ref={dialogRef}
      closedby="any"
      aria-labelledby={titleId}
      onPaste={handleModalPaste}
      onClose={() => {
        if (isCapturingRef.current) return;
        if (dialogRef.current) dialogRef.current.returnValue = '';
        onClose();
      }}
      className="w-full max-w-3xl rounded-2xl border border-[#E5E2DC] bg-[#FAF9F6] p-0 text-[#1F2328] shadow-2xl"
    >
      <div className="flex items-center justify-between px-6 py-4 bg-white border-b border-[#E5E2DC]">
        <div>
          <h1 id={titleId} className="font-serif text-xl font-medium text-[#1F2328]">
            OCR &amp; Screen Snap
          </h1>
          <p className="text-xs text-[#656D76]">
            Capture a screen region or upload/drop an image to extract clean text.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close OCR modal"
          className="p-1.5 rounded-lg text-[#656D76] hover:text-[#1F2328] hover:bg-[#F3F1EC]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="p-6 space-y-5 max-h-[82vh] overflow-y-auto">
        {errorMsg && (
          <div role="alert" className="flex items-start gap-2 p-3 rounded-xl bg-[#FDF3F1] border border-[#B93822]/30 text-xs text-[#9B2915]">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Source Buttons: Snap Screen & Upload Image */}
        <div className="grid grid-cols-2 gap-2.5">
          <button
            type="button"
            autoFocus
            disabled={isProcessing}
            onClick={handleSnapScreen}
            className="flex items-center gap-2.5 p-3 rounded-xl bg-white hover:bg-[#F3F1EC] border border-[#E5E2DC] text-left transition-colors disabled:opacity-60"
          >
            <span className="w-8 h-8 rounded-lg bg-[#C85A32]/10 text-[#C85A32] flex items-center justify-center shrink-0">
              <Camera className="w-4 h-4" />
            </span>
            <div>
              <div className="text-xs font-semibold text-[#1F2328]">Snap Screen</div>
              <div className="text-[11px] text-[#656D76]">Capture window or screen</div>
            </div>
          </button>

          <button
            type="button"
            disabled={isProcessing}
            onClick={() => fileInputRef.current?.click()}
            className="flex items-center gap-2.5 p-3 rounded-xl bg-white hover:bg-[#F3F1EC] border border-[#E5E2DC] text-left transition-colors disabled:opacity-60"
          >
            <span className="w-8 h-8 rounded-lg bg-[#C85A32]/10 text-[#C85A32] flex items-center justify-center shrink-0">
              <Upload className="w-4 h-4" />
            </span>
            <div>
              <div className="text-xs font-semibold text-[#1F2328]">Upload Image</div>
              <div className="text-[11px] text-[#656D76]">PNG, JPEG, WEBP, GIF, BMP</div>
            </div>
          </button>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif,image/bmp"
          onChange={handleFileSelected}
          className="hidden"
        />

        {/* Dropzone & Image Preview */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={`rounded-xl border-2 border-dashed p-4 transition-colors ${
            isDragging ? 'border-[#C85A32] bg-[#FFF7F4]' : 'border-[#E5E2DC] bg-white'
          }`}
        >
          {previewUrl ? (
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2 text-xs text-[#656D76]">
                <span className="font-mono truncate">{imageName}</span>
                <button
                  type="button"
                  onClick={handleClearImage}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#FDF3F1] hover:bg-[#FCE4DF] border border-[#B93822]/25 text-[#9B2915] font-medium shrink-0"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Delete Image</span>
                </button>
              </div>
              <img
                src={previewUrl}
                alt="OCR source preview"
                className="max-h-48 w-full object-contain rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]"
              />
            </div>
          ) : (
            <div className="py-6 text-center space-y-1.5 text-xs text-[#656D76]">
              <ImagePlus className="w-6 h-6 mx-auto text-[#C85A32]/80" />
              <p className="font-medium text-[#1F2328]">Drop an image here, or press Ctrl+V</p>
              <p>Supports PNG, JPEG, WEBP, GIF, and BMP</p>
            </div>
          )}
        </div>

        {/* Progress & Status */}
        {(statusText || showProgressBar) && (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="text-[#656D76] flex items-center gap-1.5">
                {showProgressBar && <Loader2 className="w-3.5 h-3.5 animate-spin text-[#C85A32]" />}
                <span>{statusText}</span>
              </span>
              {showProgressBar && <span className="font-mono text-[#1F2328]">{progress}%</span>}
            </div>
            {showProgressBar && (
              <div className="w-full h-2 rounded-full bg-[#F3F1EC] overflow-hidden">
                <div className="h-full bg-[#C85A32] transition-all duration-150" style={{ width: `${progress}%` }} />
              </div>
            )}
          </div>
        )}

        {/* Extracted Text Preview & Actions */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="ocr-extracted-text" className="text-xs font-semibold text-[#1F2328]">
              Extracted Text
            </label>
            <label className="inline-flex items-center gap-2 text-xs text-[#656D76] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={cleanEnabled}
                onChange={(e) => setCleanEnabled(e.target.checked)}
                className="rounded border-[#E5E2DC] text-[#C85A32] focus:ring-[#C85A32]"
              />
              <span>Clean OCR noise</span>
            </label>
          </div>

          <textarea
            id="ocr-extracted-text"
            rows={5}
            value={editableText}
            onChange={(e) => setEditableText(e.target.value)}
            placeholder="Extracted text will appear here..."
            className="w-full p-3 rounded-xl bg-white border border-[#E5E2DC] font-mono text-xs leading-relaxed focus:outline-none focus:border-[#C85A32]"
          />

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div className="flex items-center gap-2">
              {imageBlob && (
                <>
                  <button
                    type="button"
                    disabled={savingImage}
                    onClick={handleSaveImage}
                    className="px-3 py-2 rounded-xl bg-[#F3F1EC] hover:bg-[#EAE6DD] border border-[#E5E2DC] text-xs font-medium text-[#1F2328] inline-flex items-center gap-1.5 disabled:opacity-60"
                  >
                    <Save className="w-3.5 h-3.5 text-[#2E7D5B]" />
                    <span>{savingImage ? 'Saving Image...' : 'Save Image'}</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleClearImage}
                    className="px-3 py-2 rounded-xl bg-[#FDF3F1] hover:bg-[#FCE4DF] border border-[#B93822]/25 text-xs font-medium text-[#9B2915] inline-flex items-center gap-1.5"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Clear</span>
                  </button>
                </>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={!editableText}
                onClick={handleCopyText}
                className="px-3 py-2 rounded-xl bg-white hover:bg-[#F3F1EC] border border-[#E5E2DC] text-xs font-medium text-[#1F2328] inline-flex items-center gap-1.5 disabled:opacity-40"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-[#2E7D5B]" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copied!' : 'Copy Text'}</span>
              </button>

              <button
                type="button"
                disabled={!editableText.trim()}
                onClick={handleInsert}
                className="px-4 py-2 rounded-xl bg-[#C85A32] hover:bg-[#B24D27] text-white text-xs font-medium inline-flex items-center gap-1.5 disabled:opacity-40"
              >
                <span>Insert at Cursor</span>
              </button>
            </div>
          </div>
        </div>

        {/* Saved Images in Supabase with Delete option */}
        {savedImages.length > 0 && (
          <div className="pt-3 border-t border-[#E5E2DC] space-y-2">
            <h2 className="text-xs font-semibold text-[#1F2328]">Saved Images ({savedImages.length})</h2>
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
              {savedImages.map((img) => {
                const imgSrc = img.url.startsWith('http') ? img.url : `${API_BASE}${img.url}`;
                return (
                  <div
                    key={img.id}
                    className="flex items-center justify-between gap-2 p-2 rounded-xl bg-white border border-[#E5E2DC]"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <img
                        src={imgSrc}
                        alt={img.name}
                        className="w-9 h-9 rounded-lg object-cover border border-[#E5E2DC] bg-[#FAF9F6] shrink-0"
                      />
                      <div className="min-w-0">
                        <div className="text-xs font-medium truncate">{img.name}</div>
                        <div className="text-[10px] font-mono text-[#656D76]">
                          {Math.max(1, Math.round((img.size_bytes || 0) / 1024))} KB
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={deletingId === img.id}
                      onClick={() => handleDeleteSavedImage(img.id)}
                      className="px-2.5 py-1 rounded-lg bg-[#FDF3F1] hover:bg-[#FCE4DF] border border-[#B93822]/25 text-xs font-medium text-[#9B2915] inline-flex items-center gap-1 shrink-0 disabled:opacity-50"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>{deletingId === img.id ? 'Deleting...' : 'Delete'}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </dialog>
  );
}
