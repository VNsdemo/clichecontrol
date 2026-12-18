export type Role = 'admin' | 'operator';

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  active?: boolean;
}

export interface UserPreferences {
  theme: string;
  animation_intensity: 'off' | 'subtle' | 'normal' | 'vivid' | string;
  glass_effects: boolean;
  accent_color: string;
  primary_color: string;
  density: 'compact' | 'normal' | 'comfortable' | string;
  visual_intensity: 'subtle' | 'standard' | 'vivid' | string;
  gradients: boolean;
  motion_flair: boolean;
  background_effects: boolean;
}

export interface ApiRequestOptions extends Omit<RequestInit, 'body'> {
  body?: BodyInit | Record<string, unknown> | unknown[] | null;
}

export interface FormField {
  name: string;
  label: string;
  type?: string;
  required?: boolean;
  minLength?: number;
  maxLength?: number;
  min?: number;
  max?: number;
  step?: number;
  full?: boolean;
  rows?: number;
  placeholder?: string;
  hint?: string;
  options?: Array<{ value: string | number; label: string }>;
}

export type ViewId =
  | 'dashboard' | 'consult' | 'folders' | 'movements' | 'history' | 'locator'
  | 'relationships' | 'plates' | 'register' | 'reviews' | 'integrations'
  | 'users' | 'audit' | 'admin' | 'appearance';

export interface RouteState {
  view: ViewId;
  query: string;
}

export interface Folder {
  id: number;
  sequence_number: number;
  cabinet: string;
  drawer: string;
  address: string;
  notes?: string | null;
  codes: Array<{ code: string; [key: string]: unknown }>;
}

export interface CatalogItem {
  code: string;
  description?: string | null;
  cut_code?: string | null;
  print_code?: string | null;
  gar?: string | null;
  [key: string]: unknown;
}

export interface PhysicalPlate {
  id: number;
  plate_code: string;
  availability: 'available' | 'unverified' | 'damaged' | 'discarded' | string;
  custody: 'in_folder' | 'with_clicheria' | 'external' | 'unknown' | 'discarded' | string;
  [key: string]: unknown;
}
