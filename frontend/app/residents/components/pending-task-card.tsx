import type { ReactNode } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";
import { ChevronRightIcon } from "~/shared/components/icons";

export type PendingTask = {
  title: string;
  subtitle: string;
  icon: ReactNode;
  iconClassName: string;
  className: string;
};

export function PendingTaskCard({
  title,
  subtitle,
  icon,
  iconClassName,
  className,
}: PendingTask) {
  return (
    <button
      className={buildClassName(
        "flex items-center justify-between p-3.5 rounded-2xl bg-white dark:bg-[#1A1D21] border-2 hover:shadow-sm transition-all text-left",
        className,
      )}
    >
      <div className="flex items-center gap-3 min-w-0">
        <div
          className={buildClassName(
            "w-10 h-10 rounded-xl flex items-center justify-center shrink-0",
            iconClassName,
          )}
        >
          {icon}
        </div>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">
            {title}
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400 truncate mt-0.5">
            {subtitle}
          </p>
        </div>
      </div>
      <ChevronRightIcon className="w-4 h-4 text-gray-400 shrink-0 ml-2" />
    </button>
  );
}
