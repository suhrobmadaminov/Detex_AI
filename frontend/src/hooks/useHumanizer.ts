import { useMutation, useQuery } from '@tanstack/react-query';
import { humanizeText as humanizeTextApi, getHumanizeResult } from '@/api/humanizer';
import type { HumanizeRequest, HumanizeResult } from '@/api/humanizer';
import { useHumanizerStore } from '@/store/useHumanizerStore';

export function useHumanizer() {
  const { setHumanizedText } = useHumanizerStore();
  const settings = useHumanizerStore((s) => s.settings);
  const humanizedText = useHumanizerStore((s) => s.humanizedText);

  const humanizeMutation = useMutation({
    mutationFn: (data: HumanizeRequest) => humanizeTextApi(data),
    onMutate: () => {
      useHumanizerStore.setState({ isHumanizing: true });
    },
    onError: () => {
      useHumanizerStore.setState({ isHumanizing: false });
    },
  });

  const resultId = humanizeMutation.data?.id;

  const pollQuery = useQuery<HumanizeResult>({
    queryKey: ['humanizeResult', resultId],
    queryFn: () => getHumanizeResult(resultId!),
    enabled: !!resultId && humanizeMutation.data?.status !== 'completed',
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data && data.status === 'completed') {
        setHumanizedText(data.humanized_text);
        return false;
      }
      return 2000;
    },
    retry: false,
  });

  const humanizeText = (text: string) => {
    return humanizeMutation.mutateAsync({
      text,
      readability: settings.readability,
      purpose: settings.purpose,
      intensity: settings.intensity,
      language: settings.language,
      use_style_fingerprint: settings.useStyleFingerprint,
    });
  };

  const humanizedResult = pollQuery.data ?? humanizeMutation.data ?? null;

  return {
    humanizeText,
    humanizedResult,
    humanizedText,
    isHumanizing: humanizeMutation.isPending || useHumanizerStore.getState().isHumanizing,
    isPollLoading: pollQuery.isLoading,
    error: humanizeMutation.error || pollQuery.error,
  };
}
