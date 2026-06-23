import React from 'react';
import { useTheme } from '../hooks/useTheme';
import { Sun, Moon } from 'lucide-react';

export const ThemeToggle: React.FC = () => {
  const { theme, toggleTheme } = useTheme();

  return (
    <button
      onClick={toggleTheme}
      className="fixed top-6 right-6 z-50 flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/85 dark:bg-custom-darkCard/85 text-custom-lightText dark:text-custom-darkText text-xs font-medium backdrop-blur-md hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-all duration-300 shadow-sm"
      aria-label="Toggle Theme"
    >
      {theme === 'dark' ? (
        <>
          <Moon className="w-3.5 h-3.5 text-neutral-400" />
          <span>Dark</span>
        </>
      ) : (
        <>
          <Sun className="w-3.5 h-3.5 text-neutral-500" />
          <span>Light</span>
        </>
      )}
    </button>
  );
};
