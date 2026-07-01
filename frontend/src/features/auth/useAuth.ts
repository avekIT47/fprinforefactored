import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, ApiError } from '@/shared/api/client';
import type { User } from '@/shared/api/types';

const ME_KEY = ['auth', 'me'];

export function useAuth() {
  const queryClient = useQueryClient();

  const meQuery = useQuery<User | null>({
    queryKey: ME_KEY,
    queryFn: async () => {
      try {
        return await api.get<User>('/auth/me');
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }
    },
    staleTime: 60_000,
    retry: false,
  });

  const login = useMutation({
    mutationFn: (payload: { email: string; password: string }) =>
      api.post<User>('/auth/login', payload),
    onSuccess: (user) => {
      queryClient.setQueryData(ME_KEY, user);
    },
  });

  const logout = useMutation({
    mutationFn: () => api.post<void>('/auth/logout'),
    onSuccess: () => {
      queryClient.setQueryData(ME_KEY, null);
      queryClient.clear();
    },
  });

  const user = meQuery.data ?? null;
  return {
    user,
    isLoading: meQuery.isLoading,
    isAdmin: user?.roles.includes('administrator') ?? false,
    isModerator: user?.roles.includes('moderator') ?? false,
    isEditor: user?.roles.includes('region_editor') ?? false,
    login,
    logout,
  };
}
