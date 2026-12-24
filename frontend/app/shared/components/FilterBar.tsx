import type { FormEvent, ReactNode } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { Button } from "./button.js";

export type FilterBarLayout = "flex" | "grid";

export interface FilterBarProps {
    children: ReactNode;
    onApply?: (event: FormEvent<HTMLFormElement>) => void;
    onReset?: () => void;
    applyLabel?: string;
    resetLabel?: string;
    showActions?: boolean;
    showReset?: boolean;
    loading?: boolean;
    disabled?: boolean;
    layout?: FilterBarLayout;
    controlsClassName?: string;
    actionsClassName?: string;
    className?: string;
}

export function FilterBar({
    children,
    onApply,
    onReset,
    applyLabel = "Aplicar filtros",
    resetLabel = "Limpiar",
    showActions = true,
    showReset = true,
    loading = false,
    disabled = false,
    layout = "flex",
    controlsClassName = "",
    actionsClassName = "",
    className = "",
}: FilterBarProps) {
    const isBlocked = disabled || loading;

    const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (disabled) return;
        onApply?.(event);
    };

    const handleReset = () => {
        if (isBlocked) return;
        onReset?.();
    };

    return (
        <form
            role="search"
            aria-label="Barra de filtros"
            onSubmit={handleSubmit}
            className={buildClassName(
                "flex w-full flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 md:flex-row md:items-end md:justify-between",
                className
            )}
        >
            <div
                className={buildClassName(
                    "min-w-0 flex-1",
                    layout === "grid"
                        ? "grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3"
                        : "flex flex-wrap items-end gap-3",
                    controlsClassName
                )}
            >
                {children}
            </div>

            {showActions && (
                <div
                    className={buildClassName(
                        "flex shrink-0 flex-wrap items-center gap-2",
                        actionsClassName
                    )}
                >
                    {showReset && onReset && (
                        <Button
                            type="button"
                            variant="outline"
                            disabled={isBlocked}
                            onClick={handleReset}
                        >
                            {resetLabel}
                        </Button>
                    )}

                    <Button
                        type="submit"
                        disabled={disabled}
                        loading={loading}
                    >
                        {applyLabel}
                    </Button>
                </div>
            )}
        </form>
    );
}