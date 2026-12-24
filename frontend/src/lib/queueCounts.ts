/** A decision in an RDCO queue changes its sidebar count without a reload (IR-1138). */
const EVENT = "iris:queue-counts-changed";

export function queueCountsChanged(): void {
  window.dispatchEvent(new Event(EVENT));
}

export function onQueueCountsChanged(onChange: () => void): () => void {
  window.addEventListener(EVENT, onChange);
  return () => window.removeEventListener(EVENT, onChange);
}
