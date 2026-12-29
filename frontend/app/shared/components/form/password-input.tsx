import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

import { Input, type InputProps } from "./input.js";

export type PasswordInputProps = Omit<InputProps, "type" | "endIcon">;

export function PasswordInput({ id, ...inputProps }: PasswordInputProps) {
  const [visible, setVisible] = useState(false);

  return (
    <Input
      {...inputProps}
      id={id}
      type={visible ? "text" : "password"}
      endIcon={
        <button
          type="button"
          onClick={() => setVisible((value) => !value)}
          disabled={inputProps.disabled}
          aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
          className="pointer-events-auto rounded p-1 text-foreground/75 transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50"
        >
          {visible ? <EyeOff /> : <Eye />}
        </button>
      }
    />
  );
}
