import type { ComponentProps } from "react";
import { NavLink } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { Building2, ShieldAlert } from "lucide-react";
import { navItems } from "./nav-items";

type DesktopMenuProps = ComponentProps<"aside"> & {
  onSosClick: () => void;
};

export function DesktopMenu({
  onSosClick,
  className,
  ...rest
}: DesktopMenuProps) {
  return (
    <aside
      {...rest}
      className={buildClassName(
        "hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 lg:left-0 bg-card border-r border-border px-4 py-6 z-30",
        className,
      )}
    >
      <div className="flex items-center gap-3 px-2 mb-8">
        <div className="w-10 h-10 rounded-xl bg-accent flex items-center justify-center text-primary">
          <Building2 className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-foreground leading-tight">
            Los Álamos
          </h2>
          <p className="text-xs text-muted-foreground">
            Torre A · Depto 402
          </p>
        </div>
      </div>

      <nav className="flex-1 space-y-2">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              buildClassName(
                "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors border",
                isActive
                  ? "bg-accent border-primary/40 text-foreground"
                  : "border-transparent text-muted-foreground hover:bg-muted",
              )
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className={
                    isActive
                      ? "text-primary"
                      : "text-muted-foreground"
                  }
                >
                  {item.icon}
                </span>
                <span>{item.desktopLabel}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="pt-4 border-t border-border">
        <button
          onClick={onSosClick}
          className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-destructive hover:bg-destructive/90 text-on-destructive font-semibold text-sm shadow-sm transition-colors"
        >
          <ShieldAlert className="w-5 h-5" />
          <span>SOS</span>
        </button>
      </div>
    </aside>
  );
}
