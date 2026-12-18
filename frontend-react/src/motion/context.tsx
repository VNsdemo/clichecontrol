import { createContext, useContext } from 'react';

export type MotionIntensity = 'off' | 'subtle' | 'normal' | 'vivid' | string;
export type VisualIntensity = 'muted' | 'standard' | 'vivid' | string;

export interface MotionExperienceProfile {
  intensity: MotionIntensity;
  visualIntensity: VisualIntensity;
  flair: boolean;
  reduced: boolean;
  enabled: boolean;
}

const defaultProfile: MotionExperienceProfile = {
  intensity: 'subtle',
  visualIntensity: 'standard',
  flair: false,
  reduced: false,
  enabled: true,
};

export const MotionExperienceContext = createContext<MotionExperienceProfile>(defaultProfile);

export function useMotionExperience(): MotionExperienceProfile {
  return useContext(MotionExperienceContext);
}
