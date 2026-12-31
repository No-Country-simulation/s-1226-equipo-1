import { Fragment } from "react";
import { NavLink } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { ShieldAlert } from "lucide-react";
import { Button } from "~/shared/components/button";
import { navItems, type NavItem } from "./nav-items";

type MobileMenuProps = {
  onSosClick: () => void;
};

export function MobileMenu({ onSosClick }: MobileMenuProps) {
  return (
    <nav className="lg:hidden fixed bottom-0 inset-x-0 bg-card border-t border-border px-2 z-30">
      <div className="flex items-stretch justify-around h-22 max-w-lg mx-auto py-4">
        {navItems.map((item, index) => (
          <Fragment key={item.to}>
            {index === 2 && (
              <Button
                variant="destructive"
                size="sm"
                onClick={onSosClick}
                icon={<ShieldAlert className="w-4 h-4" />}
                className="font-bold shadow-md active:scale-95 transition-transform"
              >
                SOS
              </Button>
            )}
            <MobileMenuLink item={item} />
          </Fragment>
        ))}
      </div>
    </nav>
  );
}

function MobileMenuLink({ item }: { item: NavItem }) {
  return (
    <NavLink
      to={item.to}
      end={item.end}
      className="relative flex flex-col items-center justify-center w-16 gap-1 overflow-visible"
    >
      {({ isActive }) => (
        <>
          {isActive && (
            <span className="absolute -top-1.5 left-1/2 h-1 w-4 -translate-x-1/2 rounded-full bg-primary" />
          )}
          <span
            className={
              isActive
                ? "text-foreground"
                : "text-muted-foreground"
            }
          >
            {item.icon}
          </span>
          <span
            className={buildClassName(
              "text-[11px] font-medium",
              isActive
                ? "text-foreground"
                : "text-muted-foreground",
            )}
          >
            {item.mobileLabel}
          </span>
        </>
      )}
    </NavLink>
  );
}
