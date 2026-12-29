import React, { useState } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { Button } from "./button.js";

export type AlertVariant = "success" | "error" | "warning" | "info";

export interface AlertProps {
    variant?: AlertVariant;
    title?: React.ReactNode;
    description?: React.ReactNode;
    children?: React.ReactNode;
    icon?: React.ReactNode;
    showIcon?: boolean;
    actions?: React.ReactNode;
    dismissible?: boolean;
    open?: boolean;
    defaultOpen?: boolean;
    onClose?: () => void;
    closeButtonLabel?: string;
    className?: string;
}

const variantClasses: Record<AlertVariant, string> = {
    success: "border-semaforo-green-text/40 bg-semaforo-green-bg text-semaforo-green-text",
    error: "border-semaforo-red-text/40 bg-semaforo-red-bg text-semaforo-red-text",
    warning: "border-semaforo-orange-text/40 bg-semaforo-orange-bg text-semaforo-orange-text",
    info: "border-semaforo-blue-text/40 bg-semaforo-blue-bg text-semaforo-blue-text",
};

const iconColorClasses: Record<AlertVariant, string> = {
    success: "text-semaforo-green-text",
    error: "text-semaforo-red-text",
    warning: "text-semaforo-orange-text",
    info: "text-semaforo-blue-text",
};

const defaultIcons: Record<AlertVariant, React.ReactNode> = {
    success: (
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="9" />
            <path d="m9 12 2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    error: (
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="9" />
            <path d="m15 9-6 6m0-6 6 6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    warning: (
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="2">
            <path d="M12 3 2 20h20L12 3Z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 9v4m0 4h.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    info: (
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 16v-4m0-4h.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

export function Alert({
    variant = "info",
    title,
    description,
    children,
    icon,
    showIcon = true,
    actions,
    dismissible = false,
    open,
    defaultOpen = true,
    onClose,
    closeButtonLabel = "Cerrar alerta",
    className = "",
}: AlertProps) {
    const isControlled = open !== undefined;
    const [internalOpen, setInternalOpen] = useState(defaultOpen);
    const isVisible = isControlled ? open : internalOpen;

    if (!isVisible) return null;

    const isUrgent = variant === "error" || variant === "warning";

    const handleClose = () => {
        if (!isControlled) setInternalOpen(false);
        onClose?.();
    };

    return (
        <div
            role={isUrgent ? "alert" : "status"}
            aria-live={isUrgent ? "assertive" : "polite"}
            className={buildClassName(
                "flex w-full items-start gap-3 rounded-lg border p-4 text-sm",
                variantClasses[variant],
                className
            )}
        >
            {showIcon && (
                <span className={buildClassName("mt-0.5 shrink-0", iconColorClasses[variant])}>
                    {icon ?? defaultIcons[variant]}
                </span>
            )}

            <div className="flex min-w-0 flex-1 flex-col gap-1">
                {title && <div className="font-semibold leading-5">{title}</div>}
                {description && <div className="leading-5 opacity-90">{description}</div>}
                {children && <div className="leading-5">{children}</div>}

                {actions && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">{actions}</div>
                )}
            </div>

            {dismissible && (
                <Button
                    type="button"
                    variant="ghost"
                    aria-label={closeButtonLabel}
                    onClick={handleClose}
                    className="shrink-0"
                >
                    ✕
                </Button>
            )}
        </div>
    );
}