import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthState {
  token: string | null;
  username: string | null;
  userId: number | null;
  setAuth: (token: string, username: string, userId: number) => void;
  logout: () => void;
  isLoggedIn: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      token: null,
      username: null,
      userId: null,
      setAuth: (token, username, userId) => set({ token, username, userId }),
      logout: () => set({ token: null, username: null, userId: null }),
      isLoggedIn: () => get().token !== null,
    }),
    { name: "star-void-auth" }
  )
);
