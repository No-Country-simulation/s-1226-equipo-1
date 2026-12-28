import type { SVGProps } from "react";
import { buildClassName } from "../utils/build-class-name.js";

export type SpinnerSize = "sm" | "md" | "lg";

export interface SpinnerProps extends Omit<
  SVGProps<SVGSVGElement>,
  "children"
> {
  size?: SpinnerSize;
  label: string;
}

const sizeClasses: Record<SpinnerSize, string> = {
  sm: "size-4",
  md: "size-6",
  lg: "size-8",
};

// TODO: pendiente de ver diseño final del equipo de UXUI
export function Spinner({
  size = "md",
  label,
  className,
  ...props
}: SpinnerProps) {
  return (
    <span role="status" aria-label={label} className="inline-flex shrink-0">
      <svg
        aria-hidden="true"
        viewBox="0 0 24 24"
        fill="none"
        className={buildClassName(
          "animate-spin text-current",
          sizeClasses[size],
          className,
        )}
        {...props}
      >
        <circle
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="3"
          className="opacity-25"
        />
        <path
          d="M12 2a10 10 0 0 1 10 10"
          stroke="currentColor"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}
