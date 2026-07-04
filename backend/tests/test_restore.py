"""
Restore-after-backend-restart tests (Sevens playing state + Bluff finished state).
"""
import asyncio
import json
import os
import subprocess
import time

import pytest
import requests
import websockets

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://cardroom.preview.emergentagent.com").rstrip("/")
WS_URL = BASE_URL.replace("https://", "wss://").replace("http://", "ws://")


async def _recv_until(ws, predicate, timeout=6.0):
    async def _loop():
        while True:
            raw = await ws.recv()
            m = json.loads(raw)
            if predicate(m):
                return m
    return await asyncio.wait_for(_loop(), timeout=timeout)


async def _drain(ws, seconds=0.3):
    try:
        while True:
            await asyncio.wait_for(ws.recv(), timeout=seconds)
    except asyncio.TimeoutError:
        pass


async def _connect(code, pid):
    return await websockets.connect(f"{WS_URL}/api/ws/{code}/{pid}", open_timeout=15, close_timeout=5)


def _restart_backend_and_wait(url_check_seconds=15):
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], capture_output=True, check=False)
    # Poll /api/ for readiness
    deadline = time.time() + url_check_seconds
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE_URL}/api/", timeout=2)
            if r.status_code == 200:
                time.sleep(0.5)
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError("Backend did not come back online after restart")


async def _setup_and_start(game):
    a = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_RA"}).json()
    b = requests.post(f"{BASE_URL}/api/rooms/{a['code']}/join", json={"nickname": "TEST_RB"}).json()
    code = a["code"]
    hid, gid = a["player_id"], b["player_id"]
    wa = await _connect(code, hid)
    wb = await _connect(code, gid)
    await _drain(wa, 0.4); await _drain(wb, 0.4)
    await wa.send(json.dumps({"type": "select_game", "game": game}))
    await wa.send(json.dumps({"type": "start_game"}))
    sa = await _recv_until(wa, lambda m: m.get("type") == "state", timeout=6)
    sb = await _recv_until(wb, lambda m: m.get("type") == "state", timeout=6)
    await _drain(wa, 0.3); await _drain(wb, 0.3)
    return code, hid, gid, wa, wb, sa["state"], sb["state"]


class TestRestoreSevensPlaying:
    def test_hands_survive_restart_and_can_continue(self):
        async def run():
            code, hid, gid, wa, wb, sa, sb = await _setup_and_start("sevens")
            hand_hid_before = sa["hand"]
            hand_gid_before = sb["hand"]
            turn_before = sa["turn"]

            # Close sockets before restart so the server isn't holding stale conns
            try:
                await wa.close()
                await wb.close()
            except Exception:
                pass

            # Restart backend in a thread-friendly way
            await asyncio.get_event_loop().run_in_executor(None, _restart_backend_and_wait)

            # Reconnect
            wa2 = await _connect(code, hid)
            wb2 = await _connect(code, gid)

            room_a = await _recv_until(wa2, lambda m: m.get("type") == "room", timeout=6)
            assert room_a["room"]["status"] == "playing", f"expected playing, got {room_a['room']['status']}"
            assert room_a["room"]["game"] == "sevens"

            state_a = await _recv_until(wa2, lambda m: m.get("type") == "state", timeout=6)
            state_b = await _recv_until(wb2, lambda m: m.get("type") == "state", timeout=6)

            # Hand identity check (order sensitive)
            assert state_a["state"]["hand"] == hand_hid_before, "host hand changed after restore"
            assert state_b["state"]["hand"] == hand_gid_before, "guest hand changed after restore"
            assert state_a["state"]["turn"] == turn_before

            # Now play the mandatory 7H move to prove engine still works post-restore
            active_ws = wa2 if turn_before == hid else wb2
            active_state = state_a["state"] if turn_before == hid else state_b["state"]
            assert {"suit": "H", "rank": 7} in active_state["hand"], "expected 7H in first-player hand"

            await active_ws.send(json.dumps({
                "type": "action",
                "action": {"type": "play", "card": {"suit": "H", "rank": 7}},
            }))
            new_state = await _recv_until(active_ws, lambda m: m.get("type") == "state", timeout=5)
            assert new_state["state"]["layout"]["H"] == [7, 7], "7H did not seed hearts layout post-restore"

            await wa2.close(); await wb2.close()

        asyncio.run(run())


class TestRestoreFinishedState:
    """Drive a Bluff match to game_over, restart backend, reconnect -> should receive
    room status='finished' AND the last game_over payload replayed on connect."""

    def test_finished_state_survives_restart(self):
        async def run():
            code, hid, gid, wa, wb, sa, sb = await _setup_and_start("bluff")
            hands = {hid: sa["hand"], gid: sb["hand"]}
            ws_map = {hid: wa, gid: wb}
            turn = sa["turn"]

            game_over = None
            for _ in range(120):
                active_ws = ws_map[turn]
                other_ws = ws_map[gid if turn == hid else hid]
                active_hand = hands[turn]
                if not active_hand:
                    break

                card = active_hand[0]
                await active_ws.send(json.dumps({
                    "type": "action",
                    "action": {"type": "play", "cards": [card], "rank": card["rank"]},
                }))
                will_be_empty = len(active_hand) == 1
                if will_be_empty:
                    await _recv_until(other_ws, lambda m: m.get("type") == "state", timeout=5)
                    await other_ws.send(json.dumps({"type": "action", "action": {"type": "challenge"}}))
                    go = await _recv_until(active_ws, lambda m: m.get("type") == "game_over", timeout=5)
                    game_over = go
                    break

                msg_active = await _recv_until(active_ws, lambda m: m.get("type") in ("state", "error", "game_over"), timeout=5)
                assert msg_active.get("type") == "state", f"unexpected: {msg_active}"
                st_other = await _recv_until(other_ws, lambda m: m.get("type") == "state", timeout=5)
                await other_ws.send(json.dumps({"type": "action", "action": {"type": "pass"}}))
                st_active_new = await _recv_until(active_ws, lambda m: m.get("type") == "state", timeout=5)
                hands[turn] = st_active_new["state"]["hand"]
                turn = st_active_new["state"]["turn"]
                await _drain(active_ws, 0.1); await _drain(other_ws, 0.1)

            assert game_over is not None, "did not reach game_over"
            winner_id = game_over["winner"]["id"]

            try:
                await wa.close(); await wb.close()
            except Exception:
                pass

            await asyncio.get_event_loop().run_in_executor(None, _restart_backend_and_wait)

            # REST check: room status should be 'finished'
            info = requests.get(f"{BASE_URL}/api/rooms/{code}").json()
            assert info["status"] == "finished", f"expected finished, got {info['status']}"

            # Reconnect and verify game_over payload replayed
            wa2 = await _connect(code, hid)
            room_msg = await _recv_until(wa2, lambda m: m.get("type") == "room", timeout=6)
            assert room_msg["room"]["status"] == "finished"
            go2 = await _recv_until(wa2, lambda m: m.get("type") == "game_over", timeout=6)
            assert go2["winner"]["id"] == winner_id, "replayed winner mismatch"
            assert go2["game"] == "bluff"
            assert isinstance(go2["scores"], list)

            await wa2.close()

        asyncio.run(run())


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-p", "no:xdist"])
