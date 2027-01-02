import { LoaderCircle } from "lucide-react";
import type { ComponentProps } from "react";
import { buildClassName } from "../utils/build-class-name.js";

export type SpinnerSize = "xs" | "sm" | "md" | "lg";

export interface SpinnerProps extends Omit<
  ComponentProps<typeof LoaderCircle>,
  "size"
> {
  size?: SpinnerSize;
  label: string;
}

const sizeClasses: Record<SpinnerSize, string> = {
  xs: "size-3",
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
      <LoaderCircle
        aria-hidden="true"
        className={buildClassName(
          "animate-spin text-current",
          sizeClasses[size],
          className,
        )}
        {...props}
      />
    </span>
  );
}
