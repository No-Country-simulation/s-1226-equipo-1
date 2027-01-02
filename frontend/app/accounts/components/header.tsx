import type { ComponentProps, ReactNode } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";

type HeaderProps = ComponentProps<"header"> & {
  title: string;
  label: string;
  action?: ReactNode;
};

export function Header({ title, label, action, className, ...rest }: HeaderProps) {
  return (
    <header
      {...rest}
      className={buildClassName(
        "flex w-full items-center justify-between gap-4 border-b border-border bg-card px-4 py-4 sm:px-6 lg:px-8",
        className,
      )}
    >
      <div className="min-w-0">
        <h1 className="truncate text-xl font-bold tracking-tight text-foreground sm:text-2xl">
          {title}
        </h1>
        <p className="mt-1 truncate text-sm text-muted-foreground">{label}</p>
      </div>
      {action}
    </header>
  );
}
