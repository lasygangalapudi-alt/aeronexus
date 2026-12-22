export interface WsMessage {
  event: string;
  data: any;
}

export function createOpsWebSocket(
  onMessage: (msg: WsMessage) => void,
  onStatus: (connected: boolean) => void
): () => void {
  let ws: WebSocket | null = null;
  let closed = false;
  let timer: number | undefined;
  let pingTimer: number | undefined;

  const base =
    import.meta.env.VITE_WS_URL ||
    `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}`;
  const url = `${base.replace(/\/$/, '')}/ws/ops`;

  const connect = () => {
    if (closed) return;
    try {
      ws = new WebSocket(url);
      ws.onopen = () => {
        onStatus(true);
        pingTimer = window.setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
          }
        }, 25000);
      };
      ws.onmessage = (ev) => {
        try {
          const parsed = JSON.parse(ev.data);
          onMessage(parsed);
        } catch {
          // ignore non-JSON
        }
      };
      ws.onclose = () => {
        onStatus(false);
        if (pingTimer) window.clearInterval(pingTimer);
        if (!closed) {
          timer = window.setTimeout(connect, 3000);
        }
      };
      ws.onerror = () => {
        onStatus(false);
      };
    } catch {
      onStatus(false);
      if (!closed) timer = window.setTimeout(connect, 4000);
    }
  };

  connect();

  return () => {
    closed = true;
    if (timer) window.clearTimeout(timer);
    if (pingTimer) window.clearInterval(pingTimer);
    if (ws) ws.close();
  };
}
