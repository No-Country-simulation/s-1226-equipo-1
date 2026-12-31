import type { ComponentProps } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";
import { Bell, ChevronDown } from "lucide-react";
import { Button } from "~/shared/components/button";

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
          <Button
            variant="surface"
            size="xs"
            icon={
              <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
            }
            iconPosition="right"
            className="rounded-full!"
          >
            {label}
          </Button>
        </div>

        <Button
          title="Ver notificaciones"
          variant="surface"
          size="xs"
          aria-label="Notificaciones"
          icon={
            <span className="relative inline-flex">
              <Bell className="w-5 h-5" />
              {hasNotifications && (
                <span className="absolute top-0 right-0 w-2 h-2 bg-destructive rounded-full ring-2 ring-card" />
              )}
            </span>
          }
          className="rounded-full!"
        />
      </div>
    </header>
  );
}
