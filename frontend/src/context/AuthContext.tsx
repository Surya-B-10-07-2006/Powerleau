import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  onIdTokenChanged,
  signInWithPopup,
  signOut,
  User as FirebaseUser,
} from 'firebase/auth';
import { firebaseAuth, googleProvider } from '../config/firebase';
import { User } from '../types';

interface AuthContextType {
  user: User | null;
  idToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  signInWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [idToken, setIdToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const syncBackendUser = useCallback(async (fbUser: FirebaseUser, forceRefresh = false) => {
    const token = await fbUser.getIdToken(forceRefresh);
    setIdToken(token);
    const res = await fetch('/api/auth/me', {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to verify user session with backend.');
    }
    const userData: User = await res.json();
    setUser(userData);
  }, []);

  useEffect(() => {
    const unsubscribe = onIdTokenChanged(firebaseAuth, async (fbUser) => {
      if (!fbUser) {
        setUser(null);
        setIdToken(null);
        setIsLoading(false);
        return;
      }

      try {
        await syncBackendUser(fbUser, false);
      } catch (err) {
        console.error('Auth sync error:', err);
        setUser(null);
        setIdToken(null);
      } finally {
        setIsLoading(false);
      }
    });

    return () => unsubscribe();
  }, [syncBackendUser]);

  const signInWithGoogle = useCallback(async () => {
    setIsLoading(true);
    try {
      const credential = await signInWithPopup(firebaseAuth, googleProvider);
      await syncBackendUser(credential.user, true);
    } finally {
      setIsLoading(false);
    }
  }, [syncBackendUser]);

  const logout = useCallback(async () => {
    await signOut(firebaseAuth);
    setUser(null);
    setIdToken(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        idToken,
        isAuthenticated: !!user,
        isLoading,
        signInWithGoogle,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within an AuthProvider');
  return context;
};
