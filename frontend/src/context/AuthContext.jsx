import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('studymate_token');
    if (!token) {
      setLoading(false);
      return;
    }
    apiRequest('/auth/me')
      .then((u) => setUser(u))
      .catch(() => localStorage.removeItem('studymate_token'))
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await apiRequest('/auth/login', { method: 'POST', body: { email, password } });
    localStorage.setItem('studymate_token', res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (full_name, email, password, role = 'student') => {
    const res = await apiRequest('/auth/register', { method: 'POST', body: { full_name, email, password, role } });
    localStorage.setItem('studymate_token', res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    localStorage.removeItem('studymate_token');
    setUser(null);
  };

  const updateModel = async (preferred_model) => {
    const updated = await apiRequest('/auth/model', { method: 'PATCH', body: { preferred_model } });
    setUser(updated);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, updateModel }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
