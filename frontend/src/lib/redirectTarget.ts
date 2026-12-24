/**
 * The one validator for where a sign-in may send you (IR-236). The destination comes from outside (`?next=`
 * or router state), and a second copy of this rule is how an open redirector ships. In-app paths only:
 * nothing absolute, protocol-relative, with a scheme, or an auth screen.
 */

/** Landing back on an auth screen after signing in is a loop. */
const AUTH_PATHS = new Set(["/login", "/signup"]);

/** Path, query and fragment. The route guard and the idle-timeout redirect must agree on this. */
export function wholePath(location: {
  pathname: string;
  search: string;
  hash: string;
}): string {
  return `${location.pathname}${location.search}${location.hash}`;
}

/** Highest code point a browser strips out of a URL (the C0 control range). */
const LAST_C0_CONTROL = 0x1f;
/** DEL, stripped alongside the C0 range. */
const DEL = 0x7f;

/**
 * Removes what a browser drops from a URL before parsing (C0 controls and DEL): otherwise we validate a
 * string the browser will not act on.
 */
function stripUrlControlCharacters(value: string): string {
  let out = "";
  for (const char of value) {
    const code = char.codePointAt(0) ?? 0;
    if (code > LAST_C0_CONTROL && code !== DEL) out += char;
  }
  return out;
}

/** `//host` and `/\host`: URL parsing treats the two alike for http(s). */
function looksProtocolRelative(path: string): boolean {
  return path.startsWith("//") || path.startsWith("/\\");
}

/** `candidate` as an in-app path, or `null`. Takes `unknown`: it comes from router state or a query string. */
export function safeRedirectPath(candidate: unknown): string | null {
  if (typeof candidate !== "string") return null;

  const cleaned = stripUrlControlCharacters(candidate).trim();

  // Rejects relative paths and every scheme in one check.
  if (!cleaned.startsWith("/")) return null;

  // Both spellings of "same scheme, different host", refused up front so the
  // common case never reaches the parser.
  if (looksProtocolRelative(cleaned)) return null;

  let url: URL;
  try {
    url = new URL(cleaned, window.location.origin);
  } catch {
    return null;
  }

  // The backstop. Anything that resolved off-origin, however it was spelled,
  // stops here.
  if (url.origin !== window.location.origin) return null;

  // Checked again on the output, and needed: `new URL` resolves `/..//evil.example` into the pathname
  // `//evil.example`, passing both checks above.
  if (looksProtocolRelative(url.pathname)) return null;

  if (AUTH_PATHS.has(url.pathname)) return null;

  // Query and fragment are part of the destination: a deep link into the review
  // queue carries its filters, and an anchor carries the row someone was told
  // to look at.
  return `${url.pathname}${url.search}${url.hash}`;
}
