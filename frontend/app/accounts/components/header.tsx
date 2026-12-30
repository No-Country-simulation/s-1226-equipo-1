import type { ComponentProps } from "react";
import { buildClassName } from "~/shared/utils/build-class-name";
import { BellIcon, ChevronDownIcon } from "~/shared/components/icons";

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
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white tracking-tight">
            Hola, {firstName}
          </h1>
          <button className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white dark:bg-[#1E2228] border border-gray-200 dark:border-gray-700 text-xs font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors w-fit">
            <span>{label}</span>
            <ChevronDownIcon className="w-3.5 h-3.5 text-gray-400" />
          </button>
        </div>

        <button className="relative p-2.5 rounded-full bg-white dark:bg-[#1E2228] border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors shrink-0">
          <BellIcon className="w-5 h-5" />
          {hasNotifications && (
            <span className="absolute top-2 right-2.5 w-2 h-2 bg-[#FF5A5F] rounded-full ring-2 ring-white dark:ring-[#1E2228]" />
          )}
        </button>
      </div>
    </header>
  );
}
