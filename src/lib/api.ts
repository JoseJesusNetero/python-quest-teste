import AsyncStorage from '@react-native-async-storage/async-storage';
import Constants from 'expo-constants';
import { Platform } from 'react-native';

const API_PORT = 5055;
const TOKEN_KEY = 'pq_session_token';

export type ApiUser = {
  id: number;
  username: string;
  email: string;
  xp: number;
  stars: number;
  level: number;
  confirmed: boolean;
};

export class ApiError extends Error {
  code: string;
  field?: string | null;
  status: number;
  constructor(code: string, message: string, status: number, field?: string | null) {
    super(message);
    this.code = code;
    this.status = status;
    this.field = field;
  }
}

function baseUrl(): string {
  if (process.env.EXPO_PUBLIC_API_URL) return process.env.EXPO_PUBLIC_API_URL;
  // Web: same origin, forwarded to the Spring Boot API by metro.config.js
  if (Platform.OS === 'web') return '';
  // Native: the machine running Expo also runs the API
  const hostUri = Constants.expoConfig?.hostUri ?? '';
  const host = hostUri.split(':')[0] || (Platform.OS === 'android' ? '10.0.2.2' : 'localhost');
  return `http://${host}:${API_PORT}`;
}

export const tokenStore = {
  get: () => AsyncStorage.getItem(TOKEN_KEY),
  set: (t: string) => AsyncStorage.setItem(TOKEN_KEY, t),
  clear: () => AsyncStorage.removeItem(TOKEN_KEY),
};

export async function api<T = any>(
  path: string,
  options: { method?: 'GET' | 'POST'; body?: unknown; token?: string | null } = {}
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${baseUrl()}/api${path}`, {
      method: options.method ?? (options.body ? 'POST' : 'GET'),
      headers: {
        'Content-Type': 'application/json',
        ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      },
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError('network', 'Sem conexão com o servidor local. Inicie o backend Spring Boot com "npm start" (ou "npm run api").', 0);
  }
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON */
  }
  if (!res.ok) {
    throw new ApiError(
      data?.error ?? 'server',
      data?.message ?? 'Erro inesperado no servidor. Tente novamente.',
      res.status,
      data?.field
    );
  }
  return data as T;
}
