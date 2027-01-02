import type { ReactNode } from "react";
import { Link } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { ChevronRight } from "lucide-react";

export type PendingTask = {
  title: string;
  to: string;
  subtitle: string;
  icon: ReactNode;
  iconClassName: string;
  className: string;
};

export function PendingTaskCard({
  title,
  to,
  subtitle,
  icon,
  iconClassName,
  className,
}: PendingTask) {
  return (
    <Link
      to={to}
      className={buildClassName(
        "flex items-center justify-between p-3.5 rounded-2xl bg-card border-2 hover:shadow-sm transition-all text-left cursor-pointer",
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
          <p className="text-sm font-semibold text-foreground truncate">
            {title}
          </p>
          <p className="text-xs text-muted-foreground truncate mt-0.5">
            {subtitle}
          </p>
        </div>
      </div>
      <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0 ml-2" />
    </Link>
  );
}
