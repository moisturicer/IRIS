import { noticeApi } from "@/api/notice";
import { Spinner } from "@/components/ui/Spinner";
import { useApiRead } from "@/hooks/useApiRead";
import { failureMessage } from "@/lib/readFailure";
import { NoticeText } from "./notice/NoticeText";

/** The server's current notice (IR-800). IRIS holds no notice text of its own. */
export function DataNotice() {
  const read = useApiRead((signal) => noticeApi.current({ signal }).then((r) => r.data), []);
  const notice = read.data;

  if (read.status === "loading") {
    return (
      <p role="status" className="flex items-center gap-2 text-small text-ink-quiet">
        <Spinner size="sm" />
        Loading the data notice…
      </p>
    );
  }
  // A wrong shape is treated as a failed read (CODING_STANDARDS F1).
  if (read.status !== "ready" || !notice || typeof notice.text !== "string") {
    return (
      <div className="space-y-2 text-small text-ink-quiet">
        <p role="alert">{failureMessage(read.error, { lead: "The data notice didn't load." })}</p>
        <button type="button" onClick={read.retry} className="font-semibold text-accent underline underline-offset-4">
          Try again
        </button>
      </div>
    );
  }
  return <NoticeText notice={notice} headingLevel={3} />;
}
