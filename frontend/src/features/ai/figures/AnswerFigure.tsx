import { useEffect, useId, useState } from "react";
import { Link } from "react-router-dom";
import { recordsApi } from "@/api/records";
import { useElementWidth } from "@/hooks/useElementWidth";
import { useCitationLink } from "@/lib/citedPage";
import type { ChatCitation } from "@/types/ai";
import type { PaperFigure } from "./placeFigures";
import { shortCaption } from "./shortCaption";

const MAX_HEIGHT = 320;

function useFigureImage(record: number, figure: number) {
  const [image, setImage] = useState<{ url: string | null; failed: boolean }>({ url: null, failed: false });
  useEffect(() => {
    const controller = new AbortController();
    let url: string | null = null;
    setImage({ url: null, failed: false });
    recordsApi.figureImage(record, figure, { signal: controller.signal }).then(
      ({ data }) => {
        if (controller.signal.aborted) return;
        url = URL.createObjectURL(data);
        setImage({ url, failed: false });
      },
      () => { if (!controller.signal.aborted) setImage({ url: null, failed: true }); },
    );
    return () => {
      controller.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [record, figure]);
  return { ...image, fail: () => setImage({ url: null, failed: true }) };
}

/**
 * A figure an answer points at, under the first sentence of the author's own
 * caption (IR-293, IR-1451). The image opens the page that prints all of it.
 *
 * Nothing here says what the figure shows: the description IRIS wrote for
 * search is never displayed, nor read out (ADR-056 decision 10). A figure that
 * cannot be fetched or drawn leaves nothing behind.
 */
export function AnswerFigure({ record, figure, title, citation }: {
  record: number;
  figure: PaperFigure;
  /** The paper's title, where the page does not already say it. */
  title?: string;
  /** The citation of this caption, when the answer cited it: it carries the highlight. */
  citation?: ChatCitation;
}) {
  const captionId = useId();
  const { url, failed, fail } = useFigureImage(record, figure.id);
  const [natural, setNatural] = useState<{ width: number; height: number } | null>(null);
  const [areaRef, areaWidth] = useElementWidth<HTMLElement>(120);
  const { to, state } = useCitationLink(citation ?? {
    marker: 0, chunk_id: 0, record_id: record, record_title: title ?? "", page: figure.page,
    text: figure.caption, context_path: [], regions: [],
  });

  if (failed) return null;

  const fit = natural && Math.min(1, MAX_HEIGHT / natural.height, (areaWidth || natural.width) / natural.width);
  const size = natural && fit ? { width: Math.round(natural.width * fit), height: Math.round(natural.height * fit) } : null;

  return (
    <figure ref={areaRef} aria-labelledby={url ? captionId : undefined} className="not-prose my-4 min-w-0">
      {!url && <div aria-hidden className="mx-auto h-40 max-w-md animate-pulse rounded-control bg-disabled-surface motion-reduce:animate-none" />}
      {url && (
        <>
          <Link
            to={to}
            state={state}
            title={`Open the paper at page ${figure.page}`}
            className="mx-auto block w-fit max-w-full overflow-hidden rounded-control bg-surface ring-1 ring-divider hover:ring-accent/50"
          >
            <img
              src={url}
              alt={`Figure from ${title ? `${title}, ` : ""}page ${figure.page}. Open the paper at this page`}
              draggable={false}
              onLoad={(e) => setNatural({ width: e.currentTarget.naturalWidth, height: e.currentTarget.naturalHeight })}
              onError={fail}
              className="mx-auto block max-w-full"
              style={size ?? { maxHeight: MAX_HEIGHT }}
            />
          </Link>
          <figcaption className="mt-2 text-center text-small text-ink-quiet">
            <span id={captionId} className="line-clamp-2 break-words">{shortCaption(figure.caption)}</span>
            <span className="block">{title ? `${title}, page ${figure.page}` : `Page ${figure.page}`}</span>
          </figcaption>
        </>
      )}
    </figure>
  );
}
