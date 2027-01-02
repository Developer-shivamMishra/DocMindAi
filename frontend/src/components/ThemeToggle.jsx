import { Moon, Sun } from "lucide-react";
import { useState } from "react";

const themes = [
  { value: "light", label: "Light", Icon: Sun },
  { value: "dark", label: "Dark", Icon: Moon },
];

export default function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme);

  function selectTheme(value) {
    document.documentElement.dataset.theme = value;
    setTheme(value);
    try {
      localStorage.setItem("docmind-theme", value);
    } catch {
      // The selection still works for this tab.
    }
  }

  return (
    <div
      role="group"
      aria-label="Color theme"
      className="flex shrink-0 gap-1 rounded-full border border-line bg-canvas p-1"
    >
      {themes.map(({ value, label, Icon }) => (
        <button
          key={value}
          type="button"
          aria-label={label}
          aria-pressed={theme === value}
          onClick={() => selectTheme(value)}
          className="grid size-9 cursor-pointer place-items-center rounded-full text-muted hover:bg-hover focus-visible:outline-2 focus-visible:outline-accent aria-pressed:bg-tint aria-pressed:text-accent"
        >
          <Icon size={18} aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}
