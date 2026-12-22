/**
 * The reader's own images (IR-1444, ADR-080): waiting beside the question box, and
 * shown again with the question they were sent with. Only their owner can load them.
 */
import { useEffect, useState } from "react";
import { attachmentsApi } from "@/api/attachments";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { AttachedImage } from "./useAttachments";

/** Shown every time, before anything is sent. Its words are ADR-080's. */
export const ATTACH_WARNING = "This image will be sent to an AI company with your question. "
  + "Don't attach unpublished or confidential work unless you're allowed to share it.";
export const ATTACH_WARNING_MANY = "These images will be sent to an AI company with your question. "
  + "Don't attach unpublished or confidential work unless you're allowed to share it.";

const THUMBNAIL = "size-16 rounded-control border border-divider bg-surface object-cover";

/** What the reader is told when a question is not admitted because of its images. */
export const ATTACHMENT_REFUSALS: Record<string, string> = {
  attachments_unsupported: "Ask IRIS can't read images right now. Remove them to ask without them.",
  attachments_unavailable: "One of these images can't be sent any more. Remove them and attach them again.",
  invalid_attachments: "These images can't be sent together. Remove them and attach them again.",
};

/** The refusal code a failed submission names, or null when it was not about the images. */
export function attachmentRefusal(failure: unknown): string | null {
  const response = (failure as { response?: { status?: number; data?: { status?: unknown } } })?.response;
  const code = response?.status === 422 ? response.data?.status : undefined;
  return typeof code === "string" && code in ATTACHMENT_REFUSALS ? code : null;
}

function StoredImage({ id, alt }: { id: string; alt: string }) {
  const [url, setUrl] = useState<string>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    let made: string | undefined;
    setUrl(undefined);
    setFailed(false);
    attachmentsApi.image(id, { signal: controller.signal }).then(({ data }) => {
      if (controller.signal.aborted) return;
      made = URL.createObjectURL(data);
      setUrl(made);
    }, () => { if (!controller.signal.aborted) setFailed(true); });
    return () => {
      controller.abort();
      if (made) URL.revokeObjectURL(made);
    };
  }, [id]);
  if (failed) {
    return <span role="img" aria-label={`${alt} could not be shown`}
      className={cn(THUMBNAIL, "inline-flex items-center justify-center text-ink-quiet")}>
      <i aria-hidden className="fas fa-image" /></span>;
  }
  return url
    ? <img src={url} alt={alt} draggable={false} onError={() => setFailed(true)} className={THUMBNAIL} />
    : <span aria-hidden className={cn(THUMBNAIL, "inline-block animate-pulse motion-reduce:animate-none")} />;
}

export function AttachmentTray({ images, note, onRemove }: {
  images: AttachedImage[]; note?: string; onRemove: (key: string) => void;
}) {
  if (!images.length && !note) return null;
  return (
    <div role="group" aria-label="Images to send with your question"
      className="rounded-card border border-field bg-surface px-3 py-2 text-sm">
      {images.length > 0 && <>
        <ul className="flex flex-wrap gap-2">
          {images.map((image, n) => <li key={image.key} className="relative">
            {image.preview
              ? <img src={image.preview} alt={`Image ${n + 1}: ${image.name}`} draggable={false}
                className={cn(THUMBNAIL, !image.id && "opacity-50")} />
              : image.id && <StoredImage id={image.id} alt={`Image ${n + 1}`} />}
            {!image.id && <span role="status" className="absolute inset-0 flex items-center justify-center">
              <i aria-hidden className="fas fa-spinner animate-spin text-ink motion-reduce:animate-none" />
              <span className="sr-only">Attaching {image.name}</span>
            </span>}
            <button type="button" onClick={() => onRemove(image.key)} aria-label={`Remove image ${n + 1}`} title="Remove"
              className={cn("absolute -right-2 -top-2 inline-flex size-6 items-center justify-center rounded-full border border-field bg-surface text-ink-quiet hover:text-ink", FOCUS_RING)}>
              <i aria-hidden className="fas fa-xmark text-label" />
            </button>
          </li>)}
        </ul>
        <p className="mt-2 text-small text-ink-quiet">{images.length > 1 ? ATTACH_WARNING_MANY : ATTACH_WARNING}</p>
      </>}
      {note && <p role="alert" className={cn("text-ink", images.length > 0 && "mt-2")}>{note}</p>}
    </div>
  );
}

/** Above a question: the images it was asked with, numbered as the answer names them. */
export function AskedImages({ ids }: { ids: readonly string[] }) {
  return (
    <ul aria-label="Images sent with this question" className="ml-auto flex max-w-[85%] flex-wrap justify-end gap-2">
      {ids.map((id, n) => <li key={id}><StoredImage id={id} alt={ids.length > 1 ? `Your image ${n + 1}` : "Your image"} /></li>)}
    </ul>
  );
}
