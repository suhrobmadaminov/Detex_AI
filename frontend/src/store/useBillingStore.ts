import { create } from 'zustand';
import type { Plan, Subscription, Usage } from '@/api/types';

interface BillingState {
  currentPlan: Plan | null;
  subscription: Subscription | null;
  usage: Usage | null;
  isUpgrading: boolean;
}

interface BillingActions {
  setPlan: (plan: Plan) => void;
  setSubscription: (subscription: Subscription) => void;
  setUsage: (usage: Usage) => void;
  setIsUpgrading: (value: boolean) => void;
}

export const useBillingStore = create<BillingState & BillingActions>()((set) => ({
  currentPlan: null,
  subscription: null,
  usage: null,
  isUpgrading: false,

  setPlan: (plan) => {
    set({ currentPlan: plan });
  },

  setSubscription: (subscription) => {
    set({ subscription, currentPlan: subscription.plan });
  },

  setUsage: (usage) => {
    set({ usage });
  },

  setIsUpgrading: (value) => {
    set({ isUpgrading: value });
  },
}));
