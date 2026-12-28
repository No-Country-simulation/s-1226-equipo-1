import { useEffect, useId, useRef, type ComponentProps, type ReactNode } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { Button } from "./button.js";

export type ModalSize = "sm" | "md" | "lg";

export type ModalProps = Omit<
    ComponentProps<"dialog">,
    "open" | "onClose" | "title" | "ref"
> & {
    open: boolean;
    onClose: () => void;
    title?: ReactNode;
    footer?: ReactNode;
    size?: ModalSize;
    closeOnBackdropClick?: boolean;
    closeOnEscape?: boolean;
    showCloseButton?: boolean;
    closeButtonLabel?: string;
};

const sizeClasses: Record<ModalSize, string> = {
    sm: "max-w-md",
    md: "max-w-lg",
    lg: "max-w-3xl",
};

const panelStyles =
    "fixed inset-0 m-auto max-h-[90vh] w-[calc(100%-2rem)] flex-col overflow-hidden rounded-lg bg-white text-slate-900 shadow-xl open:flex";

// `transition-discrete` keeps the dialog visible until the closing animation ends,
// and `starting:` sets the styles it opens from.
const panelAnimation =
    "pointer-events-none scale-95 opacity-0 transition-[opacity,scale,display,overlay] transition-discrete duration-200 open:pointer-events-auto open:scale-100 open:opacity-100 starting:open:scale-95 starting:open:opacity-0";

const backdropStyles =
    "backdrop:bg-slate-950/50 backdrop:opacity-0 backdrop:transition-[opacity,display,overlay] backdrop:transition-discrete backdrop:duration-200 open:backdrop:opacity-100 starting:open:backdrop:opacity-0";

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
    className,
    ...rest
}: ModalProps) {
    const dialogRef = useRef<HTMLDialogElement>(null);
    const titleId = useId();

    // `showModal` also moves the focus inside, blocks the page behind and, on close,
    // returns the focus to the element that opened it.
    useEffect(() => {
        if (open) dialogRef.current?.showModal();
        else dialogRef.current?.close();
    }, [open]);

    return (
        <dialog
            aria-labelledby={title ? titleId : undefined}
            {...rest}
            ref={dialogRef}
            // Escape. The parent decides whether to close, so the browser must not.
            onCancel={(event) => {
                // A file input inside the modal also sends its own `cancel` event here.
                if (event.target !== event.currentTarget) return;
                event.preventDefault();
                if (closeOnEscape) onClose();
            }}
            // Browsers may ignore the above when Escape is pressed twice in a row.
            onClose={() => {
                if (open) dialogRef.current?.showModal();
            }}
            // The backdrop belongs to the dialog, so a press on it targets the dialog itself.
            // Not `onClick`: selecting text and releasing outside would close the modal.
            onMouseDown={(event) => {
                if (event.target !== event.currentTarget) return;
                event.preventDefault();
                if (closeOnBackdropClick) onClose();
            }}
            className={buildClassName(
                panelStyles,
                panelAnimation,
                backdropStyles,
                sizeClasses[size],
                className
            )}
        >
            {(title || showCloseButton) && (
                <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
                    {title && (
                        <h2 id={titleId} className="text-base font-semibold">
                            {title}
                        </h2>
                    )}

                    {showCloseButton && (
                        <Button
                            variant="ghost"
                            icon="✕"
                            aria-label={closeButtonLabel}
                            onClick={onClose}
                            className="ml-auto"
                        />
                    )}
                </header>
            )}

            <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>

            {footer && (
                <footer className="flex shrink-0 items-center justify-end gap-2 border-t border-slate-200 px-5 py-3">
                    {footer}
                </footer>
            )}
        </dialog>
    );
}
