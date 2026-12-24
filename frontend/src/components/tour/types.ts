/** One step of a guided tour (IR-997), pointing at a DOM id. */
export interface TourStep {
  id: string;
  target: string;
  title: string;
  body: string;
  /** A short list under the body, one entry per name. */
  items?: { name: string; text: string }[];
}
