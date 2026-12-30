import { useId, type ComponentProps, type ReactNode } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { controlStyles, invalidControlStyles } from "./control-styles.js";
import { Field, type FieldProps } from "./field.js";

export type InputProps = FieldProps &
  Omit<ComponentProps<"input">, "size"> & {
    startIcon?: ReactNode;
    endIcon?: ReactNode;
  };

export function Input({
  label,
  description,
  error,
  className,
  id,
  startIcon,
  endIcon,
  ...inputProps
}: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;

  return (
    <Field
      id={inputId}
      label={label}
      description={description}
      error={error}
      required={inputProps.required}
    >
      <div className="relative">
        {startIcon && (
          <span className="pointer-events-none absolute inset-y-0 left-3.5 flex items-center text-muted-foreground [&_svg]:size-5">
            {startIcon}
          </span>
        )}

        <input
          {...inputProps}
          id={inputId}
          className={buildClassName(
            controlStyles,
            error ? invalidControlStyles : undefined,
            "min-h-12 py-3 lg:min-h-11 lg:py-2",
            startIcon ? "pl-11" : undefined,
            endIcon ? "pr-11" : undefined,
            className,
          )}
        />

        {endIcon && (
          <span className="absolute inset-y-0 right-3 flex items-center text-muted-foreground [&_svg]:size-5">
            {endIcon}
          </span>
        )}
      </div>
    </Field>
  );
}
