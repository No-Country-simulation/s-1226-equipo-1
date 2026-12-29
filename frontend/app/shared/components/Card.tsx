import type { ComponentProps, ReactNode } from "react";
import { buildClassName } from "../utils/build-class-name.js";

export interface CardProps extends Omit<ComponentProps<"div">, "title"> {
    header?: ReactNode;
    actions?: ReactNode;
    footer?: ReactNode;
    headerClassName?: string;
    bodyClassName?: string;
    footerClassName?: string;
}

export function Card({
    header,
    actions,
    footer,
    headerClassName = "",
    bodyClassName = "",
    footerClassName = "",
    className = "",
    children,
    ...rest
}: CardProps) {
    const hasHeader = Boolean(header || actions);

    return (
        <div
            {...rest}
            className={buildClassName(
                "flex flex-col overflow-hidden rounded-lg bg-white text-slate-900",
                className
            )}
        >
            {hasHeader && (
                <div
                    className={buildClassName(
                        "flex items-start justify-between gap-3 border-b border-slate-200/80",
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
                <div className={buildClassName("flex-1", bodyClassName)}>
                    {children}
                </div>
            )}

            {footer && (
                <div
                    className={buildClassName(
                        "border-t border-slate-200/80 bg-slate-50/50",
                        footerClassName
                    )}
                >
                    {footer}
                </div>
            )}
        </div>
    );
}