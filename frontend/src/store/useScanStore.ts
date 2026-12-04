import { create } from 'zustand';
import type { Scan, ScanResult } from '@/api/types';

interface ScanState {
  currentScan: Scan | null;
  scanResult: ScanResult | null;
  isScanning: boolean;
  scanHistory: Scan[];
}

interface ScanActions {
  startScan: () => void;
  setScanResult: (result: ScanResult) => void;
  clearScan: () => void;
  addToHistory: (scan: Scan) => void;
}

export const useScanStore = create<ScanState & ScanActions>()((set) => ({
  currentScan: null,
  scanResult: null,
  isScanning: false,
  scanHistory: [],

  startScan: () => {
    set({ isScanning: true, scanResult: null });
  },

  setScanResult: (result) => {
    set({ scanResult: result, isScanning: false });
  },

  clearScan: () => {
    set({ currentScan: null, scanResult: null, isScanning: false });
  },

  addToHistory: (scan) => {
    set((state) => ({
      scanHistory: [scan, ...state.scanHistory],
    }));
  },
}));
