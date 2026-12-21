import hashlib
import json
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests

FANTAN_MODULE_VERSION = "1.0.32"
GAME_ID = "fan-tan-3"
PT_GAME_ID = "Fan_Tan_Classic"
COMPANY_ID = "20"
API_ROOT = "https://qm7.playmidas552.net/table/api"
LAUNCH_URL = "https://support.qm7.playmidas552.net/api/kingmakerqm/launchGame"
EXPERT_LOBBY_ID = "5f3b488984345c021a9cbf93"
EXPERT_MIN_BET = 150.0
BETTING_SECONDS = 13
_SEAT_CACHE = {}
_SEAT_CACHE_LOCK = threading.Lock()


def close_sessions():
    with _SEAT_CACHE_LOCK:
        seats = list(_SEAT_CACHE.values())
        _SEAT_CACHE.clear()
    for seat in seats:
        if seat.get("socket"):
            seat["socket"].close()


class FanTanError(Exception):
    pass


class FanTanTransportError(FanTanError):
    def __init__(self, message, cause):
        super().__init__(message)
        self.cause = cause


def _ts():
    import testscript as ts
    return ts


def _headers(token="undefined"):
    return {
        "Game-Identifier": GAME_ID,
        "X-Authentication-Token": token or "undefined",
        "X-Client-Id": "null",
        "Origin": "https://cdn.playmidas552.net",
        "Referer": "https://cdn.playmidas552.net/",
        "Accept": "*/*",
        "Content-Type": "application/json;charset=UTF-8",
    }


def proxy_request_not_sent(error):
    if not isinstance(error, requests.exceptions.ProxyError):
        return False
    message = str(error).lower()
    return "unable to connect to proxy" in message and any(marker in message for marker in (
        "tunnel connection failed", "failed to establish a new connection", "connection refused",
    ))


def _game_session(acc, direct=False):
    ts = _ts()
    session = requests.Session()
    session.trust_env = False
    session.verify = False
    if not direct:
        proxy = acc.get("proxy") or {}
        session.proxies = dict(proxy) if isinstance(proxy, dict) else {}
        if not session.proxies and acc.get("session") is not None:
            session.proxies = dict(getattr(acc["session"], "proxies", {}) or {})
    session.headers["User-Agent"] = getattr(ts, "PT_UA", None) or (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    )
    return session


def api(acc, method, path, token, body=None, timeout=12, signature=None, allow_direct=True):
    headers = _headers(token)
    if signature:
        headers["payload-signature"] = signature
    data = None if body is None else json.dumps(body, separators=(",", ":"))
    error = None
    for direct in (False, True):
        if direct and (path == "/bets/batch_create" or not allow_direct):
            break
        session = acc.get("_fantan_direct_session") if direct else acc.get("_fantan_game_session")
        if session is None:
            session = _game_session(acc, direct=direct)
            acc["_fantan_direct_session" if direct else "_fantan_game_session"] = session
        try:
            response = session.request(
                method, API_ROOT + path, headers=headers, data=data, timeout=timeout,
            )
            if response.status_code >= 400:
                message = response.text[:300]
                try:
                    payload = response.json()
                    message = payload.get("message") or payload.get("errors") or message
                except ValueError:
                    pass
                raise FanTanError("HTTP %s: %s" % (response.status_code, message))
            if not response.content:
                return {}
            try:
                return response.json()
            except ValueError as exc:
                raise FanTanError("Non-JSON response from %s" % path) from exc
        except FanTanError:
            raise
        except requests.RequestException as exc:
            error = exc
            if direct:
                break
    raise FanTanTransportError("Fan Tan transport failed: %s" % error, error)


def launch_params(acc):
    ts = _ts()
    token = acc.get("token") or ""
    if not token:
        raise FanTanError("No saved PT token")
    response = ts.post_signed(
        acc.get("session"), "/api/v2/jili/login",
        {"token": token, "third_game_id": PT_GAME_ID, "company_id": COMPANY_ID},
        {"dudd": acc.get("device_id") or "", "suid": acc.get("suid") or "",
         "CaType": "KM", "token": token},
        max_retry=1, timeout=15,
    )
    if response is None:
        raise requests.ConnectionError("PT launch returned no response")
    payload = response.json()
    game_url = payload.get("game_url") or ""
    if payload.get("code") not in (0, "0") or not game_url:
        raise FanTanError("PT launch code=%s msg=%s" % (
            payload.get("code"), payload.get("msg") or payload.get("message") or "",
        ))
    player_token = urllib.parse.parse_qs(urllib.parse.urlsplit(game_url).query).get("token", [""])[0]
    if not player_token:
        raise FanTanError("PT launch has no player token")
    launch = acc["session"].get(
        LAUNCH_URL, params={"playerToken": player_token, "gameId": GAME_ID},
        allow_redirects=False, timeout=15,
    )
    location = launch.headers.get("Location") or launch.headers.get("location") or ""
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query).get("params", [""])[0]
    if launch.status_code != 302 or not params:
        raise FanTanError("King Midas launch HTTP %s, no params" % launch.status_code)
    return params


def open_seat(acc):
    last_error = None
    for attempt in range(3):
        try:
            if attempt:
                _ts().rotate_account_ip(acc, tag="ft%s" % attempt, verify=False)
                acc.pop("_fantan_game_session", None)
                acc.pop("_fantan_direct_session", None)
            params = launch_params(acc)
            data = api(acc, "POST", "/sessions", None, {"params": params}, timeout=15)
            session = data.get("session") or {}
            token = session.get("token") or ""
            player = session.get("player") or {}
            if not token or not player.get("id") or player.get("balance") is None:
                raise FanTanError("Incomplete Fan Tan session")
            lobbies = api(acc, "GET", "/lobbies", token).get("lobbies") or []
            expert = [row for row in lobbies if row.get("id") == EXPERT_LOBBY_ID]
            if len(expert) != 1:
                raise FanTanError("Expert lobby is unavailable")
            lobby = expert[0]
            if (lobby.get("name") != "LOBBY 3" or
                    float(lobby.get("minBet") or 0) != EXPERT_MIN_BET or
                    not lobby.get("joinable")):
                raise FanTanError("Expert lobby validation failed")
            joined = api(acc, "POST", "/lobbies/%s/room_members" % EXPERT_LOBBY_ID, token)
            member = joined.get("roomMember") or {}
            room = member.get("room") or {}
            if not room.get("id") or not str(room.get("name") or "").startswith("LOBBY 3 - "):
                raise FanTanError("Did not join an Expert room")
            if float(room.get("minBet") or 0) != EXPERT_MIN_BET:
                raise FanTanError("Joined room is not Expert")
            limits = room.get("betOptionLimits") or {}
            odd_limit = float(limits.get("ft-odd") or 0)
            even_limit = float(limits.get("ft-even") or 0)
            if odd_limit < EXPERT_MIN_BET or even_limit < EXPERT_MIN_BET:
                raise FanTanError("Expert Odd/Even limits are missing")
            max_stake = min(odd_limit, even_limit)
            acc["fantan_max_stake"] = max_stake
            acc["balance"] = float(player["balance"])
            if acc["balance"] > max_stake + 0.001:
                raise FanTanError("balance %.2f exceeds Expert all-in cap %.0f" % (
                    acc["balance"], max_stake,
                ))
            return {
                "acc": acc, "token": token, "player_id": str(player["id"]),
                "room_id": str(room["id"]), "room_name": room["name"],
                "balance": float(player["balance"]), "socket": None,
            }
        except (requests.RequestException, FanTanError) as exc:
            last_error = exc
            if isinstance(exc, FanTanError) and "transport failed" not in str(exc):
                break
    raise FanTanError(str(last_error or "Fan Tan open failed"))


def epoch(value):
    if not value:
        return 0.0
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


class SeatSocket:
    def __init__(self, seat, proxy):
        self.seat = seat
        self.proxy = proxy
        self.condition = threading.Condition()
        self.stop = threading.Event()
        self.player_ready = False
        self.room_ready = False
        self.last_message = 0.0
        self.next_ping = 0.0
        self.ping_interval = 25.0
        self.round_id = ""
        self.state = ""
        self.close_at = 0.0
        self.skew = 0.0
        self.result = None
        self.balance = seat["balance"]
        self.balance_at = 0.0
        self.confirmed_batches = set()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _handle(self, message):
        ts = _ts()
        if message.startswith("0{"):
            handshake = json.loads(message[1:])
            self.ping_interval = float(handshake["pingInterval"]) / 1000.0
            self.next_ping = time.monotonic() + self.ping_interval
            self.seat["ws"].send("40/player,")
            self.seat["ws"].send("40/room,")
            return
        if message == "2":
            self.seat["ws"].send("3")
            return
        if message == "3":
            return
        if message.startswith("40/player"):
            self.seat["ws"].send("42/player," + json.dumps(
                ["subscribe", {"playerId": self.seat["player_id"]}], separators=(",", ":"),
            ))
            self.player_ready = True
            return
        if message.startswith("40/room"):
            self.seat["ws"].send("42/room," + json.dumps(
                ["subscribe", {"roomId": self.seat["room_id"]}], separators=(",", ":"),
            ))
            self.room_ready = True
            return
        if not message.startswith("42/"):
            return
        event, data = json.loads(message[message.index("["):])
        if not isinstance(data, dict) or data.get("channelId") not in (
                self.seat["room_id"], self.seat["player_id"]):
            return
        if event == "balanceUpdated":
            balance = (data.get("player") or {}).get("balance")
            if balance is not None:
                with self.condition:
                    self.balance = float(balance)
                    self.balance_at = time.time()
                    self.condition.notify_all()
        elif event == "playerBet":
            bet = data.get("bet") or {}
            if bet.get("playerId") == self.seat["player_id"] and bet.get("betBatchId"):
                self.confirmed_batches.add(str(bet["betBatchId"]))
        elif event in ("roundStartBet", "roundCloseBet"):
            rnd = data.get("round") or {}
            if rnd.get("room", {}).get("id") != self.seat["room_id"]:
                return
            rid = str(rnd.get("id") or "")
            if not rid:
                return
            server_now = epoch(rnd.get("currentTime"))
            with self.condition:
                self.round_id = rid
                self.state = rnd.get("state") or ""
                self.close_at = epoch(rnd.get("closeBetAt"))
                self.skew = server_now - time.time() if server_now else 0.0
                if event == "roundCloseBet" and rnd.get("betOptionsResult"):
                    self.result = rnd
                self.condition.notify_all()

    def _run(self):
        while not self.stop.is_set():
            try:
                raw = self.proxy.get("https") or self.proxy.get("http") if self.proxy else None
                self.seat["ws"] = _ts()._ct_ws_open(raw)
                self.next_ping = 0.0
                while not self.stop.is_set():
                    message = self.seat["ws"].recv()
                    if message:
                        self.last_message = time.time()
                        self._handle(message)
                    if self.next_ping and time.monotonic() >= self.next_ping:
                        self.seat["ws"].send("2")
                        self.next_ping = time.monotonic() + self.ping_interval
            except Exception:
                if self.stop.is_set():
                    break
                self.player_ready = False
                self.room_ready = False
                time.sleep(0.3)

    def live(self):
        return (self.player_ready and self.room_ready and self.last_message and
                time.time() - self.last_message < 35)

    def wait_ready(self, timeout=8):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.live():
                return True
            time.sleep(0.05)
        return self.live()

    def wait_open(self, used_rounds, timeout=40):
        deadline = time.monotonic() + timeout
        with self.condition:
            while time.monotonic() < deadline and not self.stop.is_set():
                if self.state == "betting" and self.round_id and self.round_id not in used_rounds:
                    return self.round_id
                self.condition.wait(0.15)
        return ""

    def seconds_left(self):
        with self.condition:
            if self.state != "betting" or not self.close_at:
                return 0.0
            return self.close_at - (time.time() + self.skew)

    def wait_result(self, rid, timeout=25):
        deadline = time.monotonic() + timeout
        with self.condition:
            while time.monotonic() < deadline:
                if self.round_id == rid and self.result:
                    return self.result
                self.condition.wait(0.15)
        return None

    def close(self):
        self.stop.set()
        try:
            self.seat["ws"].sock.close()
        except Exception:
            pass


def bet_payload(side, amount):
    bets = [{"betOption": side, "stakes": [amount]}]
    return {"bets": bets}, json.dumps(bets, separators=(",", ":"))


def bet_signature(token, compact_bets):
    return hashlib.md5((token + compact_bets).encode("utf-8")).hexdigest()


def place_bet(seat, side, amount):
    body, compact = bet_payload(side, amount)
    signature = bet_signature(seat["token"], compact)
    acc = seat["acc"]
    for attempt in range(3):
        try:
            response = api(acc, "POST", "/bets/batch_create", seat["token"],
                           body, timeout=5, signature=signature)
            break
        except FanTanTransportError as exc:
            if attempt == 2 or not proxy_request_not_sent(exc.cause):
                raise
            print("  %s Fan Tan bet proxy offline before send; fresh route %s/3" % (
                acc["phone"], attempt + 2,
            ), flush=True)
            _ts().rotate_account_ip(acc, tag="ftbet%s" % (attempt + 1), verify=False)
            acc.pop("_fantan_game_session", None)
            acc.pop("_fantan_direct_session", None)
    bet_id = str((response.get("bet") or {}).get("id") or "")
    batch_id = str((response.get("betBatch") or {}).get("id") or "")
    if not bet_id or not batch_id or bet_id != batch_id:
        raise FanTanError("Bet response has no matching bet/batch IDs")
    return batch_id


def preflight_seat(seat):
    acc = seat["acc"]
    amount = int(float(acc.get("balance") or 0))
    cap = float(acc.get("fantan_max_stake") or 0)
    if amount < EXPERT_MIN_BET or amount > cap:
        return "invalid all-in amount %s (Expert %s-%s)" % (amount, int(EXPERT_MIN_BET), int(cap))
    for attempt in range(3):
        try:
            api(acc, "GET", "/lobbies", seat["token"], timeout=5, allow_direct=False)
            return ""
        except FanTanTransportError as exc:
            if attempt == 2 or not proxy_request_not_sent(exc.cause):
                return str(exc)
            _ts().rotate_account_ip(acc, tag="ftpreflight%s" % (attempt + 1), verify=False)
            acc.pop("_fantan_game_session", None)
            acc.pop("_fantan_direct_session", None)
        except FanTanError as exc:
            return str(exc)
    return "preflight failed"


def cancel_all_bets(seat):
    try:
        response = api(seat["acc"], "DELETE", "/bets/cancel", seat["token"], timeout=5)
    except FanTanError as exc:
        if "is_not_betted" in str(exc):
            return set()
        raise
    batches = response.get("betBatches")
    if not isinstance(batches, list):
        raise FanTanError("Cancel response has no betBatches list")
    return {str(row.get("id")) for row in batches if isinstance(row, dict) and row.get("id")}


def rollback_pairs(paired, results, accepted_ids):
    print("  Fan Tan pair failure: cancelling every partner bet", flush=True)
    def cancel(item):
        seat, _side = item
        phone = seat["acc"]["phone"]
        try:
            cancelled = cancel_all_bets(seat)
            expected = accepted_ids.get(phone)
            if expected and expected not in cancelled:
                return phone, "accepted bet %s was not cancel-confirmed" % expected
            return phone, ""
        except Exception as exc:
            return phone, str(exc)
    with ThreadPoolExecutor(max_workers=len(paired)) as pool:
        cancelled = list(pool.map(cancel, paired))
    failures = ["%s: %s" % (phone, error) for phone, error in cancelled if error]
    if failures:
        return ["Settlement not confirmed: pair rollback failed: " + "; ".join(failures)]
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        waiting = []
        for seat, _side in paired:
            if abs(seat["socket"].balance - seat["balance"]) > 0.02:
                waiting.append(seat)
        if not waiting:
            for seat, _side in paired:
                phone = seat["acc"]["phone"]
                results[phone] = False
                seat["acc"]["balance"] = seat["balance"]
            return ["Pair cancelled and refunded: no unmatched bets"]
        for seat in waiting:
            try:
                api(seat["acc"], "POST", "/players/sync_balance", seat["token"], timeout=5)
            except FanTanError:
                pass
        time.sleep(0.5)
    return ["Settlement not confirmed: refunds missing for " + ", ".join(
        seat["acc"]["phone"] for seat, _side in paired
        if abs(seat["socket"].balance - seat["balance"]) > 0.02
    )]


def seat_for(acc):
    phone = acc["phone"]
    with _SEAT_CACHE_LOCK:
        cached = _SEAT_CACHE.get(phone)
    if cached is not None and cached["acc"] is acc:
        cached["balance"] = float(acc.get("balance") or 0)
        return cached
    seat = open_seat(acc)
    seat["socket"] = SeatSocket(seat, {})
    with _SEAT_CACHE_LOCK:
        _SEAT_CACHE[phone] = seat
    return seat


def _paired_seats(seats, groups):
    by_phone = {seat["acc"]["phone"]: seat for seat in seats}
    output = []
    for group in groups:
        candidates = [by_phone[a["phone"]] for a in group if a["phone"] in by_phone]
        if len(candidates) != len(group) or len(candidates) < 2:
            return []
        if len({s["room_id"] for s in candidates}) != 1:
            return []
        sides = _ts()._bac_group_sides(group) or {}
        odd = sorted([s for s in candidates if sides.get(s["acc"]["phone"]) == "0"],
                     key=lambda s: s["acc"]["phone"])
        even = sorted([s for s in candidates if sides.get(s["acc"]["phone"]) == "1"],
                      key=lambda s: s["acc"]["phone"])
        n = min(len(odd), len(even))
        output.extend((s, "ft-odd") for s in odd[:n])
        output.extend((s, "ft-even") for s in even[:n])
    return output


def wait_shared_open(paired, used_rounds, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for seat, _side in paired:
            socket = seat["socket"]
            with socket.condition:
                rid = socket.round_id
                state = socket.state
            if socket.live() and state == "betting" and rid and rid not in used_rounds:
                return socket, rid
        time.sleep(0.05)
    return None, ""


def wait_shared_result(paired, rid, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for seat, _side in paired:
            socket = seat["socket"]
            with socket.condition:
                if socket.round_id == rid and socket.result:
                    return socket.result
        time.sleep(0.05)
    return None


def payload_balance(payload):
    if not isinstance(payload, dict):
        return None
    session = payload.get("session") or {}
    data = payload.get("data") or {}
    blocks = (
        payload.get("player"), session.get("player"), data.get("player"),
        payload, session, data,
    )
    for block in blocks:
        if isinstance(block, dict) and block.get("balance") is not None:
            try:
                return float(block["balance"])
            except (TypeError, ValueError):
                pass
    return None


def refresh_seat_balance(seat):
    acc = seat["acc"]
    balance = None
    sync_error = ""
    try:
        response = api(acc, "POST", "/players/sync_balance", seat["token"], timeout=5)
        balance = payload_balance(response)
    except FanTanError as exc:
        sync_error = str(exc)
    if balance is None:
        try:
            balance, kind, detail = _ts()._balance_via_token(
                acc.get("session"), acc.get("token"), acc.get("suid"), acc.get("device_id"),
                timeout=5, max_retry=1,
            )
            if balance is None:
                print("  %s Fan Tan PT balance refresh failed: %s %s" % (
                    acc["phone"], kind, detail,
                ), flush=True)
        except Exception as exc:
            print("  %s Fan Tan PT balance refresh error: %s" % (
                acc["phone"], exc,
            ), flush=True)
    if balance is None:
        if sync_error:
            print("  %s Fan Tan sync_balance failed: %s" % (
                acc["phone"], sync_error,
            ), flush=True)
        return None
    socket = seat["socket"]
    with socket.condition:
        socket.balance = balance
        socket.balance_at = time.time()
        socket.condition.notify_all()
    return balance


def _settle(paired, results, rid):
    outcome = wait_shared_result(paired, rid)
    if not outcome:
        return ["Settlement not confirmed: no roundCloseBet result for " + rid], ""
    multipliers = outcome.get("betOptionsResult") or {}
    if multipliers.get("ft-odd") is None or multipliers.get("ft-even") is None:
        return ["Settlement not confirmed: incomplete Fan Tan result for " + rid], ""
    result_name = "odd" if float(multipliers["ft-odd"]) >= 0 else "even"
    stakes = {}
    for seat, _side in paired:
        phone = seat["acc"]["phone"]
        if results.get(phone):
            before = seat["balance"]
            stakes[phone] = (before, int(float(seat["acc"].get("balance") or before)))

    def confirmed(seat, side):
        phone = seat["acc"]["phone"]
        if phone not in stakes:
            return True
        before, amount = stakes[phone]
        balance = seat["socket"].balance
        if float(multipliers[side]) < 0:
            return abs(balance - (before - amount)) <= 0.02
        return balance > before + 0.02

    deadline = time.monotonic() + 32
    while time.monotonic() < deadline:
        missing = []
        for seat, side in paired:
            if seat["acc"]["phone"] not in stakes:
                continue
            if confirmed(seat, side):
                seat["acc"]["balance"] = seat["socket"].balance
            else:
                missing.append(seat)
        if not missing:
            return [], result_name
        for seat in missing:
            refresh_seat_balance(seat)
        time.sleep(1.5)
    return ["Settlement not confirmed: " + ", ".join(
        seat["acc"]["phone"] for seat, side in paired
        if not confirmed(seat, side)
    )], result_name


def play_groups(groups, workers=8):
    ts = _ts()
    accounts = list(dict.fromkeys(a["phone"] for group in groups for a in group))
    account_map = {a["phone"]: a for group in groups for a in group}
    seats = []
    errors = []
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(accounts)))) as pool:
        futures = {pool.submit(seat_for, account_map[phone]): phone for phone in accounts}
        for future in as_completed(futures):
            phone = futures[future]
            try:
                seat = future.result()
                seats.append(seat)
                print("  %s Fan Tan Expert %s bal=%.2f" % (
                    phone, seat["room_name"], seat["balance"],
                ), flush=True)
            except Exception as exc:
                errors.append("%s: %s" % (phone, exc))
                print("  %s Fan Tan connect: %s" % (phone, exc), flush=True)
    if not seats:
        return {phone: False for phone in accounts}, "", errors
    if errors:
        return {phone: False for phone in accounts}, "", errors + [
            "No bets sent; at least one account failed to open"
        ]
    try:
        paired = _paired_seats(seats, groups)
        if not paired:
            return {phone: False for phone in accounts}, "", errors + ["No complete Expert pair"]
        results = {phone: False for phone in accounts}
        with ThreadPoolExecutor(max_workers=len(paired)) as pool:
            preflight = list(pool.map(preflight_seat, [seat for seat, _side in paired]))
        preflight_errors = ["%s: %s" % (seat["acc"]["phone"], error)
                            for (seat, _side), error in zip(paired, preflight) if error]
        if preflight_errors:
            return results, "", errors + ["No bets sent; pair preflight failed: " + "; ".join(preflight_errors)]
        watcher, rid = wait_shared_open(paired, set(), timeout=40)
        if not rid:
            return results, "", errors + ["No fresh Expert betting round"]
        left = watcher.seconds_left()
        if left < 6:
            watcher, rid = wait_shared_open(paired, {rid}, timeout=40)
            if not rid:
                return results, "", errors + ["Expert round closed before betting"]
            left = watcher.seconds_left()
        print("  Fan Tan Expert %s | round %s | %.1fs left" % (
            watcher.seat["room_name"], rid, left,
        ), flush=True)
        barrier = threading.Barrier(len(paired))
        def fire(item):
            seat, side = item
            phone = seat["acc"]["phone"]
            amount = int(float(seat["acc"].get("balance") or 0))
            if amount < EXPERT_MIN_BET:
                return phone, False, "below Expert minimum"
            try:
                barrier.wait(timeout=3)
                batch_id = place_bet(seat, side, amount)
                return phone, True, batch_id
            except Exception as exc:
                try:
                    barrier.abort()
                except Exception:
                    pass
                return phone, False, str(exc)
        with ThreadPoolExecutor(max_workers=len(paired)) as pool:
            fired = list(pool.map(fire, paired))
        for phone, ok, message in fired:
            results[phone] = ok
            print("  %s Fan Tan %s: %s" % (
                phone, "accepted" if ok else "not accepted", message,
            ), flush=True)
        accepted_ids = {phone: message for phone, ok, message in fired if ok}
        if len(accepted_ids) != len(fired):
            rollback_errors = rollback_pairs(paired, results, accepted_ids)
            return results, "", errors + rollback_errors
        accepted_seats = [seat for seat, _side in paired if results[seat["acc"]["phone"]]]
        for seat in accepted_seats:
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                if seat["socket"].balance < seat["balance"]:
                    break
                time.sleep(0.05)
        pending, result_name = _settle(paired, results, rid)
        unresolved = pending
        print("  Fan Tan result: %s" % (result_name or "unavailable"), flush=True)
        return results, result_name, errors + unresolved
    finally:
        for seat in seats:
            seat["balance"] = float(seat["acc"].get("balance") or 0)
