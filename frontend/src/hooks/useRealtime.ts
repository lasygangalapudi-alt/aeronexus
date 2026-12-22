import { useEffect, useRef, useState } from 'react';
import { createOpsWebSocket, WsMessage } from '../services/ws';

export function useRealtime(onEvent?: (msg: WsMessage) => void) {
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<WsMessage | null>(null);
  const handlerRef = useRef(onEvent);
  handlerRef.current = onEvent;

  useEffect(() => {
    const cleanup = createOpsWebSocket(
      (msg) => {
        setLastEvent(msg);
        handlerRef.current?.(msg);
      },
      (status) => setConnected(status)
    );
    return cleanup;
  }, []);

  return { connected, lastEvent };
}
