import { useCallback, useEffect, useRef, useState } from 'react';

interface UseWebSocketOptions {
  onMessage?: (data: unknown) => void;
  maxRetries?: number;
  baseDelay?: number;
}

interface UseWebSocketReturn {
  connect: (url: string, token: string) => void;
  disconnect: () => void;
  isConnected: boolean;
}

export function useWebSocket(
  options: UseWebSocketOptions = {},
): UseWebSocketReturn {
  const { onMessage, maxRetries = 5, baseDelay = 1000 } = options;

  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const retriesRef = useRef(0);
  const urlRef = useRef('');
  const tokenRef = useRef('');
  const onMessageRef = useRef(onMessage);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  onMessageRef.current = onMessage;

  const clearReconnectTimer = useCallback(() => {
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
  }, []);

  const connectInternal = useCallback(
    (url: string, token: string) => {
      if (wsRef.current) {
        wsRef.current.close();
      }

      const separator = url.includes('?') ? '&' : '?';
      const ws = new WebSocket(`${url}${separator}token=${token}`);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        retriesRef.current = 0;
      };

      ws.onmessage = (event: MessageEvent) => {
        try {
          const data: unknown = JSON.parse(String(event.data));
          onMessageRef.current?.(data);
        } catch {
          onMessageRef.current?.(event.data);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        wsRef.current = null;

        if (retriesRef.current < maxRetries) {
          const delay = baseDelay * Math.pow(2, retriesRef.current);
          retriesRef.current += 1;
          reconnectTimerRef.current = setTimeout(() => {
            connectInternal(urlRef.current, tokenRef.current);
          }, delay);
        }
      };

      ws.onerror = () => {
        ws.close();
      };
    },
    [maxRetries, baseDelay, clearReconnectTimer],
  );

  const connect = useCallback(
    (url: string, token: string) => {
      urlRef.current = url;
      tokenRef.current = token;
      retriesRef.current = 0;
      clearReconnectTimer();
      connectInternal(url, token);
    },
    [connectInternal, clearReconnectTimer],
  );

  const disconnect = useCallback(() => {
    clearReconnectTimer();
    retriesRef.current = maxRetries; // prevent reconnect
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, [clearReconnectTimer, maxRetries]);

  useEffect(() => {
    return () => {
      clearReconnectTimer();
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [clearReconnectTimer]);

  return { connect, disconnect, isConnected };
}
