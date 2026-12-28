import { useId, type ComponentProps, type ReactNode } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { controlStyles } from "./control-styles.js";
import { Field, type FieldProps } from "./field.js";

export type InputProps = FieldProps &
  Omit<ComponentProps<"input">, "size"> & {
    endAdornment?: ReactNode;
  };

export function Input({
  label,
  description,
  error,
  className,
  id,
  endAdornment,
  ...inputProps
}: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const hasMessage = Boolean(error || description);

  const control = (
    <input
      {...inputProps}
      id={inputId}
      aria-invalid={error ? true : undefined}
      aria-describedby={hasMessage ? `${inputId}-message` : undefined}
      className={buildClassName(
        controlStyles,
        "min-h-12 py-3 sm:min-h-11 sm:py-2.5",
        endAdornment ? "pr-24" : undefined,
        className,
      )}
    />
  );

  return (
    <Field
      id={inputId}
      label={label}
      description={description}
      error={error}
      required={inputProps.required}
    >
      {endAdornment ? (
        <div className="relative">
          {control}
          <div className="absolute inset-y-0 right-2 flex items-center">
            {endAdornment}
          </div>
        </div>
      ) : (
        control
      )}
    </Field>
  );
}
