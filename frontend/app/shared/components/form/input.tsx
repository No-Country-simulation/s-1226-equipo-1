import { useId, type ComponentProps } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { controlStyles } from "./control-styles.js";
import { Field, type FieldProps } from "./field.js";

export type InputProps = FieldProps & Omit<ComponentProps<"input">, "size">;

export function Input({
  label,
  description,
  error,
  className,
  id,
  ...inputProps
}: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const hasMessage = Boolean(error || description);

  return (
    <Field
      id={inputId}
      label={label}
      description={description}
      error={error}
      required={inputProps.required}
    >
      <input
        {...inputProps}
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={hasMessage ? `${inputId}-message` : undefined}
        className={buildClassName(
          controlStyles,
          "min-h-12 py-3 sm:min-h-11 sm:py-2.5",
          className,
        )}
      />
    </Field>
  );
}
