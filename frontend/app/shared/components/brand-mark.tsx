import { buildClassName } from "../utils/build-class-name.js";

export function BrandMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 28 28"
      aria-hidden="true"
      className={buildClassName("size-7 shrink-0", className)}
    >
      <rect
        x="1.5"
        y="4"
        width="20"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="5.5"
        y="11.25"
        width="21"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="1.5"
        y="18.5"
        width="12"
        height="5.5"
        rx="1.5"
        fill="currentColor"
      />
      <rect
        x="16.5"
        y="18.5"
        width="10"
        height="5.5"
        rx="1.5"
        className="text-primary"
        fill="currentColor"
      />
    </svg>
  );
}
