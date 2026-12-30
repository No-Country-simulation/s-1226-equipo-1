import type { ReactNode } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";

export type QuickAccess = {
  label: string;
  icon: ReactNode;
  iconClassName: string;
  className: string;
};

export function QuickAccessCard({
  label,
  icon,
  iconClassName,
  className,
}: QuickAccess) {
  return (
    <button
      className={buildClassName(
        "flex items-center gap-3 p-3 rounded-2xl bg-white dark:bg-[#1A1D21] border-2 hover:shadow-sm transition-all text-left",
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
      <span className="flex-grow text-xs text-center font-semibold text-gray-800 dark:text-gray-200 leading-tight">
        {label}
      </span>
    </button>
  );
}
