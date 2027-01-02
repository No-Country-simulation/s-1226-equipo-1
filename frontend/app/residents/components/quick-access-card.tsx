import type { ReactNode } from "react";
import { Link } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";

export type QuickAccess = {
  label: string;
  to: string;
  icon: ReactNode;
  iconClassName: string;
  className: string;
};

export function QuickAccessCard({
  label,
  to,
  icon,
  iconClassName,
  className,
}: QuickAccess) {
  return (
    <Link
      to={to}
      className={buildClassName(
        "flex items-center gap-3 p-3 rounded-2xl bg-card border-2 hover:shadow-sm transition-all text-left cursor-pointer",
        className,
      )}
    >
      <div
        className={buildClassName(
          "w-9 h-9 rounded-xl flex items-center justify-center shrink-0",
          iconClassName,
        )}
      >
        {icon}
      </div>
      <span className="flex-grow text-xs text-center font-semibold text-foreground leading-tight">
        {label}
      </span>
    </Link>
  );
}
