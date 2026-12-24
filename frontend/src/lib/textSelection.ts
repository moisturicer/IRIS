/**
 * Keeps a drag-selection in a PDF text layer from jumping to unrelated text (IR-1209): over a gap between
 * spans a browser takes whatever text comes next in DOM order. Ported from pdf.js's `TextLayerBuilder`,
 * which its bare `TextLayer` lacks:
 *
 * - each layer ends with `.endOfContent`, stretched behind the spans while the layer is `.selecting`;
 * - browsers that still resolve gaps by DOM order (Chromium < 148, Safari) get it moved next to the
 *   selection's end.
 */

const layers = new Map<HTMLElement, HTMLElement>();
let listeners: AbortController | null = null;
/** Does this browser need the end element moved? Measured once per binding run. */
let endMoveNeeded: boolean | undefined;
let previous: Range | null = null;

function reset(end: HTMLElement, layer: HTMLElement) {
  layer.append(end);
  end.style.width = "";
  end.style.height = "";
  end.style.userSelect = "";
  layer.classList.remove("selecting");
}

function resetAll() {
  layers.forEach(reset);
}

/**
 * True unless the browser resolves a gap without help: Firefox, which reports
 * the end element's `user-select: none` as `-moz-user-select`, and Chromium
 * 148+. pdf.js's own test, made on an end element as pdf.js makes it.
 */
function needsEndMove(end: HTMLElement): boolean {
  if (getComputedStyle(end).getPropertyValue("-moz-user-select") === "none") return false;
  const data = (navigator as Navigator & { userAgentData?: { brands: { brand: string; version: string }[] } }).userAgentData;
  const version = data
    ? data.brands.find(({ brand }) => brand === "Chromium")?.version
    : /\bChrome\/(\d+)\b/.exec(navigator.userAgent)?.[1];
  return !(version && parseInt(version, 10) >= 148);
}

/** The element whose text the selection's moving end is in, outside any find match. */
function anchorOf(range: Range, modifyStart: boolean): Element | null {
  let anchor: Node | null = modifyStart ? range.startContainer : range.endContainer;
  if (anchor?.nodeType === Node.TEXT_NODE) anchor = anchor.parentNode;
  // Find wraps its matches in `<mark>` inside a span (`paintFindHits`); the
  // element belongs beside the span, never inside it.
  if (anchor instanceof Element && anchor.matches("mark")) anchor = anchor.parentNode;
  if (!modifyStart && range.endOffset === 0 && anchor) {
    // The selection ends at the very start of a node: it really ends in the
    // text before it.
    do {
      while (anchor && !anchor.previousSibling) anchor = anchor.parentNode;
      anchor = anchor?.previousSibling ?? null;
    } while (anchor && !anchor.childNodes.length);
  }
  return anchor instanceof Element ? anchor : null;
}

function onSelectionChange() {
  const selection = document.getSelection();
  if (!selection || selection.rangeCount === 0) {
    resetAll();
    previous = null;
    return;
  }
  const active = new Set<HTMLElement>();
  for (let i = 0; i < selection.rangeCount; i++) {
    const range = selection.getRangeAt(i);
    for (const layer of layers.keys()) {
      if (range.intersectsNode(layer)) active.add(layer);
    }
  }
  layers.forEach((end, layer) => {
    if (active.has(layer)) layer.classList.add("selecting");
    else reset(end, layer);
  });

  if (endMoveNeeded === undefined) endMoveNeeded = needsEndMove(layers.values().next().value!);
  if (!endMoveNeeded) return;

  const range = selection.getRangeAt(0);
  const modifyStart = previous !== null && (
    range.compareBoundaryPoints(Range.END_TO_END, previous) === 0
    || range.compareBoundaryPoints(Range.START_TO_END, previous) === 0
  );
  const anchor = anchorOf(range, modifyStart);
  const layer = anchor?.parentElement?.closest<HTMLElement>(".textLayer") ?? null;
  const end = layer ? layers.get(layer) : undefined;
  if (anchor && layer && end && anchor.parentElement) {
    end.style.width = layer.style.width;
    end.style.height = layer.style.height;
    end.style.userSelect = "text";
    anchor.parentElement.insertBefore(end, modifyStart ? anchor : anchor.nextSibling);
  }
  previous = range.cloneRange();
}

function listen() {
  if (listeners) return;
  listeners = new AbortController();
  const { signal } = listeners;
  let pointerDown = false;
  document.addEventListener("pointerdown", () => { pointerDown = true; }, { signal });
  document.addEventListener("pointerup", () => { pointerDown = false; resetAll(); }, { signal });
  window.addEventListener("blur", () => { pointerDown = false; resetAll(); }, { signal });
  document.addEventListener("keyup", () => { if (!pointerDown) resetAll(); }, { signal });
  document.addEventListener("selectionchange", onSelectionChange, { signal });
}

/** Bind one page's text layer after pdf.js has drawn its spans. Returns the unbind. */
export function bindTextSelection(layer: HTMLElement): () => void {
  const end = document.createElement("div");
  end.className = "endOfContent";
  layer.append(end);
  const press = new AbortController();
  layer.addEventListener("mousedown", () => layer.classList.add("selecting"), { signal: press.signal });
  layers.set(layer, end);
  listen();

  return () => {
    press.abort();
    layers.delete(layer);
    end.remove();
    layer.classList.remove("selecting");
    if (layers.size === 0) {
      listeners?.abort();
      listeners = null;
      endMoveNeeded = undefined;
      previous = null;
    }
  };
}
