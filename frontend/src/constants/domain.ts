export const RoomRole = {
  ADMIN: 'admin',
  MEMBER: 'member',
} as const;
export type RoomRole = (typeof RoomRole)[keyof typeof RoomRole];

export const EventStatus = {
  COLLECTING: 'collecting',
  SELECTING: 'selecting',
  DECIDED: 'decided',
} as const;
export type EventStatus = (typeof EventStatus)[keyof typeof EventStatus];

export const SelectionMode = {
  VOTING: 'voting',
  PIKUCO: 'pikuco',
  WHEEL: 'wheel',
} as const;
export type SelectionMode = (typeof SelectionMode)[keyof typeof SelectionMode];

export const WheelSubMode = {
  PICK: 'pick',
  ELIMINATE: 'eliminate',
} as const;
export type WheelSubMode = (typeof WheelSubMode)[keyof typeof WheelSubMode];

export const TimeSelectionStatus = {
  COLLECTING: 'collecting',
  VOTING: 'voting',
} as const;
export type TimeSelectionStatus = (typeof TimeSelectionStatus)[keyof typeof TimeSelectionStatus];

export const EventTab = {
  TOPIC: 'topic',
  TIME: 'time',
} as const;
export type EventTab = (typeof EventTab)[keyof typeof EventTab];

export const TimePeriodPreset = {
  WEEK: 'week',
  NEXT_WEEK: 'next_week',
  TWO_WEEKS: 'two_weeks',
} as const;
export type TimePeriodPreset = (typeof TimePeriodPreset)[keyof typeof TimePeriodPreset];

export const REMINDER_PRESET_MINUTES = [0, 15, 30, 60] as const;
export const TIME_SLOT_STEP_MINUTES = 30;
export const DEFAULT_START_REMINDER_MINUTES = 15;
export const MAX_START_REMINDER_MINUTES = 1440;

export const StorageKey = {
  DEV_USER_ID: 'choice_club_dev_user_id',
} as const;

export const ApiHeader = {
  TELEGRAM_INIT_DATA: 'X-Telegram-Init-Data',
  DEV_USER_ID: 'X-Dev-User-Id',
  DEV_FIRST_NAME: 'X-Dev-First-Name',
  DEV_USERNAME: 'X-Dev-Username',
} as const;

export const FieldLimit = {
  ROOM_NAME: 80,
  EVENT_TITLE: 100,
  EVENT_DESCRIPTION: 300,
  PROPOSAL_TITLE: 120,
  PROPOSAL_COMMENT: 300,
  RESCHEDULE_MESSAGE: 300,
  MAX_PROPOSALS_PER_USER_CAP: 10,
  MAX_TOTAL_PROPOSALS_CAP: 100,
  DEFAULT_PROPOSALS_PER_USER: 2,
  DEFAULT_TOTAL_PROPOSALS: 20,
} as const;

export interface DevProfile {
  readonly id: number;
  readonly firstName: string;
  readonly username: string;
}

export const DEV_PROFILES: readonly DevProfile[] = [
  { id: 1001, firstName: 'Алиса', username: 'alice_dev' },
  { id: 1002, firstName: 'Боб', username: 'bob_dev' },
  { id: 1003, firstName: 'Катя', username: 'katya_dev' },
] as const;

export const EVENT_STATUS_LABELS: Record<EventStatus, string> = {
  [EventStatus.COLLECTING]: 'Сбор вариантов',
  [EventStatus.SELECTING]: 'Идёт выбор',
  [EventStatus.DECIDED]: 'Завершено',
};

export const SELECTION_MODE_LABELS: Record<SelectionMode, string> = {
  [SelectionMode.VOTING]: 'Голосование',
  [SelectionMode.PIKUCO]: 'Турнир Pikuco',
  [SelectionMode.WHEEL]: 'Колесо фортуны',
};
