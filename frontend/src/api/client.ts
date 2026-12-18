import createClient from 'openapi-fetch';
import type { components, paths } from './schema';
import { ApiHeader } from '../constants/domain';
import { getActiveDevProfile, getTelegramInitData } from '../lib/telegram';

export type ApiSchemas = components['schemas'];
export type MeResponse = ApiSchemas['MeResponse'];
export type RoomsListResponse = ApiSchemas['RoomsListResponse'];
export type RoomSummaryResponse = ApiSchemas['RoomSummaryResponse'];
export type RoomDetailResponse = ApiSchemas['RoomDetailResponse'];
export type RoomMemberResponse = ApiSchemas['RoomMemberResponse'];
export type EventSummaryResponse = ApiSchemas['EventSummaryResponse'];
export type EventDetailResponse = ApiSchemas['EventDetailResponse'];
export type ProposalResponse = ApiSchemas['ProposalResponse'];
export type ParticipantStatusResponse = ApiSchemas['ParticipantStatusResponse'];
export type PikucoLeaderboardEntry = ApiSchemas['PikucoLeaderboardEntry'];
export type TimeAvailabilityResponse = ApiSchemas['TimeAvailabilityResponse'];
export type TimeOverlapResponse = ApiSchemas['TimeOverlapResponse'];
export type TimePollOptionResponse = ApiSchemas['TimePollOptionResponse'];

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export const apiClient = createClient<paths>({
  baseUrl: '',
});

apiClient.use({
  onRequest({ request }) {
    const initData = getTelegramInitData();
    if (initData) {
      request.headers.set(ApiHeader.TELEGRAM_INIT_DATA, initData);
    } else {
      const profile = getActiveDevProfile();
      request.headers.set(ApiHeader.DEV_USER_ID, String(profile.id));
      request.headers.set(ApiHeader.DEV_FIRST_NAME, encodeURIComponent(profile.firstName));
      request.headers.set(ApiHeader.DEV_USERNAME, encodeURIComponent(profile.username));
    }
    return request;
  },
});

interface ErrorBody {
  code?: string;
  message?: string;
  detail?: unknown;
}

export function extractApiError(error: unknown, status: number): ApiError {
  if (error && typeof error === 'object') {
    const body = error as ErrorBody;
    if (typeof body.message === 'string') {
      return new ApiError(status, body.code ?? 'api_error', body.message);
    }
    if (typeof body.detail === 'string') {
      return new ApiError(status, 'validation_error', body.detail);
    }
  }
  return new ApiError(status, 'api_error', `Ошибка запроса (${status})`);
}
