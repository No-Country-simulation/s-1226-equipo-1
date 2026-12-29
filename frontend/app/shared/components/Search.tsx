import React, { useId, useState } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { Button } from "./button.js";
import { Input } from "./form/input.js";
import { Spinner } from "./spinner.js";

export interface SearchProps {
    id?: string;
    name?: string;
    value?: string;
    defaultValue?: string;
    placeholder?: string;
    disabled?: boolean;
    loading?: boolean;
    clearable?: boolean;
    submitLabel?: string;
    clearLabel?: string;
    spinnerLabel?: string;
    showInlineSpinner?: boolean;
    onChange?: (value: string) => void;
    onSearch?: (value: string) => void;
    onClear?: () => void;
    className?: string;
}

export function Search({
    id,
    name,
    value,
    defaultValue = "",
    placeholder = "Buscar...",
    disabled = false,
    loading = false,
    clearable = true,
    submitLabel = "Buscar",
    clearLabel = "Limpiar búsqueda",
    spinnerLabel = "Buscando...",
    showInlineSpinner = false,
    onChange,
    onSearch,
    onClear,
    className = "",
}: SearchProps) {
    const generatedId = useId();
    const inputId = id ?? generatedId;

    const isControlled = value !== undefined;
    const [internalValue, setInternalValue] = useState(defaultValue);
    const currentValue = isControlled ? value : internalValue;

    const isBlocked = disabled || loading;

    const handleChange = (nextValue: string) => {
        if (!isControlled) setInternalValue(nextValue);
        onChange?.(nextValue);
    };

    const handleSearch = () => {
        if (disabled) return;
        onSearch?.(currentValue);
    };

    const handleClear = () => {
        if (isBlocked) return;
        handleChange("");
        onClear?.();
    };

    const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        handleSearch();
    };

    const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
        if (event.key === "Enter") {
            event.preventDefault();
            handleSearch();
        }
    };

    return (
        <form
            role="search"
            onSubmit={handleSubmit}
            className={buildClassName("flex w-full items-center gap-2", className)}
        >
            <div className="relative flex-1">
                <Input
                    id={inputId}
                    name={name}
                    type="search"
                    value={currentValue}
                    placeholder={placeholder}
                    disabled={disabled}
                    aria-busy={loading || undefined}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                        handleChange(e.target.value)
                    }
                    onKeyDown={handleKeyDown}
                    className={buildClassName(
                        clearable && currentValue.length > 0 ? "pr-16" : "pr-8"
                    )}
                />

                <div className="pointer-events-none absolute inset-y-0 right-2.5 flex items-center gap-1.5">
                    {loading && showInlineSpinner && (
                        <Spinner size="sm" label={spinnerLabel} />
                    )}

                    {clearable && currentValue.length > 0 && !isBlocked && (
                        <button
                            type="button"
                            aria-label={clearLabel}
                            onClick={handleClear}
                            className="pointer-events-auto rounded px-1.5 py-0.5 text-xs text-muted-foreground transition hover:bg-muted hover:text-foreground"
                        >
                            ✕
                        </button>
                    )}
                </div>
            </div>

            <Button
                type="submit"
                disabled={disabled}
                loading={loading}
                aria-label={submitLabel}
            >
                {submitLabel}
            </Button>
        </form>
    );
}