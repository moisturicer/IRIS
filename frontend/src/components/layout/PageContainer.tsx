import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * The page frame: one margin and one width for every page (IR-519, IR-521, IR-1353), so moving between
 * pages never moves the content sideways. A page sets neither, and a wide table scrolls inside its own box.
 * Ask IRIS, the PDF reader and the review workspace fill the window and sit outside it.
 *
 * Not fluid scaling: that would cancel browser zoom (WCAG 1.4.4).
 */

export const PAGE_GUTTER = "p-4 sm:p-7";

/**
 * - **standard**: centred, up to 1440px; running text keeps its own reading measure.
 * - **wide-left**: up to 1600px, for the record Overview only, which pins a rail to its right edge (IR-1144).
 *
 * Whole class strings, because Tailwind only generates what it finds written out.
 */
export type PageWidth = "standard" | "wide-left";

export const PAGE_WIDTH: Record<PageWidth, string> = {
  standard: "w-full max-w-page mx-auto",
  "wide-left": "w-full max-w-[100rem] mx-auto",
};

interface PageContainerProps {
  className?: string;
  children: ReactNode;
}

export function PageContainer({ className, children }: PageContainerProps) {
  return (
    <div className={PAGE_GUTTER}>
      <div className={cn(PAGE_WIDTH.standard, className)}>{children}</div>
    </div>
  );
}
