import { create } from "zustand";
import { createClient } from "./supabase";
import type { User } from "@supabase/supabase-js";

interface AuthState {
  user: User | null;
  loading: boolean;
  setUser: (u: User | null) => void;
  signOut: () => Promise<void>;
  init: () => () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,

  setUser: (user) => set({ user, loading: false }),

  signOut: async () => {
    const supabase = createClient();
    await supabase.auth.signOut();
    set({ user: null });
  },

  init: () => {
    const supabase = createClient();

    // Hydrate from local session first; if auth refresh fails, fall back to signed-out state.
    void (async () => {
      try {
        const { data, error } = await supabase.auth.getSession();
        if (error) {
          set({ user: null, loading: false });
          return;
        }
        set({ user: data.session?.user ?? null, loading: false });
      } catch {
        set({ user: null, loading: false });
      }
    })();

    // Subscribe to auth changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      set({ user: session?.user ?? null, loading: false });
    });

    return () => subscription.unsubscribe();
  },
}));
