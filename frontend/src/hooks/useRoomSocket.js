import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export function useRoomSocket(code, playerId) {
  const [room, setRoom] = useState(null);
  const [gameState, setGameState] = useState(null);
  const [result, setResult] = useState(null);
  const [kicked, setKicked] = useState(false);
  const [fatal, setFatal] = useState(false);
  const wsRef = useRef(null);
  const stopRef = useRef(false);

  useEffect(() => {
    stopRef.current = false;
    let timer = null;
    const connect = () => {
      const wsUrl = `${BACKEND_URL.replace(/^http/, "ws")}/api/ws/${code}/${playerId}`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data);
        if (msg.type === "room") {
          setRoom(msg.room);
          if (msg.room.status === "lobby") {
            setGameState(null);
            setResult(null);
          }
          if (msg.room.status === "playing") setResult(null);
        } else if (msg.type === "state") {
          setGameState(msg.state);
        } else if (msg.type === "event") {
          toast(msg.message);
        } else if (msg.type === "game_over") {
          setResult(msg);
        } else if (msg.type === "kicked") {
          stopRef.current = true;
          setKicked(true);
        } else if (msg.type === "error") {
          if (msg.fatal) {
            stopRef.current = true;
            setFatal(true);
          } else {
            toast.error(msg.message);
          }
        }
      };

      ws.onclose = () => {
        if (!stopRef.current) {
          timer = setTimeout(connect, 1500);
        }
      };
    };

    connect();
    return () => {
      stopRef.current = true;
      clearTimeout(timer);
      wsRef.current?.close();
    };
    // BACKEND_URL is a module constant and state setters are stable
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, playerId]);

  const send = useCallback((payload) => {
    if (wsRef.current?.readyState === 1) {
      wsRef.current.send(JSON.stringify(payload));
    }
  }, []);

  return { room, gameState, result, kicked, fatal, send };
}
