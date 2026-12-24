import React, { useEffect, useId, useRef, useState } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { Button } from "./button.js";

export type ModalSize = "sm" | "md" | "lg";
export type ModalPhase = "open" | "closing" | "closed";

export interface ModalProps {
    open: boolean;
    onClose: () => void;
    title?: React.ReactNode;
    children: React.ReactNode;
    footer?: React.ReactNode;
    size?: ModalSize;
    closeOnBackdropClick?: boolean;
    closeOnEscape?: boolean;
    showCloseButton?: boolean;
    closeButtonLabel?: string;
    closeDurationMs?: number;
    backgroundContainerId?: string;
    className?: string;
}

const sizeClasses: Record<ModalSize, string> = {
    sm: "max-w-md",
    md: "max-w-lg",
    lg: "max-w-3xl",
};

const FOCUSABLE_SELECTOR =
    'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function Modal({
    open,
    onClose,
    title,
    children,
    footer,
    size = "md",
    closeOnBackdropClick = true,
    closeOnEscape = true,
    showCloseButton = true,
    closeButtonLabel = "Cerrar modal",
    closeDurationMs = 200,
    backgroundContainerId,
    className = "",
}: ModalProps) {
    const titleId = useId();
    const dialogRef = useRef<HTMLDivElement | null>(null);
    const openerRef = useRef<HTMLElement | null>(null);

    const [phase, setPhase] = useState<ModalPhase>(open ? "open" : "closed");

    // Start closing while rendering, not in the effect, to avoid an extra render
    if (!open && phase === "open") {
        setPhase("closing");
    }

    // Transiciones open -> closing -> closed manteniendo el componente montado
    useEffect(() => {
        if (open) {
            openerRef.current = document.activeElement as HTMLElement | null;
            const frame = requestAnimationFrame(() => setPhase("open"));
            return () => cancelAnimationFrame(frame);
        }

        const timer = window.setTimeout(() => {
            setPhase("closed");
            openerRef.current?.focus?.();
        }, closeDurationMs);

        return () => window.clearTimeout(timer);
    }, [open, closeDurationMs]);

    // Bloqueo de scroll y bloqueo de interacción con el fondo
    useEffect(() => {
        const isActive = open || phase === "open";
        if (!isActive) return;

        const prevOverflow = document.body.style.overflow;
        document.body.style.overflow = "hidden";

        const bgEl = backgroundContainerId
            ? document.getElementById(backgroundContainerId)
            : null;
        const prevAriaHidden = bgEl?.getAttribute("aria-hidden") ?? null;
        const prevInert = bgEl ? (bgEl as HTMLElement & { inert?: boolean }).inert : undefined;

        if (bgEl) {
            bgEl.setAttribute("aria-hidden", "true");
            (bgEl as HTMLElement & { inert?: boolean }).inert = true;
        }

        return () => {
            document.body.style.overflow = prevOverflow;
            if (bgEl) {
                if (prevAriaHidden === null) bgEl.removeAttribute("aria-hidden");
                else bgEl.setAttribute("aria-hidden", prevAriaHidden);
                if (prevInert !== undefined) {
                    (bgEl as HTMLElement & { inert?: boolean }).inert = prevInert;
                }
            }
        };
    }, [open, phase, backgroundContainerId]);

    // Initial focus. Kept apart from the keyboard effect: that one runs again whenever
    // `onClose` changes, and it would steal the focus while the user is typing.
    useEffect(() => {
        if (!open) return;

        const focusTimer = window.setTimeout(() => {
            const dialog = dialogRef.current;
            if (!dialog) return;
            const focusables = dialog.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR);
            (focusables[0] ?? dialog).focus();
        }, 10);

        return () => window.clearTimeout(focusTimer);
    }, [open]);

    // Escape + focus trap por teclado
    useEffect(() => {
        if (!open) return;

        const handleKeyDown = (event: KeyboardEvent) => {
            if (event.key === "Escape" && closeOnEscape) {
                event.preventDefault();
                onClose();
                return;
            }

            if (event.key === "Tab" && dialogRef.current) {
                const focusables = Array.from(
                    dialogRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
                ).filter((el) => el.offsetParent !== null || el === document.activeElement);

                if (focusables.length === 0) {
                    event.preventDefault();
                    dialogRef.current.focus();
                    return;
                }

                const first = focusables[0];
                const last = focusables[focusables.length - 1];

                if (event.shiftKey && document.activeElement === first) {
                    event.preventDefault();
                    last.focus();
                } else if (!event.shiftKey && document.activeElement === last) {
                    event.preventDefault();
                    first.focus();
                }
            }
        };

        document.addEventListener("keydown", handleKeyDown);
        return () => document.removeEventListener("keydown", handleKeyDown);
    }, [open, closeOnEscape, onClose]);

    const isClosed = phase === "closed" && !open;
    const isVisible = open && phase === "open";

    return (
        <div
            data-state={phase}
            aria-hidden={isClosed || undefined}
            className={buildClassName(
                "fixed inset-0 z-50 flex items-center justify-center p-4 transition-opacity duration-200",
                isVisible
                    ? "pointer-events-auto opacity-100"
                    : "pointer-events-none opacity-0",
                isClosed && "invisible"
            )}
        >
            <div
                aria-hidden="true"
                onClick={() => {
                    if (closeOnBackdropClick && open) onClose();
                }}
                className="fixed inset-0 bg-slate-950/50"
            />

            <div
                ref={dialogRef}
                role="dialog"
                aria-modal="true"
                aria-labelledby={title ? titleId : undefined}
                tabIndex={-1}
                className={buildClassName(
                    "relative z-10 flex max-h-[90vh] w-full flex-col overflow-hidden rounded-lg bg-white shadow-xl transition-transform duration-200 focus:outline-none",
                    sizeClasses[size],
                    isVisible ? "scale-100" : "scale-95",
                    className
                )}
            >
                {(title || showCloseButton) && (
                    <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
                        {title ? (
                            <h2 id={titleId} className="text-base font-semibold text-slate-900">
                                {title}
                            </h2>
                        ) : (
                            <span />
                        )}

                        {showCloseButton && (
                            <Button
                                type="button"
                                variant="ghost"
                                icon="✕"
                                aria-label={closeButtonLabel}
                                onClick={onClose}
                            />
                        )}
                    </header>
                )}

                <div className="max-h-[calc(90vh-8.5rem)] flex-1 overflow-y-auto px-5 py-4">
                    {children}
                </div>

                {footer && (
                    <footer className="flex shrink-0 items-center justify-end gap-2 border-t border-slate-200 px-5 py-3">
                        {footer}
                    </footer>
                )}
            </div>
        </div>
    );
}