import { SearchGlyph } from "@/components/brand/IrisBrand";

interface IconProps {
  className?: string;
  /** Accessible name; omit when adjacent text already names the thing. */
  title?: string;
}

function a11y(title?: string) {
  return title
    ? { role: "img" as const, "aria-label": title }
    : { "aria-hidden": true as const, focusable: false as const };
}

export function RepositorySearchIcon({ className = "w-4 h-4", title }: IconProps) {
  return <SearchGlyph className={className} title={title} />;
}

export function CitationIcon({ className = "w-3.5 h-3.5", title }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...a11y(title)}
    >
      <path d="M3 11a3 3 0 0 1 3-3h1a3 3 0 0 1 3 3v4a3 3 0 0 1-3 3H5a2 2 0 0 1-2-2v-5z" fill="currentColor" fillOpacity="0.1" />
      <path d="M7 11V8a3 3 0 0 0-3-3" />
      <path d="M14 11a3 3 0 0 1 3-3h1a3 3 0 0 1 3 3v4a3 3 0 0 1-3 3h-2a2 2 0 0 1-2-2v-5z" fill="currentColor" fillOpacity="0.1" />
      <path d="M18 11V8a3 3 0 0 0-3-3" />
    </svg>
  );
}
