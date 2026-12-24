/**
 * The one place pdf.js is imported (IR-335), so tests can mock it: jsdom has no canvas and can't run the
 * worker. The worker is bundled by Vite, never fetched from a CDN.
 */
import * as pdfjsLib from "pdfjs-dist";
import pdfWorkerSrc from "pdfjs-dist/build/pdf.worker.min.mjs?url";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerSrc;

export type PdfDocument = pdfjsLib.PDFDocumentProxy;
export type PdfPage = pdfjsLib.PDFPageProxy;

export interface LoadedPdf {
  document: PdfDocument;
  /** Lives on the loading task, not `PDFDocumentProxy` (`document.destroy` does not exist). */
  destroy: () => Promise<void>;
}

/**
 * Opens a PDF from its bytes. `destroy` is safe to call twice (IR-565). Aborting `signal` while opening
 * releases it at once, so pdf.js doesn't parse a file nobody will read.
 */
export async function loadPdfDocument(data: ArrayBuffer, signal?: AbortSignal): Promise<LoadedPdf> {
  const task = pdfjsLib.getDocument({ data });
  let released: Promise<void> | null = null;
  const destroy = () => (released ??= task.destroy());
  const onAbort = () => void destroy();
  if (signal?.aborted) onAbort();
  signal?.addEventListener("abort", onAbort, { once: true });
  try {
    const document = await task.promise;
    return { document, destroy };
  } catch (error) {
    await destroy();
    throw error;
  } finally {
    signal?.removeEventListener("abort", onAbort);
  }
}

export interface PageSize {
  width:  number;
  height: number;
}

/**
 * Synchronous, so every page's box can be sized the moment the zoom changes, before any canvas repaints
 * (IR-352). At scale 1 it is the size in PDF points.
 */
export function pageSize(page: PdfPage, scale: number): PageSize {
  const { width, height } = page.getViewport({ scale });
  return { width, height };
}

/**
 * Drawn off-screen and copied in: resizing a canvas clears it (IR-352). Cancellable, so a stale render
 * never paints over a newer one.
 */
export function renderPageToCanvas(
  page: PdfPage,
  canvas: HTMLCanvasElement,
  scale: number,
): { promise: Promise<void>; cancel: () => void } {
  const viewport = page.getViewport({ scale });
  const offscreen = document.createElement("canvas");
  offscreen.width = viewport.width;
  offscreen.height = viewport.height;

  const task = page.render({ canvas: offscreen, viewport });
  return {
    promise: task.promise.then(() => {
      canvas.width = offscreen.width;
      canvas.height = offscreen.height;
      canvas.getContext("2d")?.drawImage(offscreen, 0, 0);
    }),
    cancel: () => task.cancel(),
  };
}

/**
 * One run of a page's text (IR-353). `top` and `bottom` are fractions of page height, like a citation's
 * `Region`. Runs are in text-layer span order, so a run's index is its span.
 */
export interface TextRun {
  str: string;
  /** The run ends a line: find reads a space here, not two words joined. */
  eol: boolean;
  top: number;
  bottom: number;
}

/** A glyph's descent below its baseline, as a share of its height. */
const DESCENT = 0.2;

type TextContent = Awaited<ReturnType<PdfPage["getTextContent"]>>;
type ContentItem = TextContent["items"][number];
type TextItem = Extract<ContentItem, { str: string }>;

/** Shared by the text layer and find, so the worker is asked once (IR-353). */
const textContents = new WeakMap<PdfPage, Promise<TextContent>>();

function textContent(page: PdfPage): Promise<TextContent> {
  let content = textContents.get(page);
  if (!content) {
    content = page.getTextContent();
    textContents.set(page, content);
  }
  return content;
}

function isTextItem(item: ContentItem): item is TextItem {
  return "str" in item;
}

/** A scanned page yields none or only whitespace: that is "no searchable text", not "no matches" (IR-353). */
export async function pageText(page: PdfPage): Promise<TextRun[]> {
  const { items } = await textContent(page);
  const viewport = page.getViewport({ scale: 1 });
  return items.filter(isTextItem).map((item) => {
    const tx = pdfjsLib.Util.transform(viewport.transform, item.transform);
    const fontHeight = Math.hypot(tx[2], tx[3]);
    const baseline = tx[5];
    return {
      str: item.str,
      eol: item.hasEOL,
      top: clampFraction((baseline - fontHeight) / viewport.height),
      bottom: clampFraction((baseline + fontHeight * DESCENT) / viewport.height),
    };
  });
}

function clampFraction(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export interface TextLayerHandle {
  /** Settles once every span is in the container. */
  promise: Promise<void>;
  /** Lays the spans out again for a new zoom. */
  update: (scale: number) => void;
  cancel: () => void;
  /** One span per `TextRun`, in the same order. */
  spans: () => HTMLElement[];
}

/**
 * Transparent positioned spans for selection and find (IR-353). Placed in percentages and sized from
 * `--total-scale-factor`, so they follow a zoom without a re-render; `update` only re-measures widths.
 */
export function renderTextLayer(page: PdfPage, container: HTMLElement, scale: number): TextLayerHandle {
  let layer: pdfjsLib.TextLayer | null = null;
  let cancelled = false;
  const promise = textContent(page).then((content) => {
    if (cancelled) return;
    layer = new pdfjsLib.TextLayer({
      textContentSource: content,
      container,
      viewport: page.getViewport({ scale }),
    });
    // pdf.js sizes the layer with CSS `round()`; the page's box already has
    // the right size, and the layer is `inset: 0` inside it.
    container.style.width = "100%";
    container.style.height = "100%";
    return layer.render();
  });
  return {
    promise: promise.then(() => undefined),
    update: (next) => layer?.update({ viewport: page.getViewport({ scale: next }) }),
    cancel: () => {
      cancelled = true;
      layer?.cancel();
    },
    spans: () => layer?.textDivs ?? [],
  };
}
