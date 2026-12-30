import { Fragment } from "react";
import { NavLink } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { ShieldAlertIcon } from "~/shared/components/icons";
import { navItems, type NavItem } from "./nav-items";

type MobileMenuProps = {
  onSosClick: () => void;
};

export function MobileMenu({ onSosClick }: MobileMenuProps) {
  return (
    <nav className="lg:hidden fixed bottom-0 inset-x-0 bg-white dark:bg-[#16191D] border-t border-gray-200 dark:border-gray-800 px-2 z-30">
      <div className="flex items-stretch justify-around h-22 max-w-lg mx-auto py-4">
        {navItems.map((item, index) => (
          <Fragment key={item.to}>
            {index === 2 && (
              <button
                onClick={onSosClick}
                className="flex items-center justify-center gap-1.5 px-4 rounded-xl bg-[#FF5A5F] hover:bg-[#ff4248] text-black font-bold text-sm shadow-md active:scale-95 transition-transform"
              >
                <ShieldAlertIcon className="w-4 h-4" />
                <span>SOS</span>
              </button>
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
            <span className="absolute -top-1.5 left-1/2 h-1 w-4 -translate-x-1/2 rounded-full bg-[#84CC16]" />
          )}
          <span
            className={
              isActive
                ? "text-gray-900 dark:text-white"
                : "text-gray-400 dark:text-gray-500"
            }
          >
            {item.icon}
          </span>
          <span
            className={buildClassName(
              "text-[11px] font-medium",
              isActive
                ? "text-gray-900 dark:text-white"
                : "text-gray-500 dark:text-gray-400",
            )}
          >
            {item.mobileLabel}
          </span>
        </>
      )}
    </NavLink>
  );
}
