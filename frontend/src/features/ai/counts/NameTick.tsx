/** A group's name under its column, wrapped inside the column's own width. */
export function NameTick({ x = 0, y = 0, payload, band }: { x?: number; y?: number; payload?: { value: string }; band: number }) {
  return (
    <foreignObject x={Number(x) - band / 2} y={Number(y)} width={band} height={64}>
      <div className="text-center text-label leading-4 text-ink-quiet [overflow-wrap:anywhere]">{payload?.value}</div>
    </foreignObject>
  );
}
