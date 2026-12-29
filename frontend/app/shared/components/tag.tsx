import React from "react";
import { buildClassName } from "../utils/build-class-name.js";

export type TagVariant = "neutral" | "info" | "success" | "warning" | "danger";
export type TagSize = "sm" | "md" | "lg";
export type TagIconPosition = "start" | "end";

export interface TagProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: TagVariant;
  size?: TagSize;
  icon?: React.ReactNode;
  iconPosition?: TagIconPosition;
}

const variantClasses: Record<TagVariant, string> = {
  neutral: "bg-muted text-foreground border-border",
  info: "bg-semaforo-blue-bg text-semaforo-blue-text border-semaforo-blue-text/30",
  success:
    "bg-semaforo-green-bg text-semaforo-green-text border-semaforo-green-text/30",
  warning:
    "bg-semaforo-orange-bg text-semaforo-orange-text border-semaforo-orange-text/30",
  danger:
    "bg-semaforo-red-bg text-semaforo-red-text border-semaforo-red-text/30",
};

const sizeClasses: Record<TagSize, string> = {
  sm: "w-24 min-h-6 px-2 py-0.5 text-xs gap-1",
  md: "w-32 min-h-7 px-2.5 py-1 text-sm gap-1.5",
  lg: "w-40 min-h-9 px-3 py-1.5 text-base gap-2",
};

const iconSizeClasses: Record<TagSize, string> = {
  sm: "h-3.5 w-3.5",
  md: "h-4 w-4",
  lg: "h-5 w-5",
};

export const Tag: React.FC<TagProps> = ({
  variant = "neutral",
  size = "md",
  icon,
  iconPosition = "start",
  className,
  children,
  ...rest
}) => {
  const hasChildren =
    children !== undefined && children !== null && children !== false;

  const renderedIcon = icon ? (
    <span
      aria-hidden={!hasChildren ? undefined : true}
      className={buildClassName(
        "inline-flex shrink-0 items-center justify-center",
        iconSizeClasses[size],
      )}
    >
      {icon}
    </span>
  ) : null;

  return (
    <span
      className={buildClassName(
        "inline-flex items-center justify-center rounded-full border font-medium leading-snug break-words",
        sizeClasses[size],
        variantClasses[variant],
        className,
      )}
      {...rest}
    >
      {iconPosition === "start" && renderedIcon}
      {hasChildren && (
        <span className="min-w-0 flex-1 text-center">{children}</span>
      )}
      {iconPosition === "end" && renderedIcon}
    </span>
  );
};
