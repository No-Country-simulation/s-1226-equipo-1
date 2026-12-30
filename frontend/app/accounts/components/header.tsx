import type { ComponentProps } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";
import { Bell, ChevronDown } from "lucide-react";

type HeaderProps = ComponentProps<"header"> & {
  firstName: string;
  label: string;
  hasNotifications?: boolean;
};

export function Header({
  firstName,
  label,
  hasNotifications = true,
  className,
  ...rest
}: HeaderProps) {
  return (
    <header
      {...rest}
      className={buildClassName(
        "w-full px-4 sm:px-6 lg:px-8 pt-6 pb-4",
        className,
      )}
    >
      <div className="flex items-start sm:items-center justify-between gap-4">
        <div className="flex flex-col lg:flex-row lg:items-center gap-2 lg:gap-4">
          <h1 className="text-2xl font-bold text-foreground tracking-tight">
            Hola, {firstName}
          </h1>
          <button className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-card border border-border text-xs font-medium text-muted-foreground hover:bg-muted transition-colors w-fit">
            <span>{label}</span>
            <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
          </button>
        </div>

        <button className="relative p-2.5 rounded-full bg-card border border-border text-muted-foreground hover:bg-muted transition-colors shrink-0">
          <Bell className="w-5 h-5" />
          {hasNotifications && (
            <span className="absolute top-2 right-2.5 w-2 h-2 bg-destructive rounded-full ring-2 ring-card" />
          )}
        </button>
      </div>
    </header>
  );
}
