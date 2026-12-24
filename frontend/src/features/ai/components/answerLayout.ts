/**
 * The one Markdown style for a model's answer (IR-450) and the chat column width (IR-451), shared by chat and
 * the AI Overview. Colours and tables live in `tailwind.config.js` under `typography`.
 */
export const ANSWER_MARKDOWN = [
  "chat-markdown prose prose-base max-w-none prose-pre:my-2 prose-pre:bg-selected prose-pre:text-ink",
  // One reading type for every model answer (IR-1306): 16 px Inter at 1.75. Headings are maroon Garamond,
  // sized above the body text because its small x-height reads small.
  "text-md prose-p:leading-[1.75] prose-li:leading-[1.75] prose-li:my-[0.3em] prose-li:marker:text-accent",
  "prose-headings:text-accent prose-h1:border-b-0 prose-h2:border-b-0 prose-h1:pb-0 prose-h2:pb-0",
  "prose-h1:text-[1.3125em] prose-h2:text-[1.1875em] prose-h3:text-[1.125em] prose-h4:text-[1.0625em]",
  "prose-h1:mt-[1.6em] prose-h2:mt-[1.6em] prose-h3:mt-[1.3em] prose-h1:mb-[0.35em] prose-h2:mb-[0.35em] prose-h3:mb-[0.3em]",
].join(" ");

/** As an Ask IRIS answer, but justified like the abstract (IR-1221, IR-1306). */
export const OVERVIEW_MARKDOWN = [
  ANSWER_MARKDOWN,
  "[&_p]:text-justified",
].join(" ");

// The thread's width: one literal, so Tailwind sees the whole class.
const CHAT_MEASURE = "max-w-[min(92vw,136ch)]";

/**
 * Shared by the transcript and composer so they cannot drift (IR-451). `92vw` avoids a horizontal scrollbar
 * on a narrow screen; the 136-character cap is at the owner's request.
 */
export const CHAT_COLUMN = `w-full ${CHAT_MEASURE} mx-auto`;

/** At or below this page width, not window width, conversations open as a dialog (IR-1233). */
export const ASK_PHONE_MAX_PX = 640;

// Auto margins center the opening content and collapse when it needs to scroll.
export const CHAT_OPENING = "overflow-y-auto before:my-auto before:content-[''] after:my-auto after:content-['']";

export const CHAT_COMPOSER_SURFACE =
  "rounded-card border border-field bg-surface transition-[border-color,box-shadow] duration-150 hover:border-accent/50 hover:ring-4 hover:ring-focus/15 focus-within:border-accent focus-within:ring-2 focus-within:ring-focus/20 motion-reduce:transition-none";

// Grows with the question up to a cap; browsers without field-sizing keep `rows`.
export const CHAT_COMPOSER_FIELD =
  "resize-none caret-brand [field-sizing:content] max-h-40 overflow-y-auto scrollbar-thin";

// A new chat's prompt, starters and composer share this narrower measure (IR-1090).
export const CHAT_OPENING_COLUMN = "mx-auto w-full max-w-[min(92vw,68ch)]";

// A round composer control: 44 px on touch, 36 px beside a pointer.
export const CHAT_COMPOSER_ICON =
  "inline-flex size-11 shrink-0 items-center justify-center rounded-full [@media(pointer:fine)]:size-9";
