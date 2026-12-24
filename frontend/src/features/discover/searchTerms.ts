import React from "react";

import { MATCH } from "@/components/ui/highlightRoles";

import { escapeRegExp } from "./discoverUtils";

/**
 * Discover searches by word (IR-1095). The endpoint requires every word it is given but cannot ignore
 * filler words or punctuation, so the page strips them, and each card highlights the same words.
 */

/** Words that can be a subject ("IT", "may", "will") are deliberately left out. */
const STOPWORDS = new Set([
  "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can", "could", "did", "do", "does",
  "for", "from", "has", "have", "how", "if", "in", "into", "is", "its", "of", "on",
  "or", "should", "so", "that", "the", "their", "there", "these", "this", "those", "to", "was", "were",
  "what", "when", "where", "which", "who", "whom", "whose", "why", "with", "would",
]);

const QUESTION_WORDS = new Set([
  "what", "why", "how", "when", "where", "who", "whom", "whose", "which",
  "can", "could", "do", "does", "did", "is", "are", "was", "were", "will", "would", "should", "shall",
]);

/** Inner hyphens and apostrophes stay ("low-cost", "women's"). */
const WORD = /[\p{L}\p{N}]+(?:[-'’][\p{L}\p{N}]+)*/gu;

function words(text: string): string[] {
  return text.match(WORD) ?? [];
}

/** When everything typed is a stopword the typed words stay, so a search is never silently emptied. */
export function searchTerms(text: string): string[] {
  const all = [...new Set(words(text).map((word) => word.toLowerCase()))];
  const content = all.filter((word) => !STOPWORDS.has(word));
  return content.length > 0 ? content : all;
}

/** Ends in "?", or opens with a question word followed by at least one more word. */
export function looksLikeQuestion(text: string): boolean {
  const trimmed = text.trim();
  const typedWords = words(trimmed);
  if (typedWords.length === 0) return false;
  if (trimmed.endsWith("?")) return true;
  return typedWords.length >= 2 && QUESTION_WORDS.has(typedWords[0].toLowerCase());
}

/** Returns the plain string when there is nothing to mark. */
export function highlightTerms(text: string | null | undefined, query: string): React.ReactNode {
  const source = text ?? "";
  // Longest first, so "forecasting" is marked whole rather than as "forecast".
  const terms = searchTerms(query).sort((a, b) => b.length - a.length);
  if (terms.length === 0 || !source) return source;

  const pattern = new RegExp(`(${terms.map(escapeRegExp).join("|")})`, "gi");
  // Split with one capture group puts every match at an odd index.
  const parts = source.split(pattern);
  return React.createElement(
    React.Fragment,
    null,
    ...parts.map((part, i) =>
      i % 2 === 1
        ? React.createElement(
            "mark",
            { key: i, className: `${MATCH} rounded-none px-px` },
            part,
          )
        : part,
    ),
  );
}
