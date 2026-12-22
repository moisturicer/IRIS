import { createContext } from "react";

/** Puts a question in the message box, unsent. False when the reader's own text is already there. */
export type AskAbout = (question: string) => boolean;

/** Null where there is no message box, or it is not taking text: groups are then read, not selected. */
export const AskAboutContext = createContext<AskAbout | null>(null);
