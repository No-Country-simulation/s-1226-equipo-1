import React from 'react';
import { buildClassName } from '../utils/build-class-name.js';

export type TagVariant = 'neutral' | 'info' | 'success' | 'warning' | 'danger';
export type TagSize = 'sm' | 'md' | 'lg';
export type TagIconPosition = 'start' | 'end';

export interface TagProps extends React.HTMLAttributes<HTMLSpanElement> {
    variant?: TagVariant;
    size?: TagSize;
    icon?: React.ReactNode;
    iconPosition?: TagIconPosition;
}

const variantClasses: Record<TagVariant, string> = {
    neutral: 'bg-slate-100 text-slate-700 border-slate-200',
    info: 'bg-sky-50 text-sky-700 border-sky-200',
    success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    warning: 'bg-amber-50 text-amber-800 border-amber-200',
    danger: 'bg-rose-50 text-rose-700 border-rose-200',
};

const sizeClasses: Record<TagSize, string> = {
    sm: 'w-24 min-h-6 px-2 py-0.5 text-xs gap-1',
    md: 'w-32 min-h-7 px-2.5 py-1 text-sm gap-1.5',
    lg: 'w-40 min-h-9 px-3 py-1.5 text-base gap-2',
};

const iconSizeClasses: Record<TagSize, string> = {
    sm: 'h-3.5 w-3.5',
    md: 'h-4 w-4',
    lg: 'h-5 w-5',
};

export const Tag: React.FC<TagProps> = ({
    variant = 'neutral',
    size = 'md',
    icon,
    iconPosition = 'start',
    className,
    children,
    ...rest
}) => {
    const hasChildren =
        children !== undefined && children !== null && children !== false;

    const renderedIcon = icon ? (
        <span
            aria-hidden={!hasChildren ? undefined : true}
            className={buildClassName(
                'inline-flex shrink-0 items-center justify-center',
                iconSizeClasses[size]
            )}
        >
            {icon}
        </span>
    ) : null;

    return (
        <span
            className={buildClassName(
                'inline-flex items-center justify-center rounded-full border font-medium leading-snug break-words',
                sizeClasses[size],
                variantClasses[variant],
                className
            )}
            {...rest}
        >
            {iconPosition === 'start' && renderedIcon}
            {hasChildren && <span className="min-w-0 flex-1 text-center">{children}</span>}
            {iconPosition === 'end' && renderedIcon}
        </span>
    );
};