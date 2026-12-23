import type { HTMLAttributes, ReactNode } from "react";
import { buildClassName } from "../utils/build-class-name.js";
import { omitKeys } from "../utils/omit-keys.js";

export type CardPadding = "none" | "sm" | "md" | "lg";

export interface CardProps extends Omit<HTMLAttributes<HTMLDivElement>, "title"> {
    header?: ReactNode;
    actions?: ReactNode;
    footer?: ReactNode;
    bordered?: boolean;
    shadow?: boolean;
    padding?: CardPadding;
    headerClassName?: string;
    bodyClassName?: string;
    footerClassName?: string;
}

const paddingClasses: Record<CardPadding, string> = {
    none: "p-0",
    sm: "p-3",
    md: "p-5",
    lg: "p-7",
};

const sectionPaddingClasses: Record<CardPadding, string> = {
    none: "px-0 py-0",
    sm: "px-3 py-2.5",
    md: "px-5 py-4",
    lg: "px-7 py-5",
};

const CARD_CUSTOM_KEYS = [
    "header",
    "actions",
    "footer",
    "bordered",
    "shadow",
    "padding",
    "headerClassName",
    "bodyClassName",
    "footerClassName",
    "className",
    "children",
] as const;

export function Card({
    header,
    actions,
    footer,
    bordered = true,
    shadow = false,
    padding = "md",
    headerClassName = "",
    bodyClassName = "",
    footerClassName = "",
    className = "",
    children,
    ...rest
}: CardProps) {
    const domProps = omitKeys(
        rest as Record<string, unknown>,
        CARD_CUSTOM_KEYS as unknown as (keyof Record<string, unknown>)[]
    );

    const hasHeader = Boolean(header || actions);

    return (
        <div
            {...(domProps as HTMLAttributes<HTMLDivElement>)}
            className={buildClassName(
                "flex flex-col overflow-hidden rounded-lg bg-white text-slate-900",
                bordered ? "border border-slate-200" : "border-0",
                shadow ? "shadow-md" : "shadow-none",
                className
            )}
        >
            {hasHeader && (
                <div
                    className={buildClassName(
                        "flex items-start justify-between gap-3 border-b border-slate-200/80",
                        sectionPaddingClasses[padding],
                        headerClassName
                    )}
                >
                    <div className="min-w-0 flex-1">{header}</div>
                    {actions && (
                        <div className="flex shrink-0 items-center gap-2">{actions}</div>
                    )}
                </div>
            )}

            {children !== undefined && children !== null && (
                <div
                    className={buildClassName(
                        "flex-1",
                        paddingClasses[padding],
                        bodyClassName
                    )}
                >
                    {children}
                </div>
            )}

            {footer && (
                <div
                    className={buildClassName(
                        "border-t border-slate-200/80 bg-slate-50/50",
                        sectionPaddingClasses[padding],
                        footerClassName
                    )}
                >
                    {footer}
                </div>
            )}
        </div>
    );
}