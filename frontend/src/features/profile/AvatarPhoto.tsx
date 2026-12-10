import { useState, type ReactNode } from "react";

import { useAuthedImage } from "./useAuthedImage";

export function AvatarPhoto({ photoUrl, alt = "", className, children }: {
  photoUrl: string | null;
  alt?: string;
  className: string;
  children: ReactNode;
}) {
  const src = useAuthedImage(photoUrl);
  const [failedSrc, setFailedSrc] = useState<string | null>(null);

  if (!src || src === failedSrc) return <>{children}</>;
  return <img src={src} alt={alt} className={className} onError={() => setFailedSrc(src)} />;
}
