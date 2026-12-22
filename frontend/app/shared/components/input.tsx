import { forwardRef, useId } from "react";
import type {
  InputHTMLAttributes,
  TextareaHTMLAttributes,
  ReactNode,
  Ref,
} from "react";

import { buildClassName } from "../utils/build-class-name.js";
import { omitKeys } from "../utils/omit-keys.js";

interface InputBaseProps {
  label?: ReactNode;
  description?: ReactNode;
  error?: string;
  className?: string;
}

type InputAsInputProps = InputBaseProps &
  Omit<InputHTMLAttributes<HTMLInputElement>, "size"> & {
    multiline?: false;
  };

type InputAsTextareaProps = InputBaseProps &
  TextareaHTMLAttributes<HTMLTextAreaElement> & {
    multiline: true;
  };

export type InputProps = InputAsInputProps | InputAsTextareaProps;

const baseStyles =
  "box-border w-full rounded-md border bg-background px-3 text-sm text-foreground placeholder:text-muted-foreground transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 aria-[invalid=true]:border-destructive aria-[invalid=true]:focus-visible:ring-destructive read-only:cursor-default read-only:bg-muted";

const inputStyles = "min-h-12 py-3 sm:min-h-11 sm:py-2.5";

const textareaStyles =
  "min-h-24 resize-y py-3 sm:min-h-20 sm:py-2.5";

const labelStyles = "mb-1.5 block text-sm font-medium text-foreground";

const descriptionStyles = "mt-1.5 text-xs text-muted-foreground";

const errorStyles = "mt-1.5 text-xs text-destructive";

const internalProps = [
  "label",
  "description",
  "error",
  "className",
  "multiline",
] as const;

// TODO: Pending final design validation with the UX/UI team.
// Styles, dimensions and responsive behavior may change.

export const Input = forwardRef<
  HTMLInputElement | HTMLTextAreaElement,
  InputProps
>((props, forwardedRef) => {
  const generatedId = useId();
  const messageId = useId();

  const {
    label,
    description,
    error,
    className,
    id,
    required = false,
  } = props;

  const inputId = id ?? generatedId;
  const hasError = Boolean(error);
  const helperText = hasError ? error : description;

  //TODO: hacer una util reutilizable para omitir valores aclarados por el usuario del array, y eso usaria internamente build-class-name
  const ariaDescribedBy =
    [
      props["aria-describedby"],
      helperText ? messageId : undefined,
    ]
      .filter(Boolean)
      .join(" ") || undefined;

  const showRequiredAsterisk = Boolean(required && label != null);

  const fieldClasses = buildClassName(
    baseStyles,
    props.multiline ? textareaStyles : inputStyles,
    className
  );

  const helper = helperText ? (
    <p
      id={messageId}
      role={hasError ? "alert" : undefined}
      className={hasError ? errorStyles : descriptionStyles}
    >
      {helperText}
    </p>
  ) : null;

  const fieldLabel =
    label != null ? (
      <label htmlFor={inputId} className={labelStyles}>
        {label}
        {showRequiredAsterisk && (
          <span className="ml-1 text-destructive" aria-hidden="true">
            *
          </span>
        )}
      </label>
    ) : null;

  if (props.multiline) {
    const textareaProps = omitKeys(props, internalProps);

    return (
      <div className="w-full">
        {fieldLabel}

        <textarea
          {...textareaProps}
          ref={forwardedRef as Ref<HTMLTextAreaElement>}
          id={inputId}
          required={required}
          aria-required={
            required ? true : textareaProps["aria-required"]
          }
          aria-invalid={
            hasError ? true : textareaProps["aria-invalid"]
          }
          aria-describedby={ariaDescribedBy}
          className={fieldClasses}
        />

        {helper}
      </div>
    );
  }

  const inputProps = omitKeys(props, internalProps);

  return (
    <div className="w-full">
      {fieldLabel}

      <input
        {...inputProps}
        ref={forwardedRef as Ref<HTMLInputElement>}
        id={inputId}
        required={required}
        aria-required={
          required ? true : inputProps["aria-required"]
        }
        aria-invalid={
          hasError ? true : inputProps["aria-invalid"]
        }
        aria-describedby={ariaDescribedBy}
        className={fieldClasses}
      />

      {helper}
    </div>
  );
});

Input.displayName = "Input";