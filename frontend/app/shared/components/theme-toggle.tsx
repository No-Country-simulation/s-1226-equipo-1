import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";

import { Button } from "./button.js";

const STORAGE_KEY = "theme";
const CHANGE_EVENT = "themechange";

// Registers React's change callback on the event that can change the theme.
// Returns the cleanup that removes that listener.
function subscribe(callback: () => void) {
  window.addEventListener(CHANGE_EVENT, callback);

  return () => {
    window.removeEventListener(CHANGE_EVENT, callback);
  };
}

// Snapshot of the external store: the `dark` class lives on <html>, outside React.
function getSnapshot() {
  return document.documentElement.classList.contains("dark");
}

// The server has no DOM, so the server render always starts in light mode.
function getServerSnapshot() {
  return false;
}

// Provisional switch to test the light and dark palette by hand.
export function ThemeToggle() {
  const isDark = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot,
  );

  const toggleTheme = () => {
    const nextIsDark = !isDark;
    document.documentElement.classList.toggle("dark", nextIsDark);

    try {
      localStorage.setItem(STORAGE_KEY, nextIsDark ? "dark" : "light");
    } catch {
      // The toggle still works when storage is unavailable.
    }

    window.dispatchEvent(new Event(CHANGE_EVENT));
  };

  return (
    <Button
      type="button"
      variant="floating"
      shape="round"
      size="sm"
      icon={isDark ? <Sun /> : <Moon />}
      aria-label={isDark ? "Activar modo claro" : "Activar modo oscuro"}
      aria-pressed={isDark}
      onClick={toggleTheme}
      className="fixed right-4 bottom-4 z-50"
    />
  );
}
