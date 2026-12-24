import { useEffect, useState } from "react";

import { profileApi } from "@/api/profile";

/** An `<img src>` cannot send the Bearer header, so the photo is fetched like a document (IR-699). */
export function useAuthedImage(photoUrl: string | null): string | null {
  const [src, setSrc] = useState<string | null>(null);
  useEffect(() => {
    setSrc(null);
    if (!photoUrl) return;
    let objectUrl: string | null = null;
    let current = true;
    profileApi.photo(photoUrl)
      .then(({ data }) => {
        if (!current) return;
        objectUrl = URL.createObjectURL(data);
        setSrc(objectUrl);
      })
      .catch(() => { if (current) setSrc(null); });
    return () => {
      current = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [photoUrl]);
  return src;
}
