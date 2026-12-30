import {
  useEffect,
  useId,
  useImperativeHandle,
  useRef,
  type ComponentProps,
} from "react";
import { Check, Minus } from "lucide-react";
import { buildClassName } from "../utils/build-class-name.js";

export interface CheckboxProps extends Omit<
  ComponentProps<"input">,
  "type" | "size"
> {
  label?: string;
  description?: string;
  error?: string;
  indeterminate?: boolean;
}

export function Checkbox({
  id,
  ref,
  label,
  description,
  error,
  indeterminate = false,
  required = false,
  disabled = false,
  className,
  ...rest
}: CheckboxProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = useId();

  const inputRef = useRef<HTMLInputElement>(null);

  // Gives the parent the same node we need below for `indeterminate`.
  useImperativeHandle(ref, () => inputRef.current as HTMLInputElement, []);

  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.indeterminate = Boolean(indeterminate);
    }
  }, [indeterminate]);

  const helperText = error || description;
  const hasError = Boolean(error);
  const showRequiredAsterisk = Boolean(required && label);

  return (
    <div className={buildClassName("flex flex-col gap-1", className)}>
      <div className="flex items-center gap-2.5">
        <span className="relative inline-flex size-5 shrink-0 items-center justify-center">
          <input
            ref={inputRef}
            id={inputId}
            type="checkbox"
            required={required}
            disabled={disabled}
            aria-checked={indeterminate ? "mixed" : rest.checked}
            aria-invalid={hasError || undefined}
            aria-describedby={helperText ? messageId : undefined}
            className="peer size-5 cursor-pointer appearance-none rounded-full border border-border bg-background transition-colors checked:border-primary checked:bg-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            {...rest}
          />
          {indeterminate ? (
            <Minus
              aria-hidden="true"
              className="pointer-events-none absolute size-3.5 text-primary-foreground"
            />
          ) : (
            <Check
              aria-hidden="true"
              className="pointer-events-none absolute size-3.5 text-primary-foreground opacity-0 peer-checked:opacity-100"
            />
          )}
        </span>

        {label && (
          <label
            htmlFor={inputId}
            className={buildClassName(
              "text-sm leading-5 font-medium select-none",
              disabled ? "cursor-not-allowed opacity-60" : "cursor-pointer",
            )}
          >
            {label}
            {showRequiredAsterisk && (
              <span className="ml-1 text-destructive" aria-hidden="true">
                *
              </span>
            )}
          </label>
        )}
      </div>

      {helperText && (
        <p
          id={messageId}
          role={hasError ? "alert" : undefined}
          className={buildClassName(
            "text-xs leading-4",
            hasError ? "text-destructive" : "text-muted-foreground",
          )}
        >
          {helperText}
        </p>
      )}
    </div>
  );
}
