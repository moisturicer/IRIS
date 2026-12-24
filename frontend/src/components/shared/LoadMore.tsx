import { Button } from "@/components/ui/Button";

interface LoadMoreProps {
  /** The server has another page. */
  hasMore: boolean;
  /** The last attempt to read the next page failed; shown above the button. */
  error: string | null;
  loading: boolean;
  onLoadMore: () => void;
  /** Spacing and borders from the screen the control sits in. */
  className?: string;
}

/**
 * "Load more" under a paged list (IR-1100): shown only while the server has another page, or a failed
 * read waits for a retry.
 */
export function LoadMore({ hasMore, error, loading, onLoadMore, className = "" }: LoadMoreProps) {
  if (!hasMore && !error) return null;
  return (
    <div className={`flex flex-col items-center gap-2 ${className}`}>
      {error && <p role="alert" className="text-small text-ink">{error}</p>}
      <Button type="button" variant="outline" size="sm" onClick={onLoadMore} loading={loading}>
        Load more
      </Button>
    </div>
  );
}
