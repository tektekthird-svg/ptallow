import asyncio
import json
import os
import random
import subprocess
import sys
import time
import urllib.parse
from urllib.parse import urlsplit

TABLE_ID = "NoCommBac0000001"
EVO_MODULE_VERSION = "1.0.21"
COMPANY_ID = "3"
GAME_URL_PATH = "/api/v2/jili/login"
BET_SENDER_NEEDLE = "constructor(t){this.props=t,this.bet=this.bet.bind(this)"
BET_SENDER_REPLACEMENT = (
    "constructor(t){window.__evoBetSender=this;this.props=t,this.bet=this.bet.bind(this)"
)
_runtime_ready = False


def ensure_evo_runtime():
    global _runtime_ready
    if _runtime_ready:
        return
    try:
        import playwright  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"], timeout=240)
    chrome_paths = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    if not any(os.path.isfile(path) for path in chrome_paths):
        subprocess.check_call(
            [sys.executable, "-m", "playwright", "install", "chrome"],
            timeout=600,
        )
    _runtime_ready = True


class EvoError(Exception):
    pass


def instrument_baccarat_bundle(source):
    if source.count(BET_SENDER_NEEDLE) != 1:
        raise EvoError("EVO baccarat bundle changed; native bet sender was not found.")
    return source.replace(BET_SENDER_NEEDLE, BET_SENDER_REPLACEMENT, 1)


def launch_game_url(acc):
    import testscript as ts

    token = acc.get("token") or ""
    if not token:
        raise EvoError("No saved PT token.")
    response = ts.post_signed(
        acc.get("session"),
        GAME_URL_PATH,
        {"token": token, "third_game_id": TABLE_ID, "company_id": COMPANY_ID},
        {
            "dudd": acc.get("device_id") or "",
            "suid": acc.get("suid") or "",
            "CaType": "Evolution",
            "token": token,
        },
        max_retry=2,
        timeout=30,
    )
    try:
        payload = response.json() if response is not None else {}
    except ValueError as exc:
        raise EvoError("EVO launch returned non-JSON data.") from exc
    if not isinstance(payload, dict) or payload.get("code") not in (0, "0", 200, "200"):
        raise EvoError("EVO launch failed: code=%s msg=%s" % (
            payload.get("code"), payload.get("msg") or payload.get("message") or "",
        ))
    game_url = payload.get("game_url") or ""
    if not game_url:
        raise EvoError("EVO launch returned no game_url.")
    return game_url


def browser_proxy(acc):
    raw = ""
    proxy = acc.get("proxy")
    if isinstance(proxy, dict):
        raw = proxy.get("https") or proxy.get("http") or ""
    elif isinstance(proxy, str):
        raw = proxy
    if not raw and acc.get("session") is not None:
        proxies = getattr(acc["session"], "proxies", {}) or {}
        raw = proxies.get("https") or proxies.get("http") or ""
    if not raw:
        return None
    parsed = urlsplit(raw)
    if not parsed.hostname:
        return None
    result = {
        "server": "%s://%s:%s" % (parsed.scheme or "http", parsed.hostname, parsed.port or 80),
    }
    if parsed.username:
        result["username"] = urllib.parse.unquote(parsed.username)
        result["password"] = urllib.parse.unquote(parsed.password or "")
    return result


def entry_rejection(body):
    lowered = str(body or "").lower()
    if "access denied" in lowered or "don't have permission" in lowered:
        return "EVO entry access denied on this proxy route."
    if "authentication failed" in lowered or "session may be expired" in lowered:
        return "EVO entry session was rejected."
    return ""


def normalize_winner(value):
    text = str(value or "").strip().lower()
    if text in ("player", "playerwin", "playerwins", "p", "blue"):
        return "player"
    if text in ("banker", "bankerwin", "bankerwins", "b", "red"):
        return "banker"
    if text in ("tie", "tied", "draw", "t"):
        return "tie"
    return ""


def find_winner(value):
    if isinstance(value, dict):
        for key in ("winner", "result", "winningBetSpot"):
            winner = normalize_winner(value.get(key))
            if winner:
                return winner
        for key in ("result", "gameData", "gameResult", "currentGame"):
            if key in value:
                winner = find_winner(value[key])
                if winner:
                    return winner
    return ""


class EvoSeat:
    def __init__(self, acc, side, amount, group_index=0):
        self.acc = acc
        self.phone = acc["phone"]
        self.side = side
        self.amount = int(amount)
        self.group_index = int(group_index)
        self.context = None
        self.page = None
        self.game_frame = None
        self.phase = ""
        self.game_id = ""
        self.round_timestamp = 0
        self.time_remaining = 0.0
        self.accepted = False
        self.accepted_once = False
        self.placed = False
        self.placed_once = False
        self.rejected = ""
        self.resolved = False
        self.winner = ""
        self.error = ""
        self.last_messages = []

    async def open(self, browser):
        import testscript as ts

        last_error = None
        for attempt in range(3):
            if attempt:
                base_proxy = self.acc.get("proxy") or ts.get_proxy()
                label = "evo%s%s%s" % (
                    ts.phone_key(self.phone)[-6:], attempt, random.randint(1000, 9999)
                )
                self.acc["proxy"] = ts.sticky_proxy(base_proxy, label)
            try:
                await self._open_once(browser)
                return
            except Exception as exc:
                last_error = exc
                await self.close()
        raise EvoError("EVO seat connection failed after 3 proxy routes: %s" % last_error)

    async def _open_once(self, browser):
        import testscript as ts

        self.error = ""
        game_url = await asyncio.to_thread(launch_game_url, self.acc)
        self.context = await browser.new_context(
            ignore_https_errors=True,
            proxy=browser_proxy(self.acc),
            user_agent=getattr(ts, "PT_UA", None) or (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
            ),
        )
        await self.context.add_init_script("""
            window.__evoMessages = [];
            window.__evoDrainErrors = [];
            const evoSetAttribute = Element.prototype.setAttribute;
            Element.prototype.setAttribute = function(name, value) {
                if (this.tagName === 'SCRIPT' && String(name).toLowerCase() === 'integrity') return;
                return evoSetAttribute.call(this, name, value);
            };
            const evoIntegrity = Object.getOwnPropertyDescriptor(HTMLScriptElement.prototype, 'integrity');
            if (evoIntegrity && evoIntegrity.set) {
                Object.defineProperty(HTMLScriptElement.prototype, 'integrity', {
                    configurable: true,
                    get: function() { return ''; },
                    set: function(value) { return; }
                });
            }
        """)
        await self.context.route("**/baccarat.regular.*.js", self._instrument_route)
        self.page = await self.context.new_page()
        await self.page.goto(game_url, wait_until="domcontentloaded", timeout=90000)
        deadline = time.monotonic() + 90
        state_poll = 0
        while time.monotonic() < deadline:
            state_poll += 1
            if self.error:
                raise EvoError(self.error)
            if state_poll == 1 or state_poll % 8 == 0:
                try:
                    body = await self.page.locator("body").inner_text(timeout=2000)
                    rejection = entry_rejection(body)
                    if rejection:
                        raise EvoError(rejection)
                except EvoError:
                    raise
                except Exception:
                    pass
            for frame in self.page.frames:
                try:
                    if await frame.evaluate("!!window.__evoBetSender"):
                        self.game_frame = frame
                        break
                except Exception:
                    continue
            if self.game_frame is not None:
                break
            if self.page.is_closed():
                raise EvoError("EVO page closed before the bet sender was ready.")
            await asyncio.sleep(0.25)
        else:
            body = await self.page.locator("body").inner_text()
            raise EvoError("EVO native bet sender timeout. Page state: %s" % body[:300])
        if self.error:
            raise EvoError(self.error)
        await self.game_frame.evaluate("""
            () => {
                const sender = window.__evoBetSender;
                sender.props.transport.addHandler(message => {
                    try { window.__evoMessages.push(JSON.parse(JSON.stringify(message))); }
                    catch (error) { window.__evoDrainErrors.push(String(error)); }
                });
            }
        """)
        await self.drain()

    async def _instrument_route(self, route):
        try:
            response = await route.fetch()
            source = await response.text()
            body = instrument_baccarat_bundle(source)
            await route.fulfill(response=response, body=body)
        except EvoError as exc:
            self.error = str(exc)
            await route.continue_()
        except Exception:
            await route.continue_()

    async def drain(self):
        if self.game_frame is None:
            return []
        messages = await self.game_frame.evaluate("""
            () => {
                const rows = window.__evoMessages || [];
                window.__evoMessages = [];
                return rows;
            }
        """)
        for message in messages:
            self.process_message(message)
        if messages:
            self.last_messages.extend(messages)
            self.last_messages = self.last_messages[-80:]
        return messages

    def update_round(self, payload, server_timestamp=0):
        if not isinstance(payload, dict) or not any(
            key in payload for key in ("gameId", "game_id", "betting", "phase", "dealing", "gameData", "result")
        ):
            return
        self.game_id = str(payload.get("gameId") or payload.get("game_id") or self.game_id or "")
        try:
            self.round_timestamp = int(server_timestamp or 0)
        except (TypeError, ValueError):
            self.round_timestamp = 0
        betting = str(payload.get("betting") or payload.get("phase") or "")
        if betting:
            self.phase = betting
        if betting.lower() == "betsopen":
            try:
                self.time_remaining = float(payload.get("timeRemaining") or 0)
            except (TypeError, ValueError):
                self.time_remaining = 0.0
        else:
            self.time_remaining = 0.0
        dealing = str(payload.get("dealing") or "")
        if dealing.lower() in ("finished", "cancelled"):
            self.resolved = True
        winner = find_winner(payload)
        if winner:
            self.winner = winner
            self.resolved = True

    def process_bet_state(self, state):
        if not isinstance(state, dict):
            return
        was_placed = self.placed_once
        was_accepted = self.accepted_once
        status = str(state.get("status") or "").lower()
        accepted_bets = state.get("acceptedBets") or {}
        rejected_bets = state.get("rejectedBets") or {}
        current_chips = state.get("currentChips") or {}
        try:
            total_amount = float(state.get("totalAmount") or 0)
        except (TypeError, ValueError):
            total_amount = 0.0
        if current_chips or total_amount > 0:
            self.placed = True
            self.placed_once = True
        if status == "accepted" or accepted_bets:
            self.accepted = True
            self.accepted_once = True
            self.rejected = ""
        if status in ("rejected", "cancelled") or rejected_bets:
            self.rejected = json.dumps(rejected_bets or state, ensure_ascii=False)[:500]
        if self.placed_once and not was_placed:
            print("  %s EVO chips registered: %s %s" % (
                self.phone, self.side, self.amount,
            ), flush=True)
        if self.accepted_once and not was_accepted:
            print("  %s EVO bet accepted: %s %s" % (
                self.phone, self.side, self.amount,
            ), flush=True)

    def process_message(self, message):
        if not isinstance(message, dict):
            return
        kind = str(message.get("type") or "")
        payload = message.get("payload") or {}
        timestamp = message.get("timestamp") or 0
        if kind == "baccarat.tableState":
            current = payload.get("currentGame") or {}
            self.update_round(current, timestamp)
        elif kind in ("baccarat.newGame", "baccarat.gameState"):
            if kind == "baccarat.newGame" and self.game_id != str(payload.get("gameId") or self.game_id):
                self.accepted = False
                self.rejected = ""
                self.resolved = False
                self.winner = ""
            self.update_round(payload, timestamp)
        elif kind == "baccarat.playerBettingState":
            state = payload.get("state") or {}
            self.process_bet_state(state)
            winner = find_winner(state)
            if winner:
                self.winner = winner
        elif kind == "baccarat.playerBetResponse":
            self.process_bet_state(payload.get("state") or {})
            error = payload.get("errorCode") or payload.get("error") or payload.get("message")
            if error:
                self.rejected = "EVO bet error %s" % str(error)[:480]
        elif kind == "baccarat.resolved":
            self.resolved = True
            self.update_round(payload, timestamp)
            self.winner = find_winner(payload) or self.winner

    async def place_bet(self):
        if self.amount < 1:
            raise EvoError("All-in amount is zero.")
        if not self.game_id:
            raise EvoError("Cannot bet without a current EVO game ID.")
        await self.game_frame.evaluate(
            """
            bet => {
                const sender = window.__evoBetSender;
                sender.props.agX.setGameRoundId(bet.gameId);
                sender.bet({betSpot:bet.side, amount:bet.amount});
            }
            """,
            {"side": self.side, "amount": self.amount, "gameId": self.game_id},
        )
        print("  %s EVO native bet sent: %s %s" % (
            self.phone, self.side, self.amount,
        ), flush=True)

    async def close(self):
        if self.context is not None:
            try:
                await self.context.close()
            except Exception:
                pass
            self.context = None
            self.page = None
            self.game_frame = None


async def drain_all(seats):
    async def drain_one(seat):
        try:
            await asyncio.wait_for(seat.drain(), timeout=5)
        except Exception as exc:
            seat.error = str(exc)
    await asyncio.gather(*[drain_one(seat) for seat in seats])


def select_fresh_betting_round(seats, minimum_remaining_ms=5000):
    timestamped = [seat for seat in seats if seat.game_id and seat.round_timestamp > 0]
    if not timestamped:
        return ""
    latest_timestamp = max(seat.round_timestamp for seat in timestamped)
    latest = [seat for seat in timestamped if seat.round_timestamp == latest_timestamp]
    if len({seat.game_id for seat in latest}) != 1:
        return ""
    if not all(
        seat.phase.lower() == "betsopen" and seat.time_remaining >= minimum_remaining_ms
        for seat in latest
    ):
        return ""
    return latest[0].game_id


async def wait_bets_open(seats, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        await drain_all(seats)
        game_id = select_fresh_betting_round(seats)
        if game_id:
            for seat in seats:
                seat.game_id = game_id
                seat.resolved = False
                seat.winner = ""
            print("  EVO synchronized on fresh game %s" % game_id, flush=True)
            return game_id
        if any(seat.error for seat in seats):
            raise EvoError("EVO message stream error: %s" % "; ".join(
                "%s=%s" % (seat.phone, seat.error) for seat in seats if seat.error
            ))
        await asyncio.sleep(0.12)
    states = [
        "%s=%s/%s ts=%s left=%s" % (
            seat.phone, seat.phase or "none", seat.game_id or "none",
            seat.round_timestamp, int(seat.time_remaining),
        )
        for seat in seats
    ]
    raise EvoError("Timed out waiting for a fresh common EVO betting round: %s" % ", ".join(states))


async def wait_bet_confirmations(seats, timeout=65):
    deadline = time.monotonic() + timeout
    last_progress = time.monotonic()
    accepted_at = None
    while time.monotonic() < deadline:
        await drain_all(seats)
        if all(seat.accepted or seat.rejected or seat.error for seat in seats):
            return
        if any(seat.accepted_once for seat in seats):
            if accepted_at is None:
                accepted_at = time.monotonic()
            elif time.monotonic() - accepted_at >= 3:
                return
        if time.monotonic() - last_progress >= 5:
            print("  EVO waiting: registered %d/%d | accepted %d | rejected %d" % (
                sum(1 for seat in seats if seat.placed_once), len(seats),
                sum(1 for seat in seats if seat.accepted_once),
                sum(1 for seat in seats if seat.rejected),
            ), flush=True)
            last_progress = time.monotonic()
        await asyncio.sleep(0.12)


async def wait_resolution(seats, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        await drain_all(seats)
        if any(seat.resolved for seat in seats):
            return next((seat.winner for seat in seats if seat.winner), "")
        await asyncio.sleep(0.25)
    return ""


async def settle_hall_balances(seats, winner, timeout=35):
    import testscript as ts

    previous = {seat.phone: float(seat.acc.get("balance") or 0) for seat in seats}
    deadline = time.monotonic() + timeout
    pending = {seat.phone: seat for seat in seats}
    while pending and time.monotonic() < deadline:
        rows = await asyncio.gather(*[
            asyncio.to_thread(ts._bac_hall_bal, seat.acc) for seat in pending.values()
        ])
        for phone, balance in list(zip(list(pending), rows)):
            seat = pending[phone]
            if balance is None:
                continue
            before = previous[phone]
            changed = abs(balance - before) > 0.75
            tie_returned = winner == "tie" and abs(balance - before) <= 0.75
            lost = balance <= max(0.0, before - int(before)) + 1.0
            if changed or tie_returned or lost:
                seat.acc["balance"] = float(balance)
                pending.pop(phone, None)
        if pending:
            await asyncio.sleep(0.8)
    for phone, seat in pending.items():
        balance = await asyncio.to_thread(ts._bac_hall_bal, seat.acc)
        if balance is not None:
            seat.acc["balance"] = float(balance)


def balanced_open_seats(seats, opened):
    healthy = {seat for seat, ok in zip(seats, opened) if ok and not seat.error}
    selected = []
    excluded = []
    group_ids = sorted({seat.group_index for seat in seats})
    for group_id in group_ids:
        group = [seat for seat in seats if seat.group_index == group_id]
        players = sorted(
            [seat for seat in group if seat in healthy and seat.side == "Player"],
            key=lambda seat: seat.phone,
        )
        bankers = sorted(
            [seat for seat in group if seat in healthy and seat.side == "Banker"],
            key=lambda seat: seat.phone,
        )
        pair_count = min(len(players), len(bankers))
        keep = set(players[:pair_count] + bankers[:pair_count])
        selected.extend(seat for seat in group if seat in keep)
        excluded.extend(seat for seat in group if seat not in keep)
    return selected, excluded


async def play_groups_async(bands, workers=1):
    from playwright.async_api import async_playwright

    import testscript as ts

    seats = []
    for group_index, group in enumerate(bands):
        sides = ts._bac_group_sides(group) or {}
        for acc in group:
            side_code = sides.get(acc["phone"])
            side = "Player" if side_code == "0" else "Banker"
            seats.append(EvoSeat(acc, side, ts._bac_allin_amt(acc), group_index=group_index))
    if not seats:
        return {}, ""
    all_seats = list(seats)

    playwright = await async_playwright().start()
    browser = None
    try:
        browser = await playwright.chromium.launch(
            channel="chrome",
            headless=False,
            args=[
                "--start-minimized",
                "--disable-dev-shm-usage",
                "--disable-background-timer-throttling",
                "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding",
                "--mute-audio",
            ],
        )
        semaphore = asyncio.Semaphore(max(1, min(4, int(workers or 1))))

        async def open_limited(seat):
            async with semaphore:
                try:
                    await seat.open(browser)
                    return True
                except Exception as exc:
                    seat.error = str(exc)
                    return False

        opened = await asyncio.gather(*[open_limited(seat) for seat in seats])
        for seat in seats:
            if seat.error:
                print("  %s EVO connect: %s" % (seat.phone, seat.error), flush=True)
        seats, excluded = balanced_open_seats(seats, opened)
        if excluded:
            print(
                "  EVO sit out %d unpaired/unavailable seat(s): %s" % (
                    len(excluded), ", ".join(seat.phone for seat in excluded),
                ),
                flush=True,
            )
        if not seats:
            return {seat.phone: False for seat in all_seats}, ""
        print("  EVO firing balanced subset %d/%d seats" % (len(seats), len(all_seats)), flush=True)
        try:
            await wait_bets_open(seats)
            await asyncio.gather(*[seat.place_bet() for seat in seats])
            await wait_bet_confirmations(seats)
            registered = [seat for seat in seats if seat.placed_once]
            print("  EVO chips registered %d/%d | accepted so far %d" % (
                len(registered), len(seats), sum(1 for seat in seats if seat.accepted_once),
            ), flush=True)
            if not registered and not any(seat.accepted_once for seat in seats):
                for seat in seats:
                    if seat.rejected:
                        print("  %s EVO bet rejected: %s" % (seat.phone, seat.rejected), flush=True)
                    else:
                        print("  %s EVO no chip registration response" % seat.phone, flush=True)
                return {seat.phone: False for seat in all_seats}, ""
            winner = await wait_resolution(seats)
            await drain_all(seats)
            confirmations = {seat.phone: False for seat in excluded}
            confirmations.update({
                seat.phone: bool(seat.accepted_once and not seat.rejected) for seat in seats
            })
            for seat in seats:
                if seat.rejected:
                    print("  %s EVO bet rejected: %s" % (seat.phone, seat.rejected), flush=True)
            await settle_hall_balances(seats, winner)
            return confirmations, winner
        except EvoError as exc:
            print("  EVO round stopped: %s" % exc, flush=True)
            return {seat.phone: False for seat in all_seats}, ""
    finally:
        await asyncio.gather(*[seat.close() for seat in all_seats], return_exceptions=True)
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
        await playwright.stop()


def play_groups(bands, workers=1):
    ensure_evo_runtime()
    return asyncio.run(play_groups_async(bands, workers=workers))
