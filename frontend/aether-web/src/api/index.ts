import type { ApiClient } from './types';
import { liveClient } from './client';
import { mockClient } from './mockClient';

export const api: ApiClient = import.meta.env.VITE_API_MODE === 'mock' ? mockClient : liveClient;
export type { ApiClient } from './types';
