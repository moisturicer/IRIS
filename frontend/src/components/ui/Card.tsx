import type { ReactNode } from "react";

interface CardProps {
  children:  ReactNode;
  className?: string;
  padding?:   boolean;
}

export function Card({ children, className = "", padding = true }: CardProps) {
  return (
    <div className={`bg-surface rounded-card border border-divider overflow-hidden ${padding ? "p-5" : ""} ${className}`}>
      {children}
    </div>
  );
}

export function CardHeader({ title, description }: { title: string; description?: string }) {
  return (
    <div className="mb-4">
      <h3 className="text-heading font-semibold text-ink">{title}</h3>
      {description && <p className="text-body text-ink-quiet mt-0.5">{description}</p>}
    </div>
  );
}
