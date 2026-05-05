import { cn } from "@/lib/utils";
import { type HTMLAttributes } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  accent?: boolean;
}

export function Card({ children, className, accent, ...props }: CardProps) {
  return (
    <div
      className={cn(
        "rounded-md border border-border-subtle bg-bg-surface p-4 shadow-soft",
        accent && "border-t-brand-primary border-t-[3px]",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
