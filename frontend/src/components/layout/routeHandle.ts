/** What a route says about its page, read by the browser tab. */
export type RouteHandle = {
  /** For the browser tab (IR-1073); the page draws its own title (IR-1255). */
  title?: string;
};
