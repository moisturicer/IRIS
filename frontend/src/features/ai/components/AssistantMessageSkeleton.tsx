import { SkeletonBlock } from "@/components/ui/Skeleton";

import { SynthesisIcon } from "./AskIrisIcons";

/** Placeholder while a grounded answer is being retrieved (FR-M3-01). */
export function AssistantMessageSkeleton() {
  return (
    <div className="flex gap-3" aria-busy="true" aria-label="IRIS is searching the repository">
      <div className="w-8 h-8 rounded-full bg-selected/60 text-accent shrink-0 flex items-center justify-center">
        <SynthesisIcon className="w-[18px] h-[18px]" spinning />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-body font-medium text-ink-quiet mb-2.5">
          Searching the research repository…
        </p>
        <div className="space-y-2.5 max-w-lg">
          <SkeletonBlock tone="strong" shape="pill" className="h-3 w-[92%]" />
          <SkeletonBlock tone="strong" shape="pill" className="h-3 w-[78%]" />
          <SkeletonBlock shape="pill" className="h-3 w-[55%]" />
        </div>
      </div>
    </div>
  );
}
