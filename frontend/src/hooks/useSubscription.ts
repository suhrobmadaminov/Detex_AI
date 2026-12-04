import { useCallback, useMemo } from 'react';
import { useBillingStore } from '@/store/useBillingStore';

export function useSubscription() {
  const currentPlan = useBillingStore((s) => s.currentPlan);
  const subscription = useBillingStore((s) => s.subscription);
  const usage = useBillingStore((s) => s.usage);
  const setIsUpgrading = useBillingStore((s) => s.setIsUpgrading);

  const hasHumanizer = currentPlan?.has_humanizer ?? false;
  const hasMedia = currentPlan?.has_media_analysis ?? false;
  const hasApiAccess = currentPlan?.has_api_access ?? false;
  const hasPrioritySupport = currentPlan?.has_priority_support ?? false;

  const isActive = subscription?.status === 'active' || subscription?.status === 'trialing';

  const usageLimits = useMemo(() => {
    if (!usage || !currentPlan) return null;
    return {
      scansRemaining: Math.max(0, currentPlan.scans_per_day - usage.scans_today),
      wordsRemaining: Math.max(0, currentPlan.words_per_month - usage.words_this_month),
      humanizationsRemaining: Math.max(
        0,
        usage.humanizations_limit_daily - usage.humanizations_today,
      ),
      scansPercent: (usage.scans_today / Math.max(1, currentPlan.scans_per_day)) * 100,
      wordsPercent: (usage.words_this_month / Math.max(1, currentPlan.words_per_month)) * 100,
    };
  }, [usage, currentPlan]);

  const canUseFeature = useCallback(
    (feature: 'scanner' | 'humanizer' | 'media' | 'plagiarism' | 'optimizer' | 'api'): boolean => {
      if (!currentPlan) return false;
      switch (feature) {
        case 'scanner':
          return true;
        case 'humanizer':
          return hasHumanizer;
        case 'media':
          return hasMedia;
        case 'plagiarism':
          return true;
        case 'optimizer':
          return true;
        case 'api':
          return hasApiAccess;
        default:
          return false;
      }
    },
    [currentPlan, hasHumanizer, hasMedia, hasApiAccess],
  );

  const triggerUpgradePrompt = useCallback(() => {
    setIsUpgrading(true);
  }, [setIsUpgrading]);

  return {
    currentPlan,
    subscription,
    usage,
    isActive,
    hasHumanizer,
    hasMedia,
    hasApiAccess,
    hasPrioritySupport,
    usageLimits,
    canUseFeature,
    triggerUpgradePrompt,
  };
}
