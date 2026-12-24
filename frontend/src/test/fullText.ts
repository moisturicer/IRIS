/**
 * A cut (DESIGN.md Full Text Rule) is `truncate`, `text-ellipsis` or `line-clamp-*`, with or without a
 * variant. Width caps and `whitespace-nowrap` are a reviewer's call (CODING_STANDARDS F2).
 */
import { withoutComments } from "./radius";

const CUT = /(?<![\w-])(?:truncate|text-ellipsis|line-clamp-(?!none(?![\w-]))[\w[\]-]+)(?![\w-])/g;

/** Every cut class in `source`, in order of appearance, comments not read. */
export function cutClasses(source: string): string[] {
  return withoutComments(source).match(CUT) ?? [];
}
