import { NavLink } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { navItemsForRole, type AppRole } from "./nav-items";

export function MobileMenu({ role }: { role: AppRole }) {
  return (
    <nav
      aria-label="Navegación principal"
      className="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-card px-2 pb-[env(safe-area-inset-bottom)] lg:hidden"
    >
      <div className="mx-auto flex h-16 max-w-lg items-stretch justify-around gap-1 overflow-x-auto">
        {navItemsForRole(role).map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            aria-label={item.desktopLabel}
            className="relative flex min-w-16 shrink-0 flex-col items-center justify-center gap-1"
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute top-0 h-0.5 w-7 rounded-full bg-primary" />
                )}
                <span className={isActive ? "text-foreground" : "text-muted-foreground"}>
                  {item.icon}
                </span>
                <span className={buildClassName("text-[10px] font-medium", isActive ? "text-foreground" : "text-muted-foreground")}>
                  {item.mobileLabel}
                </span>
              </>
            )}
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
