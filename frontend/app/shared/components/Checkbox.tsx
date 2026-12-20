import React, { useEffect, useId, useRef } from 'react';
import { buildClassName } from '../utils/build-class-name.js';

export interface CheckboxProps
    extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type' | 'size'> {
    label?: string;
    description?: string;
    error?: string;
    indeterminate?: boolean;
}

export const Checkbox = React.forwardRef<HTMLInputElement, CheckboxProps>(
    (
        {
            id,
            label,
            description,
            error,
            indeterminate = false,
            required = false,
            disabled = false,
            className,
            ...rest
        },
        forwardedRef
    ) => {
        const generatedId = useId();
        const inputId = id ?? generatedId;
        const messageId = useId();

        const innerRef = useRef<HTMLInputElement | null>(null);

        // Sincroniza ref externa e interna
        const setRefs = (node: HTMLInputElement | null) => {
            innerRef.current = node;
            if (typeof forwardedRef === 'function') {
                forwardedRef(node);
            } else if (forwardedRef) {
                forwardedRef.current = node;
            }
        };

        useEffect(() => {
            if (innerRef.current) {
                innerRef.current.indeterminate = Boolean(indeterminate);
            }
        }, [indeterminate]);

        const helperText = error ?? description;
        const hasError = Boolean(error);
        const showRequiredAsterisk = Boolean(required && label);

        return (
            <div className={buildClassName('flex flex-col gap-1', className)}>
                <div className="flex items-start gap-2.5">
                    <input
                        ref={setRefs}
                        id={inputId}
                        type="checkbox"
                        required={required}
                        disabled={disabled}
                        aria-checked={indeterminate ? 'mixed' : rest.checked}
                        aria-invalid={hasError || undefined}
                        aria-describedby={helperText ? messageId : undefined}
                        className="h-4 w-4 shrink-0 cursor-pointer rounded border-slate-300 text-slate-900 focus:ring-2 focus:ring-slate-500 disabled:cursor-not-allowed disabled:opacity-50"
                        {...rest}
                    />

                    {label && (
                        <label
                            htmlFor={inputId}
                            className={buildClassName(
                                'text-sm font-medium leading-5 select-none',
                                disabled
                                    ? 'cursor-not-allowed opacity-60'
                                    : 'cursor-pointer'
                            )}
                        >
                            {label}
                            {showRequiredAsterisk && (
                                <span className="ml-1 text-red-600" aria-hidden="true">
                                    *
                                </span>
                            )}
                        </label>
                    )}
                </div>

                {helperText && (
                    <p
                        id={messageId}
                        role={hasError ? 'alert' : undefined}
                        className={buildClassName(
                            'text-xs leading-4',
                            hasError ? 'text-red-600' : 'text-slate-500'
                        )}
                    >
                        {helperText}
                    </p>
                )}
            </div>
        );
    }
);

Checkbox.displayName = 'Checkbox';