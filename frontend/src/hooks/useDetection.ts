import { useMutation, useQuery } from '@tanstack/react-query';
import axios from 'axios';
import { useAuthStore } from '@/store/useAuthStore';
import { useScanStore } from '@/store/useScanStore';
import type { Scan, ScanResult } from '@/api/types';

const api = axios.create({ baseURL: '/api/v1' });

api.interceptors.request.use((config) => {
  const tokens = useAuthStore.getState().tokens;
  if (tokens) {
    config.headers.Authorization = `Bearer ${tokens.access}`;
  }
  return config;
});

export function useDetection() {
  const { startScan, setScanResult, addToHistory } = useScanStore();
  const scanResult = useScanStore((s) => s.scanResult);
  const currentScan = useScanStore((s) => s.currentScan);

  const scanMutation = useMutation({
    mutationFn: async ({
      text,
      language,
    }: {
      text: string;
      language: string;
    }): Promise<Scan> => {
      const res = await api.post<Scan>('/detection/scan/text/', {
        text,
        language,
      });
      return res.data;
    },
    onMutate: () => {
      startScan();
    },
    onSuccess: (scan) => {
      addToHistory(scan);
      useScanStore.setState({ currentScan: scan });
    },
  });

  const scanText = (text: string, language: string) => {
    return scanMutation.mutateAsync({ text, language });
  };

  const pollQuery = useQuery<ScanResult>({
    queryKey: ['scanResult', currentScan?.id],
    queryFn: async () => {
      const res = await api.get<ScanResult>(
        `/detection/scans/${currentScan!.id}/result/`,
      );
      return res.data;
    },
    enabled: !!currentScan && currentScan.status !== 'completed',
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data) {
        setScanResult(data);
        return false;
      }
      return 2000;
    },
    retry: false,
  });

  return {
    scanText,
    scanResult,
    isScanning: scanMutation.isPending,
    isPollLoading: pollQuery.isLoading,
    scanError: scanMutation.error,
    pollError: pollQuery.error,
  };
}
