import type { ReactNode } from "react";

import { buildClassName } from "../../utils/build-class-name.js";

export interface FieldProps {
  label?: ReactNode;
  description?: ReactNode;
  error?: string;
}

interface FieldLayoutProps extends FieldProps {
  id: string;
  required?: boolean;
  children: ReactNode;
}

export function Field({
  id,
  label,
  description,
  error,
  required,
  children,
}: FieldLayoutProps) {
  const message = error || description;

  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={id}
          className="mb-1.5 block text-sm font-medium text-foreground"
        >
          {label}
          {required && (
            <span className="ml-1 text-destructive" aria-hidden="true">
              *
            </span>
          )}
        </label>
      )}

      {children}

      {message && (
        <p
          id={`${id}-message`}
          role={error ? "alert" : undefined}
          className={buildClassName(
            "mt-1.5 text-xs",
            error ? "text-destructive" : "text-muted-foreground",
          )}
        >
          {message}
        </p>
      )}
    </div>
  );
}
