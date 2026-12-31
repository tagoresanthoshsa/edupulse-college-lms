import React, { createContext, useContext, useEffect, useState } from 'react';

export const THEMES = [
  {
    id: 'light',
    name: 'Modern Light',
    subtitle: 'Clean white with blue accents',
    swatches: ['#f4f7fb', '#ffffff', '#2563eb', '#0ea5e9'],
  },
  {
    id: 'dark',
    name: 'Dark Mode',
    subtitle: 'Deep slate with purple & blue',
    swatches: ['#0b0f1a', '#131a2b', '#8b5cf6', '#3b82f6'],
  },
  {
    id: 'academic',
    name: 'Academic',
    subtitle: 'University navy, ivory & gold',
    swatches: ['#f8f5ee', '#1b365d', '#b45309', '#fffdf9'],
  },
  {
    id: 'glass',
    name: 'Glassmorphism',
    subtitle: 'Frosted cards & aurora gradient',
    swatches: ['#1e1b4b', '#06b6d4', '#9333ea', '#38bdf8'],
  },
  {
    id: 'minimal',
    name: 'Minimal',
    subtitle: 'Distraction-free monochrome',
    swatches: ['#ffffff', '#fafafa', '#111827', '#e4e4e7'],
  },
];

const ThemeContext = createContext({
  theme: 'light',
  setTheme: () => {},
  themes: THEMES,
});

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => {
    return localStorage.getItem('edupulse_theme') || 'light';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('edupulse_theme', theme);
  }, [theme]);

  const setTheme = (next) => {
    if (THEMES.some((t) => t.id === next)) {
      setThemeState(next);
    }
  };

  return (
    <ThemeContext.Provider value={{ theme, setTheme, themes: THEMES }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
