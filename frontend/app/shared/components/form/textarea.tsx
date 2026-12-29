import { useId, type ComponentProps } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { controlStyles, invalidControlStyles } from "./control-styles.js";
import { Field, type FieldProps } from "./field.js";

export type TextareaProps = FieldProps & ComponentProps<"textarea">;

export function Textarea({
  label,
  description,
  error,
  className,
  id,
  ...textareaProps
}: TextareaProps) {
  const generatedId = useId();
  const textareaId = id ?? generatedId;

  return (
    <Field
      id={textareaId}
      label={label}
      description={description}
      error={error}
      required={textareaProps.required}
    >
      <textarea
        {...textareaProps}
        id={textareaId}
        className={buildClassName(
          controlStyles,
          error ? invalidControlStyles : undefined,
          "min-h-24 resize-y py-3 sm:min-h-20 sm:py-2.5",
          className,
        )}
      />
    </Field>
  );
}
