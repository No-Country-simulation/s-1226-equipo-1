import { useId, useState } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { controlStyles, invalidControlStyles } from "./control-styles.js";
import { Field } from "./field.js";
import type { InputProps } from "./input.js";

export type PasswordInputProps = Omit<InputProps, "type">;

export function PasswordInput({
  label,
  description,
  error,
  className,
  id,
  ...inputProps
}: PasswordInputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const [visible, setVisible] = useState(false);

  return (
    <Field
      id={inputId}
      label={label}
      description={description}
      error={error}
      required={inputProps.required}
    >
      <div className="relative">
        <input
          {...inputProps}
          id={inputId}
          type={visible ? "text" : "password"}
          className={buildClassName(
            controlStyles,
            error ? invalidControlStyles : undefined,
            "min-h-12 py-3 pr-24 sm:min-h-11 sm:py-2.5",
            className,
          )}
        />
        <button
          type="button"
          onClick={() => setVisible((value) => !value)}
          disabled={inputProps.disabled}
          className="absolute inset-y-0 right-2 my-auto h-8 rounded px-2 text-xs font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50"
        >
          {visible ? "Ocultar" : "Mostrar"}
        </button>
      </div>
    </Field>
  );
}
