import React, { createContext, useContext, useState, useEffect } from 'react';
import { createClient } from '@supabase/supabase-js';

const AuthContext = createContext(null);

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL;
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY;

let supabase = null;
if (SUPABASE_URL && SUPABASE_ANON_KEY) {
  try {
    supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
  } catch (e) {
    console.error("Failed to initialize Supabase client:", e);
  }
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isMock, setIsMock] = useState(!supabase);

  useEffect(() => {
    if (!isMock && supabase) {
      // 1. Live Supabase Auth Flow
      supabase.auth.getSession().then(({ data: { session } }) => {
        if (session) {
          setUser(session.user);
          setToken(session.access_token);
        }
        setLoading(false);
      });

      const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
        if (session) {
          setUser(session.user);
          setToken(session.access_token);
        } else {
          setUser(null);
          setToken(null);
        }
        setLoading(false);
      });

      return () => subscription.unsubscribe();
    } else {
      // 2. Mock LocalStorage Auth Flow
      const mockUser = localStorage.getItem('techmyst_mock_user');
      if (mockUser) {
        const parsed = JSON.parse(mockUser);
        setUser(parsed);
        setToken(`mock-token-${parsed.id}`);
      }
      setLoading(false);
    }
  }, [isMock]);

  const login = async (email, password) => {
    if (!isMock && supabase) {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      return data;
    } else {
      // Mock Login
      const users = JSON.parse(localStorage.getItem('techmyst_mock_users') || '[]');
      const found = users.find(u => u.email === email && u.password === password);
      if (!found) {
        throw new Error("Invalid email or password.");
      }
      const loggedUser = { id: found.id, email: found.email, tier: 'free' };
      localStorage.setItem('techmyst_mock_user', JSON.stringify(loggedUser));
      setUser(loggedUser);
      setToken(`mock-token-${found.id}`);
      return { user: loggedUser };
    }
  };

  const signup = async (email, password) => {
    if (!isMock && supabase) {
      const { data, error } = await supabase.auth.signUp({ email, password });
      if (error) throw error;
      return data;
    } else {
      // Mock Signup
      const users = JSON.parse(localStorage.getItem('techmyst_mock_users') || '[]');
      if (users.some(u => u.email === email)) {
        throw new Error("User already exists.");
      }
      const newId = Math.random().toString(36).substring(2, 15);
      const newUser = { id: newId, email, password };
      users.push(newUser);
      localStorage.setItem('techmyst_mock_users', JSON.stringify(users));
      
      const loggedUser = { id: newId, email, tier: 'free' };
      localStorage.setItem('techmyst_mock_user', JSON.stringify(loggedUser));
      setUser(loggedUser);
      setToken(`mock-token-${newId}`);
      return { user: loggedUser };
    }
  };

  const logout = async () => {
    if (!isMock && supabase) {
      const { error } = await supabase.auth.signOut();
      if (error) throw error;
    } else {
      localStorage.removeItem('techmyst_mock_user');
      setUser(null);
      setToken(null);
    }
  };

  const value = {
    user,
    token,
    loading,
    isMock,
    login,
    signup,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => useContext(AuthContext);
export { supabase };
