import { useCallback, useEffect, useRef, useState } from "react";
import { attachmentsApi } from "@/api/attachments";
import { errorDetail, fieldError } from "@/lib/errorDetail";

/** The limits of ADR-080; the server checks both again. */
export const MAX_IMAGES = 10;
export const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
export const IMAGE_TYPES = ["image/jpeg", "image/png"];

export const TOO_MANY = `You can attach up to ${MAX_IMAGES} images to a question.`;

export interface AttachedImage {
  key: string;
  name: string;
  /** Null while it uploads. */
  id: string | null;
  /** The reader's own file, shown before it is sent; absent for an image sent with an earlier question. */
  preview?: string;
}

/** Why the browser itself turns a file away, before anything is uploaded. */
function refusal(file: File): string | null {
  if (!IMAGE_TYPES.includes(file.type)) return `${file.name} is not a JPEG or PNG image.`;
  if (file.size > MAX_IMAGE_BYTES) return `${file.name} is larger than 10 MB. Choose a smaller one.`;
  return null;
}

/**
 * The images waiting to go with the next question (IR-1444). Each is uploaded as
 * soon as it is chosen, one at a time, and deleted at once when the reader removes it.
 */
export function useAttachments() {
  const [images, setImages] = useState<AttachedImage[]>([]);
  const [note, setNote] = useState<string>();
  const now = useRef<AttachedImage[]>([]);
  const queue = useRef<Promise<void>>(Promise.resolve());

  const update = useCallback((next: AttachedImage[]) => {
    for (const image of now.current) {
      if (image.preview && !next.some((kept) => kept.key === image.key)) URL.revokeObjectURL(image.preview);
    }
    now.current = next;
    setImages(next);
  }, []);

  const add = useCallback((files: File[]) => {
    const problems: string[] = [];
    const chosen: { file: File; key: string }[] = [];
    for (const file of files) {
      const problem = refusal(file);
      if (problem) problems.push(problem);
      else if (now.current.length + chosen.length >= MAX_IMAGES) { problems.push(TOO_MANY); break; }
      else chosen.push({ file, key: crypto.randomUUID() });
    }
    setNote(problems.join(" ") || undefined);
    update([...now.current, ...chosen.map(({ file, key }) => (
      { key, name: file.name, id: null, preview: URL.createObjectURL(file) }))]);
    for (const { file, key } of chosen) {
      queue.current = queue.current.then(async () => {
        const wanted = () => now.current.some((image) => image.key === key);
        if (!wanted()) return;
        try {
          const { data } = await attachmentsApi.upload(file);
          if (wanted()) update(now.current.map((image) => (image.key === key ? { ...image, id: data.id } : image)));
          else await attachmentsApi.remove(data.id).catch(() => undefined);
        } catch (failure) {
          if (!wanted()) return;
          update(now.current.filter((image) => image.key !== key));
          setNote(`${file.name} was not attached. ${fieldError(failure, "image") ?? errorDetail(failure, "Try again.")}`);
        }
      });
    }
  }, [update]);

  const discard = useCallback((gone: AttachedImage[]) => {
    // The server keeps one that was already sent; its daily sweep catches a failure here.
    for (const image of gone) if (image.id) void attachmentsApi.remove(image.id).catch(() => undefined);
  }, []);

  const remove = useCallback((key: string) => {
    discard(now.current.filter((image) => image.key === key));
    update(now.current.filter((image) => image.key !== key));
    setNote(undefined);
  }, [discard, update]);

  /** Empties the tray: as its images are sent, or, with `unsent`, when the reader leaves the conversation. */
  const clear = useCallback((unsent = false) => {
    if (unsent) discard(now.current);
    update([]);
    setNote(undefined);
  }, [discard, update]);

  /** Puts a stopped or edited question's images back, unless the reader has since chosen others. */
  const restore = useCallback((ids: readonly string[] | undefined) => {
    if (!ids?.length || now.current.length) return;
    update(ids.map((id, n) => ({ key: id, id, name: `Image ${n + 1}` })));
  }, [update]);

  // Leaving the page: the previews go, and what was not sent is deleted.
  useEffect(() => () => {
    discard(now.current);
    for (const image of now.current) if (image.preview) URL.revokeObjectURL(image.preview);
    now.current = [];
  }, [discard]);

  return { images, note, setNote, add, remove, clear, restore, uploading: images.some((image) => image.id === null) };
}
