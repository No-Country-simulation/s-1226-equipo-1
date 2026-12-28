import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { buildClassName } from '../utils/build-class-name';
import { Spinner } from './spinner';

export interface SelectOption<T extends string = string> {
    value: T;
    label: string;
    disabled?: boolean;
}

export interface SelectProps<T extends string = string> {
    id?: string;
    name?: string;
    label?: string;
    placeholder?: string;
    description?: string;
    error?: string;
    required?: boolean;
    disabled?: boolean;
    readOnly?: boolean;
    loading?: boolean;
    multiple?: boolean;
    maxSelected?: number;
    options: SelectOption<T>[];
    value?: T | T[];
    defaultValue?: T | T[];
    onChange?: (value: T | T[]) => void;
    searchable?: boolean;
    autocomplete?: boolean;
    onSearch?: (query: string) => void;
    emptyMessage?: string;
    renderOption?: (option: SelectOption<T>, isSelected: boolean) => React.ReactNode;
    renderSelected?: (selected: SelectOption<T>[]) => React.ReactNode;
    className?: string;
}

export function Select<T extends string = string>({
    id,
    name,
    label,
    placeholder = 'Seleccionar...',
    description,
    error,
    required = false,
    disabled = false,
    readOnly = false,
    loading = false,
    multiple = false,
    maxSelected,
    options,
    value,
    defaultValue,
    onChange,
    searchable = false,
    autocomplete = true,
    onSearch,
    emptyMessage = 'Sin resultados',
    renderOption,
    renderSelected,
    className = '',
}: SelectProps<T>) {
    const generatedId = useId();
    const controlId = id ?? generatedId;
    const messageId = useId();
    const listId = useId();
    const containerRef = useRef<HTMLDivElement | null>(null);
    const triggerRef = useRef<HTMLButtonElement | null>(null);

    const isControlled = value !== undefined;
    const [internalValue, setInternalValue] = useState<T | T[]>(() => {
        if (defaultValue !== undefined) return defaultValue;
        return multiple ? [] : ('' as T);
    });

    const currentValue = isControlled ? value : internalValue;
    const selectedValues = useMemo<T[]>(() => {
        if (multiple) return Array.isArray(currentValue) ? currentValue : [];
        return currentValue ? [currentValue as T] : [];
    }, [currentValue, multiple]);

    const [open, setOpen] = useState(false);
    const [query, setQuery] = useState('');
    const [activeIndex, setActiveIndex] = useState(0);

    useEffect(() => {
        if (!open) return;
        const handleOutside = (event: MouseEvent) => {
            if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
                setOpen(false);
            }
        };
        document.addEventListener('mousedown', handleOutside);
        return () => document.removeEventListener('mousedown', handleOutside);
    }, [open]);

    const closeList = () => {
        setOpen(false);
        triggerRef.current?.focus();
    };

    const commitValue = (next: T | T[]) => {
        if (!isControlled) setInternalValue(next);
        onChange?.(next);
    };

    const isMaxReached =
        Boolean(multiple && maxSelected !== undefined && selectedValues.length >= maxSelected);

    const handleToggleOption = (option: SelectOption<T>) => {
        if (disabled || readOnly || loading || option.disabled) return;

        if (multiple) {
            const exists = selectedValues.includes(option.value);
            if (exists) {
                commitValue(selectedValues.filter((v) => v !== option.value));
            } else if (!isMaxReached) {
                commitValue([...selectedValues, option.value]);
            }
        } else {
            commitValue(option.value);
            closeList();
        }
    };

    // The removed button disappears, so the focus goes back to the trigger.
    const handleRemoveValue = (val: T) => {
        commitValue(selectedValues.filter((v) => v !== val));
        triggerRef.current?.focus();
    };

    const handleClearAll = () => {
        commitValue([]);
        triggerRef.current?.focus();
    };

    const handleQueryChange = (nextQuery: string) => {
        setQuery(nextQuery);
        setActiveIndex(0);
        onSearch?.(nextQuery);
    };

    const filteredOptions = useMemo(() => {
        if (!searchable || onSearch || !query.trim()) return options;
        const q = query.toLowerCase();
        return options.filter((opt) => opt.label.toLowerCase().includes(q));
    }, [options, searchable, onSearch, query]);

    const selectedOptions = useMemo(
        () => options.filter((opt) => selectedValues.includes(opt.value)),
        [options, selectedValues]
    );

    const activeOption = open ? filteredOptions[activeIndex] : undefined;
    const activeOptionId = activeOption ? `${listId}-${activeIndex}` : undefined;

    // The focus stays on the trigger or the search field, so the browser does not
    // scroll to the active option by itself.
    useEffect(() => {
        if (activeOptionId) {
            document.getElementById(activeOptionId)?.scrollIntoView({ block: 'nearest' });
        }
    }, [activeOptionId]);

    const openList = () => {
        if (disabled || readOnly || loading) return;
        const selectedIndex = filteredOptions.findIndex((opt) => selectedValues.includes(opt.value));
        setActiveIndex(Math.max(selectedIndex, 0));
        setOpen(true);
    };

    const handleListKeyDown = (event: React.KeyboardEvent) => {
        const lastIndex = filteredOptions.length - 1;
        const isTyping = event.target instanceof HTMLInputElement;

        switch (event.key) {
            case 'ArrowDown':
                setActiveIndex(Math.min(activeIndex + 1, Math.max(lastIndex, 0)));
                break;
            case 'ArrowUp':
                setActiveIndex(Math.max(activeIndex - 1, 0));
                break;
            case 'Home':
                if (isTyping) return;
                setActiveIndex(0);
                break;
            case 'End':
                if (isTyping) return;
                setActiveIndex(Math.max(lastIndex, 0));
                break;
            case ' ':
                if (isTyping) return;
                if (activeOption) handleToggleOption(activeOption);
                break;
            case 'Enter':
                if (activeOption) handleToggleOption(activeOption);
                break;
            case 'Escape':
                // Inside a Modal, Escape closes only the list.
                event.stopPropagation();
                closeList();
                break;
            case 'Tab':
                setOpen(false);
                return;
            default:
                return;
        }
        event.preventDefault();
    };

    const handleTriggerKeyDown = (event: React.KeyboardEvent) => {
        if (open) {
            handleListKeyDown(event);
        } else if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(event.key)) {
            event.preventDefault();
            openList();
        }
    };

    const canEditSelection = multiple && !disabled && !readOnly && !loading;
    const selectedText = selectedOptions.map((opt) => opt.label).join(', ') || placeholder;
    const helperText = error || description;
    const hasError = Boolean(error);
    const showRequiredAsterisk = Boolean(required && label);

    return (
        <div ref={containerRef} className={buildClassName('flex flex-col gap-1', className)}>
            {label && (
                <label htmlFor={controlId} className="text-sm font-medium text-slate-900">
                    {label}
                    {showRequiredAsterisk && (
                        <span className="ml-1 text-red-600" aria-hidden="true">
                            *
                        </span>
                    )}
                </label>
            )}

            {/* Conserva el envío en readOnly; en multiple emite un input por valor para FormData */}
            {name && !disabled &&
                (multiple ? (
                    selectedValues.map((val) => (
                        <input key={val} type="hidden" name={name} value={val} />
                    ))
                ) : (
                    <input type="hidden" name={name} value={selectedValues[0] ?? ''} />
                ))}

            <div className="relative">
                <div
                    className={buildClassName(
                        'relative flex min-h-10 w-full items-center justify-between gap-2 rounded-md border px-3 py-1.5 text-left text-sm',
                        hasError ? 'border-red-500' : 'border-slate-300',
                        disabled ? 'bg-slate-100 opacity-60' : 'bg-white'
                    )}
                >
                    {/* Covers the whole control. The remove and clear buttons sit on top of it,
                        because a button cannot contain other buttons. */}
                    <button
                        ref={triggerRef}
                        id={controlId}
                        type="button"
                        role="combobox"
                        disabled={disabled}
                        aria-disabled={loading || readOnly || undefined}
                        aria-readonly={readOnly || undefined}
                        aria-required={required || undefined}
                        aria-haspopup="listbox"
                        aria-expanded={open}
                        aria-controls={open ? listId : undefined}
                        aria-activedescendant={activeOptionId}
                        aria-invalid={hasError || undefined}
                        aria-describedby={helperText ? messageId : undefined}
                        onClick={() => (open ? setOpen(false) : openList())}
                        onKeyDown={handleTriggerKeyDown}
                        onKeyUp={(event) => {
                            // Firefox also fires a click when Space is released.
                            if (event.key === ' ') event.preventDefault();
                        }}
                        className="absolute inset-0 rounded-md transition focus:outline-none focus:ring-2 focus:ring-slate-500 disabled:cursor-not-allowed"
                    >
                        <span className="sr-only">{selectedText}</span>
                    </button>

                    <div className="pointer-events-none relative flex min-w-0 flex-1 flex-wrap items-center gap-1">
                        {selectedOptions.length === 0 ? (
                            <span className="text-slate-400" aria-hidden="true">{placeholder}</span>
                        ) : renderSelected ? (
                            renderSelected(selectedOptions)
                        ) : multiple ? (
                            selectedOptions.map((opt) => (
                                <span
                                    key={opt.value}
                                    className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-800"
                                >
                                    <span aria-hidden="true">{opt.label}</span>
                                    {canEditSelection && (
                                        <button
                                            type="button"
                                            aria-label={`Quitar ${opt.label}`}
                                            onClick={() => handleRemoveValue(opt.value)}
                                            className="pointer-events-auto cursor-pointer hover:text-red-600"
                                        >
                                            ×
                                        </button>
                                    )}
                                </span>
                            ))
                        ) : (
                            <span className="truncate text-slate-900" aria-hidden="true">
                                {selectedOptions[0].label}
                            </span>
                        )}
                    </div>

                    <div className="pointer-events-none relative flex shrink-0 items-center gap-1.5">
                        {canEditSelection && selectedValues.length > 0 && (
                            <button
                                type="button"
                                aria-label="Limpiar selección"
                                onClick={handleClearAll}
                                className="pointer-events-auto cursor-pointer px-1 text-xs text-slate-500 hover:text-slate-800"
                            >
                                Limpiar
                            </button>
                        )}
                        {loading ? (
                            <Spinner size="sm" label={label ? `Cargando ${label}` : "Cargando opciones"} />
                        ) : (
                            <span className="text-xs text-slate-500" aria-hidden="true">
                                ▾
                            </span>
                        )}
                    </div>
                </div>

                {open && !disabled && !readOnly && !loading && (
                    <div className="absolute z-30 mt-1 w-full rounded-md border border-slate-200 bg-white p-1.5 shadow-lg">
                        {searchable && (
                            <input
                                type="text"
                                role="combobox"
                                autoFocus
                                aria-label={label ? `Buscar en ${label}` : 'Buscar'}
                                aria-expanded
                                aria-controls={listId}
                                aria-activedescendant={activeOptionId}
                                onKeyDown={handleListKeyDown}
                                value={query}
                                autoComplete={autocomplete ? 'on' : 'off'}
                                onChange={(e) => handleQueryChange(e.target.value)}
                                placeholder="Buscar..."
                                className="mb-1.5 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-slate-500"
                            />
                        )}

                        {multiple && maxSelected !== undefined && (
                            <div className="px-2 py-1 text-xs text-slate-500">
                                Seleccionados: {selectedValues.length}/{maxSelected}
                                {isMaxReached && ' (límite alcanzado)'}
                            </div>
                        )}

                        <ul
                            id={listId}
                            role="listbox"
                            aria-label={label ?? 'Opciones'}
                            aria-multiselectable={multiple}
                            className="max-h-56 overflow-y-auto"
                        >
                            {filteredOptions.length === 0 ? (
                                <li className="px-2.5 py-2 text-sm text-slate-500">{emptyMessage}</li>
                            ) : (
                                filteredOptions.map((opt, index) => {
                                    const isSelected = selectedValues.includes(opt.value);
                                    const blockedByMax = multiple && !isSelected && isMaxReached;
                                    const itemDisabled = Boolean(opt.disabled || blockedByMax);

                                    return (
                                        <li
                                            key={opt.value}
                                            id={`${listId}-${index}`}
                                            role="option"
                                            aria-selected={isSelected}
                                            aria-disabled={itemDisabled}
                                            // Keeps the focus where the keyboard is handled.
                                            onMouseDown={(event) => event.preventDefault()}
                                            onMouseEnter={() => setActiveIndex(index)}
                                            onClick={() => handleToggleOption(opt)}
                                            className={buildClassName(
                                                'cursor-pointer rounded px-2.5 py-1.5 text-sm',
                                                isSelected ? 'bg-slate-100 font-medium text-slate-900' : 'text-slate-700',
                                                itemDisabled && 'cursor-not-allowed opacity-50',
                                                index === activeIndex && 'ring-2 ring-inset ring-slate-400'
                                            )}
                                        >
                                            {renderOption ? renderOption(opt, isSelected) : opt.label}
                                        </li>
                                    );
                                })
                            )}
                        </ul>
                    </div>
                )}
            </div>

            {helperText && (
                <p
                    id={messageId}
                    role={hasError ? 'alert' : undefined}
                    className={buildClassName('text-xs', hasError ? 'text-red-600' : 'text-slate-500')}
                >
                    {helperText}
                </p>
            )}
        </div>
    );
}