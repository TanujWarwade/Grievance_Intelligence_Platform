import React, { createContext, useContext, useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [permissions, setPermissions] = useState({});
  const [loading, setLoading] = useState(true);

  const loadSession = async () => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const res = await api.me();
      setUser(res.user);
      setPermissions(res.permissions || {});
    } catch {
      setStoredToken(null);
      setUser(null);
      setPermissions({});
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSession();
  }, []);

  const login = async (username, password) => {
    const res = await api.login(username, password);
    setStoredToken(res.access_token);
    setUser(res.user);
    const me = await api.me();
    setPermissions(me.permissions || {});
    return res.user;
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setPermissions({});
  };

  return (
    <AuthContext.Provider value={{ user, permissions, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
