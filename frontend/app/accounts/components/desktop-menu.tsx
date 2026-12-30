import type { ComponentProps } from "react";
import { NavLink } from "react-router";
import { buildClassName } from "~/shared/utils/build-class-name";
import { BuildingIcon, ShieldAlertIcon } from "~/shared/components/icons";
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
        "hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 lg:left-0 bg-white dark:bg-[#16191D] border-r border-gray-200 dark:border-gray-800 px-4 py-6 z-30",
        className,
      )}
    >
      <div className="flex items-center gap-3 px-2 mb-8">
        <div className="w-10 h-10 rounded-xl bg-[#ECFDF5] dark:bg-[#1E2E16] flex items-center justify-center text-[#84CC16]">
          <BuildingIcon className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-gray-900 dark:text-white leading-tight">
            Los Álamos
          </h2>
          <p className="text-xs text-gray-500 dark:text-gray-400">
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
                  ? "bg-[#ECFCCB] dark:bg-[#233219] border-[#84CC16]/40 dark:border-[#84CC16]/50 text-gray-900 dark:text-white"
                  : "border-transparent text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800/60",
              )
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className={
                    isActive
                      ? "text-[#84CC16]"
                      : "text-gray-400 dark:text-gray-500"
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

      <div className="pt-4 border-t border-gray-200 dark:border-gray-800">
        <button
          onClick={onSosClick}
          className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-[#FF5A5F] hover:bg-[#ff4248] text-black font-semibold text-sm shadow-sm transition-colors"
        >
          <ShieldAlertIcon className="w-5 h-5" />
          <span>SOS</span>
        </button>
      </div>
    </aside>
  );
}
