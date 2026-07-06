"""
Tests for iteration_4 deliverables:
  1. Last-man-standing behavior (Sevens/Bluff/UNO): first to empty hand is marked
     finished; game continues until only <=1 active player left. finished[0] wins.
  2. Mid-game host kick: room.engine.eliminate + roster update + turn skip + finalize
     when only 1 active left.
"""
import asyncio
import json
import os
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
    msgs = []
    try:
        while True:
            raw = await asyncio.wait_for(ws.recv(), timeout=seconds)
            msgs.append(json.loads(raw))
    except asyncio.TimeoutError:
        pass
    return msgs


async def _connect(code, pid):
    return await websockets.connect(f"{WS_URL}/api/ws/{code}/{pid}", open_timeout=10, close_timeout=5)


async def _setup_three_players(game=None):
    a = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_H"}).json()
    b = requests.post(f"{BASE_URL}/api/rooms/{a['code']}/join", json={"nickname": "TEST_G1"}).json()
    c = requests.post(f"{BASE_URL}/api/rooms/{a['code']}/join", json={"nickname": "TEST_G2"}).json()
    code = a["code"]
    wa = await _connect(code, a["player_id"])
    wb = await _connect(code, b["player_id"])
    wc = await _connect(code, c["player_id"])
    await _drain(wa, 0.5); await _drain(wb, 0.5); await _drain(wc, 0.5)
    ids = (a["player_id"], b["player_id"], c["player_id"])
    if game:
        await wa.send(json.dumps({"type": "select_game", "game": game}))
        await wa.send(json.dumps({"type": "start_game"}))
        # wait for state for each
        sa = await _recv_until(wa, lambda m: m.get("type") == "state", timeout=6)
        sb = await _recv_until(wb, lambda m: m.get("type") == "state", timeout=6)
        sc = await _recv_until(wc, lambda m: m.get("type") == "state", timeout=6)
        await _drain(wa, 0.2); await _drain(wb, 0.2); await _drain(wc, 0.2)
        return code, ids, (wa, wb, wc), (sa["state"], sb["state"], sc["state"])
    return code, ids, (wa, wb, wc), None


# --------------------------- MID-GAME KICK (3 players -> continues) ---------------------------

class TestMidGameKick:
    def test_kick_midgame_continues_when_two_remain(self):
        """Host starts Sevens with 3 players, kicks player 3 mid-game.
        Game should continue with 2 players, roster should update, kicked player
        gets 'kicked' message."""
        async def run():
            code, (hid, gid1, gid2), (wa, wb, wc), _ = await _setup_three_players("sevens")

            # Host kicks gid2
            await wa.send(json.dumps({"type": "kick", "player_id": gid2}))

            # Kicked player should receive kicked msg
            kicked = await _recv_until(wc, lambda m: m.get("type") == "kicked", timeout=5)
            assert kicked["type"] == "kicked"

            # Remaining clients: expect an event about removal + updated room
            room_upd = await _recv_until(wa, lambda m: m.get("type") == "room", timeout=5)
            player_ids = [p["id"] for p in room_upd["room"]["players"]]
            assert gid2 not in player_ids, "kicked player should be removed from roster"
            assert set(player_ids) == {hid, gid1}
            assert room_upd["room"]["status"] == "playing"

            # Should still be playable — get a state on host side
            st = await _recv_until(wa, lambda m: m.get("type") == "state", timeout=5)
            # engine view should have exactly 2 players remaining OR 3 with gid2 eliminated.
            engine_players = st["state"]["players"]
            gid2_row = next((p for p in engine_players if p["id"] == gid2), None)
            if gid2_row is not None:
                assert gid2_row["eliminated"] is True

            await wa.close()
            try: await wb.close()
            except Exception: pass
            try: await wc.close()
            except Exception: pass
        asyncio.run(run())

    def test_kick_midgame_finalizes_when_one_remains(self):
        """2-player game — host kicks the other player → game_over with host as winner."""
        async def run():
            a = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_H2"}).json()
            b = requests.post(f"{BASE_URL}/api/rooms/{a['code']}/join", json={"nickname": "TEST_G2"}).json()
            code, hid, gid = a["code"], a["player_id"], b["player_id"]
            wa = await _connect(code, hid)
            wb = await _connect(code, gid)
            await _drain(wa, 0.4); await _drain(wb, 0.4)

            await wa.send(json.dumps({"type": "select_game", "game": "sevens"}))
            await wa.send(json.dumps({"type": "start_game"}))
            await _recv_until(wa, lambda m: m.get("type") == "state", timeout=6)
            await _recv_until(wb, lambda m: m.get("type") == "state", timeout=6)
            await _drain(wa, 0.2); await _drain(wb, 0.2)

            # Kick guest
            await wa.send(json.dumps({"type": "kick", "player_id": gid}))
            go = await _recv_until(wa, lambda m: m.get("type") == "game_over", timeout=6)
            assert go["winner"]["id"] == hid, "host should be sole winner after kicking the only opponent"
            assert go["game"] == "sevens"

            try: await wa.close()
            except Exception: pass
            try: await wb.close()
            except Exception: pass
        asyncio.run(run())

    def test_non_host_cannot_kick_midgame(self):
        """Guest attempts kick → error."""
        async def run():
            code, (hid, gid1, gid2), (wa, wb, wc), _ = await _setup_three_players("sevens")
            await wb.send(json.dumps({"type": "kick", "player_id": gid2}))
            err = await _recv_until(wb, lambda m: m.get("type") == "error", timeout=5)
            assert "host" in err["message"].lower()
            await wa.close(); await wb.close(); await wc.close()
        asyncio.run(run())


# --------------------------- ENGINE UNIT TESTS FOR ELIMINATION / LAST-MAN-STANDING ---------------------------
# Use engines directly for deterministic behavior (WS-driven full 3-player play would be too random)

class TestEngineElimination:
    """Test the engine .eliminate() and view() finished/eliminated/rank flags directly."""

    def test_sevens_eliminate_marks_and_skips_turn(self):
        from game_engines.sevens import SevensGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = SevensGame(players)
        # eliminate the player whose turn is up
        cur = g.players[g.turn]
        others = [p for p in g.players if p != cur]
        events = g.eliminate(cur)
        assert any("removed" in e for e in events)
        # eliminated should show in view
        v = g.view(others[0])
        p_row = next(p for p in v["players"] if p["id"] == cur)
        assert p_row["eliminated"] is True
        assert v["turn"] != cur
        assert g.winner is None  # 2 still active

    def test_sevens_eliminate_to_one_triggers_game_over(self):
        from game_engines.sevens import SevensGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}]
        g = SevensGame(players)
        g.eliminate("p2")
        assert g.winner == "p1"

    def test_bluff_eliminate_last_claimer_clears_pile(self):
        from game_engines.bluff import BluffGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = BluffGame(players)
        # Fake a pile with p2 as last claimer
        g.pile = [{"pid": "p2", "rank": 5, "cards": [{"suit": "H", "rank": 5}]}]
        g.current_rank = 5
        g.eliminate("p2")
        assert g.pile == []
        assert g.current_rank is None
        v = g.view("p1")
        p2_row = next(p for p in v["players"] if p["id"] == "p2")
        assert p2_row["eliminated"] is True

    def test_uno_eliminate_skips_turn(self):
        from game_engines.uno import UnoGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = UnoGame(players)
        cur = g.players[g.turn]
        g.eliminate(cur)
        assert g.players[g.turn] != cur
        assert g.winner is None

    def test_uno_finished_player_gets_rank_and_game_continues(self):
        """Simulate a player emptying hand — they become finished with rank=1; game continues."""
        from game_engines.uno import UnoGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = UnoGame(players)
        # Force p1's turn and give them a single trivially playable card
        g.turn = 0
        top = g.discard[-1]
        # match by color
        matching = {"color": top["color"], "value": top["value"]}
        g.hands["p1"] = [matching]
        events = g.act("p1", {"type": "play", "card": matching})
        assert "p1" in g.finished
        v = g.view("p2")
        p1_row = next(p for p in v["players"] if p["id"] == "p1")
        assert p1_row["finished"] is True
        assert p1_row["rank"] == 1
        assert g.winner is None  # 2 still active

    def test_sevens_last_man_standing_finished_first_wins(self):
        """Manually finish p1, then eliminate p2 → p1 (finished first) is the winner."""
        from game_engines.sevens import SevensGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = SevensGame(players)
        # Simulate p1 finished
        g.finished.append("p1")
        g.hands["p1"] = []
        # Now eliminate p3 — active count becomes 1 (only p2)
        g.eliminate("p3")
        assert g.winner == "p1", "first-finisher should win in last-man-standing"

    def test_bluff_second_finisher_triggers_game_over(self):
        """When 2 of 3 are finished, game ends with finished[0] as winner."""
        from game_engines.bluff import BluffGame
        players = [{"id": "p1", "nickname": "A"}, {"id": "p2", "nickname": "B"}, {"id": "p3", "nickname": "C"}]
        g = BluffGame(players)
        g.finished.append("p1")
        g.hands["p1"] = []
        events = []
        g._finish("p2", events)
        # After _finish, game_over check
        g._check_game_over(events)
        assert g.winner == "p1"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
