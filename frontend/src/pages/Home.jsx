import { useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { motion } from "framer-motion";
import { Spade, BookOpen, Zap, Users } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Home() {
  const { code: urlCode } = useParams();
  const navigate = useNavigate();
  const [nickname, setNickname] = useState(localStorage.getItem("cardz_nick") || "");
  const [joinCode, setJoinCode] = useState(urlCode || "");
  const [busy, setBusy] = useState(false);

  const requireNick = () => {
    const n = nickname.trim();
    if (!n) {
      toast.error("Pick a nickname first");
      return null;
    }
    localStorage.setItem("cardz_nick", n);
    return n;
  };

  const createRoom = async () => {
    const n = requireNick();
    if (!n) return;
    setBusy(true);
    try {
      const { data } = await axios.post(`${API}/rooms`, { nickname: n });
      localStorage.setItem(`cardz_room_${data.code}`, data.player_id);
      navigate(`/room/${data.code}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || "Could not create room");
    } finally {
      setBusy(false);
    }
  };

  const joinRoom = async () => {
    const n = requireNick();
    if (!n) return;
    const code = joinCode.trim().toUpperCase();
    if (code.length < 4) {
      toast.error("Enter a valid room code");
      return;
    }
    setBusy(true);
    try {
      const existing = localStorage.getItem(`cardz_room_${code}`);
      const { data } = await axios.post(`${API}/rooms/${code}/join`, {
        nickname: n,
        player_id: existing || null,
      });
      localStorage.setItem(`cardz_room_${data.code}`, data.player_id);
      navigate(`/room/${data.code}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || "Could not join room");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[100dvh] flex flex-col max-w-lg mx-auto px-6 py-8 relative overflow-hidden">
      <div className="flex items-center justify-between mb-10">
        <div className="flex items-center gap-2">
          <Spade className="w-6 h-6 text-neon" fill="#22C55E" />
          <span className="font-heading font-black text-xl tracking-tighter">
            TABLE<span className="text-neon">STAKES</span>
          </span>
        </div>
        <Link to="/rules" data-testid="rules-page-link" className="neo-label flex items-center gap-1.5 hover:text-neon transition-colors">
          <BookOpen className="w-4 h-4" /> How to play
        </Link>
      </div>

      <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}>
        <h1 className="font-heading text-4xl sm:text-5xl lg:text-6xl font-black tracking-tighter leading-[0.95] mb-3">
          YOUR CREW.<br />
          <span className="text-neon">YOUR TABLE.</span><br />
          <span className="text-pink">NO DOWNLOADS.</span>
        </h1>
        <p className="text-zinc-400 font-medium mb-10">
          Private card rooms for you and your friends. Sevens, Bluff Master &amp; UNO — live, in the browser.
        </p>
      </motion.div>

      <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.12 }} className="space-y-6">
        <div>
          <label className="neo-label block mb-2">Your nickname</label>
          <input
            data-testid="nickname-input"
            className="neo-input"
            placeholder="e.g. CardShark"
            maxLength={20}
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
          />
        </div>

        <button data-testid="create-room-btn" onClick={createRoom} disabled={busy} className="neo-btn w-full py-4 text-lg">
          <Zap className="w-5 h-5" /> Create private room
        </button>

        <div className="flex items-center gap-3">
          <div className="h-0.5 flex-1 bg-zinc-800" />
          <span className="neo-label">or join with a code</span>
          <div className="h-0.5 flex-1 bg-zinc-800" />
        </div>

        <div className="flex gap-3">
          <input
            data-testid="join-code-input"
            className="neo-input uppercase tracking-[0.3em] font-heading text-center"
            placeholder="ROOM CODE"
            maxLength={6}
            value={joinCode}
            onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
            onKeyDown={(e) => e.key === "Enter" && joinRoom()}
          />
          <button data-testid="join-room-btn" onClick={joinRoom} disabled={busy} className="neo-btn-pink shrink-0">
            <Users className="w-5 h-5" /> Join
          </button>
        </div>
      </motion.div>

      <div className="mt-auto pt-10 text-zinc-600 text-xs font-bold uppercase tracking-widest">
        Up to 10 players · invite-only · scores &amp; rematches
      </div>
    </div>
  );
}
