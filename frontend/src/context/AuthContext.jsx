import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../api';
import { useTheme } from './ThemeContext';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [aiStatus, setAiStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const { setTheme } = useTheme();

  useEffect(() => {
    async function restore() {
      const tok = getToken();
      if (!tok) {
        setLoading(false);
        return;
      }
      try {
        const data = await api.get('/auth/me');
        setUser(data.user);
        setAiStatus(data.ai_status);
        if (data.user?.theme_pref && !localStorage.getItem('edupulse_theme')) {
          setTheme(data.user.theme_pref);
        }
      } catch {
        setToken('');
        setUser(null);
      } finally {
        setLoading(false);
      }
    }
    restore();
  }, []);

  const login = async (email, password) => {
    const data = await api.post('/auth/login', { email, password });
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    const data = await api.post('/auth/register', payload);
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    setToken('');
    setUser(null);
  };

  const updatePreferences = async (prefs) => {
    const data = await api.patch('/auth/preferences', prefs);
    setUser(data.user);
    if (prefs.theme_pref) setTheme(prefs.theme_pref);
    return data.user;
  };

  return (
    <AuthContext.Provider value={{ user, aiStatus, loading, login, register, logout, updatePreferences, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
