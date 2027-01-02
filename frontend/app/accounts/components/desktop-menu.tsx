import type { ComponentProps } from "react";
import { NavLink } from "react-router";
import { Building2 } from "lucide-react";
import { buildClassName } from "~/shared/utils/build-class-name";
import { navItemsForRole, type AppRole } from "./nav-items";

type DesktopMenuProps = ComponentProps<"aside"> & {
  role: AppRole;
  label: string;
};

export function DesktopMenu({ role, label, className, ...rest }: DesktopMenuProps) {
  return (
    <aside
      {...rest}
      className={buildClassName(
        "fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-border bg-card px-4 py-6 lg:flex",
        className,
      )}
    >
      <div className="mb-8 flex items-center gap-3 px-2">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent text-primary">
          <Building2 className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <h2 className="text-sm font-bold leading-tight text-foreground">Ediflow</h2>
          <p className="truncate text-xs text-muted-foreground">{label}</p>
        </div>
      </div>
      <nav aria-label="Navegación principal" className="flex-1 space-y-1 overflow-y-auto">
        {navItemsForRole(role).map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              buildClassName(
                "flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "border-primary/40 bg-accent text-foreground"
                  : "border-transparent text-muted-foreground hover:bg-muted",
              )
            }
          >
            {({ isActive }) => (
              <>
                <span className={isActive ? "text-primary" : "text-muted-foreground"}>{item.icon}</span>
                <span>{item.desktopLabel}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
