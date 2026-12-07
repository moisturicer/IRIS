import { useMemo, useState } from "react";
import { Modal } from "@/components/ui/Modal";
import type { RecordListItem } from "@/types/records";
import { buildCitation, CITATION_STYLES, type CitationStyle } from "./discoverUtils";
import { cn } from "@/lib/utils";

interface PaperCiteModalProps {
  record: RecordListItem | null;
  isOpen: boolean;
  onClose: () => void;
}

/**
 * Citation builder. Every string is derived from the record's own fields —
 * authors, title and year — so nothing here depends on metadata IRIS does not
 * actually store.
 */
export function PaperCiteModal({ record, isOpen, onClose }: PaperCiteModalProps) {
  const [style, setStyle] = useState<CitationStyle>("APA");
  const [copied, setCopied] = useState(false);

  const citation = useMemo(
    () => (record ? buildCitation(record, style) : ""),
    [record, style],
  );

  if (!record) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(citation);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <Modal open={isOpen} onClose={onClose} title="Cite this paper" size="lg">
      <div className="space-y-4">
        <p className="break-words text-xs text-ink-quiet leading-relaxed">
          <span className="font-semibold text-ink-quiet">{record.title}</span>
        </p>

        {/* Style switcher */}
        <div className="flex items-center gap-1.5">
          {CITATION_STYLES.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setStyle(option)}
              className={cn(
                "px-3 py-1.5 rounded-card text-xs font-bold transition cursor-pointer",
                style === option
                  ? "bg-action text-action-ink"
                  : "bg-disabled-surface text-ink-quiet hover:bg-selected/70",
              )}
            >
              {option}
            </button>
          ))}
        </div>

        {/* Citation body */}
        <pre className="bg-canvas border border-divider/70 rounded-control p-4 text-xs text-ink whitespace-pre-wrap break-words font-mono leading-relaxed max-h-64 overflow-y-auto">
          {citation}
        </pre>

        <div className="flex items-center justify-between gap-3">
          <p className="text-label text-ink-quiet">
            Generated from the record&apos;s authors, title and year.
          </p>
          <button
            type="button"
            onClick={handleCopy}
            className="px-4 py-2 rounded-card bg-action hover:bg-action-hover text-action-ink text-xs font-bold transition flex items-center gap-1.5 shrink-0"
          >
            <i className={cn("fas text-label", copied ? "fa-check" : "fa-copy")} aria-hidden />
            <span>{copied ? "Copied" : "Copy citation"}</span>
          </button>
        </div>
      </div>
    </Modal>
  );
}
