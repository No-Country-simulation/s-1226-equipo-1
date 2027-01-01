import type * as React from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { omitKeys } from "../utils/omit-keys.js";
import { Spinner } from "./spinner.js";

type ButtonVariant =
  | "primary"
  | "secondary"
  | "outline"
  | "ghost"
  | "link"
  | "floating"
  | "destructive"
  | "surface";

type ButtonShape = "default" | "round" | "pill";

type ButtonSize = "xs" | "sm" | "md" | "lg";

type IconPosition = "left" | "right";

interface ButtonBaseProps {
  variant?: ButtonVariant;
  shape?: ButtonShape;
  size?: ButtonSize;
  icon?: React.ReactNode;
  iconPosition?: IconPosition;
  loading?: boolean;
}

type ButtonAsButtonProps = ButtonBaseProps &
  Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "size"> & {
    as?: "button";
  };

type ButtonAsAnchorProps = ButtonBaseProps &
  React.AnchorHTMLAttributes<HTMLAnchorElement> & {
    as: "a";
    disabled?: boolean;
  };

// An icon alone says nothing to a screen reader, so it needs a name.
type AccessibleNameProps =
  | { children: NonNullable<React.ReactNode> }
  | { children?: never; "aria-label": string }
  | { children?: never; "aria-labelledby": string };

export type ButtonProps = (ButtonAsButtonProps | ButtonAsAnchorProps) &
  AccessibleNameProps;

const variants: Record<ButtonVariant, string> = {
  primary:
    "bg-primary text-primary-foreground hover:bg-primary/90 active:bg-primary/80",
  secondary: "bg-secondary text-secondary-foreground hover:bg-secondary/80",
  outline:
    "border border-border bg-transparent hover:bg-accent hover:text-accent-foreground",
  ghost: "bg-transparent hover:bg-accent hover:text-accent-foreground",
  link: "bg-transparent text-primary underline-offset-4 hover:underline",
  // A FAB-style button that floats over the page: elevated surface and a
  // shadow. Pair it with shape="round" and icon-only usage at size="sm".
  floating:
    "border border-border bg-card text-card-foreground shadow-lg hover:bg-accent",
  destructive:
    "bg-destructive text-on-destructive hover:bg-destructive/90 active:bg-destructive/80",
  surface:
    "border border-border bg-card text-muted-foreground hover:bg-muted hover:text-muted-foreground",
};

const sizes: Record<ButtonSize, string> = {
  xs: "h-auto min-h-7 px-3 py-1 text-xs gap-1.5",
  sm: "h-auto min-h-11 sm:min-h-10 w-24 px-3 py-3 text-xs gap-1.5 sm:py-2",
  md: "h-auto min-h-12 sm:min-h-11 w-32 px-4 py-3 text-sm gap-2 sm:py-2.5",
  lg: "h-auto min-h-[52px] sm:min-h-12 w-40 px-5 py-3.5 text-base gap-2.5 sm:py-3",
};

const iconOnlySizes: Record<ButtonSize, string> = {
  xs: "size-10 p-0",
  sm: "size-11 p-0 sm:size-10",
  md: "size-12 p-0 sm:size-11",
  lg: "size-[52px] p-0 sm:size-12",
};

const iconSizes: Record<ButtonSize, string> = {
  xs: "size-4",
  sm: "size-4",
  md: "size-5",
  lg: "size-6",
};

const baseStyles =
  "box-border inline-flex shrink-0 items-center justify-center overflow-hidden whitespace-nowrap font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 aria-disabled:pointer-events-none aria-disabled:opacity-50";

// Shape is an axis of its own so any variant can be round or pill without
// a new variant per combination. The radius lives here instead of the base
// so no two radius utilities compete on the same element.
const shapes: Record<ButtonShape, string> = {
  default: "rounded-xl",
  round: "rounded-full",
  pill: "rounded-full",
};

const iconStyles =
  "inline-flex shrink-0 items-center justify-center overflow-hidden [&_svg]:block [&_svg]:!size-full [&_svg]:max-h-full [&_svg]:max-w-full";

const internalProps = [
  "as",
  "variant",
  "shape",
  "size",
  "icon",
  "iconPosition",
  "loading",
  "className",
  "children",
] as const;

// TODO: Pending final design validation with the UX/UI team.
// Variants, sizes, dimensions and responsive behavior may change.

export function Button(props: ButtonProps) {
  const {
    variant = "primary",
    shape = "default",
    size = "md",
    icon,
    iconPosition = "left",
    loading = false,
    children,
    className,
  } = props;

  const hasChildren = children !== null && children !== undefined;
  const iconOnly = !hasChildren && !!icon;

  const isDisabled =
    loading ||
    ("disabled" in props && !!props.disabled) ||
    ("aria-disabled" in props &&
      (props["aria-disabled"] === true || props["aria-disabled"] === "true"));

  const classes = buildClassName(
    baseStyles,
    shapes[shape],
    isDisabled ? undefined : "cursor-pointer",
    variants[variant],
    iconOnly ? iconOnlySizes[size] : sizes[size],
    className,
  );

  const iconNode = icon ? (
    <span
      className={buildClassName(iconStyles, iconSizes[size])}
      aria-hidden="true"
    >
      {icon}
    </span>
  ) : null;

  const content = loading ? (
    <>
      <Spinner size={size} label="Cargando" />
      {hasChildren && <span className="sr-only">{children}</span>}
    </>
  ) : (
    <>
      {iconPosition === "left" && iconNode}

      {hasChildren && <span className="min-w-0 truncate">{children}</span>}

      {iconPosition === "right" && iconNode}
    </>
  );

  if (props.as === "a") {
    const anchorProps = omitKeys(props, [...internalProps, "disabled"]);

    return (
      <a
        {...anchorProps}
        href={isDisabled ? undefined : anchorProps.href}
        className={classes}
        aria-disabled={isDisabled || undefined}
        aria-busy={loading || undefined}
        tabIndex={isDisabled ? -1 : anchorProps.tabIndex}
        onClick={(event) => {
          if (isDisabled) {
            event.preventDefault();
            return;
          }

          anchorProps.onClick?.(event);
        }}
      >
        {content}
      </a>
    );
  }

  const buttonProps = omitKeys(props, internalProps);

  return (
    <button
      {...buttonProps}
      type={buttonProps.type ?? "button"}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={classes}
    >
      {content}
    </button>
  );
}
