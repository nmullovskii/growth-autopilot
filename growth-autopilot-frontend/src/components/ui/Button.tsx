import { cn } from "@/lib/utils";
import { type ButtonHTMLAttributes, forwardRef } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", loading, children, className, disabled, ...props }, ref) => {
    const base =
      "inline-flex items-center justify-center gap-1.5 font-medium rounded-md transition-all focus-visible:outline-none disabled:opacity-50 disabled:cursor-not-allowed select-none";
    const variants = {
      primary: "bg-gradient-to-r from-brand-primary to-brand-end text-white hover:scale-[1.01] hover:shadow-soft active:scale-[0.99]",
      secondary: "bg-bg-alt border border-border-subtle text-text-secondary hover:border-border-strong hover:text-text-primary",
      ghost: "bg-transparent text-text-secondary hover:bg-brand-primary/10 hover:text-text-primary",
    };
    const sizes = { sm: "px-3 py-1.5 text-xs", md: "px-5 py-2.5 text-sm", lg: "px-6 py-3 text-base" };

    return (
      <button
        ref={ref}
        className={cn(base, variants[variant], sizes[size], className)}
        disabled={disabled || loading}
        {...props}
      >
        {loading && (
          <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" />
        )}
        {children}
      </button>
    );
  }
);
Button.displayName = "Button";
