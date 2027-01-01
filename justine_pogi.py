import requests
import hashlib
import time
import random
import string
import json
import os
import sys
import struct
import qrcode
import sqlite3
import re
import threading
import ctypes
import socket
import urllib.parse
import urllib3
import uuid
import subprocess
import atexit
import copy
import functools
import contextlib
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

class C:
    G = "\033[92m"
    R = "\033[91m"
    Y = "\033[93m"
    B = "\033[94m"
    M = "\033[95m"
    C = "\033[96m"
    W = "\033[97m"
    BOLD = "\033[1m"
    END = "\033[0m"

SCRIPT_NAME = "JUSTINE POGI"
if __name__ == "__main__":
    try:
        sys.stdout.write("%sJUSTINE POGI%s  starting...\n" % (C.C, C.END))
        sys.stdout.flush()
    except Exception:
        pass
BASE_URL = "https://io.playgame.zone"
SECRET_SIGN = "p&YCK^Ko0$!"
SECRET_KEY = "!1ha6N?4he5HaZb"

CAPSOLVER_KEY = "CAP-3A7BFE28DC5CB444B1843C71D9615FF44F52125C6F231C87E07A86073E5575F5"
# Solverify (PlaytimeConsole solve_ts API). Live createTask accepts this key.
SOLVERIFY_KEY = "RH0vxlHfrtLDsG0dezqSFv3Ypn5atwNMyHH6BoDUkA8riRU8J2EStjWoyMjBmqyE"
SOLVERIFY_URL = "https://solver.solverify.net"
PAYMONGO_SECRET = "sk_live_iNyoxAx7QDXVYP2xetBpEdiZ"
SITE_KEY = "0x4AAAAAABvE6wH9brzCpDfh"          # COMMON_MANAGED / CFG ts_managed
WITHDRAW_SITE_KEY = "0x4AAAAAABvE6lIyPtYqmihP"    # COMMON_INVISABLE / CFG ts_sitekey (login)
LOGIN_SITE_KEY = "0x4AAAAAABpKiQV8_G7FJy6p"       # SCENE_LOGIN (managed)
SMS_SITE_KEY = "0x4AAAAAABr7g7wlrQ1mUxfw"         # SCENE_SMS / CFG ts_sms
BIND_SITE_KEY = "0x4AAAAAABt7ubGXiqHzhDa8"        # CFG ts_bind
WITHDRAW_PAGE = "https://vertical-activity.ptgaming.ph/turnstile.html?siteKey=0x4AAAAAABvE6lIyPtYqmihP&appearance=always&isNative=0&os=web"
PAGE_URL = "https://www.ptgaming.ph/"
ORIGIN_URL = "https://www.ptgaming.ph"
FARM_URL = "http://127.0.0.1:7714/token"

ACCOUNTS_FILE = "accounts.txt"
NUMBERKUMAG_FILE = "numberkumag.txt"
NUMBERKUMAG_BATCH = 16
DEAD_IP_FILE = "dead_ips.txt"
ACCOUNTS_JSON = "accounts.json"
DEPOT_FILE = "depo.txt"
TOKENS_FILE = "tokens.txt"
QR_FOLDER = "qr_images"
LOG_FILE = "justine_pogi.log"
CONFIG_FILE = "config.json"
PROXIES_FILE = "proxies.txt"
SESSIONS_DIR = "sessions"
CYPHER_DB = os.path.expandvars(r"%LOCALAPPDATA%\CypherLink\phone_data.db")
RETOKEN_FILE = "retoken.txt"
INVITE_FILE = "invite.txt"
INVITE_LEFT_FILE = "invite_left.txt"
DEPOSIT_DONE_FILE = "deposit_done.txt"
MERGE_LOG = "merge_log.txt"
MERGE_LEFT_FILE = "merge_left.txt"
HAS_BALANCE_FILE = "has_balance.txt"
WITHDRAW_STATUS_FILE = "withdraw_status.txt"
REFRESH_LOGOUT_FILE = "refresh_logout.txt"
REFRESH_FAIL_FILE = "refresh_fail.txt"
AMPAO_LOGOUT_FILE = "ampao_logout.txt"
PH_TZ = timezone(timedelta(hours=8))
DEFAULT_LOGIN_PW = "123123qwe"
_LOGIN_FALLBACK_PWS = []
_auto_ampao_running = False
_PERF_ENABLED = os.environ.get("JUSTINE_PROFILE", "").strip().lower() in ("1", "true", "yes", "on")
_PERF_LOCK = threading.Lock()
_PERF_STATS = {}


def _perf_add(name, elapsed):
    if not _PERF_ENABLED:
        return
    with _PERF_LOCK:
        count, total, peak = _PERF_STATS.get(name, (0, 0.0, 0.0))
        _PERF_STATS[name] = (count + 1, total + elapsed, max(peak, elapsed))


def _timed(name):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapped(*args, **kwargs):
            if not _PERF_ENABLED:
                return fn(*args, **kwargs)
            started = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _perf_add(name, time.perf_counter() - started)
        return wrapped
    return decorate


def print_perf_stats():
    if not _PERF_ENABLED:
        print("  Set JUSTINE_PROFILE=1 before starting to collect timings.")
        return
    with _PERF_LOCK:
        rows = sorted(_PERF_STATS.items())
    for name, (count, total, peak) in rows:
        print("  %s n=%s total=%.3fs avg=%.3fs max=%.3fs" % (
            name, count, total, total / max(1, count), peak,
        ))


def _uniq_passwords(*parts):
    out = []
    seen = set()
    for p in parts:
        if isinstance(p, (list, tuple)):
            for x in p:
                s = str(x or "").strip()
                if s and s not in seen:
                    seen.add(s)
                    out.append(s)
            continue
        s = str(p or "").strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _login_wrong_password(code, msg):
    if code in (102004, "102004"):
        return True
    blob = ("%s %s" % ("" if code is None else code, msg or "")).lower()
    return "incorrect account or password" in blob or "102004" in blob


def used_login_password(session, fallback=""):
    return (getattr(session, "_login_password", None) or fallback or "").strip()


def prompt_login_passwords(missing_pw=None, default=None):
    """Password 1 then Password 2. 102004 on first uses the second."""
    global _LOGIN_FALLBACK_PWS
    default = str(default or DEFAULT_LOGIN_PW).strip() or DEFAULT_LOGIN_PW
    extra = ""
    if missing_pw is not None:
        extra = " (%s with no password)" % missing_pw
    raw = input("%sPassword 1%s (Enter = %s): %s" % (C.Y, extra, default, C.END)).strip()
    pw1 = ""
    pw2 = ""
    if raw:
        for sep in ("|", ","):
            if sep in raw:
                a, b = [x.strip() for x in raw.split(sep, 1)]
                if a and b:
                    pw1, pw2 = a, b
                    break
        if not pw1:
            pw1 = raw
    else:
        pw1 = default
    if not pw2:
        pw2 = input("%sPassword 2 (if first incorrect) (): %s" % (C.Y, C.END)).strip()
    _LOGIN_FALLBACK_PWS = _uniq_passwords(pw1, pw2)
    shown = pw1
    if pw2 and pw2 != pw1:
        shown = "%s then %s" % (pw1, pw2)
    print("  %sLogin passwords: %s%s" % (C.G, shown, C.END))
    return pw1


# 20 register + 110 deposit + 50 first-deposit bonus + 50 invite = 230 to merge
AP_DEPOSIT_AMOUNT = 110
AP_MERGE_STAKE = 230
OPTION3_DEPOSIT_AMOUNT = 110
RL_GAME_ID = "227"
RL_MAX_DIFF = 300.0
RL_TABLE_ID = "g03y1t9vvuhrfytl"
RL_DOZENS = (("43", "1st12"), ("44", "2nd12"), ("45", "3rd12"))
# PlaytimeConsole.exe CFG['proxies'] built-in (ThorData PH residential)
PT_BUILTIN_PROXY = "http://td-customer-SOqKM1a1uuul-country-PH:ONtomrm8p3mp@79h93lb9.as.thordata.net:9999"

DEFAULT_CONFIG = {
    "delay_min": 2,
    "delay_max": 5,
    "max_retry": 3,
    "deposit_amount": OPTION3_DEPOSIT_AMOUNT,
    "activity_id": "285658177817542661",
    "third_game_id": "404",
    # PlaytimeConsole USER_SETTINGS — own PacketStream URL as-is (no _session- pin)
    "proxy": "http://td-customer-Pangat2-country-PH:kulotsalot@qrxwrhw7.as.thordata.net:9999",
    "use_own_proxy": True,
    "herosms_api_key": "",
    "herosms_service": "awz",
    "herosms_country": 4,
    "herosms_max_price": 0.06,
    "herosms_operator": "globe_telecom,tm",
    "farm_url": "http://127.0.0.1:7714",
    "cf_source": "solverify",
    "solverify_url": "https://solver.solverify.net",
    "solverify_key": "RH0vxlHfrtLDsG0dezqSFv3Ypn5atwNMyHH6BoDUkA8riRU8J2EStjWoyMjBmqyE",
    "capsolver_key": "",
}

def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] [{SCRIPT_NAME}] {msg}"
    with _ap_print_lock:
        print(line)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")

def md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def is_invalid(val) -> bool:
    return val is None or val is False or val in ("", "null", "undefined", "false", "NaN")

def generate_sign_str(params: dict) -> str:
    def n(val):
        if is_invalid(val):
            return ""
        if not isinstance(val, (dict, list)):
            return str(val)
        if isinstance(val, list):
            return "||".join(n(x) for x in val if not is_invalid(x))
        parts = []
        for k in sorted(val.keys()):
            r = val[k]
            if is_invalid(r):
                continue
            s = n(r)
            if s:
                parts.append(s)
        return "||".join(parts)
    return n(params)

def make_sign(params: dict) -> str:
    return md5(generate_sign_str(params) + "||" + SECRET_SIGN + SECRET_KEY)

def generate_device_id(length=11) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_password(length=10) -> str:
    return "".join(random.choices(string.ascii_letters + string.digits, k=length))

def normalize_phone(phone: str) -> str:
    phone = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    if phone.startswith("63") and len(phone) >= 12:
        phone = "0" + phone[2:]
    if phone.startswith("9") and len(phone) == 10:
        phone = "0" + phone
    return phone

def looks_like_phone(raw: str) -> bool:
    p = (raw or "").strip().replace(" ", "").replace("-", "").replace("+", "")
    if p.startswith("63") and len(p) >= 12:
        p = p[2:]
    if p.startswith("0"):
        p = p[1:]
    return p.isdigit() and len(p) == 10 and p.startswith("9")

def phone_key(phone: str) -> str:
    """Canonical key for matching: always without leading 0."""
    p = normalize_phone(phone)
    return p[1:] if p.startswith("0") else p

def phone_no_zero(phone: str) -> str:
    return phone_key(phone)

LIVE_ACTIVITY_ID = "288194982714540037"
DEAD_ACTIVITY_IDS = {"280222680316235781", "283121623454711813", "285658177817542661"}

_CONFIG_LOCK = threading.RLock()
_CONFIG_CACHE = {"mtime_ns": None, "data": None}


def load_config():
    with _CONFIG_LOCK:
        try:
            mtime_ns = os.stat(CONFIG_FILE).st_mtime_ns
        except OSError:
            mtime_ns = None
        cached = _CONFIG_CACHE["data"]
        if cached is not None and mtime_ns == _CONFIG_CACHE["mtime_ns"]:
            return cached.copy()
        cfg = DEFAULT_CONFIG.copy()
        if mtime_ns is not None:
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg.update(json.load(f))
            except Exception:
                pass
        cfg["deposit_amount"] = int(OPTION3_DEPOSIT_AMOUNT)
        if str(cfg.get("activity_id")) in DEAD_ACTIVITY_IDS:
            cfg["activity_id"] = LIVE_ACTIVITY_ID
            save_config(cfg)
            print(f"  activity_id updated -> {LIVE_ACTIVITY_ID}")
            return cfg
        _CONFIG_CACHE["mtime_ns"] = mtime_ns
        _CONFIG_CACHE["data"] = cfg.copy()
        return cfg

def refresh_activity_id(session, token, suid, device_id, cfg):
    """Read live treasure activity_id from dashboard so invite does not use a dead id."""
    try:
        r = post_json(
            session, "/bmp-treasure/v1/dashboard",
            {"token": token, "helper_limit": 4, "leaderboard_limit": 10},
            token, suid, device_id,
        )
        data = _json_or_empty(r)
        act = ((data.get("data") or {}).get("activity") or {}).get("activity_id")
        if act:
            act = str(act)
            if act != str(cfg.get("activity_id")):
                old = cfg.get("activity_id")
                DEAD_ACTIVITY_IDS.add(str(old))
                cfg["activity_id"] = act
                save_config(cfg)
                ap_print("  activity_id %s -> %s" % (old, act))
            return act
    except Exception as e:
        ap_print("  activity_id refresh: %s" % e)
    return cfg.get("activity_id", LIVE_ACTIVITY_ID)

def save_config(cfg):
    cfg["deposit_amount"] = int(OPTION3_DEPOSIT_AMOUNT)
    with _CONFIG_LOCK:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        try:
            mtime_ns = os.stat(CONFIG_FILE).st_mtime_ns
        except OSError:
            mtime_ns = None
        _CONFIG_CACHE["mtime_ns"] = mtime_ns
        _CONFIG_CACHE["data"] = cfg.copy()

_proxy_index = 0
_proxy_lock = __import__("threading").Lock()


class _PpLaunchGate:
    """Named cross-process semaphore for registration and game-launch limits."""

    def __init__(self, n=3, name="Local\\JustinePPLaunch3"):
        self.local = threading.BoundedSemaphore(n)
        self.h = None
        self._use_local = True
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            self._wait = k32.WaitForSingleObject
            self._rel = k32.ReleaseSemaphore
            self._wait.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            self._wait.restype = ctypes.c_uint32
            self._rel.argtypes = [ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p]
            self._rel.restype = ctypes.c_int
            create = k32.CreateSemaphoreW
            create.argtypes = [ctypes.c_void_p, ctypes.c_long, ctypes.c_long, ctypes.c_wchar_p]
            create.restype = ctypes.c_void_p
            self.h = create(None, n, n, name)
        except Exception:
            self.h = None

    def __enter__(self):
        if self.h:
            rc = self._wait(self.h, 180000)
            if rc == 0:
                self._use_local = False
                return self
        self.local.acquire()
        self._use_local = True
        return self

    def __exit__(self, *exc):
        if self.h and not self._use_local:
            self._rel(self.h, 1, None)
        else:
            try:
                self.local.release()
            except Exception:
                pass


_pp_launch_gate = _PpLaunchGate(3)
_pp_game_launch_gate = _PpLaunchGate(8, "Local\\JustinePPLaunch8")
_account_file_lock = __import__("threading").RLock()
_accounts_json_cache = {"mtime_ns": None, "data": None}


@contextlib.contextmanager
def _cross_process_account_lock():
    path = os.path.abspath(ACCOUNTS_JSON + ".lock")
    with open(path, "a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
_ap_print_lock = __import__("threading").RLock()
_otp_input_lock = __import__("threading").Lock()
_ap_log_lock = __import__("threading").Lock()
_deposit_done_lock = __import__("threading").Lock()
_global_used_ips = set()          # exit IPs already handed out this run
_dead_ips = set()                  # exit IPs that could not reach the site
_ip_to_proxy = {}                 # exit_ip -> last proxy dict that produced it
_paymongo_lock = __import__("threading").Lock()
_paymongo_last = 0.0
_paymongo_limit_until = 0.0
_paid_qr_seen = set()
_paymongo_inflight = set()
_paymongo_local = threading.local()
_hwid_cache = ""
_BOOT_HTTP = {}
_workers_cfg_lock = __import__("threading").Lock()
_workers_cfg_fetch_lock = __import__("threading").Lock()
_workers_cfg_cache = {"ts": 0.0, "data": None}
_quota_lock = __import__("threading").Lock()
_quota_reserved = 0
_quota_reserved_amount = 0.0
_worker_claim_local = threading.local()
_worker_sync_started = False
WORKER_LOG_FILE = "worker_sends.json"
WORKERS_JSON_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/workers.json"
DEFAULT_TRACKER_URL = "https://ban-unions-system-far.trycloudflare.com"
LAN_TRACKER_URL = "http://192.168.254.152:8787"
LEGACY_TRACKER_URL = "http://192.168.254.108:8787"
LOCAL_TRACKER_URL = "http://127.0.0.1:8787"
WORKER_REPORT_SECRET = "jpwtrk_7f3c2a91e04b"
TRACKER_PORT = 8787
_tracker_discovery_lock = threading.Lock()
_tracker_discovery_state = {"url": "", "last_scan": 0.0}
_tracker_net_cache = {"ts": 0.0, "subnets": [], "gateways": []}


def _script_bases():
    bases = []
    try:
        module_dir = os.path.dirname(os.path.abspath(__file__))
        if module_dir:
            bases.append(module_dir)
    except Exception:
        pass
    try:
        here = os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv else "."))
        if here:
            bases.append(here)
    except Exception:
        pass
    cwd = os.getcwd()
    if cwd not in bases:
        bases.append(cwd)
    return bases


def _read_tracker_file(filename):
    for base in _script_bases():
        path = os.path.join(base, filename)
        try:
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    lines = f.read().strip().splitlines()
                line = lines[0].strip().rstrip("/") if lines else ""
                if line.startswith("http"):
                    return line
        except Exception:
            pass
    return ""


def _save_lan_tracker_cache(url):
    try:
        with open(os.path.join(_script_bases()[0], ".tracker_lan_cache"), "w", encoding="utf-8") as f:
            f.write(url.rstrip("/") + "\n")
    except Exception:
        pass


def _local_lan_info():
    now = time.time()
    if now - float(_tracker_net_cache["ts"] or 0) < 60:
        return _tracker_net_cache["subnets"], _tracker_net_cache["gateways"]
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ips.append(s.getsockname()[0])
        finally:
            s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.append(info[4][0])
    except Exception:
        pass
    gateways = []
    if os.name == "nt":
        try:
            out = subprocess.check_output(
                "ipconfig", shell=True, stderr=subprocess.DEVNULL, timeout=3
            ).decode(errors="ignore")
            for m in re.finditer(r"IPv4 Address[.\s]*:\s*([\d.]+)", out):
                ips.append(m.group(1))
            for m in re.finditer(r"Default Gateway[.\s]*:\s*([\d.]+)", out):
                gw = m.group(1).strip()
                if gw and gw != "0.0.0.0":
                    gateways.append(gw)
        except Exception:
            pass
    subnets = []
    for ip in ips:
        parts = ip.split(".")
        if len(parts) != 4 or ip.startswith("127.") or ip.startswith("169.254."):
            continue
        prefix = ".".join(parts[:3])
        if prefix not in subnets:
            subnets.append(prefix)
    _tracker_net_cache.update({"ts": now, "subnets": subnets, "gateways": list(dict.fromkeys(gateways))})
    return _tracker_net_cache["subnets"], _tracker_net_cache["gateways"]


def _probe_lan_tracker(ip, timeout=0.3):
    url = "http://%s:%d" % (ip, TRACKER_PORT)
    session = requests.Session()
    session.trust_env = False
    session.proxies = {"http": None, "https": None}
    try:
        r = session.get(url + "/api/health", timeout=timeout)
        if r.status_code != 200:
            return ""
        server = str(r.headers.get("Server") or "")
        js = r.json()
        if server.startswith("JustineTracker") or (isinstance(js, dict) and js.get("ok") is True and "time" in js):
            return url
    except Exception:
        return ""
    finally:
        session.close()
    return ""


def discover_lan_tracker(force=False):
    now = time.time()
    with _tracker_discovery_lock:
        known = _tracker_discovery_state["url"]
        if known and not force:
            return known
        if not force and now - float(_tracker_discovery_state["last_scan"] or 0) < 45:
            return ""
        _tracker_discovery_state["last_scan"] = now
        subnets, gateways = _local_lan_info()
        ips = []
        for gw in gateways:
            if gw not in ips:
                ips.append(gw)
        for prefix in subnets:
            for host in (194, 100, 108, 1, 2):
                ip = "%s.%d" % (prefix, host)
                if ip not in ips:
                    ips.append(ip)
        for prefix in subnets:
            for host in range(1, 255):
                ip = "%s.%d" % (prefix, host)
                if ip not in ips:
                    ips.append(ip)
        found = ""
        with ThreadPoolExecutor(max_workers=64) as ex:
            futures = {ex.submit(_probe_lan_tracker, ip): ip for ip in ips}
            for fut in as_completed(futures):
                hit = fut.result()
                if hit:
                    found = hit
                    for pending in futures:
                        if not pending.done():
                            pending.cancel()
                    break
        if found:
            _tracker_discovery_state["url"] = found
            _save_lan_tracker_cache(found)
        return found


def _tracker_url_candidates(include_scan=False):
    urls = []
    file_url = _read_tracker_file("tracker_url.txt")
    if file_url:
        urls.append(file_url)
    if _tracker_discovery_state["url"]:
        urls.append(_tracker_discovery_state["url"])
    if include_scan:
        scanned = discover_lan_tracker()
        if scanned:
            urls.append(scanned)
    cached_lan = _read_tracker_file(".tracker_lan_cache")
    if cached_lan:
        urls.append(cached_lan)
    subnets, gateways = _local_lan_info()
    for gw in gateways:
        urls.append("http://%s:%d" % (gw, TRACKER_PORT))
    for u in (LAN_TRACKER_URL, LEGACY_TRACKER_URL, LOCAL_TRACKER_URL, DEFAULT_TRACKER_URL):
        if u:
            urls.append(u.rstrip("/"))
    out = []
    seen = set()
    for u in urls:
        if u and u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _machine_hwid():
    global _hwid_cache
    if _hwid_cache:
        return _hwid_cache
    import platform
    import subprocess
    parts = []
    try:
        if platform.system() == "Windows":
            cmds = [
                "wmic csproduct get uuid",
                "wmic baseboard get serialnumber",
                "wmic diskdrive get serialnumber",
            ]

            def _wmic_val(cmd):
                try:
                    out = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL, timeout=5).decode(errors="ignore")
                    val = "".join(out.split()[1:]) if len(out.split()) > 1 else ""
                    if val and val.lower() not in ("none", "to be filled by o.e.m.", "default string"):
                        return val
                except Exception:
                    pass
                return ""

            with ThreadPoolExecutor(max_workers=3) as ex:
                for val in ex.map(_wmic_val, cmds):
                    if val:
                        parts.append(val)
        else:
            try:
                out = subprocess.check_output("cat /etc/machine-id", shell=True, timeout=5).decode().strip()
                if out:
                    parts.append(out)
            except Exception:
                pass
    except Exception:
        pass
    if not parts:
        parts.append(platform.node() + platform.machine())
    raw = "|".join(parts)
    _hwid_cache = hashlib.md5(raw.encode()).hexdigest()[:16]
    return _hwid_cache


def _ph_today():
    return datetime.now(PH_TZ).date().isoformat()


def _load_worker_log():
    try:
        with open(WORKER_LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def _save_worker_log(rows):
    """Retry replace — deposit.py + autopilot both hit this file."""
    payload = json.dumps(rows[-4000:], ensure_ascii=False)
    tmp = WORKER_LOG_FILE + ".tmp"
    last_err = None
    for attempt in range(10):
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(payload)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except Exception:
                    pass
            os.replace(tmp, WORKER_LOG_FILE)
            return
        except OSError as e:
            last_err = e
            time.sleep(0.04 * (attempt + 1))
    try:
        with open(WORKER_LOG_FILE, "w", encoding="utf-8") as f:
            f.write(payload)
        return
    except OSError:
        if last_err:
            raise last_err
        raise


def _tracker_timeout_for(url, read_remote=6.0, read_lan=2.0):
    host = urllib.parse.urlparse(url).hostname or ""
    if host in ("127.0.0.1", "localhost") or host.startswith(("192.168.", "10.", "172.")):
        return (0.6, read_lan)
    return (2.5, read_remote)


def _is_local_tracker_url(url):
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return host in ("127.0.0.1", "localhost") or host.startswith(("192.168.", "10.", "172."))


def _tracker_proxy_fallback():
    try:
        return get_proxy() or None
    except Exception:
        return None


def _tracker_get(url, timeout=None):
    session = requests.Session()
    session.trust_env = False
    session.proxies = {"http": None, "https": None}
    try:
        req_timeout = timeout if timeout is not None else _tracker_timeout_for(url)
        try:
            return session.get(
                url,
                timeout=req_timeout,
                headers={"X-Worker-Key": WORKER_REPORT_SECRET},
            )
        except requests.RequestException:
            if _is_local_tracker_url(url):
                raise
            px = _tracker_proxy_fallback()
            if not px:
                raise
            return session.get(
                url,
                timeout=(4.0, 8.0),
                headers={"X-Worker-Key": WORKER_REPORT_SECRET},
                proxies=px,
            )
    finally:
        session.close()


def _tracker_post(url, payload=None, timeout=None, json=None):
    if json is not None:
        payload = json
    parsed = urllib.parse.urlparse(url)
    candidates = [url]
    for base in _tracker_url_candidates():
        candidate = base + parsed.path
        if candidate not in candidates:
            candidates.append(candidate)
    last = None
    for candidate in candidates:
        session = requests.Session()
        session.trust_env = False
        session.proxies = {"http": None, "https": None}
        try:
            req_timeout = timeout if timeout is not None else _tracker_timeout_for(candidate, read_remote=10.0, read_lan=4.0)
            try:
                return session.post(candidate, json=payload, timeout=req_timeout)
            except requests.RequestException:
                if _is_local_tracker_url(candidate):
                    raise
                px = _tracker_proxy_fallback()
                if not px:
                    raise
                return session.post(candidate, json=payload, timeout=(4.0, 10.0), proxies=px)
        except Exception as e:
            last = e
        finally:
            session.close()
    raise last


def _fetch_workers_cfg(force=False):
    now = time.time()
    with _workers_cfg_lock:
        cached = _workers_cfg_cache.get("data")
        if not force and cached is not None and now - float(_workers_cfg_cache.get("ts") or 0) < 20:
            return cached
    data = None

    def take(js):
        return js if isinstance(js, dict) and isinstance(js.get("workers"), dict) else None

    lan_hit = [None]
    gh_hit = [None]

    def probe_candidates(candidates, remember=False):
        candidates = [url for url in candidates if url]
        if not candidates:
            return None
        ex = ThreadPoolExecutor(max_workers=min(8, len(candidates)))
        futures = {
            ex.submit(_tracker_get, url + "/api/workers.json", timeout=_tracker_timeout_for(url)): url
            for url in candidates
        }
        try:
            for future in as_completed(futures):
                url = futures[future]
                try:
                    live = future.result()
                    if live.status_code == 200:
                        hit = take(live.json())
                        if hit:
                            if not str(hit.get("tracker_url") or "").strip():
                                hit["tracker_url"] = url
                            if remember:
                                _remember_working_tracker(url)
                            for pending in futures:
                                pending.cancel()
                            return hit
                except Exception:
                    pass
            return None
        finally:
            ex.shutdown(wait=False, cancel_futures=True)

    def try_lan():
        lan_hit[0] = probe_candidates(_tracker_url_candidates(include_scan=True), remember=True)

    def try_gh():
        try:
            r = requests.get(WORKERS_JSON_URL + "?t=" + str(int(now)), timeout=4, headers={"Cache-Control": "no-cache"})
            if r.status_code == 200:
                js = r.json()
                gh_hit[0] = take(js) or (js if isinstance(js, dict) else None)
        except Exception:
            pass

    t_lan = threading.Thread(target=try_lan, daemon=True)
    t_gh = threading.Thread(target=try_gh, daemon=True)
    t_lan.start()
    t_gh.start()
    t_lan.join()
    data = lan_hit[0]
    if data is None:
        t_gh.join()
        data = gh_hit[0]
        if isinstance(data, dict):
            candidates = [str(data.get("tracker_url") or "").strip().rstrip("/")]
            backup = str(data.get("tracker_url_backup") or "").strip().rstrip("/")
            if backup:
                candidates.append(backup)
            for alt in data.get("tracker_urls") or []:
                if isinstance(alt, str) and alt.startswith("http"):
                    alt = alt.strip().rstrip("/")
                    if alt not in candidates:
                        candidates.append(alt)
            data = probe_candidates(candidates) or data
    if not isinstance(data, dict):
        data = cached if isinstance(cached, dict) else {"workers": {}, "default_daily_limit": None}
    with _workers_cfg_lock:
        _workers_cfg_cache["ts"] = now
        _workers_cfg_cache["data"] = data
    return data


def fetch_workers_cfg(force=False):
    now = time.time()
    with _workers_cfg_lock:
        cached = _workers_cfg_cache.get("data")
        if not force and cached is not None and now - float(_workers_cfg_cache.get("ts") or 0) < 20:
            return cached
    with _workers_cfg_fetch_lock:
        now = time.time()
        with _workers_cfg_lock:
            cached = _workers_cfg_cache.get("data")
            if not force and cached is not None and now - float(_workers_cfg_cache.get("ts") or 0) < 20:
                return cached
        return _fetch_workers_cfg(force=force)


def worker_profile(cfg=None):
    cfg = fetch_workers_cfg() if cfg is None else cfg
    cfg = cfg or {}
    hwid = _machine_hwid()
    row = ((cfg.get("workers") or {}).get(hwid) or {})
    cap = row.get("daily_limit")
    if cap in ("", None):
        cap = cfg.get("default_daily_limit")
    try:
        cap = None if cap in ("", None) else int(cap)
    except Exception:
        cap = None
    budget = row.get("daily_budget_php")
    if budget in ("", None):
        budget = cfg.get("default_daily_budget_php")
    try:
        budget = None if budget in ("", None) else float(budget)
    except Exception:
        budget = None
    balance = row.get("deposit_balance_php")
    if balance in ("", None):
        balance = cfg.get("default_deposit_balance_php")
    try:
        balance = None if balance in ("", None) else float(balance)
    except Exception:
        balance = None
    enabled = bool(row.get("enabled", True)) if row else False
    name = str(row.get("name") or "").strip()
    tracker_url = str(cfg.get("tracker_url") or "").strip().rstrip("/")
    reset_at = str(cfg.get("reset_at") or "").strip()
    return {
        "hwid": hwid,
        "name": name,
        "enabled": enabled,
        "daily_limit": cap,
        "daily_budget_php": budget,
        "deposit_balance_php": balance,
        "tracker_url": tracker_url,
        "reset_at": reset_at,
    }


def _remember_working_tracker(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host in ("127.0.0.1", "localhost"):
        return
    if host.startswith(("192.168.", "10.", "172.")):
        _tracker_discovery_state["url"] = url
        _save_lan_tracker_cache(url)


def _forget_working_tracker(url):
    if url and url == _tracker_discovery_state["url"]:
        _tracker_discovery_state["url"] = ""


_gh_tracker_ptr = {"ts": 0.0, "url": ""}


def _github_tracker_urls():
    now = time.time()
    if now - float(_gh_tracker_ptr["ts"] or 0) < 60:
        cached = _gh_tracker_ptr.get("urls")
        if cached:
            return cached
        url = _gh_tracker_ptr.get("url") or ""
        return [url] if url else []
    urls = []
    gh_url = WORKERS_JSON_URL + "?t=" + str(int(now))
    gh_headers = {"Cache-Control": "no-cache"}
    r = None
    try:
        r = requests.get(gh_url, timeout=4, headers=gh_headers)
    except requests.RequestException:
        px = _tracker_proxy_fallback()
        if px:
            try:
                r = requests.get(gh_url, timeout=8, headers=gh_headers, proxies=px)
            except requests.RequestException:
                r = None
    if r is not None and r.status_code == 200:
        try:
            js = r.json()
            if isinstance(js, dict):
                for key in ("tracker_url", "tracker_url_backup"):
                    candidate = str(js.get(key) or "").strip().rstrip("/")
                    if candidate.startswith("http") and candidate not in urls:
                        urls.append(candidate)
                for alt in js.get("tracker_urls") or []:
                    if isinstance(alt, str) and alt.startswith("http"):
                        alt = alt.strip().rstrip("/")
                        if alt not in urls:
                            urls.append(alt)
        except ValueError:
            pass
    _gh_tracker_ptr.update({"ts": now, "url": urls[0] if urls else "", "urls": urls})
    return urls


def _github_tracker_url():
    urls = _github_tracker_urls()
    return urls[0] if urls else ""


def _try_live_profile_url(url, tried, errors):
    if not url or url in tried:
        return None
    tried.add(url)
    try:
        r = _tracker_get(url + "/api/workers.json", timeout=_tracker_timeout_for(url))
        if r.status_code != 200:
            errors.append("%s HTTP %s" % (url, r.status_code))
            return None
        data = r.json()
        if not isinstance(data, dict) or not isinstance(data.get("workers"), dict):
            errors.append("%s invalid worker config" % url)
            return None
        if not str(data.get("tracker_url") or "").strip():
            data["tracker_url"] = url
        _remember_working_tracker(url)
        profile = worker_profile(data)
        profile["_tracker_online"] = True
        return profile
    except Exception as e:
        _forget_working_tracker(url)
        errors.append("%s %s: %s" % (url, type(e).__name__, str(e)[:250]))
        return None


def live_worker_profile():
    errors = []
    tried = set()
    for pass_no in range(3):
        if pass_no == 0:
            candidates = _tracker_url_candidates()
        elif pass_no == 1:
            scanned = discover_lan_tracker(force=True)
            candidates = [scanned] if scanned else []
        else:
            candidates = _github_tracker_urls()
        for url in candidates:
            profile = _try_live_profile_url(url, tried, errors)
            if profile is not None:
                return profile
    profile = worker_profile({"workers": {}, "default_daily_limit": None})
    profile["_tracker_online"] = False
    profile["_tracker_errors"] = errors
    return profile


def _worker_event_key(row):
    ref = str((row or {}).get("ref") or "").strip()
    tid = str((row or {}).get("tid") or "").strip()
    qr_hash = str((row or {}).get("qr_hash") or "").strip().lower()
    event_id = str((row or {}).get("event_id") or "").strip()
    if ref:
        return "ref:" + ref
    if tid:
        return "tid:" + tid
    if qr_hash:
        return "qr:" + qr_hash
    if event_id:
        return "event:" + event_id
    raw = "|".join([
        str((row or {}).get("hwid") or "").strip(),
        str((row or {}).get("phone") or "").strip(),
        str((row or {}).get("amount") or "").strip(),
        str((row or {}).get("ts") or "").strip(),
    ])
    return "hash:" + hashlib.sha256(raw.encode()).hexdigest()


def _worker_rows_active(rows, reset_at=""):
    unique = {}
    for row in rows or []:
        if isinstance(row, dict):
            unique[_worker_event_key(row)] = row
    today = _ph_today()
    active = []
    for row in unique.values():
        if str(row.get("status") or "submitted").lower() in ("failed", "cancelled", "canceled"):
            continue
        ts = str(row.get("ts") or "")
        if reset_at:
            if ts >= reset_at:
                active.append(row)
        elif str(row.get("date") or "") == today:
            active.append(row)
    return active


def worker_used_today():
    prof = worker_profile() or {}
    return len(_worker_rows_active(_load_worker_log(), str(prof.get("reset_at") or "").strip()))


def worker_quota_view(live=False):
    prof = live_worker_profile() if live else worker_profile()
    active = _worker_rows_active(_load_worker_log(), str(prof.get("reset_at") or "").strip())
    used = len(active)
    amount_committed = round(sum(float(row.get("amount") or 0) for row in active), 2)
    with _quota_lock:
        reserved = int(_quota_reserved)
        reserved_amount = float(_quota_reserved_amount)
    used_plus = used + reserved
    amount_used = round(amount_committed + reserved_amount, 2)
    cap = prof.get("daily_limit")
    budget = prof.get("daily_budget_php")
    remaining = None if cap is None else max(0, int(cap) - used_plus)
    budget_remaining = None if budget is None else max(0.0, round(float(budget) - amount_used, 2))
    deposit_balance = prof.get("deposit_balance_php")
    balance_remaining = None if deposit_balance is None else round(float(deposit_balance) - reserved_amount, 2)
    if not prof.get("enabled", True):
        remaining = 0
        budget_remaining = 0.0 if budget is not None else None
        balance_remaining = 0.0 if deposit_balance is not None else None
    return {
        "hwid": prof["hwid"],
        "name": prof.get("name") or "",
        "enabled": prof.get("enabled", True),
        "daily_limit": cap,
        "daily_budget_php": budget,
        "deposit_balance_php": deposit_balance,
        "balance_remaining": balance_remaining,
        "committed": used,
        "used": used_plus,
        "remaining": remaining,
        "amount_committed": amount_committed,
        "amount_reserved": round(reserved_amount, 2),
        "amount_used": amount_used,
        "budget_remaining": budget_remaining,
        "tracker_url": prof.get("tracker_url") or "",
        "_tracker_online": prof.get("_tracker_online"),
        "_tracker_errors": prof.get("_tracker_errors") or [],
    }


def _worker_claim_stack():
    stack = getattr(_worker_claim_local, "amounts", None)
    if stack is None:
        stack = []
        _worker_claim_local.amounts = stack
    return stack


def _release_worker_claim(amount, payment_id=None):
    global _quota_reserved, _quota_reserved_amount
    payment_id = str(payment_id or "").strip()
    completed = getattr(_worker_claim_local, "completed", None)
    if completed is None:
        completed = set()
        _worker_claim_local.completed = completed
    if payment_id and payment_id in completed:
        return False
    target = round(float(amount or 0), 2)
    stack = _worker_claim_stack()
    for i in range(len(stack) - 1, -1, -1):
        if abs(stack[i] - target) <= 0.001:
            stack.pop(i)
            break
    else:
        return False
    with _quota_lock:
        if _quota_reserved > 0:
            _quota_reserved -= 1
        _quota_reserved_amount = max(0.0, round(_quota_reserved_amount - target, 2))
    if payment_id:
        completed.add(payment_id)
    return True


def worker_claim_slot(amount, phone=None):
    """Reserve one auto-PayMongo deposit against today's count and peso caps."""
    global _quota_reserved, _quota_reserved_amount
    try:
        amount = round(float(amount or 0), 2)
    except Exception:
        return False
    if amount <= 0:
        return False
    view = worker_quota_view(live=True)
    if not view.get("enabled", True):
        if view.get("_tracker_online") is False:
            _worker_claim_local.last_block_reason = "tracker_offline"
            print(f"  {C.R}Tracker unreachable; PayMongo blocked. HWID {view.get('hwid')}{C.END}")
            for error in view.get("_tracker_errors") or []:
                print(f"  {C.Y}{error}{C.END}")
        else:
            print(f"  {C.R}HWID {view.get('hwid')} is unlisted or disabled. PayMongo blocked.{C.END}")
        return False
    cap = view.get("daily_limit")
    budget = view.get("daily_budget_php")
    balance = view.get("deposit_balance_php")
    with _quota_lock:
        used = int(view.get("committed") or 0)
        if cap is not None and used + int(_quota_reserved) >= int(cap):
            print(
                f"  {C.Y}Quota {used + int(_quota_reserved)}/{cap} deposits today. Owner cap hit, skip PayMongo.{C.END}"
            )
            return False
        amount_used = float(view.get("amount_committed") or 0) + float(_quota_reserved_amount)
        if budget is not None and amount_used + amount > float(budget) + 0.001:
            print(
                f"  {C.Y}Budget PHP {amount_used + amount:.2f}/{float(budget):.2f}. Owner cap hit, skip PayMongo.{C.END}"
            )
            return False
        balance_left = None if balance is None else float(balance) - float(_quota_reserved_amount)
        if balance_left is not None and amount > balance_left + 0.001:
            print(
                f"  {C.Y}Deposit balance PHP {balance_left:.2f}; need PHP {amount:.2f}. Add balance in tracker.{C.END}"
            )
            return False
        _quota_reserved += 1
        _quota_reserved_amount = round(_quota_reserved_amount + amount, 2)
        _worker_claim_stack().append(amount)
    who = view.get("name") or view.get("hwid")
    if cap is not None:
        left = int(cap) - (used + int(_quota_reserved))
        print(f"  {C.C}Quota {who}: {used + int(_quota_reserved)}/{cap} (left {left}){C.END}")
    if budget is not None:
        print(f"  {C.C}Budget {who}: PHP {amount_used + amount:.2f}/{float(budget):.2f}{C.END}")
    if balance_left is not None:
        print(f"  {C.C}Deposit balance {who}: PHP {balance_left - amount:.2f} left after this claim{C.END}")
    return True


def worker_release_slot(amount):
    _release_worker_claim(amount)


def _worker_same_payment(a, b):
    for key in ("ref", "tid", "qr_hash", "event_id"):
        left = str((a or {}).get(key) or "").strip()
        right = str((b or {}).get(key) or "").strip()
        if left and right and left == right:
            return True
    return _worker_event_key(a) == _worker_event_key(b)


def _worker_event_payload(rec, prof):
    payload = {
        "secret": WORKER_REPORT_SECRET,
        "event_id": str(rec.get("event_id") or ""),
        "hwid": rec.get("hwid") or _machine_hwid(),
        "name": prof.get("name") or "",
        "phone": rec.get("phone") or "",
        "amount": rec.get("amount"),
        "tid": rec.get("tid") or "",
        "ref": rec.get("ref") or "",
        "qr_hash": rec.get("qr_hash") or "",
        "ts": rec.get("ts") or "",
    }
    if rec.get("status"):
        payload["status"] = rec["status"]
    return payload


def _worker_balance_cache_debit(hwid, amount):
    with _workers_cfg_lock:
        data = _workers_cfg_cache.get("data") or {}
        row = (data.get("workers") or {}).get(hwid) or {}
        balance = row.get("deposit_balance_php")
        if balance not in (None, ""):
            row["deposit_balance_php"] = round(float(balance) - float(amount), 2)
            (data.setdefault("workers", {}))[hwid] = row
            _workers_cfg_cache["data"] = data


def _worker_cache_invalidate():
    with _workers_cfg_lock:
        _workers_cfg_cache["ts"] = 0.0


def worker_commit_slot(phone, amount, tid="", ref=""):
    meta = getattr(_paymongo_local, "meta", {}) or {}
    ref = ref or meta.get("ref") or ""
    tid = tid or meta.get("tid") or ""
    rec = {
        "event_id": str(ref or tid or meta.get("qr_hash") or ""),
        "date": _ph_today(),
        "ts": datetime.now(PH_TZ).isoformat(timespec="seconds"),
        "phone": phone or "",
        "amount": float(amount or 0),
        "tid": str(tid or ""),
        "ref": str(ref or ""),
        "qr_hash": str(meta.get("qr_hash") or ""),
        "status": "submitted",
        "hwid": _machine_hwid(),
    }
    prof = worker_profile()
    is_new = True
    with _quota_lock:
        try:
            rows = _load_worker_log()
            is_new = not any(_worker_same_payment(row, rec) for row in rows)
            if is_new:
                rows.append(rec)
                _save_worker_log(rows)
        except Exception as e:
            print(f"  {C.Y}worker_sends.json skip: {e}{C.END}")
    if is_new:
        _worker_balance_cache_debit(rec["hwid"], rec["amount"])
    try:
        url = (prof.get("tracker_url") or DEFAULT_TRACKER_URL).strip().rstrip("/")
        if url:
            try:
                r = _tracker_post(url + "/api/event", json=_worker_event_payload(rec, prof), timeout=6)
                if 200 <= int(getattr(r, "status_code", 0) or 0) < 300:
                    _worker_cache_invalidate()
            except Exception:
                pass
    finally:
        _release_worker_claim(amount, payment_id=ref or tid or rec.get("qr_hash") or rec.get("event_id"))


def worker_report_status(acc, status):
    status = str(status or "").strip().lower()
    if status not in ("submitted", "pending", "succeeded", "failed", "cancelled", "unread"):
        return
    tid = str(acc.get("paymongo_tid") or "").strip()
    ref = str(acc.get("paymongo_ref") or "").strip()
    if not tid and not ref:
        return
    if acc.get("_paymongo_local_status") != status:
        with _quota_lock:
            try:
                rows = _load_worker_log()
                changed = False
                for row in rows:
                    if (tid and str(row.get("tid") or "") == tid) or (ref and str(row.get("ref") or "") == ref):
                        row["status"] = status
                        row["updated_at"] = datetime.now(PH_TZ).isoformat(timespec="seconds")
                        changed = True
                if changed:
                    _save_worker_log(rows)
            except Exception:
                pass
        acc["_paymongo_local_status"] = status
    if acc.get("_paymongo_reported_status") == status:
        return
    prof = worker_profile()
    url = (prof.get("tracker_url") or DEFAULT_TRACKER_URL).strip().rstrip("/")
    if not url:
        acc["_paymongo_reported_status"] = status
        return
    rec = {
        "event_id": ref or tid,
        "hwid": _machine_hwid(),
        "phone": acc.get("phone") or "",
        "amount": acc.get("deposit_amount"),
        "tid": tid,
        "ref": ref,
        "status": status,
        "ts": datetime.now(PH_TZ).isoformat(timespec="seconds"),
    }
    try:
        r = _tracker_post(url + "/api/event", json=_worker_event_payload(rec, prof), timeout=4)
        if 200 <= int(getattr(r, "status_code", 0) or 0) < 300:
            _worker_cache_invalidate()
            acc["_paymongo_reported_status"] = status
    except Exception:
        pass


def _worker_reconcile_rows(rows):
    unique = {}
    for row in rows or []:
        if isinstance(row, dict):
            unique[_worker_event_key(row)] = row
    candidates = [
        row for row in list(unique.values())[-200:]
        if row.get("tid") and str(row.get("status") or "submitted").lower() in ("submitted", "pending", "unread")
    ]
    if not candidates:
        return False

    def live_status(rec):
        return rec, paymongo_transfer_status(rec.get("tid"))

    changed = False
    with ThreadPoolExecutor(max_workers=max(1, min(8, len(candidates)))) as ex:
        results = list(ex.map(live_status, candidates))
    for rec, live in results:
        live = str(live or "").strip().lower()
        if live in ("succeeded", "paid", "success"):
            status = "succeeded"
        elif live in ("failed", "cancelled", "canceled"):
            status = "failed" if live == "failed" else "cancelled"
        elif live in ("pending", "processing"):
            status = "pending"
        else:
            continue
        if str(rec.get("status") or "submitted") != status:
            rec["status"] = status
            rec["updated_at"] = datetime.now(PH_TZ).isoformat(timespec="seconds")
            rec["reported_status"] = ""
            changed = True
    return changed


def worker_sync_logs():
    prof = worker_profile()
    url = (prof.get("tracker_url") or DEFAULT_TRACKER_URL).strip().rstrip("/")
    if not url:
        return
    rows = _load_worker_log()
    reconciled = _worker_reconcile_rows(rows)
    unique = {}
    for row in rows:
        if isinstance(row, dict):
            unique[_worker_event_key(row)] = row
    pending = [
        row for row in unique.values()
        if not row.get("reported_at") or str(row.get("reported_status") or "") != str(row.get("status") or "submitted")
    ]
    synced = False
    for rec in pending[-500:]:
        try:
            r = _tracker_post(url + "/api/event", json=_worker_event_payload(rec, prof), timeout=3)
            if 200 <= int(getattr(r, "status_code", 0) or 0) < 300:
                rec["reported_at"] = datetime.now(PH_TZ).isoformat(timespec="seconds")
                rec["reported_status"] = str(rec.get("status") or "submitted")
                synced = True
        except Exception:
            break
    if synced or reconciled:
        with _quota_lock:
            try:
                current = _load_worker_log()
                for rec in pending[-500:]:
                    for row in current:
                        if _worker_same_payment(row, rec):
                            row["status"] = rec.get("status") or row.get("status") or "submitted"
                            row["updated_at"] = rec.get("updated_at") or row.get("updated_at") or ""
                            if rec.get("reported_at"):
                                row["reported_at"] = rec["reported_at"]
                                row["reported_status"] = rec["reported_status"]
                            break
                    else:
                        current.append(rec)
                _save_worker_log(current)
            except Exception:
                pass
        _worker_cache_invalidate()


def worker_sync_loop():
    while True:
        try:
            worker_sync_logs()
        except Exception:
            pass
        time.sleep(15)


def worker_boot_banner():
    global _worker_sync_started
    view = worker_quota_view()
    who = view.get("name") or view.get("hwid")
    cap = view.get("daily_limit")
    cap_txt = "unlimited" if cap is None else str(cap)
    print(
        f"  Worker {who} | today {view.get('used')}/{cap_txt} | left {view.get('remaining') if view.get('remaining') is not None else 'unlimited'}"
    )
    budget = view.get("daily_budget_php")
    if budget is not None:
        print(
            f"  Deposit budget PHP {view.get('amount_used'):.2f}/{float(budget):.2f} | left {view.get('budget_remaining'):.2f}"
        )
    if view.get("deposit_balance_php") is not None:
        print(f"  Running deposit balance: PHP {view.get('balance_remaining'):.2f}")
    url = view.get("tracker_url") or DEFAULT_TRACKER_URL
    if url:
        print(f"  Tracker LAN: {url}")
        if not _worker_sync_started:
            _worker_sync_started = True
            threading.Thread(target=worker_sync_loop, daemon=True).start()
    if not view.get("enabled", True):
        if view.get("_tracker_online") is False:
            print(f"  {C.R}Owner tracker unreachable. PayMongo blocked until tracker is online.{C.END}")
        else:
            print(f"  {C.R}This PC is disabled on the owner tracker. PayMongo blocked.{C.END}")



def _norm_proxy_url(url):
    url = (url or "").strip()
    if not url:
        return ""
    if not url.startswith("http"):
        url = "http://" + url
    return url

def _proxy_dict(url):
    url = _norm_proxy_url(url)
    if not url:
        return {}
    return {"http": url, "https": url}

def _is_thordata(url):
    parsed = urllib.parse.urlparse(_norm_proxy_url(url) or "")
    user = urllib.parse.unquote(parsed.username or "")
    host = (parsed.hostname or "").lower()
    return "thordata" in host or user.startswith("td-customer-")

_pt_proxy_announced = False

def _own_proxy_url():
    """PlaytimeConsole USER_SETTINGS['proxy'] — only config.json 'proxy'."""
    cfg = load_config()
    return _norm_proxy_url(cfg.get("proxy") or "")

def _active_proxy():
    """PlaytimeConsole _active_proxy: own URL if set+enabled, else builtin ThorData."""
    cfg = load_config()
    up = _norm_proxy_url(cfg.get("proxy") or "")
    if up and cfg.get("use_own_proxy", True):
        return up
    return PT_BUILTIN_PROXY or ""

def get_proxy():
    """PlaytimeConsole get_proxy — {http,https} for requests.Session."""
    p = _active_proxy()
    return _proxy_dict(p) if p else {}

def no_proxy():
    """PlaytimeConsole no_proxy — force direct."""
    return {}

def _proxy_host(px):
    raw = ""
    if isinstance(px, dict):
        raw = px.get("http") or px.get("https") or ""
    elif isinstance(px, str):
        raw = px
    try:
        return urllib.parse.urlparse(_norm_proxy_url(raw)).hostname or ""
    except Exception:
        return ""

def _announce_pt_proxy():
    global _pt_proxy_announced
    if _pt_proxy_announced:
        return
    _pt_proxy_announced = True
    cfg = load_config()
    up = _norm_proxy_url(cfg.get("proxy") or "")
    if up and cfg.get("use_own_proxy", True):
        shown = up if len(up) <= 56 else up[:53] + "..."
        print("  Using your proxy: %s" % shown)
    else:
        print("  Using built-in proxy")

def _mask_proxy_url(url):
    raw = _norm_proxy_url(url or "")
    if not raw:
        return ""
    try:
        p = urllib.parse.urlparse(raw)
        host = p.hostname or ""
        port = (":%s" % p.port) if p.port else ""
        user = urllib.parse.unquote(p.username or "")
        if user:
            return "%s:***@%s%s" % (user, host, port)
        return "%s%s" % (host, port)
    except Exception:
        return raw[:56]

def _parse_pasted_proxy(raw):
    raw = (raw or "").strip().strip('"').strip("'")
    if not raw:
        return ""
    low = raw.lower()
    if low.startswith("socks5://") or low.startswith("socks4://"):
        return raw
    if "://" in raw:
        return _norm_proxy_url(raw)
    if "@" not in raw and raw.count(":") >= 3:
        host, port, user, password = raw.split(":", 3)
        host, port, user, password = host.strip(), port.strip(), user.strip(), password.strip()
        if host and port.isdigit() and user:
            user_q = urllib.parse.quote(user, safe="-._")
            pw_q = urllib.parse.quote(password, safe="")
            return "http://%s:%s@%s:%s" % (user_q, pw_q, host, port)
    return _norm_proxy_url(raw)

def _thordata_missing_ph(url):
    if not _is_thordata(url):
        return False
    try:
        user = urllib.parse.unquote(urllib.parse.urlparse(_norm_proxy_url(url)).username or "")
    except Exception:
        return False
    return "-country-ph" not in user.lower()

def _proxy_status_line():
    cfg = load_config()
    up = _norm_proxy_url(cfg.get("proxy") or "")
    if up and cfg.get("use_own_proxy", True):
        if PT_BUILTIN_PROXY and _norm_proxy_url(PT_BUILTIN_PROXY) != up:
            return "own + built-in", _mask_proxy_url(up) + " + " + _mask_proxy_url(PT_BUILTIN_PROXY)
        return "own", _mask_proxy_url(up)
    return "built-in", _mask_proxy_url(PT_BUILTIN_PROXY)

def _cf_label(src=None):
    src = src or cf_source_name()
    return {"solverify": "Solverify", "capsolver": "CapSolver", "farm": "Farm"}.get(src, src)

def load_proxies():
    cfg = load_config()
    up = _norm_proxy_url(cfg.get("proxy") or "")
    out = []
    if up and cfg.get("use_own_proxy", True):
        out.append(_proxy_dict(up))
    builtin = _norm_proxy_url(PT_BUILTIN_PROXY)
    if builtin and builtin != up:
        out.append(_proxy_dict(builtin))
    return out

def next_proxy():
    """Round-robin proxies.txt (ThorData + PacketStream). Thread-safe."""
    global _proxy_index
    proxies = load_proxies()
    if not proxies:
        p = get_proxy()
        return p or None
    with _proxy_lock:
        p = proxies[_proxy_index % len(proxies)]
        _proxy_index += 1
    return p

def load_proxy():
    """Next rotating gateway dict (or None)."""
    return next_proxy()

def _is_capsolver(raw):
    return "capsolver.com" in (raw or "").lower()


def sticky_proxy(base, label=None):
    """ThorData -sessid-. CapSolver username -s_LABEL. PacketStream password _session-."""
    if not base:
        return None
    raw = base.get("http") or base.get("https") or ""
    if not raw:
        return None
    parsed = urllib.parse.urlparse(raw)
    if not parsed.hostname or not parsed.username:
        return base
    if not label:
        return base
    user = urllib.parse.unquote(parsed.username)
    password = urllib.parse.unquote(parsed.password or "")
    safe = re.sub(r"[^A-Za-z0-9]", "", str(label))[:20] or "acct"
    if _is_thordata(raw):
        user = re.sub(r"-sessid-[A-Za-z0-9]+", "", user)
        user = re.sub(r"-sesstime-\d+", "", user)
        user = "%s-sessid-%s" % (user, safe)
    elif _is_capsolver(raw):
        gen = "-session_" in user or "-rotate_" in user
        user = re.sub(r"-s_[A-Za-z0-9]+", "", user)
        user = re.sub(r"-session_[A-Za-z0-9]+", "", user)
        user = user.rstrip("-")
        if "-r_" not in user and "-rotate_" not in user:
            user = user + "-r_60m"
        if gen:
            user = "%s-session_%s" % (user, safe)
        else:
            user = "%s-s_%s" % (user, safe)
    else:
        password = re.sub(r"_session-[A-Za-z0-9]+$", "", password)
        password = f"{password}_session-{safe}"
    user_q = urllib.parse.quote(user, safe="-_.")
    pw_q = urllib.parse.quote(password, safe="")
    port = f":{parsed.port}" if parsed.port else ""
    url = f"{parsed.scheme}://{user_q}:{pw_q}@{parsed.hostname}{port}"
    return {"http": url, "https": url}

def assign_proxy(phone, proxies):
    if proxies:
        global _proxy_index
        with _proxy_lock:
            p = proxies[_proxy_index % len(proxies)]
            _proxy_index += 1
        return sticky_proxy(p, phone_key(phone))
    p = get_proxy()
    return sticky_proxy(p, phone_key(phone)) if p else None

def open_pt_session(phone=None, quiet=False):
    """One sticky exit per account on the active gateway (PacketStream or ThorData)."""
    _announce_pt_proxy()
    base = get_proxy() or next_proxy()
    px = sticky_proxy(base, phone_key(phone)) if (base and phone) else (base or None)
    session = make_session(px)
    host = _proxy_host(px) or "direct"
    if not quiet and phone:
        print("  %s proxy=%s" % (phone, host))
    return session, px, host

def open_rotate_session(phone, fallback=None, n=0):
    """Fresh sticky session. Login itself is the probe."""
    base = next_proxy() or fallback or get_proxy()
    label = "%sr%s%s" % (phone_key(phone), n, random.randint(1000, 99999))
    use_proxy = sticky_proxy(base, label) if base else None
    return make_session(use_proxy), use_proxy, label

def ws_proxy_kwargs(proxy):
    """PlaytimeConsole get_ws_proxy — host/port (default 8000) + optional auth."""
    if not proxy:
        return {}
    raw = proxy.get("http") or proxy.get("https") or ""
    parsed = urllib.parse.urlparse(raw)
    if not parsed.hostname:
        return {}
    kw = {
        "http_proxy_host": parsed.hostname,
        "http_proxy_port": int(parsed.port or 8000),
        "proxy_type": "http",
    }
    if parsed.username:
        kw["http_proxy_auth"] = (
            urllib.parse.unquote(parsed.username),
            urllib.parse.unquote(parsed.password or ""),
        )
    return kw

def pp_ws_connect(ws_url, headers, timeout=10):
    """PlaytimeConsole _pp_ws_connect: PP baccarat WS is DIRECT. One proxy cannot hold many WS tunnels."""
    import websocket
    return websocket.create_connection(ws_url, timeout=timeout, header=headers)


def _ws_timeout(exc):
    return isinstance(exc, (socket.timeout, TimeoutError)) or "timed out" in str(exc).lower()


def _ip_is_taken(ip, used_ips, ip_lock):
    """True if this exit IP is already assigned (local batch or global)."""
    if not ip:
        return True
    with _proxy_lock:
        if ip in _global_used_ips:
            return True
    if used_ips is not None and ip_lock is not None:
        with ip_lock:
            if ip in used_ips:
                return True
    return False

def _claim_ip_once(ip, used_ips, ip_lock, proxy):
    """Claim only if still free. Stops two logins grabbing one IP at the same time."""
    if not ip:
        return False
    with _proxy_lock:
        if ip in _global_used_ips:
            return False
        if used_ips is not None and ip in used_ips:
            return False
        _global_used_ips.add(ip)
        if used_ips is not None:
            used_ips.add(ip)
        if proxy:
            _ip_to_proxy[ip] = proxy
    return True

def _claim_ip(ip, used_ips, ip_lock, proxy):
    if ip == "direct":
        return
    with _proxy_lock:
        _global_used_ips.add(ip)
        if proxy:
            _ip_to_proxy[ip] = proxy
    if used_ips is not None and ip_lock is not None:
        with ip_lock:
            used_ips.add(ip)

def _release_ip(ip, used_ips=None):
    """Free an exit IP so the next account in a bulk run can reuse it."""
    if not ip or ip == "direct":
        return
    with _proxy_lock:
        _global_used_ips.discard(ip)
        if used_ips is not None:
            used_ips.discard(ip)

@_timed("ip.unique_session")
def open_unique_session(phone, fallback=None, used_ips=None, ip_lock=None, allow_shared=True, probe_site=True, quiet=False, ip_timeout=10, native=False, android_ver=None, sticky_salt=0, overall_timeout=60, allow_direct=True):
    """Rotate sticky labels until a healthy exit IP is available, with optional strict proxy mode."""
    _announce_pt_proxy()
    proxies = load_proxies()
    last = None
    max_tries = max(12, len(proxies) * 3) if proxies else 6
    salt = int(sticky_salt or 0)
    deadline = time.monotonic() + max(1, float(overall_timeout or 120))

    for n in range(max_tries):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        if proxies:
            base = next_proxy()
        else:
            base = fallback or get_proxy()
        spin = n + salt
        label = ("%sx%s%s" % (phone_key(phone), spin, random.randint(10, 99))) if spin else phone_key(phone)
        use_proxy = sticky_proxy(base, label) if base else None
        session = make_session(use_proxy, native=native, android_ver=android_ver)
        if probe_site:
            with ThreadPoolExecutor(max_workers=2) as ex:
                fut_ip = ex.submit(check_exit_ip, session, timeout=max(0.1, min(ip_timeout, remaining)))
                fut_site = ex.submit(proxy_reaches_site, session, timeout=max(0.1, min(10, remaining)))
                ip = fut_ip.result() or "direct"
                site_ok = fut_site.result()
        else:
            ip = check_exit_ip(session, timeout=max(0.1, min(ip_timeout, remaining))) or "direct"
            site_ok = True

        if ip == "direct":
            if allow_direct:
                last = (session, use_proxy, ip)
            continue
        if ip in _dead_ips:
            last = (session, use_proxy, ip)
            continue
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            last = (session, use_proxy, ip)
            break
        if probe_site and not site_ok:
            remember_dead_ip(ip)
            last = (session, use_proxy, ip)
            if not quiet:
                print(f"  {phone} IP {ip} blocked, rotating")
            continue
        if _ip_is_taken(ip, used_ips, ip_lock):
            last = (session, use_proxy, ip)
            if not quiet:
                print(f"  {phone} IP {ip} already used, rotating")
            if allow_shared and n == max_tries - 1:
                break
            continue
        if not _claim_ip_once(ip, used_ips, ip_lock, use_proxy):
            last = (session, use_proxy, ip)
            continue
        if not quiet:
            print(f"  {phone} unique IP={ip}")
        return session, use_proxy, ip

    if last and not allow_shared:
        raise RuntimeError("No healthy unused proxy IP available")
    if last:
        _claim_ip(last[2], used_ips, ip_lock, last[1])
        if not quiet:
            print(f"  {C.Y}{phone} could not get unique IP, using {last[2]}{C.END}")
        return last
    if not allow_direct:
        raise RuntimeError("No healthy proxy connection available")
    fb = fallback or get_proxy()
    return make_session(fb, native=native, android_ver=android_ver), fb, "direct"


def rotate_account_ip(acc, tag="", verify=True):
    """Force a new exit IP via sticky session on the same gateway."""
    phone = acc.get("phone") or "acct"
    base = acc.get("proxy") if isinstance(acc.get("proxy"), dict) else None
    if not base:
        base = load_proxy() or get_proxy()
    if not base and acc.get("session") and acc["session"].proxies:
        base = {
            "http": acc["session"].proxies.get("http"),
            "https": acc["session"].proxies.get("https"),
        }
    if not base:
        print(f"  {phone} no proxy to rotate")
        return acc.get("ip")

    old_ip = acc.get("ip")
    label = f"{phone_key(phone)}r{tag}{random.randint(1000, 9999)}"
    use_proxy = sticky_proxy(base, label)
    session = make_session(use_proxy)
    ip = old_ip
    if verify:
        ip = check_exit_ip(session) or "direct"
        if ip == old_ip or ip == "direct" or ip in _dead_ips:
            label = f"{phone_key(phone)}r{tag}{random.randint(10000, 99999)}"
            use_proxy = sticky_proxy(base, label)
            session = make_session(use_proxy)
            ip = check_exit_ip(session) or "direct"
    else:
        ip = f"sticky-{label[-8:]}"

    acc["session"] = session
    acc["proxy"] = use_proxy
    acc["ip"] = ip
    acc.pop("jsession", None)
    acc.pop("table_id", None)
    acc.pop("ws", None)
    acc.pop("u_id", None)
    print(f"  {phone} round IP {old_ip or '?'} -> {ip}")
    return ip

def random_delay(cfg):
    time.sleep(random.uniform(cfg.get("delay_min", 2), cfg.get("delay_max", 5)))

def _okhttp_ident(android_ver=None):
    v = str(android_ver or "13").split(".")[0]
    return {
        "7": "okhttp4_android_7",
        "8": "okhttp4_android_8",
        "9": "okhttp4_android_9",
        "10": "okhttp4_android_10",
        "11": "okhttp4_android_11",
        "12": "okhttp4_android_12",
        "13": "okhttp4_android_13",
        "14": "okhttp4_android_13",
        "15": "okhttp4_android_13",
    }.get(v, "okhttp4_android_13")


class NativeOkhttpSession:
    """tls_client okhttp4 Android JA3. Same .get/.post/.proxies surface as requests."""

    def __init__(self, android_ver=None):
        import tls_client
        self._s = tls_client.Session(
            client_identifier=_okhttp_ident(android_ver),
            random_tls_extension_order=True,
        )
        self.headers = self._s.headers
        self.headers.clear()
        self.headers.update({
            "User-Agent": NATIVE_UA,
            "Accept": "*/*",
            "Accept-Language": "en-PH,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Cache-Control": "no-cache",
        })
        if not isinstance(self._s.proxies, dict):
            self._s.proxies = {}
        self.proxies = self._s.proxies
        self.cookies = self._s.cookies
        self.trust_env = False
        self.verify = False
        self._login_net_fail = False
        self._last_net_error = ""

    def get(self, url, **kw):
        kw.pop("verify", None)
        timeout = kw.pop("timeout", 15)
        headers = kw.pop("headers", None)
        h = dict(self.headers)
        if headers:
            h.update(headers)
        try:
            return self._s.get(
                url,
                headers=h,
                timeout=timeout,
                insecure_skip_verify=True,
                allow_redirects=kw.get("allow_redirects", True),
            )
        except Exception as e:
            if "HTTP response to HTTPS" not in str(e):
                raise
            return self._plain().get(
                url, headers=h, timeout=timeout,
                allow_redirects=kw.get("allow_redirects", True),
            )

    def post(self, url, data=None, json=None, **kw):
        kw.pop("verify", None)
        timeout = kw.pop("timeout", 15)
        headers = kw.pop("headers", None)
        h = dict(self.headers)
        if headers:
            h.update(headers)
        try:
            return self._s.post(
                url,
                data=data,
                json=json,
                headers=h,
                timeout=timeout,
                insecure_skip_verify=True,
                allow_redirects=kw.get("allow_redirects", False),
            )
        except Exception as e:
            if "HTTP response to HTTPS" not in str(e):
                raise
            return self._plain().post(
                url, data=data, json=json, headers=h, timeout=timeout,
                allow_redirects=kw.get("allow_redirects", False),
            )

    def _plain(self):
        s = getattr(self, "_plain_s", None)
        if s is None:
            s = requests.Session()
            s.trust_env = False
            s.verify = False
            self._plain_s = s
        s.headers.update(dict(self.headers))
        if isinstance(self.proxies, dict):
            s.proxies = dict(self.proxies)
        return s


def make_session(proxy=None, native=False, android_ver=None):
    if native:
        try:
            s = NativeOkhttpSession(android_ver)
        except Exception:
            s = requests.Session()
            s.headers.update({
                "User-Agent": NATIVE_UA,
                "Accept": "*/*",
                "Accept-Language": "en-PH,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Cache-Control": "no-cache",
            })
            s.trust_env = False
            s.verify = False
        if proxy:
            if not isinstance(s.proxies, dict):
                s.proxies = {}
            s.proxies.update(proxy)
        return s
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Origin": "https://www.ptgaming.ph",
        "Referer": "https://www.ptgaming.ph/",
    })
    if proxy:
        s.proxies.update(proxy)
    s.trust_env = False
    s.verify = False
    return s

def check_exit_ip(session, timeout=10):
    try:
        r = session.get("https://api.ipify.org", timeout=timeout)
        if r.status_code == 200:
            return r.text.strip()
    except Exception:
        pass
    return None

def remember_dead_ip(ip):
    if not ip or ip == "direct" or ip in _dead_ips:
        return
    _dead_ips.add(ip)
    try:
        with open(DEAD_IP_FILE, "a", encoding="utf-8") as f:
            f.write(ip + "\n")
    except Exception:
        pass

def load_dead_ips():
    if not os.path.exists(DEAD_IP_FILE):
        return
    try:
        with open(DEAD_IP_FILE, "r", encoding="utf-8") as f:
            for line in f:
                ip = line.strip()
                if ip:
                    _dead_ips.add(ip)
    except Exception:
        pass

def _cf_wall(resp):
    """Cloudflare challenge HTML. The game API itself answers JSON."""
    if resp is None:
        return False
    try:
        status = int(resp.status_code)
    except Exception:
        return False
    if status not in (403, 503, 520, 521, 522, 523, 524):
        return False
    try:
        body = resp.text or ""
    except Exception:
        body = ""
    low = body[:1500].lower()
    if "cloudflare" in low or "attention required" in low or "cf-ray" in low:
        return True
    return status == 403 and body.lstrip().startswith("<")


def proxy_reaches_site(session, timeout=10):
    """True only if this proxy can POST the game API, not just ipify."""
    try:
        r = session.post(BASE_URL + "/api/v2/jili/backhall", data={"token": "0"}, timeout=timeout)
        if r is None or r.status_code == 502 or _cf_wall(r):
            return False
        return True
    except Exception:
        return False

load_dead_ips()

def _set_session_proxy(session, px):
    """Write proxies into tls_client / requests. Rebind of session.proxies misses NativeOkhttpSession._s."""
    d = dict(px or {})
    inner = getattr(session, "_s", None)
    if inner is not None:
        cur = getattr(inner, "proxies", None)
        if not isinstance(cur, dict):
            inner.proxies = {}
            cur = inner.proxies
        cur.clear()
        cur.update(d)
        session.proxies = cur
        return
    cur = getattr(session, "proxies", None)
    if isinstance(cur, dict):
        cur.clear()
        cur.update(d)
    else:
        session.proxies = d


def _sticky_offline_err(err):
    blob = str(err or "").lower()
    if "502" not in blob and "sticky" not in blob:
        return False
    return (
        "sticky session" in blob
        or "proxy responded with non 200" in blob
        or "selected session" in blob
    )


def _fresh_sticky_on_session(session):
    raw = ""
    px = getattr(session, "proxies", None)
    if isinstance(px, dict):
        raw = px.get("http") or px.get("https") or ""
    base = {"http": raw, "https": raw} if raw else (get_proxy() or {})
    if not base:
        return False
    label = "r%s" % random.randint(10000, 999999)
    nxt = sticky_proxy(base, label)
    if not nxt:
        return False
    _set_session_proxy(session, nxt)
    return True


def _pp_browser_get(browser, url, pt_session, allow_redirects=True, timeout=(6, 12)):
    """Same sticky/proxy refresh as post_signed. No direct IP — GameLaunch 403s off PH."""
    last = None
    for _t in range(3):
        try:
            r = browser.get(url, allow_redirects=allow_redirects, timeout=timeout)
            if r is not None:
                return r
        except Exception as e:
            last = e
            if _sticky_offline_err(e) and _t < 2:
                _fresh_sticky_on_session(pt_session)
                _fresh_sticky_on_session(browser)
            elif _t < 2:
                nxt = get_proxy()
                if nxt:
                    _set_session_proxy(pt_session, nxt)
                    _set_session_proxy(browser, nxt)
            time.sleep(0.25)
    if last:
        raise last
    return None


def _http_slot_count():
    try:
        return max(4, min(128, int(os.environ.get("PT_GLOBAL_HTTP_SLOTS") or "48")))
    except (TypeError, ValueError):
        return 48


@contextlib.contextmanager
def _shared_http_slot():
    count = _http_slot_count()
    root = os.environ.get("PT_SHARED_RUNTIME_DIR") or ("/dev/shm" if os.name == "posix" else os.environ.get("TEMP") or ".")
    directory = os.path.join(root, "justine_http_slots")
    os.makedirs(directory, exist_ok=True)
    acquired = None
    try:
        while acquired is None:
            for index in range(count):
                path = os.path.join(directory, "%02d.lock" % index)
                handle = open(path, "a+b")
                try:
                    if os.name == "nt":
                        import msvcrt
                        handle.seek(0, os.SEEK_END)
                        if handle.tell() == 0:
                            handle.write(b"\0")
                            handle.flush()
                        handle.seek(0)
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    acquired = handle
                    break
                except (OSError, BlockingIOError):
                    handle.close()
            if acquired is None:
                time.sleep(0.02 + random.random() * 0.03)
        yield
    finally:
        if acquired is not None:
            try:
                acquired.close()
            except OSError:
                pass


@_timed("http.post_signed")
def post_signed(session, path, body, extra_headers=None, max_retry=3, timeout=15, require_s=False):
    """PlaytimeConsole PT._sp: 6 tries, 429 backoff 2+_t*2, fail → refresh get_proxy(), then no_proxy."""
    n = 6 if max_retry >= 3 else max(1, max_retry)
    cf_left = 2
    _t = 0
    while _t < n:
        ts = str(int(time.time()))
        terminal = str((extra_headers or {}).get("terminal") or "128")
        sign_params = dict(body)
        sign_params["terminal"] = terminal
        sign_params["ts"] = ts
        sign = make_sign(sign_params)
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "ts": ts,
            "sign": sign,
            "terminal": terminal,
            "client-version": "2.10.5",
        }
        if extra_headers:
            headers.update(extra_headers)
        if require_s or headers.get("User-Agent") == NATIVE_UA:
            headers["s"] = md5(sign)
        try:
            with _shared_http_slot():
                r = session.post(BASE_URL + path, data=body, headers=headers, timeout=timeout)
            if r is None:
                session._last_net_error = "post returned None"
                _t += 1
                continue
            session._last_net_error = "http %s" % r.status_code
            if r.status_code == 429:
                time.sleep(2 + _t * 2)
                _t += 1
                continue
            if _cf_wall(r):
                session._last_net_error = "cloudflare %s" % r.status_code
                try:
                    bad_ip = check_exit_ip(session, timeout=4)
                except Exception:
                    bad_ip = ""
                if bad_ip:
                    remember_dead_ip(bad_ip)
                if cf_left > 0:
                    cf_left -= 1
                    _fresh_sticky_on_session(session)
                    time.sleep(0.3)
                    _t += 1
                    if _t >= n:
                        n = _t + 1
                    continue
                return None
            return r
        except Exception as e:
            session._last_net_error = "%s: %s" % (type(e).__name__, e or "empty")
            if _t >= n - 1:
                print(f"  request error {path}: {session._last_net_error[:160]}")
            if _sticky_offline_err(e) and _t < n - 1:
                _fresh_sticky_on_session(session)
            elif _t < 4:
                _set_session_proxy(session, get_proxy())
            elif _t == 4:
                _set_session_proxy(session, no_proxy())
            else:
                break
            time.sleep(1)
            _t += 1
    if not getattr(session, "_last_net_error", ""):
        session._last_net_error = "no response"
    return None

@_timed("http.post_json")
def post_json(session, path, body, token, suid, device_id, extra_headers=None, max_retry=6, timeout=20, deadline=None):
    headers = {
        "Content-Type": "application/json",
        "token": token,
        "dudd": device_id,
        "suid": suid,
        "terminal": "128",
        "client-version": "2.10.4",
    }
    if extra_headers:
        headers.update(extra_headers)
    last = None
    tries = max(1, int(max_retry or 6))
    for _t in range(tries):
        request_timeout = timeout
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            request_timeout = max(0.1, min(timeout, remaining))
        try:
            with _shared_http_slot():
                r = session.post(BASE_URL + path, json=body, headers=headers, timeout=request_timeout)
            if r is not None:
                return r
        except Exception as e:
            last = e
            if _sticky_offline_err(e) and _t < tries - 1:
                _fresh_sticky_on_session(session)
            elif _t < min(4, tries - 1):
                _set_session_proxy(session, get_proxy())
            elif _t == 4 and _t < tries - 1:
                _set_session_proxy(session, no_proxy())
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(1, remaining))
            else:
                time.sleep(1)
    if last:
        raise last
    return None

def capsolver_proxy_fields():
    proxy = get_proxy()
    if not proxy:
        return None
    parsed = urllib.parse.urlparse(proxy.get("http") or "")
    if not parsed.hostname:
        return None
    fields = {
        "proxyType": "http",
        "proxyAddress": parsed.hostname,
        "proxyPort": parsed.port or 8000,
    }
    if parsed.username:
        fields["proxyLogin"] = urllib.parse.unquote(parsed.username)
    if parsed.password:
        fields["proxyPassword"] = urllib.parse.unquote(parsed.password)
    return fields

_SV_SEM = __import__("threading").Semaphore(4)
_CAP_SEM = __import__("threading").Semaphore(20)

@_timed("captcha.solverify")
def get_cf_token_solverify(site_key=None, page_url=None, retries=3, quiet=False, max_seconds=None):
    """PlaytimeConsole solve_ts: Solverify type=turnstile, websiteURL=CFG origin."""
    site_key = site_key or WITHDRAW_SITE_KEY
    try:
        cfg = load_config() or {}
    except Exception:
        cfg = {}
    key = str(cfg.get("solverify_key") or "").strip() or SOLVERIFY_KEY or ""
    if not key:
        return None
    url = str(cfg.get("solverify_url") or "").strip().rstrip("/") or SOLVERIFY_URL
    s = requests.Session()
    s.trust_env = False
    s.proxies = {"http": None, "https": None}
    try:
        with _SV_SEM:
            return _solverify_solve(s, key, site_key, ORIGIN_URL, retries, quiet, url=url, max_seconds=max_seconds)
    finally:
        try:
            s.close()
        except Exception:
            pass
    return None

_SV_RETRYABLE = (
    "network_timeout",
    "error_timeout",
    "error_no_capacity",
    "error_internal",
    "error_task_failed",
    "error_task_creation_failed",
    "timeout",
)


def _sv_err(blob):
    if not isinstance(blob, dict):
        return True, "", str(blob)[:160]
    code = str(blob.get("errorCode") or "").strip()
    desc = str(blob.get("errorDescription") or "").strip()
    eid = blob.get("errorId", 0)
    return eid not in (0, None), code, desc


def _sv_retryable(code, desc):
    blob = ("%s %s" % (code, desc)).lower()
    return any(k in blob for k in _SV_RETRYABLE)


def _solverify_solve(s, key, site_key, page_url, retries, quiet, url=None, max_seconds=None):
    """Match PlaytimeConsole solve_ts: createTask type=turnstile, poll 65 x 2s."""
    page_url = ORIGIN_URL
    url = (url or SOLVERIFY_URL).rstrip("/")
    s.trust_env = False
    s.proxies = {"http": None, "https": None}
    s.headers["Content-Type"] = "application/json"
    deadline = time.monotonic() + float(max_seconds) if max_seconds is not None else None
    for attempt in range(1, max(1, int(retries or 3)) + 1):
        left = None if deadline is None else deadline - time.monotonic()
        if left is not None and left <= 0:
            return None
        try:
            cr = s.post(
                url + "/createTask",
                json={
                    "clientKey": key,
                    "task": {
                        "type": "turnstile",
                        "websiteURL": page_url,
                        "websiteKey": site_key,
                    },
                },
                timeout=30 if left is None else max(0.1, min(30, left)),
            )
            r = cr.json()
        except Exception as e:
            if not quiet:
                print(f"  Solverify create: {e}")
            time.sleep(1.5)
            continue
        bad, code, desc = _sv_err(r)
        tid = r.get("taskId") if isinstance(r, dict) else None
        if bad or not tid:
            if not quiet:
                print(f"  Solverify create: {desc or code or r}")
            time.sleep(1.2 * attempt)
            continue
        for _poll in range(65):
            left = None if deadline is None else deadline - time.monotonic()
            if left is not None and left <= 0:
                return None
            time.sleep(2 if left is None else min(2, max(0, left)))
            left = None if deadline is None else deadline - time.monotonic()
            if left is not None and left <= 0:
                return None
            try:
                pr = s.post(
                    url + "/getTaskResult",
                    json={"clientKey": key, "taskId": tid},
                    timeout=15 if left is None else max(0.1, min(15, left)),
                )
                r2 = pr.json()
            except Exception as e:
                if not quiet:
                    print(f"  Solverify poll: {e}")
                continue
            st = r2.get("status")
            pbad, pcode, pdesc = _sv_err(r2)
            if st in ("completed", "ready"):
                sol = r2.get("solution") or {}
                tok = sol.get("value") or sol.get("token") or ""
                if tok:
                    if not quiet:
                        print(f"  {C.G}Solverify token{C.END}")
                    return tok
                break
            if st == "failed" or pbad:
                if not quiet:
                    print("  Solverify failed — new task")
                break
        time.sleep(1.2 * attempt)
    return None

@_timed("captcha.capsolver")
def get_cf_token_capsolver(site_key=None, page_url=None, use_proxy=False, proxy_dict=None, max_retries=3, quiet=False, max_seconds=None):
    """Builtin CapSolver. Direct to api.capsolver.com — never PacketStream / env proxy."""
    site_key = site_key or SITE_KEY
    page_url = page_url or PAGE_URL
    key = ""
    try:
        key = str((load_config() or {}).get("capsolver_key") or "").strip()
    except Exception:
        key = ""
    if not key:
        key = CAPSOLVER_KEY or ""
    if not key:
        if not quiet:
            print("  CapSolver: no key")
        return None
    with _CAP_SEM:
        return _capsolver_solve(key, site_key, page_url, use_proxy, proxy_dict, max_retries, quiet, max_seconds)


def _capsolver_retryable(err):
    blob = str(err or "").lower()
    return any(
        k in blob
        for k in (
            "600010",
            "bot behavior",
            "timeout",
            "service unavailable",
            "too many",
            "rate",
            "busy",
            "no slot",
            "no idle",
            "network",
            "error_task_not_found",
            "task not found",
            "task data has expired",
        )
    )


def _capsolver_solve(key, site_key, page_url, use_proxy, proxy_dict, max_retries, quiet, max_seconds=None):
    started = time.monotonic()

    def remaining():
        if max_seconds is None:
            return None
        return float(max_seconds) - (time.monotonic() - started)

    s = requests.Session()
    s.trust_env = False
    s.proxies = {"http": None, "https": None}
    s.headers["Content-Type"] = "application/json"
    try:
        for attempt in range(1, max_retries + 1):
            task = {
                "type": "AntiTurnstileTaskProxyLess",
                "websiteURL": page_url,
                "websiteKey": site_key,
            }
            fields = None
            if use_proxy and proxy_dict:
                raw = proxy_dict.get("http") or proxy_dict.get("https") or ""
                parsed = urllib.parse.urlparse(raw)
                if parsed.hostname and parsed.port:
                    fields = {
                        "proxyType": "http",
                        "proxyAddress": parsed.hostname,
                        "proxyPort": parsed.port,
                    }
                    if parsed.username:
                        fields["proxyLogin"] = urllib.parse.unquote(parsed.username)
                    if parsed.password:
                        fields["proxyPassword"] = urllib.parse.unquote(parsed.password or "")
            elif use_proxy:
                fields = capsolver_proxy_fields()
            if fields:
                task = {
                    "type": "AntiTurnstileTask",
                    "websiteURL": page_url,
                    "websiteKey": site_key,
                }
                task.update(fields)
            left = remaining()
            if left is not None and left <= 0:
                return None
            request_timeout = 30 if left is None else max(0.1, min(30, left))
            try:
                r = s.post(
                    "https://api.capsolver.com/createTask",
                    json={"clientKey": key, "task": task},
                    timeout=request_timeout,
                )
                data = r.json()
            except Exception as e:
                if not quiet:
                    print(f"  CapSolver exception: {e}")
                if attempt < max_retries:
                    time.sleep(2)
                    continue
                return None
            if data.get("errorId") != 0:
                err = "%s %s" % (data.get("errorCode") or "", data.get("errorDescription") or "")
                if not quiet:
                    print(f"  CapSolver error: {err.strip()}")
                if attempt < max_retries and _capsolver_retryable(err):
                    time.sleep(2 + attempt)
                    continue
                return None
            task_id = data.get("taskId")
            if not task_id:
                if not quiet:
                    print("  CapSolver error: no taskId")
                return None
            for _ in range(25):
                left = remaining()
                if left is not None and left <= 0:
                    return None
                time.sleep(2 if left is None else min(2, max(0, left)))
                left = remaining()
                if left is not None and left <= 0:
                    return None
                poll_timeout = 30 if left is None else max(0.1, min(30, left))
                try:
                    r2 = s.post(
                        "https://api.capsolver.com/getTaskResult",
                        json={"clientKey": key, "taskId": task_id},
                        timeout=poll_timeout,
                    )
                    res = r2.json()
                except Exception as e:
                    if not quiet:
                        print(f"  CapSolver poll: {e}")
                    continue
                if res.get("status") == "ready":
                    tok = ((res.get("solution") or {}).get("token")
                           or (res.get("solution") or {}).get("value") or "")
                    if tok:
                        if not quiet:
                            print(f"  {C.G}CapSolver token{C.END}")
                        return tok
                    break
                if res.get("errorId") not in (0, None):
                    err = "%s %s" % (res.get("errorCode") or "", res.get("errorDescription") or "")
                    if not quiet:
                        print(f"  CapSolver failed: {err.strip()}")
                    if attempt < max_retries and _capsolver_retryable(err):
                        time.sleep(2 + attempt)
                        break
                    return None
            else:
                if not quiet:
                    print("  CapSolver timeout")
                if attempt < max_retries:
                    time.sleep(2)
                    continue
        return None
    finally:
        try:
            s.close()
        except Exception:
            pass

_farm_lock = __import__("threading").Lock()
_farm_probe_lock = __import__("threading").Lock()
_farm_ok = [None, 0.0]
_farm_base_cache = ["", 0.0]
_farm_http_sess = None

def _farm_tcp_ok(timeout=0.35):
    try:
        u = urllib.parse.urlparse(farm_base_url())
        host = u.hostname or "127.0.0.1"
        port = int(u.port or (443 if (u.scheme or "").lower() == "https" else 80))
        s = socket.create_connection((host, port), timeout=timeout)
        try:
            s.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        s.close()
        return True
    except Exception:
        return False

def farm_base_url():
    """solver.py on this PC or dummy PC. config.json farm_url / env FARM_URL."""
    now = time.time()
    with _farm_lock:
        if _farm_base_cache[0] and now - _farm_base_cache[1] < 5:
            return _farm_base_cache[0]
    env = (os.environ.get("FARM_URL") or os.environ.get("CAPTCHA_FARM_URL") or "").strip()
    url = env
    if not url:
        try:
            url = str(load_config().get("farm_url") or "").strip()
        except Exception:
            url = ""
    if not url:
        url = "http://127.0.0.1:7714"
    url = url.rstrip("/")
    for suf in ("/token", "/health", "/stats"):
        if url.endswith(suf):
            url = url[: -len(suf)]
    url = url.replace("://localhost", "://127.0.0.1")
    with _farm_lock:
        _farm_base_cache[0] = url
        _farm_base_cache[1] = now
    return url

def _farm_req(method, path, timeout=2.0, json_body=None):
    """Own Session per call. Shared Session is not thread-safe (invite help stampede)."""
    url = farm_base_url() + path
    s = requests.Session()
    s.trust_env = False
    s.proxies = {"http": None, "https": None}
    s.headers["Accept"] = "application/json"
    try:
        if str(method or "GET").upper() == "POST":
            return s.post(url, json=json_body or {}, timeout=timeout)
        return s.get(url, timeout=timeout)
    finally:
        try:
            s.close()
        except Exception:
            pass

def farm_stats(timeout=2.0):
    try:
        if not _farm_tcp_ok(min(0.35, float(timeout) if timeout else 0.35)):
            return None
        r = _farm_req("GET", "/stats", timeout=timeout)
        if r is not None and r.status_code == 200:
            return r.json() or {}
    except Exception:
        return None
    return None

def farm_available():
    now = time.time()
    with _farm_lock:
        cached, ts = _farm_ok[0], _farm_ok[1]
        if cached is True and now - ts < 8:
            return True
        if cached is False and now - ts < 8:
            return False
    with _farm_probe_lock:
        now = time.time()
        with _farm_lock:
            cached, ts = _farm_ok[0], _farm_ok[1]
            if cached is True and now - ts < 8:
                return True
            if cached is False and now - ts < 8:
                return False
        ok = False
        try:
            if _farm_tcp_ok(0.35):
                r = _farm_req("GET", "/health", timeout=0.6)
                ok = r is not None and r.status_code == 200
        except Exception:
            ok = False
        with _farm_lock:
            _farm_ok[0] = ok
            _farm_ok[1] = time.time()
        return ok

def farm_stack_line(st=None):
    st = st if st is not None else farm_stats()
    if not st:
        return ""
    pools = st.get("pools") or {}
    parts = []
    for name in ("invis", "sms", "managed", "login", "bind"):
        row = pools.get(name) or {}
        parts.append("%s=%s" % (name, row.get("stacked", 0)))
    return " ".join(parts)

def wait_farm_ready(seconds=20, quiet=False):
    """Wait until solver.py answers. Returns stats or None."""
    deadline = time.time() + max(0, seconds)
    last = None
    while time.time() <= deadline:
        last = farm_stats(timeout=0.6)
        if last:
            with _farm_lock:
                _farm_ok[0] = True
                _farm_ok[1] = time.time()
            if not quiet:
                print(f"  {C.G}Farm up {farm_base_url()}  {farm_stack_line(last)}{C.END}")
            return last
        time.sleep(0.25)
    if not quiet:
        print(f"  {C.Y}Farm down {farm_base_url()}. Run solver.py / run_solver.bat on dummy PC.{C.END}")
    return None

_farm_client_label = [""]

def farm_client_label():
    if _farm_client_label[0]:
        return _farm_client_label[0]
    host = socket.gethostname() or "pc"
    tag = host
    try:
        h = get_hwid()
        if h:
            tag = "%s %s" % (host, str(h)[:10])
    except Exception:
        pass
    _farm_client_label[0] = tag
    return tag

@_timed("captcha.farm")
def get_cf_token_farm(site_key=None, page_url=None, wait_s=60, quiet=False):
    if not farm_available():
        return None
    site_key = site_key or SITE_KEY
    wait_s = max(1, int(wait_s))
    try:
        r = _farm_req(
            "POST",
            "/token",
            timeout=wait_s + 8,
            json_body={
                "sitekey": site_key,
                "url": page_url or PAGE_URL,
                "wait": wait_s,
                "client": farm_client_label(),
            },
        )
        if r is not None and r.status_code == 200:
            data = r.json() or {}
            token = data.get("token")
            if token:
                with _farm_lock:
                    _farm_ok[0] = True
                    _farm_ok[1] = time.time()
                if not quiet:
                    left = data.get("left")
                    if left is not None:
                        print(f"  {C.G}Farm token (stack {left}){C.END}")
                    else:
                        print(f"  {C.G}Farm token{C.END}")
                return token
            if not quiet:
                print(f"  {C.Y}Farm stack empty{C.END}")
            return None
    except (requests.exceptions.Timeout, requests.exceptions.ReadTimeout):
        if not quiet:
            print(f"  {C.Y}Farm wait timeout (stack empty){C.END}")
        return None
    except Exception:
        with _farm_lock:
            _farm_ok[0] = False
            _farm_ok[1] = time.time()
        if not quiet:
            print(f"  {C.Y}Farm unreachable {farm_base_url()}{C.END}")
    return None

def cf_source_name():
    src = ""
    try:
        src = str((load_config() or {}).get("cf_source") or "solverify").strip().lower()
    except Exception:
        src = "solverify"
    if src in ("farm", "farmer", "solver", "local"):
        return "farm"
    if src in ("capsolver", "cap"):
        return "capsolver"
    return "solverify"

def cf_capsolver_first():
    return cf_source_name() == "capsolver"

def get_cf_token_login(site_key=None, page_url=None, quiet=False):
    """Login CF: VPS farmer first, then CapSolver."""
    return _get_cf_token(site_key or WITHDRAW_SITE_KEY, page_url or PAGE_URL, quiet=quiet)


def get_cf_token_login_fast(site_key=None, page_url=None, quiet=False, max_seconds=75):
    site_key = site_key or WITHDRAW_SITE_KEY
    page_url = page_url or PAGE_URL
    started = time.monotonic()

    def remaining():
        if max_seconds is None:
            return None
        return float(max_seconds) - (time.monotonic() - started)

    with NATIVE_CAPTCHA_SEM:
        left = remaining()
        if left is not None and left <= 0:
            return None
        token = get_cf_token_farm(
            site_key, page_url,
            wait_s=5 if left is None else max(1, min(5, int(left))),
            quiet=quiet,
        )
        if token:
            return token
        left = remaining()
        if left is not None and left <= 0:
            return None
        token = get_cf_token_solverify(
            site_key, page_url, retries=1, quiet=quiet, max_seconds=left,
        )
        if token:
            return token
        if not quiet:
            print("  Solverify miss; trying CapSolver")
        return get_cf_token_capsolver(
            site_key, page_url, max_retries=1, quiet=quiet, max_seconds=remaining(),
        )


def get_cf_token_registration(site_key=None, page_url=None, quiet=False):
    site_key = site_key or SMS_SITE_KEY
    page_url = page_url or PAGE_URL
    token = get_cf_token_solverify(
        site_key, page_url, retries=1, quiet=quiet, max_seconds=45,
    )
    if token:
        return token
    if not quiet:
        print("  Solverify miss; trying farmer/CapSolver")
    return get_cf_token_login_fast(site_key, page_url, quiet=quiet, max_seconds=75)


def get_cf_token(site_key=None, page_url=None):
    return _get_cf_token(site_key or SITE_KEY, page_url or PAGE_URL, quiet=False)

def _get_cf_token(site_key, page_url, quiet=False):
    tok = get_cf_token_farm(site_key, page_url, wait_s=5, quiet=quiet)
    if tok:
        return tok
    if not quiet:
        print(f"  {C.Y}Farm miss; trying Solverify{C.END}")
    tok = get_cf_token_solverify(site_key, page_url, retries=1, quiet=quiet, max_seconds=45)
    if tok:
        return tok
    if not quiet:
        print(f"  {C.Y}Solverify miss; trying CapSolver{C.END}")
    tok = get_cf_token_capsolver(site_key, page_url, max_retries=1, quiet=quiet, max_seconds=35)
    if tok:
        return tok
    if not quiet:
        print(f"  {C.Y}CapSolver miss{C.END}")
    return None

def _login_needs_cf(code, msg):
    if code == 104100:
        return True
    s = str(msg or "").lower()
    return any(x in s for x in ("captcha", "turnstile", "cf-token", "cloudflare", "verify you are human"))


def _refresh_cf_headers(extra, body=None):
    cf_token = get_cf_token(SITE_KEY, PAGE_URL)
    if not cf_token:
        return False
    extra["cf-token"] = cf_token
    extra["cf-scene"] = "COMMON_MANAGED"
    if body is not None:
        body["cf-token"] = cf_token
        body["cf-scene"] = "COMMON_MANAGED"
    return True


def get_bind_tokens():
    print("  CF tokens (VPS farm, then CapSolver)...", flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        withdraw_job = pool.submit(get_cf_token_login, WITHDRAW_SITE_KEY, PAGE_URL)
        main_job = pool.submit(get_cf_token, SITE_KEY, PAGE_URL)
        return withdraw_job.result(), main_job.result()

def _numberkumag_short(phone):
    p = re.sub(r"\D", "", str(phone or ""))
    if p.startswith("63") and len(p) >= 12:
        p = p[2:]
    if p.startswith("0"):
        p = p[1:]
    return p

def load_numberkumag():
    nums = []
    if not os.path.isfile(NUMBERKUMAG_FILE):
        return nums
    with open(NUMBERKUMAG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.lower().startswith("batch"):
                continue
            p = _numberkumag_short(line)
            if len(p) >= 10:
                nums.append(p)
    return nums

def save_numberkumag(nums):
    seen = set()
    out = []
    for n in nums:
        s = _numberkumag_short(n)
        if len(s) < 10 or s in seen:
            continue
        seen.add(s)
        out.append(s)
    lines = []
    for i in range(0, len(out), NUMBERKUMAG_BATCH):
        chunk = out[i:i + NUMBERKUMAG_BATCH]
        lines.append(f"Batch {i // NUMBERKUMAG_BATCH + 1}")
        lines.extend(chunk)
        lines.append("")
    with open(NUMBERKUMAG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    return len(out)

def append_numberkumag(phone):
    """Numbers only, no token. 16 per Batch N. Thread-safe rewrite."""
    with _account_file_lock, _cross_process_account_lock():
        nums = load_numberkumag()
        short = _numberkumag_short(phone)
        if len(short) < 10:
            return 0, 0
        if short not in nums:
            nums.append(short)
        total = save_numberkumag(nums)
        batch_no = (total + NUMBERKUMAG_BATCH - 1) // NUMBERKUMAG_BATCH
        in_batch = ((total - 1) % NUMBERKUMAG_BATCH) + 1
        return batch_no, in_batch

def save_account(phone, password, token, user_id, device_id):
    line = f"{phone}|{password}|{token}|{user_id}|{device_id}|{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    with _account_file_lock, _cross_process_account_lock():
        with open(ACCOUNTS_FILE, "a", encoding="utf-8") as f:
            f.write(line)
        _update_account_json_unlocked(phone, token=token, password=password, did=device_id)
    set_login_count(phone, 1)

def save_token(phone, password, token, user_id, device_id):
    line = f"{phone}:{password}|{token}|{user_id}|{device_id}|{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    with _account_file_lock, _cross_process_account_lock():
        with open(TOKENS_FILE, "a", encoding="utf-8") as f:
            f.write(line)

def save_session(phone, session, token, suid, device_id):
    os.makedirs(SESSIONS_DIR, exist_ok=True)
    cookies = {}
    jar = getattr(session, "cookies", None)
    if jar is not None:
        try:
            cookies = requests.utils.dict_from_cookiejar(jar)
        except Exception:
            try:
                cookies = dict(jar)
            except Exception:
                cookies = {}
    data = {
        "token": token,
        "suid": suid,
        "device_id": device_id,
        "cookies": cookies,
    }
    with _account_file_lock, _cross_process_account_lock():
        for name in _session_name_candidates(phone):
            path = os.path.join(SESSIONS_DIR, f"{name}.json")
            temporary = path + ".%s.%s.tmp" % (os.getpid(), threading.get_ident())
            with open(temporary, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(temporary, path)
        _update_account_json_unlocked(phone, token=token, did=device_id, suid=suid)

def _session_name_candidates(phone):
    pk = phone_key(phone)
    names = [normalize_phone(phone)]
    if pk and not str(pk).startswith("0"):
        names.append("0" + pk)
    names.extend([pk, phone])
    seen = set()
    out = []
    for name in names:
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def load_session(phone):
    with _account_file_lock:
        for name in _session_name_candidates(phone):
            path = os.path.join(SESSIONS_DIR, f"{name}.json")
            if not os.path.exists(path):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                continue
    return None


def load_session_candidates(phone):
    """All saved session variants. 0-prefix first (pre-CF token), then 10-digit."""
    found = []
    seen_tok = set()
    with _account_file_lock:
        for name in _session_name_candidates(phone):
            path = os.path.join(SESSIONS_DIR, f"{name}.json")
            if not os.path.exists(path):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue
            tok = data.get("token") or ""
            if not tok or tok in seen_tok:
                continue
            seen_tok.add(tok)
            found.append(data)
    return found

def account_logins(phone):
    row = load_accounts_json().get(phone_no_zero(phone)) or {}
    try:
        return int(row.get("logins") or 0)
    except Exception:
        return 0

def set_login_count(phone, n):
    with _account_file_lock, _cross_process_account_lock():
        data = _load_accounts_json_unlocked()
        key = phone_no_zero(phone)
        row = data.get(key) or {}
        try:
            cur = int(row.get("logins") or 0)
        except Exception:
            cur = 0
        if n > cur:
            row["logins"] = n
            data[key] = row
            _save_accounts_json_unlocked(data)

def load_accounts():
    with _account_file_lock, _cross_process_account_lock():
        if not os.path.exists(ACCOUNTS_FILE):
            return []
        accounts = []
        with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|")
                if len(parts) >= 2:
                    accounts.append({
                        "phone": parts[0],
                        "password": parts[1],
                        "token": parts[2] if len(parts) > 2 else "",
                        "user_id": parts[3] if len(parts) > 3 else "",
                        "device_id": parts[4] if len(parts) > 4 else generate_device_id(),
                    })
        return accounts


def _save_accounts_json_unlocked(accounts_dict):
    temporary = ACCOUNTS_JSON + ".%s.%s.tmp" % (os.getpid(), threading.get_ident())
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(accounts_dict, f, indent=2)
    os.replace(temporary, ACCOUNTS_JSON)
    try:
        mtime_ns = os.stat(ACCOUNTS_JSON).st_mtime_ns
    except OSError:
        mtime_ns = None
    _accounts_json_cache["mtime_ns"] = mtime_ns
    _accounts_json_cache["data"] = copy.deepcopy(accounts_dict)


def save_accounts_json(accounts_dict):
    """Save accounts in friend's JSON format."""
    with _account_file_lock, _cross_process_account_lock():
        _save_accounts_json_unlocked(accounts_dict)


def _load_accounts_json_unlocked():
    try:
        mtime_ns = os.stat(ACCOUNTS_JSON).st_mtime_ns
    except OSError:
        mtime_ns = None
    cached = _accounts_json_cache["data"]
    if cached is not None and mtime_ns == _accounts_json_cache["mtime_ns"]:
        return copy.deepcopy(cached)
    data = {}
    if mtime_ns is not None:
        try:
            with open(ACCOUNTS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    _accounts_json_cache["mtime_ns"] = mtime_ns
    _accounts_json_cache["data"] = copy.deepcopy(data)
    return data


def load_accounts_json():
    """Load accounts from JSON format. Returns dict keyed by phone."""
    with _account_file_lock:
        return _load_accounts_json_unlocked()


def _apply_account_json(data, phone, token=None, password=None, balance=None, did=None, suid=None, extra=None):
    key = phone_no_zero(phone)
    row = data.setdefault(key, {})
    if token is not None:
        row["token"] = token
    if password is not None:
        row["password"] = password
    if balance is not None:
        row["balance"] = balance
    if did is not None:
        row["did"] = did
    if suid is not None:
        row["suid"] = suid
    if extra:
        for k, v in extra.items():
            if v is not None:
                row[k] = v


def _update_account_json_unlocked(phone, token=None, password=None, balance=None, did=None, suid=None, extra=None):
    data = _load_accounts_json_unlocked()
    _apply_account_json(data, phone, token, password, balance, did, suid, extra)
    _save_accounts_json_unlocked(data)


def update_account_json(phone, token=None, password=None, balance=None, did=None, suid=None, extra=None):
    """Update or add one account in JSON file."""
    with _account_file_lock, _cross_process_account_lock():
        _update_account_json_unlocked(phone, token, password, balance, did, suid, extra)


def update_accounts_json(changes):
    """Apply independent account changes with one read and one write."""
    if not changes:
        return
    with _account_file_lock, _cross_process_account_lock():
        data = _load_accounts_json_unlocked()
        for phone, fields in changes.items():
            fields = fields or {}
            _apply_account_json(
                data,
                phone,
                token=fields.get("token"),
                password=fields.get("password"),
                balance=fields.get("balance"),
                did=fields.get("did"),
                suid=fields.get("suid"),
                extra=fields.get("extra"),
            )
        _save_accounts_json_unlocked(data)

def export_accounts_to_json():
    """Convert accounts.txt to accounts.json format."""
    accounts = load_accounts()
    data = {}
    for acc in accounts:
        key = phone_no_zero(acc["phone"])
        sess = load_session(acc["phone"])
        data[key] = {
            "token": acc.get("token", ""),
            "password": acc.get("password", ""),
            "balance": 0,
            "did": acc.get("device_id", ""),
            "suid": sess.get("suid", "") if sess else "",
        }
    save_accounts_json(data)
    print(f"  {C.G}Exported {len(data)} accounts to {ACCOUNTS_JSON}{C.END}")
    return data


def load_invite_left():
    phones = []
    if not os.path.exists(INVITE_LEFT_FILE):
        return phones
    try:
        with open(INVITE_LEFT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                p = phone_key(line.split("|")[0].split(":")[0].split(",")[0])
                if p and p not in phones:
                    phones.append(p)
    except Exception:
        return phones
    return phones

def save_invite_left(phones):
    seen = []
    for p in phones or []:
        k = phone_key(p)
        if k and k not in seen:
            seen.append(k)
    with open(INVITE_LEFT_FILE, "w", encoding="utf-8") as f:
        for p in seen:
            f.write(p + "\n")

def add_invite_left(phone):
    k = phone_key(phone)
    if not k:
        return
    phones = load_invite_left()
    if k not in phones:
        phones.append(k)
        save_invite_left(phones)
        print(f"  {C.Y}{phone} saved to invite_left.txt (pair on next invite){C.END}")

def drop_invite_left(*phones):
    left = load_invite_left()
    drop = {phone_key(p) for p in phones if p}
    if not drop:
        return
    save_invite_left([p for p in left if p not in drop])

def _prune_invite_left_tokens(all_acc=None):
    """Drop dead leftover tokens. One summary line. Returns live leftover keys."""
    left = load_invite_left()
    if not left:
        return []
    all_acc = all_acc or {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()
    live = []
    dead = []
    lock = threading.Lock()

    def one(p):
        _acc, token, suid, _pw, device_id = resolve_saved_auth(p, all_acc, json_acc)
        token = (token or "").strip()
        if not token:
            with lock:
                dead.append(p)
            return
        session, _, _ = open_pt_session(p, quiet=True)
        if not session:
            with lock:
                live.append(p)
            return
        apply_native_headers(session)
        extra = {
            "dudd": device_id,
            "suid": suid or "",
            "client-version": NATIVE_CLIENT_VERSION,
            "User-Agent": NATIVE_UA,
        }
        r = post_signed(session, "/api/v2/jili/backhall", {"token": token}, extra, max_retry=1)
        try:
            code = (r.json() if r is not None else {}).get("code")
        except Exception:
            code = None
        with lock:
            if code in (200, "200", 0, "0"):
                live.append(p)
            else:
                dead.append(p)

    with ThreadPoolExecutor(max_workers=min(8, len(left))) as ex:
        list(ex.map(one, left))
    if dead:
        save_invite_left(live)
        print(f"  {C.Y}invite_left dropped {len(dead)} dead, {len(live)} live{C.END}")
    return live


def _invite_fill_holes(holes, act_id, used_ips, ip_lock, cfg, have):
    """Give missing +50 using a leftover helper. Park unfilled holes on invite_left."""
    seen = set()
    uniq = []
    for h in holes or []:
        k = phone_key((h or {}).get("phone") or "")
        if not k or k in seen or h.get("got_help"):
            continue
        seen.add(k)
        uniq.append(h)
    if not uniq:
        return
    have = set(have or [])
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    live_left = load_invite_left()
    for hole in uniq:
        if hole.get("got_help"):
            continue
        filled = False
        for lp in list(live_left):
            if phone_key(lp) in have:
                continue
            row = login_invite_account(lp, cfg, used_ips, ip_lock, all_acc)
            if not row:
                continue
            if row.get("got_help"):
                drop_invite_left(row["phone"])
                continue
            if row.get("helped") or row.get("help_blocked"):
                continue
            tok = _share_token(hole, act_id, used_ips, ip_lock)
            if not tok:
                continue
            res = invite_one_way(row, hole, tok, act_id, used_ips, ip_lock)
            have.add(phone_key(row["phone"]))
            if res in (True, "claimed") or hole.get("got_help"):
                _iv_ok(hole)
                drop_invite_left(row["phone"])
                filled = True
                break
        if not filled:
            _iv_fail(hole, "no invite")
            add_invite_left(hole["phone"])


def login_invite_account(phone, cfg, used_ips=None, ip_lock=None, all_acc=None):
    """Leftover helper: live saved token + native session. Skip dead tokens."""
    all_acc = all_acc or {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()
    acc, token, suid, password, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    if not acc and not token:
        drop_invite_left(phone)
        return None
    token = (token or "").strip()
    if not token:
        drop_invite_left(phone)
        return None
    row_json = (json_acc or {}).get(phone_key(phone)) or {}
    profile = sticky_android_profile(phone, row_json)
    device_id = profile["did"]
    session, use_proxy, ip = open_unique_session(
        phone, load_proxy(), used_ips, ip_lock, native=True,
        android_ver=profile.get("version"),
        probe_site=False, ip_timeout=4,
        sticky_salt=random.randint(1, 99),
        quiet=True,
    )
    if not session:
        return None
    apply_native_headers(session)
    extra = {
        "dudd": device_id,
        "suid": suid or "",
        "client-version": NATIVE_CLIENT_VERSION,
        "User-Agent": NATIVE_UA,
    }
    r = post_signed(session, "/api/v2/jili/backhall", {"token": token}, extra, max_retry=1)
    try:
        code = (r.json() if r is not None else {}).get("code")
    except Exception:
        code = None
    if code not in (200, "200", 0, "0"):
        drop_invite_left(phone)
        return None
    print(f"  {C.G}leftover {normalize_phone(phone)} ready IP={ip}{C.END}")
    return {
        "phone": normalize_phone(phone),
        "session": session,
        "token": token,
        "suid": suid or "",
        "device_id": device_id,
        "proxy": use_proxy,
        "ip": ip,
        "claimed": True,
        "password": password or (acc or {}).get("password") or "",
    }


def _invite_can_help(acc):
    return bool(
        acc
        and acc.get("session")
        and acc.get("token")
        and not acc.get("helped")
        and not acc.get("help_blocked")
    )


def _invite_claim_safe(acc, act_id, tries=8):
    if not acc or acc.get("claimed_chest"):
        return True
    try:
        return bool(_claim_invite_chest(acc, act_id, tries=tries))
    except Exception as e:
        print(f"  {C.Y}{acc.get('phone')} claim: {e}{C.END}", flush=True)
        return bool(acc.get("claimed_chest"))


def _invite_close_gaps(accounts, act_id, used_ips, ip_lock, cfg, sit=None):
    """Claim landed helps, rematch leftover holes, then invite_left helpers. Never raise."""
    sit_set = {phone_key(a.get("phone") or "") for a in (sit or [])}
    live = [a for a in (accounts or []) if phone_key(a.get("phone") or "") not in sit_set]
    if not live:
        return

    for a in live:
        if a.get("claimed_chest"):
            _iv_ok(a)
    pending_claims = [a for a in live if not a.get("claimed_chest") and a.get("got_help")]
    if pending_claims:
        with ThreadPoolExecutor(max_workers=max(1, min(4, len(pending_claims)))) as ex:
            futs = {
                ex.submit(_invite_claim_safe, a, act_id, 8): a
                for a in pending_claims
            }
            for fut in as_completed(futs):
                a = futs[fut]
                print(f"  {C.C}{a['phone']} claim pending{C.END}", flush=True)
                try:
                    if fut.result():
                        _iv_ok(a)
                except Exception as e:
                    print(f"  {C.R}claim {a['phone']}: {e}{C.END}", flush=True)

    holes = [a for a in live if not a.get("claimed_chest") and not a.get("got_help")]
    pairable = [a for a in holes if _invite_can_help(a)]
    if len(pairable) % 2 == 1:
        pairable = pairable[:-1]
    if pairable:
        rematch_pairs = [(pairable[i], pairable[i + 1]) for i in range(0, len(pairable), 2)]
        print(f"  {C.Y}Rematch {len(rematch_pairs)} pair(s){C.END}", flush=True)
        wave_n = 2
        for i in range(0, len(rematch_pairs), wave_n):
            chunk = rematch_pairs[i:i + wave_n]
            for a, b in chunk:
                print(f"  {C.C}{a['phone']} <-> {b['phone']}{C.END}", flush=True)
            workers = max(1, min(len(chunk), wave_n))
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {
                    ex.submit(do_mutual_invite_pair, a, b, act_id, used_ips, ip_lock, cfg): (a, b)
                    for a, b in chunk
                }
                for fut in as_completed(futs):
                    a, b = futs[fut]
                    try:
                        fut.result()
                    except Exception as e:
                        print(f"  {C.R}rematch {a['phone']}/{b['phone']}: {e}{C.END}", flush=True)
            if i + wave_n < len(rematch_pairs):
                time.sleep(0.2)

    holes = [a for a in live if not a.get("claimed_chest") and not a.get("got_help")]
    helpers = [a for a in live if _invite_can_help(a) and a.get("claimed_chest")]
    for hole in holes:
        if hole.get("got_help") or hole.get("claimed_chest"):
            continue
        helper = None
        for h in helpers:
            if h is hole:
                continue
            if phone_key(h.get("phone") or "") == phone_key(hole.get("phone") or ""):
                continue
            if h.get("helped") or h.get("help_blocked"):
                continue
            helper = h
            break
        if not helper:
            continue
        print(f"  {C.C}{helper['phone']} -> {hole['phone']}{C.END}", flush=True)
        try:
            tok = _share_token(hole, act_id, used_ips, ip_lock)
            if tok:
                invite_one_way(helper, hole, tok, act_id, used_ips, ip_lock)
        except Exception as e:
            print(f"  {C.R}fill {hole['phone']}: {e}{C.END}", flush=True)
        if helper.get("helped") or helper.get("help_blocked"):
            helpers = [h for h in helpers if h is not helper]
        if hole.get("claimed_chest"):
            _iv_ok(hole)

    holes = [a for a in live if not a.get("claimed_chest") and not a.get("got_help")]
    if holes:
        have = {phone_key(a.get("phone") or "") for a in live}
        try:
            _invite_fill_holes(holes, act_id, used_ips, ip_lock, cfg, have)
        except Exception as e:
            print(f"  {C.R}invite_left fill: {e}{C.END}", flush=True)

    miss = []
    last_claims = []
    for a in live:
        if a.get("claimed_chest"):
            _iv_ok(a)
            continue
        if a.get("_iv_fail_shown"):
            miss.append(a.get("phone"))
            continue
        if a.get("got_help"):
            last_claims.append(a)
            continue
        _iv_fail(a, "no chest")
        ap_save_log("INVITE FAIL %s no chest" % a.get("phone"))
        add_invite_left(a.get("phone"))
        miss.append(a.get("phone"))
    if last_claims:
        with ThreadPoolExecutor(max_workers=max(1, min(4, len(last_claims)))) as ex:
            futs = {
                ex.submit(_invite_claim_safe, a, act_id, 6): a
                for a in last_claims
            }
            for fut in as_completed(futs):
                a = futs[fut]
                print(f"  {C.C}{a['phone']} last claim{C.END}", flush=True)
                try:
                    if fut.result():
                        _iv_ok(a)
                        continue
                except Exception as e:
                    print(f"  {C.R}last claim {a['phone']}: {e}{C.END}", flush=True)
                _iv_fail(a, "no chest")
                ap_save_log("INVITE FAIL %s no chest" % a.get("phone"))
                miss.append(a.get("phone"))
    ok_n = sum(1 for a in live if a.get("claimed_chest"))
    print(f"  {C.G}Invite claimed {ok_n}/{len(live)}{C.END}", flush=True)
    if miss:
        print(f"  {C.Y}no chest: {', '.join(str(p) for p in miss if p)}{C.END}", flush=True)


def treasure_join(s, act_id, cfg=None):
    """Join treasure. On 10001 pull a live activity_id and retry once."""
    cfg = cfg or load_config()
    act_id = str(act_id or cfg.get("activity_id") or LIVE_ACTIVITY_ID)
    if act_id in DEAD_ACTIVITY_IDS:
        new_id = refresh_activity_id(
            s["session"], s["token"], s["suid"], s["device_id"], cfg,
        )
        if new_id:
            print(f"  {C.Y}activity_id {act_id} dead -> {new_id}{C.END}")
            act_id = str(new_id)

    def _join(aid):
        return post_json(
            s["session"], "/bmp-treasure/v1/join",
            {"token": s["token"], "activity_id": aid},
            s["token"], s["suid"], s["device_id"],
        )

    rj = _join(act_id)
    data = _json_or_empty(rj)
    code = data.get("code")
    msg = data.get("message") or data.get("msg") or ""
    if code == 10001:
        new_id = refresh_activity_id(
            s["session"], s["token"], s["suid"], s["device_id"], cfg,
        )
        if new_id and str(new_id) != str(act_id):
            print(f"  {C.Y}activity_id {act_id} dead -> {new_id}{C.END}")
            act_id = str(new_id)
            rj = _join(act_id)
            data = _json_or_empty(rj)
            code = data.get("code")
            msg = data.get("message") or data.get("msg") or ""
    return act_id, code, msg

def load_invite_accounts():
    if not os.path.exists(INVITE_FILE):
        return []
    accounts = []
    with open(INVITE_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("|")
            if len(parts) >= 2:
                accounts.append({
                    "phone": parts[0],
                    "password": parts[1],
                    "token": parts[2] if len(parts) > 2 else "",
                    "device_id": parts[4] if len(parts) > 4 else generate_device_id(),
                })
    return accounts

def add_to_retoken(phone):
    phone = normalize_phone(phone)
    existing = set()
    if os.path.exists(RETOKEN_FILE):
        with open(RETOKEN_FILE, "r", encoding="utf-8") as f:
            existing = {normalize_phone(l.split("|")[0].split(":")[0].strip()) for l in f if l.strip()}
    if phone not in existing:
        with open(RETOKEN_FILE, "a", encoding="utf-8") as f:
            f.write(phone + "\n")
        print(f"  {C.Y}Added {phone} to retoken.txt{C.END}")

def remove_expired_from_accounts(phone):
    phone = normalize_phone(phone)
    if not os.path.exists(ACCOUNTS_FILE):
        return
    lines = []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip() and normalize_phone(line.split("|")[0]) != phone:
                lines.append(line)
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"  {C.Y}Removed expired token for {phone} from accounts.txt{C.END}")

_CYPHER_PROCESS_CACHE = {"at": 0.0, "dir": ""}
_CYPHER_DB_CACHE = {"at": 0.0, "path": CYPHER_DB}


def cypherlink_executable():
    candidates = [
        os.path.expanduser(r"~\Desktop\cypherlink\Client\CypherLink.exe"),
        os.path.join(os.path.dirname(CYPHER_DB), "CypherLink.exe"),
    ]
    return next((path for path in candidates if os.path.isfile(path)), candidates[0])


def cypherlink_process_paths():
    target = cypherlink_executable()
    paths = [target]
    if os.name == "nt":
        buffer = ctypes.create_unicode_buffer(1024)
        length = ctypes.windll.kernel32.GetShortPathNameW(target, buffer, len(buffer))
        if length:
            paths.append(buffer.value)
    return list(dict.fromkeys(paths))


def _cypher_process_dir(fresh=False):
    if os.name != "nt":
        return ""
    now = time.monotonic()
    if not fresh and now - _CYPHER_PROCESS_CACHE["at"] < 30:
        return _CYPHER_PROCESS_CACHE["dir"]
    _CYPHER_PROCESS_CACHE["at"] = now
    try:
        output = subprocess.check_output(
            [
                "powershell.exe", "-NoProfile", "-Command",
                "Get-Process -Name CypherLink -ErrorAction SilentlyContinue | Where-Object { $_.Path } | ForEach-Object { $_.Path }",
            ],
            text=True, timeout=4, stderr=subprocess.DEVNULL,
        ).strip()
        paths = list(dict.fromkeys(line.strip() for line in output.splitlines() if line.strip()))
        with_db = [path for path in paths if os.path.isfile(os.path.join(os.path.dirname(path), "phone_data.db"))]
        selected = (with_db or paths or [""])[0]
        _CYPHER_PROCESS_CACHE["dir"] = os.path.dirname(selected) if selected else ""
    except Exception:
        _CYPHER_PROCESS_CACHE["dir"] = ""
    return _CYPHER_PROCESS_CACHE["dir"]


def cypher_db_path():
    now = time.monotonic()
    if now - _CYPHER_DB_CACHE["at"] < 30:
        return _CYPHER_DB_CACHE["path"]
    process_dir = _cypher_process_dir()
    candidates = [
        os.path.join(process_dir, "phone_data.db") if process_dir else "",
        os.path.expanduser(r"~\Desktop\cypherlink\Client\phone_data.db"),
        CYPHER_DB,
    ]
    existing = list(dict.fromkeys(path for path in candidates if path and os.path.isfile(path)))
    selected = max(existing, key=os.path.getmtime) if existing else CYPHER_DB
    _CYPHER_DB_CACHE.update({"at": now, "path": selected})
    return selected


BRIDGE_BASE_URL = "https://ptgamingjustine.com"
CYPHER_AGENT_VERSION = "2"
CYPHER_AGENT_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/cypherlink_agent.py"


def bridge_config():
    root = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(root, "cypherlink_agent.json")
    try:
        data = json.loads(open(path, encoding="utf-8").read())
    except Exception:
        data = {}
    data.setdefault("base_url", BRIDGE_BASE_URL)
    if data.get("agent_id") and data.get("agent_token"):
        return data
    try:
        session = requests.Session()
        session.trust_env = False
        response = session.post(
            data["base_url"].rstrip("/") + "/api/tools/bridge/enroll",
            json={"hwid": get_hwid()}, timeout=15,
        )
        response.raise_for_status()
        result = response.json()
        if result.get("ok") is not True:
            raise RuntimeError(result.get("error") or "Bridge enrollment failed")
        data.update({"agent_id": result["agent_id"], "agent_token": result["agent_token"]})
        temporary = path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        os.replace(temporary, path)
        return data
    except Exception:
        if data.get("owner_key"):
            return data
        return None


def bridge_auth(config):
    return {
        "key": config.get("owner_key") or "",
        "agent_id": config.get("agent_id") or "",
        "agent_token": config.get("agent_token") or "",
    }


def _cypher_agent_process_running():
    if os.name != "nt":
        return False
    try:
        command = (
            "$rows = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | "
            "Where-Object { $_.Name -match '^python(w)?\\.exe$' -and "
            "$_.CommandLine -match 'cypherlink_agent[.]py' }; "
            "if ($rows) { 'yes' }"
        )
        output = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", command],
            text=True, timeout=4, stderr=subprocess.DEVNULL,
        ).strip()
        return output.lower() == "yes"
    except Exception:
        return False


def ensure_cypherlink_agent(quiet=False):
    if os.name != "nt" or os.environ.get("JUSTINE_CYPHERLINK_AGENT") == "1":
        return False
    root = os.path.dirname(os.path.abspath(__file__))
    agent = os.path.join(root, "cypherlink_agent.py")
    if bridge_config() is None:
        if not quiet:
            print(f"  {C.Y}CypherLink bridge enrollment failed; check VPS internet{C.END}")
        return False
    try:
        marker = ('AGENT_VERSION = "%s"' % CYPHER_AGENT_VERSION).encode()
        if not os.path.isfile(agent) or marker not in open(agent, "rb").read():
            session = requests.Session()
            session.trust_env = False
            response = session.get(CYPHER_AGENT_URL + "?v=" + CYPHER_AGENT_VERSION, timeout=20)
            response.raise_for_status()
            if marker not in response.content or not response.content.lstrip().startswith(b"import"):
                raise RuntimeError("Invalid agent download")
            temporary = agent + ".new"
            with open(temporary, "wb") as handle:
                handle.write(response.content)
            os.replace(temporary, agent)
    except Exception as exc:
        if not quiet:
            print(f"  {C.Y}CypherLink agent download: {exc}{C.END}")
        return False
    lock_path = os.path.join(root, "cypherlink_agent.lock")
    active_path = os.path.join(root, "cypherlink_agent.active")
    try:
        import msvcrt
        with open(lock_path, "a+b") as handle:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                return True
            try:
                running = _cypher_agent_process_running()
                active_version = open(active_path, encoding="utf-8").read().strip() if os.path.isfile(active_path) else ""
                if running and active_version == CYPHER_AGENT_VERSION:
                    return True
                if running:
                    subprocess.run([
                        "powershell.exe", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^python(w)?\\.exe$' -and $_.CommandLine -match 'cypherlink_agent[.]py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }",
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                env = dict(os.environ, JUSTINE_CYPHERLINK_AGENT="1")
                subprocess.Popen(
                    [sys.executable, agent], cwd=root, env=env,
                    stdin=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                )
                with open(active_path, "w", encoding="utf-8") as active_handle:
                    active_handle.write(CYPHER_AGENT_VERSION)
                print(f"  {C.G}CypherLink VPS OTP bridge auto-started{C.END}")
                return True
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    except Exception as exc:
        if not quiet:
            print(f"  {C.Y}CypherLink VPS bridge auto-start: {exc}{C.END}")
        return False


def ensure_cypherlink_ready():
    process_dir = _cypher_process_dir(fresh=True)
    settings_dir = process_dir or os.path.dirname(cypherlink_executable())
    settings_path = os.path.join(settings_dir, "app_settings.json")
    if os.path.isdir(settings_dir):
        try:
            with open(settings_path, "r", encoding="utf-8") as handle:
                settings = json.load(handle)
            if settings.get("relay_auto_reconnect") is not True:
                settings["relay_auto_reconnect"] = True
                temporary = settings_path + ".tmp"
                with open(temporary, "w", encoding="utf-8") as handle:
                    json.dump(settings, handle, indent=2)
                os.replace(temporary, settings_path)
        except Exception as exc:
            print(f"  {C.Y}CypherLink auto-reconnect setting: {exc}{C.END}")
    if not process_dir:
        candidates = [cypherlink_executable()]
        for candidate in candidates:
            if os.path.isfile(candidate):
                try:
                    os.startfile(candidate, cwd=os.path.dirname(candidate))
                    print(f"  {C.G}CypherLink started{C.END}")
                    break
                except Exception as exc:
                    print(f"  {C.Y}CypherLink launch failed: {exc}{C.END}")
    db = cypher_db_path()
    print(f"  {C.G}CypherLink DB: {db}{C.END}")
    print(f"  {C.G}CypherLink auto-reconnect enabled{C.END}")
    ensure_cypherlink_agent()
    return db


def auto_detect_cypherlink_agent():
    if os.name != "nt" or os.environ.get("JUSTINE_CYPHERLINK_AGENT") == "1":
        return False
    installed = bool(_cypher_process_dir()) or os.path.isfile(cypherlink_executable()) or os.path.isfile(CYPHER_DB)
    if not installed:
        return False
    ensure_cypherlink_ready()
    return True


def get_latest_otp(phone, after_timestamp=None, exclude_otp=None, max_age_seconds=45, wait_seconds=40):
    phone_short = phone.lstrip("0")
    start = time.monotonic()
    seen = {exclude_otp} if exclude_otp else set()
    conn = None
    try:
        while time.monotonic() - start < wait_seconds:
            try:
                if conn is None:
                    conn = sqlite3.connect(cypher_db_path())
                sql = """
                    SELECT body, timestamp_ms FROM messages
                    WHERE (phone LIKE ? OR phone LIKE ?)
                    AND body LIKE '%Verification Code%'
                """
                params = [f"%{phone_short}%", f"%0{phone_short}%"]
                if after_timestamp:
                    sql += " AND timestamp_ms >= ?"
                    params.append(after_timestamp)
                sql += " ORDER BY timestamp_ms DESC LIMIT 5"
                rows = conn.execute(sql, params).fetchall()
                for body, ts in rows:
                    if after_timestamp and ts < after_timestamp:
                        continue
                    age = (time.time() * 1000 - ts) / 1000
                    if age > max_age_seconds:
                        continue
                    m = re.search(r"Verification Code:\s*(\d{4,8})", body)
                    if m:
                        otp = m.group(1)
                        if otp not in seen:
                            print(f"  {C.G}Found OTP: {otp} (age {age:.1f}s){C.END}")
                            return otp
                        seen.add(otp)
            except Exception as e:
                print(f"  OTP read error: {e}")
                try:
                    if conn is not None:
                        conn.close()
                except Exception:
                    pass
                conn = None
            time.sleep(0.75)
        print(f"  {C.R}OTP timeout{C.END}")
        return None
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass

def ask_otp_manual(phone, label):
    """Block until they type the OTP digits for this phone."""
    with _otp_input_lock:
        while True:
            raw = input(f"  {C.Y}>>> {label} OTP for {phone}: {C.END}").strip()
            code = re.sub(r"\D", "", raw or "")
            if 4 <= len(code) <= 8:
                print(f"  {C.G}Using {label} OTP {code}{C.END}")
                return code
            print(f"  {C.R}Type the OTP number (4-8 digits){C.END}")

def get_cypherlink_phones():
    try:
        conn = sqlite3.connect(cypher_db_path())
        try:
            rows = conn.execute(
                "SELECT phone, status FROM phones WHERE phone NOT LIKE 'No SIM' AND phone != ''"
            ).fetchall()
        finally:
            conn.close()
        completed = {
            phone_key(phone) for phone, status in rows
            if phone and str(status or "").strip().lower() == "success"
        }
        phones = []
        seen = set(completed)
        for phone, status in rows:
            if not phone:
                continue
            key = phone_key(phone)
            if key in seen:
                continue
            seen.add(key)
            phones.append(normalize_phone(phone))
        return phones
    except Exception as exc:
        print(f"  {C.R}CypherLink DB error: {exc}{C.END}")
        return []

def mark_cypherlink_status(phone, status="Success"):
    conn = None
    try:
        conn = sqlite3.connect(cypher_db_path(), timeout=5)
        short = phone_key(phone)
        variants = list(dict.fromkeys((normalize_phone(phone), short, "+63" + short)))
        placeholders = ",".join("?" for _ in variants)
        with conn:
            conn.execute(
                "UPDATE phones SET status = ?, status_ts = ? WHERE phone IN (%s)" % placeholders,
                [status, int(time.time() * 1000), *variants],
            )
    except Exception:
        pass
    finally:
        if conn is not None:
            conn.close()

def _emmz_existing_error(value):
    text = str(value or "").lower()
    return "already" in text and ("regist" in text or "exist" in text)


class EmmzApiSession:
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.connect_over_cdp("http://127.0.0.1:9225")
        self.page = next(
            (
                page
                for context in self.browser.contexts
                for page in context.pages
                if urllib.parse.urlsplit(page.url).path.startswith("/gcash/")
            ),
            None,
        )
        if self.page is None:
            raise RuntimeError("EmmzGbot Mini App is not open")
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            self.browser.close()
        finally:
            self.playwright.stop()

    def call(self, path, body=None):
        result = self.page.evaluate(
            "({path, body}) => api(path, body || {})",
            {"path": path, "body": body or {}},
        )
        if not isinstance(result, dict):
            raise RuntimeError("EmmzGbot returned a non-JSON response")
        return result

    def default_mpin(self):
        value = str(self.page.evaluate("() => typeof S !== 'undefined' ? (S.defaultCode || '') : ''") or "")
        if not re.fullmatch(r"\d{4}", value):
            raise RuntimeError("Set the EmmzGbot default MPIN first")
        return value

    def otp(self, phone, after, exclude=None):
        code = get_latest_otp(
            phone, after_timestamp=after, exclude_otp=exclude,
            max_age_seconds=90, wait_seconds=75,
        )
        if not code:
            raise RuntimeError("OTP timeout for %s" % phone)
        return code

    def activate(self, phone, action):
        result = self.call("/account/activate", {"phone": phone})
        if result.get("ok") is not True:
            raise RuntimeError(result.get("error") or "Could not activate the GCash account")
        return {"ok": True, "phone": phone, "action": action}

    def confirm_active(self, phone):
        result = self.call("/accounts")
        if result.get("ok") is not True:
            raise RuntimeError(result.get("error") or "Could not verify logged-in accounts")
        row = next((row for row in result.get("accounts") or [] if phone_key(row.get("phone")) == phone_key(phone)), None)
        if row and row.get("authed") is not False:
            return True
        if row:
            trusted = self.call("/login/trusted", {"phone": phone})
            if trusted.get("ok") is True and trusted.get("logged_in") is True:
                return True
        return False

    def login(self, phone):
        started = int(time.time() * 1000)
        result = self.call("/login", {"phone": phone})
        attempt = str(result.get("attempt_id") or "")
        if result.get("ok") is not True or result.get("step") != "otp" or not attempt:
            raise RuntimeError(result.get("error") or "GCash login could not start")
        first_otp = self.otp(phone, started)
        result = self.call("/login/verify", {"code": first_otp, "attempt_id": attempt})
        if result.get("ok") is not True or result.get("step") != "mpin":
            raise RuntimeError(result.get("error") or "GCash login OTP failed")
        result = self.call("/login/mpin", {"mpin": self.default_mpin(), "attempt_id": attempt})
        if result.get("ok") is True and result.get("logged_in") is True:
            return True
        if result.get("step") != "verification_required":
            raise RuntimeError(result.get("error") or result.get("failure_kind") or "GCash MPIN login failed")
        verification_started = int(time.time() * 1000)
        result = self.call("/login/riskcloud-init", {"attempt_id": attempt})
        if result.get("ok") is not True or result.get("step") != "riskcloud_verify" or result.get("verification_request_accepted") is not True:
            raise RuntimeError(result.get("error") or "Additional GCash verification was not accepted")
        verification_otp = self.otp(phone, verification_started, exclude=first_otp)
        result = self.call("/login/riskcloud-verify", {"code": verification_otp, "attempt_id": attempt})
        if result.get("ok") is not True or result.get("logged_in") is not True:
            raise RuntimeError(result.get("error") or "Additional GCash verification failed")
        return True

    def register(self, phone):
        started = int(time.time() * 1000)
        result = self.call("/register/start", {"phone": phone, "mpin": self.default_mpin()})
        if result.get("ok") is not True:
            error = str(result.get("error") or "GCash registration could not start")
            if _emmz_existing_error(error):
                return self.login(phone)
            raise RuntimeError(error)
        first_otp = self.otp(phone, started)
        device_started = int(time.time() * 1000)
        device_verify_after = time.monotonic() + 15
        result = self.call("/register/verify", {"code": first_otp, "fuse": True})
        if result.get("ok") is not True:
            error = str(result.get("error") or "GCash registration OTP failed")
            if _emmz_existing_error(error):
                return self.login(phone)
            raise RuntimeError(error)
        if result.get("logged_in") is True:
            return True
        if result.get("device_binding") is not True:
            return False
        device_otp = self.otp(phone, device_started, exclude=first_otp)
        remaining = device_verify_after - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        result = self.call("/register/device-verify", {"code": device_otp})
        if result.get("ok") is not True or result.get("logged_in") is not True:
            raise RuntimeError(result.get("error") or "GCash device-link verification failed")
        return True

    def prepare(self, exclude=None, numbers=None):
        excluded = {phone_key(phone) for phone in exclude or []}
        if numbers:
            phones = [normalize_phone(phone) for phone in numbers if phone_key(phone) not in excluded]
            if not phones:
                raise RuntimeError("No unused GCash numbers in the custom list")
        else:
            phones = [phone for phone in get_all_cypherlink_phones() if phone_key(phone) not in excluded]
            if not phones:
                raise RuntimeError("No unused CypherLink numbers available")
        accounts = self.call("/accounts")
        if accounts.get("ok") is not True:
            raise RuntimeError(accounts.get("error") or "Could not load EmmzGbot accounts")
        rows = accounts.get("accounts") or []
        for phone in phones:
            row = next((row for row in rows if phone_key(row.get("phone")) == phone_key(phone)), None)
            if row and row.get("authed") is not False:
                return self.activate(phone, "existing")
        phone = phones[0]
        for row in rows:
            if phone_key(row.get("phone")) == phone_key(phone) and row.get("authed") is False:
                trusted = self.call("/login/trusted", {"phone": phone})
                if trusted.get("ok") is True and trusted.get("logged_in") is True:
                    return self.activate(phone, "unlocked")
        checked = self.call("/checker", {"numbers": [phone]})
        check_row = (checked.get("results") or [{}])[0] if checked.get("ok") is True else {}
        if check_row.get("registered") is True:
            logged = self.login(phone)
        else:
            logged = self.register(phone)
        if not logged or not self.confirm_active(phone):
            raise RuntimeError("GCash account is registered but not Active in EmmzGbot")
        return self.activate(phone, "ready")


def get_all_cypherlink_phones():
    try:
        conn = sqlite3.connect(cypher_db_path())
        try:
            rows = conn.execute("SELECT phone FROM phones WHERE phone NOT LIKE 'No SIM' AND phone != ''").fetchall()
        finally:
            conn.close()
        phones = []
        seen = set()
        for (phone,) in rows:
            normalized = normalize_phone(phone)
            key = phone_key(normalized)
            if not looks_like_phone(normalized) or key in seen:
                continue
            seen.add(key)
            phones.append(normalized)
        return phones
    except Exception as exc:
        print(f"  {C.R}CypherLink DB error: {exc}{C.END}")
        return []


def _emmz_debug_ready():
    try:
        response = requests.get("http://127.0.0.1:9225/json/list", timeout=2)
        return any(urllib.parse.urlsplit(item.get("url") or "").path.startswith("/gcash/") for item in response.json())
    except Exception:
        return False


def ensure_emmz_api_connection():
    if _emmz_debug_ready():
        return True
    if os.name != "nt":
        raise RuntimeError("EmmzGbot bridge requires the Windows CypherLink PC")
    telegram = os.path.expanduser(r"~\AppData\Roaming\Telegram Desktop\Telegram.exe")
    if not os.path.isfile(telegram):
        raise RuntimeError("Telegram Desktop is not installed on the CypherLink PC")
    subprocess.run(["taskkill", "/IM", "Telegram.exe", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    env = dict(os.environ, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=9225")
    subprocess.Popen([telegram], cwd=os.path.dirname(telegram), env=env)
    time.sleep(5)
    os.startfile(r"tg://resolve?domain=EmmzGbot")
    time.sleep(4)
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if hwnd:
        class Rect(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
        rect = Rect()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        user32.SetCursorPos(rect.left + 55, rect.bottom - 26)
        user32.mouse_event(2, 0, 0, 0, 0)
        user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(8)
    if not _emmz_debug_ready():
        raise RuntimeError("EmmzGbot Mini App did not reconnect")
    return True


_EMMZ_VPS_LOCK = None


def emmz_vps_main():
    global _EMMZ_VPS_LOCK
    if os.name != "nt":
        return
    root = os.path.dirname(os.path.abspath(__file__))
    config = bridge_config()
    if not config:
        return
    base_url = str(config.get("base_url") or BRIDGE_BASE_URL).rstrip("/")
    owner_key = str(config.get("owner_key") or "")
    import msvcrt
    _EMMZ_VPS_LOCK = open(os.path.join(root, "emmz_vps_agent.lock"), "a+b")
    _EMMZ_VPS_LOCK.seek(0, os.SEEK_END)
    if _EMMZ_VPS_LOCK.tell() == 0:
        _EMMZ_VPS_LOCK.write(b"\0")
        _EMMZ_VPS_LOCK.flush()
    _EMMZ_VPS_LOCK.seek(0)
    try:
        msvcrt.locking(_EMMZ_VPS_LOCK.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        _EMMZ_VPS_LOCK.close()
        return
    session = requests.Session()
    session.trust_env = False
    last_error = 0.0
    print("EmmzGbot API bridge connected to VPS", flush=True)
    while True:
        try:
            response = session.post(base_url + "/api/tools/emmz/sync", json=bridge_auth(config), timeout=15)
            response.raise_for_status()
            data = response.json()
            if data.get("ok") is False:
                raise RuntimeError(data.get("error") or "Emmz sync rejected")
            for request in data.get("pending") or []:
                request_id = str(request.get("id") or "")
                try:
                    if request.get("action") != "prepare_gcash":
                        raise RuntimeError("Unsupported Emmz action")
                    ensure_emmz_api_connection()
                    with EmmzApiSession() as api:
                        result = api.prepare(exclude=request.get("exclude") or [], numbers=request.get("numbers") or None)
                except Exception as exc:
                    result = {"ok": False, "error": str(exc)}
                session.post(
                    base_url + "/api/tools/emmz/result",
                    json={**bridge_auth(config), "id": request_id, "result": result}, timeout=15,
                ).raise_for_status()
        except Exception as exc:
            if time.time() - last_error >= 10:
                print("EmmzGbot bridge sync error:", exc, flush=True)
                last_error = time.time()
        time.sleep(1)


def auto_start_emmz_vps_agent():
    if os.name != "nt" or os.environ.get("JUSTINE_EMMZ_AGENT") == "1":
        return False
    if not os.path.isfile(os.path.expanduser(r"~\AppData\Roaming\Telegram Desktop\Telegram.exe")):
        return False
    if not (_cypher_process_dir() or os.path.isfile(cypherlink_executable()) or os.path.isfile(CYPHER_DB)):
        return False
    threading.Thread(target=emmz_vps_main, daemon=True, name="emmz-api-bridge").start()
    return True


def _flatten_task_blob(blob):
    """Live /api/task/list data is {new_player: {tasks: [...]}, daily: {tasks, bonuses}}."""
    if isinstance(blob, list):
        return blob
    if not isinstance(blob, dict):
        return []
    out = []
    for group in ("new_player", "daily"):
        node = blob.get(group)
        if isinstance(node, dict):
            for it in node.get("tasks") or []:
                if isinstance(it, dict):
                    row = dict(it)
                    row["_group"] = group
                    out.append(row)
            for it in node.get("bonuses") or []:
                if isinstance(it, dict):
                    row = dict(it)
                    row["_group"] = "%s_bonus" % group
                    out.append(row)
        elif isinstance(node, list):
            out.extend(node)
    if out:
        return out
    for k in ("list", "tasks", "task_list", "records", "bonus_list"):
        if isinstance(blob.get(k), list):
            return blob[k]
    return [blob]


def fetch_task_list(session, token, suid, device_id, quiet=False):
    """Native /api/task/list uses JSON + token header, not form-sign."""
    for path in ("/api/task/list", "/api/v2/task/list"):
        r = post_json(session, path, {"token": token}, token, suid or "", device_id)
        if r is None:
            if not quiet:
                print(f"  task list {path} no response")
            continue
        try:
            data = r.json()
        except Exception:
            if not quiet:
                print(f"  task list {path} not json {(r.text or '')[:180]}")
            continue
        if not quiet:
            print(f"  task list {path} code={data.get('code')} msg={data.get('msg') or data.get('message')}")
        if data.get("code") not in (200, "200", 0, "0"):
            if not quiet:
                print(f"  task list body {(r.text or '')[:240]}")
            continue
        return _flatten_task_blob(data.get("data"))
    return []


def _is_download_app_bonus(it):
    if not isinstance(it, dict):
        return False
    name = " ".join(
        str(it.get(k) or "")
        for k in ("activity_name", "name", "title", "task_name", "bonus_name", "desc", "remark")
    ).lower()
    if any(k in name for k in ("download", "install app", "download app", "app bonus", "download the app")):
        return True
    try:
        cash = float(it.get("cashback") or it.get("bonus") or it.get("amount") or it.get("reward") or 0)
    except Exception:
        cash = 0
    return cash == 10 and "deposit" not in name and "invite" not in name and "register" not in name


def claim_task_bonus(session, token, suid, device_id, update_type, task_id=None, bonus_id=None, task_type=None):
    extra = {"dudd": device_id, "suid": suid or ""}
    body = {
        "task_type": task_type,
        "task_id": task_id,
        "bonus_id": bonus_id,
        "update_type": update_type,
        "token": token,
    }
    last = None
    for path in ("/api/task/claim", "/api/v2/task/claim"):
        r = post_json(session, path, body, token, suid or "", device_id)
        if r is None:
            print(f"  task claim {path} no response")
            continue
        try:
            data = r.json()
        except Exception:
            print(f"  task claim {path} not json {(r.text or '')[:180]}")
            continue
        last = data
        print(f"  task claim {path} update_type={update_type} code={data.get('code')} msg={data.get('message') or data.get('msg')}")
        if data.get("code") in (200, "200", 0, "0"):
            return data
    return last


def claim_download_app_10(session, token, suid, device_id, log_fn=None):
    """Claim new_player download_app +10. JSON /api/task/claim with task_type=new_player."""
    say = log_fn or (lambda m: print(m, flush=True))
    extra = {
        "dudd": device_id,
        "suid": suid or "",
        "client-version": NATIVE_CLIENT_VERSION,
        "User-Agent": NATIVE_UA,
    }
    try:
        r = post_signed(session, "/api/v2/appdownload/detail", {"token": token}, extra)
        if r is not None:
            d = r.json()
            say("  appdownload detail code=%s data=%s" % (d.get("code"), d.get("data")))
    except Exception as e:
        say("  appdownload detail %s" % e)
    tasks = fetch_task_list(session, token, suid, device_id, quiet=True)
    hit = None
    for it in tasks or []:
        if str(it.get("task_id") or "") == "download_app" or _is_download_app_bonus(it):
            hit = it
            break
    if hit:
        say("  download_app status=%s progress=%s bonus=%s" % (
            hit.get("status"), hit.get("progress"), hit.get("bonus"),
        ))
        if str(hit.get("status")) in ("2", "3"):
            say("  download app already done")
            return "already"
    body = {"token": token, "task_type": "new_player", "task_id": "download_app"}
    r = post_json(session, "/api/task/claim", body, token, suid or "", device_id)
    if r is None:
        say("  download claim no response")
        return "fail"
    try:
        data = r.json()
    except Exception:
        say("  download claim not json %s" % ((getattr(r, "text", "") or "")[:160],))
        return "fail"
    code = data.get("code")
    msg = data.get("message") or data.get("msg")
    say("  download claim code=%s %s" % (code, msg))
    if code in (200, "200", 0, "0"):
        return "ok"
    blob = str(msg or "").lower()
    if code == 1004 and any(x in blob for x in ("already", "status is 2", "claimed")):
        return "already"
    if code == 1004 and "not initialized" in blob:
        return "pending"
    return "fail"


def _dump_bonus_item(kind, it, i):
    if not isinstance(it, dict):
        print(f"  [{kind} {i}] {it}")
        return
    keys = (
        "id", "activity_name", "name", "title", "task_name", "bonus_name",
        "cashback", "bonus", "amount", "reward", "status", "status_name",
        "update_type", "task_type", "task_id", "bonus_id", "desc",
    )
    bits = []
    for k in keys:
        if it.get(k) not in (None, ""):
            bits.append("%s=%s" % (k, it.get(k)))
    extra = [k for k in it.keys() if k not in keys]
    print(f"  [{kind} {i}] " + " ".join(bits))
    if extra:
        print(f"           extra={ {k: it.get(k) for k in extra[:12]} }")


def run_test_download_app_bonus(cfg):
    """Option 27: dump cashback + task list, try claim Download App +10. No merge."""
    print(f"""
{C.M}TEST DOWNLOAD APP +10{C.END}
  Fetch cashback + /api/task/list. Claim if status=1 and name/10 matches.
  Does not merge. Paste phones, then we see if the 10 is claimable.
""")
    print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
    lines = []
    while True:
        line = input().strip()
        if not line:
            break
        lines.append(line)
    parsed = _parse_account_lines(lines)
    if not parsed:
        print(f"{C.R}No accounts{C.END}")
        return
    missing_pw = sum(1 for _, pw in parsed if not pw)
    fill = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    pairs = [(p, pw or fill) for p, pw in parsed]
    used_ips = set()
    ip_lock = threading.Lock()
    json_acc = load_accounts_json()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}

    def one(pair):
        phone, password = pair
        phone = phone_key(phone)
        acc, token, suid, pw, did = resolve_saved_auth(phone, all_acc, json_acc)
        password = (password or pw or fill).strip()
        did = did or generate_device_id()
        session, _, ip = open_unique_session(phone, load_proxy(), used_ips, ip_lock)
        print(f"\n{C.C}=== {phone} IP={ip} ==={C.END}")
        if not token and password:
            print(f"  {C.Y}no token, password login{C.END}")
            session, token, suid = _relogin_account(session, phone, password, did, cfg)
            if token:
                password = used_login_password(session, password)
                try:
                    update_account_json(phone, token=token, password=password, did=did, suid=suid)
                except Exception:
                    pass
        if not token:
            print(f"  {C.R}{phone} no token{C.END}")
            return
        print(f"  token={str(token)[:12]}...")
        bal = get_balance(session, token, suid or "", did, phone=phone, max_retry=2, purge_expired=False)
        print(f"  hall bal={bal}")
        items = fetch_cashback_list(session, token, suid or "", did)
        if items is None:
            print(f"  cashback fetch fail")
            items = []
        print(f"  cashback n={len(items)}")
        for i, it in enumerate(items or []):
            _dump_bonus_item("cashback", it, i)
        tasks = fetch_task_list(session, token, suid or "", did)
        if not tasks and password:
            print(f"  {C.Y}task list empty/expired, relogin retry{C.END}")
            session, token, suid = _relogin_account(session, phone, password, did, cfg)
            if token:
                tasks = fetch_task_list(session, token, suid or "", did)
        print(f"  tasks n={len(tasks or [])}")
        for i, it in enumerate(tasks or []):
            _dump_bonus_item("task", it, i)
        hits = [it for it in (items or []) if _is_download_app_bonus(it)]
        hits += [it for it in (tasks or []) if _is_download_app_bonus(it) or str(it.get("task_id") or "") == "download_app"]
        if not hits:
            print(f"  {C.Y}no download-app / +10 item found — dump above is the live list{C.END}")
        else:
            for it in hits:
                st = str(it.get("status") or "")
                name = it.get("activity_name") or it.get("name") or it.get("title") or it.get("task_name")
                print(f"  {C.G}HIT {name} status={st} cash={it.get('cashback') or it.get('bonus') or it.get('amount')} task_id={it.get('task_id')}{C.END}")
                cid = it.get("id")
                if st == "1" and cid is not None and it in (items or []):
                    amt = claim_cashback(session, token, suid or "", did, ids=[str(cid)])
                    print(f"  cashback receive -> {amt}")
                ut = it.get("update_type")
                if ut not in (None, ""):
                    claim_task_bonus(
                        session, token, suid or "", did, ut,
                        task_id=it.get("task_id") or it.get("id"),
                        bonus_id=it.get("bonus_id"),
                        task_type=it.get("task_type") or "new_player",
                    )
        print(f"  {C.C}claim download_app via task_type=new_player{C.END}")
        got = claim_download_app_10(session, token, suid or "", did)
        print(f"  download claim result={got}")
        bal2 = get_balance(session, token, suid or "", did, phone=phone, max_retry=1, purge_expired=False)
        print(f"  hall after={bal2}")

    with ThreadPoolExecutor(max_workers=min(8, len(pairs))) as ex:
        list(ex.map(one, pairs))
    print(f"\n{C.G}Download-app test done{C.END}")


def claim_new_account_bonus(session, token, suid, device_id):
    body = {"task_type": None, "task_id": None, "bonus_id": None, "update_type": 94, "token": token}
    headers = {
        "Content-Type": "application/json",
        "token": token,
        "dudd": device_id,
        "suid": suid,
        "terminal": "128",
        "client-version": "2.10.4",
    }
    try:
        r = session.post(f"{BASE_URL}/api/task/claim", json=body, headers=headers, timeout=10)
        if r.json().get("code") == 200:
            print(f"  {C.G}20 bonus claimed{C.END}")
    except Exception:
        pass

def _register_response_json(session, response):
    if response is None:
        detail = str(getattr(session, "_last_net_error", "") or "PT request returned no response")
        raise RuntimeError(detail)
    return response.json()


def post_registration_direct_first(session, path, body, extra_headers=None, max_retry=1, timeout=15, keep_direct=False, require_s=True):
    direct = make_session({}, native=True)
    primary = None
    try:
        primary = post_signed(direct, path, body, extra_headers, max_retry=max_retry, timeout=timeout, require_s=require_s)
        if primary is not None:
            try:
                data = primary.json()
            except Exception:
                data = {}
            if isinstance(data, dict) and data.get("code") in (200, "200"):
                try:
                    session.cookies.update(direct.cookies)
                except Exception:
                    pass
                if keep_direct:
                    _set_session_proxy(session, {})
                return primary
        fallback = post_signed(session, path, body, extra_headers, max_retry=max_retry, timeout=timeout, require_s=require_s)
        return fallback if fallback is not None else primary
    finally:
        try:
            direct.close()
        except Exception:
            pass


_REGISTER_PASSWORD_PENDING = {}


def complete_registration_password(session, phone, password, device_id, token, suid, user_id, console_headers, error_context=None, defer_persistence=False):
    print(f"  {C.Y}Setting password...{C.END}")
    pool = ThreadPoolExecutor(max_workers=1)
    cf_job = pool.submit(get_cf_token_registration, WITHDRAW_SITE_KEY, PAGE_URL)
    cf_token = None
    try:
        cf_token = cf_job.result(timeout=45)
    except Exception:
        cf_token = None
    pool.shutdown(wait=False)
    if not cf_token:
        print(f"  {C.Y}Getting fresh cf-token...{C.END}")
        cf_token = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)

    print(f"  {C.Y}Setting password...{C.END}")
    body5 = {
        "token": token,
        "phone": phone_no_zero(phone),
        "telephone_code": "+63",
        "upd_column": "password",
        "password": md5(password),
        "type": "22",
    }
    extra5 = dict(console_headers, dudd=device_id, suid=suid)
    last_password_error = "no response"
    for password_try in range(2):
        if password_try:
            print(f"  {C.Y}Refreshing set-password CF token, attempt {password_try + 1}/2{C.END}")
            cf_token = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)
        if cf_token:
            extra5["cf-token"] = cf_token
            extra5["cf-scene"] = "COMMON_INVISABLE"
        else:
            extra5.pop("cf-token", None)
            extra5.pop("cf-scene", None)
        password_route = "proxy" if _session_proxy_dict(session) else "direct"
        print(f"  Set password payload: phone={phone_no_zero(phone)}, type=22 (no code) cf={'yes' if cf_token else 'NO'} route={password_route}")
        with _pp_launch_gate:
            r5 = post_signed(session, "/api/v2/set/phone/passwd", body5, extra5, max_retry=1, timeout=10, require_s=True)
        try:
            data5 = _register_response_json(session, r5)
            print(f"  Set password response: {data5}")
            if data5.get("code") == 200:
                print(f"  {C.G}Account ready; password confirmed{C.END}")
                _REGISTER_PASSWORD_PENDING.pop(phone_key(phone), None)
                if not defer_persistence:
                    save_account(phone, password, token, user_id, device_id)
                    save_session(phone, session, token, suid, device_id)
                    mark_cypherlink_status(phone, "Success")
                    bno, binb = append_numberkumag(phone)
                    if bno:
                        if binb >= NUMBERKUMAG_BATCH:
                            print(f"  {C.M}numberkumag.txt  Batch {bno} sealed ({NUMBERKUMAG_BATCH}){C.END}")
                        else:
                            print(f"  {C.C}numberkumag.txt  Batch {bno} {binb}/{NUMBERKUMAG_BATCH}{C.END}")
                return True
            last_password_error = str(data5.get("msg") or data5.get("message") or data5)
        except Exception as e:
            last_password_error = str(e)
            print(f"  {C.R}Set password error: {e}{C.END}")
        if password_try < 1:
            time.sleep(1)
    print(f"  {C.R}Password was not confirmed after 2 attempts: {last_password_error}{C.END}")
    if error_context is not None:
        error_context["message"] = last_password_error
        error_context["retry_password_only"] = True
    if not defer_persistence:
        save_session(phone, session, token, suid, device_id)
        add_to_retoken(phone)
    mark_cypherlink_status(phone, "Failed")
    return False


def register_one(session, phone, password, device_id, shared_cf_token=None, manual_otp=False, otp_waiter=None, otp_prompt=True, after_register=None, error_context=None, defer_persistence=False):
    print(f"  {C.C}Processing {phone}...{C.END}")
    phone = normalize_phone(phone)
    phone_short = phone_no_zero(phone)
    console_headers = {
        "terminal": "4",
        "client-version": "2.9.0",
        "User-Agent": "PlayTime-mobile/28.94 CFNetwork/3860.300.31 Darwin/25.2.0",
        "Accept": "*/*",
    }
    pending = _REGISTER_PASSWORD_PENDING.get(phone_key(phone))
    if pending and pending.get("password_ready"):
        print(f"  {C.Y}Retrying password only; bonus 20 is already verified{C.END}")
        return complete_registration_password(
            session, phone, password, pending["device_id"], pending["token"], pending["suid"],
            pending["user_id"], console_headers, error_context=error_context,
            defer_persistence=defer_persistence,
        )

    print(f"  {C.Y}Sending OTP to {phone}...{C.END}")
    # Get session proxy for CapSolver
    sess_proxy = None
    if session.proxies:
        sess_proxy = {"http": session.proxies.get("http"), "https": session.proxies.get("https")}
    sms_cf = shared_cf_token or ""
    body1 = {
        "phone": phone_short,
        "type": "2",
        "appPackageName": "com.playmate.playtime",
        "telephoneCode": "+63",
        "deviceId": device_id,
    }
    extra = dict(console_headers, dudd=device_id)
    if sms_cf:
        extra["cf-token"] = sms_cf
        body1["cf-token"] = sms_cf
        body1["cf-scene"] = "COMMON_INVISABLE"
    # Retry SMS send up to 3 times
    for sms_try in range(3):
        r1 = post_registration_direct_first(session, "/api/v2/sms/send/short/msg", body1, extra)
        if r1 is None:
            print(f"  {C.Y}No response, retry {sms_try + 1}/3{C.END}")
            session, _, new_ip = open_unique_session(phone, load_proxy())
            sess_proxy = _session_proxy_dict(session)
            print(f"  {phone} new IP={new_ip}")
            time.sleep(1)
            continue
        try:
            data = r1.json()
            if data.get("code") == 200:
                print(f"  {C.G}OTP1 sent successfully{C.END}")
                break
            if data.get("code") == 1 and "limit" in str(data.get("msg", "")).lower():
                print(f"  {C.R}Rate limited, skipping{C.END}")
                return False
            if data.get("code") == 104100 and sms_try < 2:
                sms_cf = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)
                if sms_cf:
                    extra["cf-token"] = sms_cf
                    extra["cf-scene"] = "COMMON_INVISABLE"
                    body1["cf-token"] = sms_cf
                    body1["cf-scene"] = "COMMON_INVISABLE"
                time.sleep(1)
                continue
            message = "PT rejected captcha verification. Try again." if data.get("code") == 104100 else str(data.get("msg") or data)
            print(f"  {C.R}Send OTP failed: {message}{C.END}")
            return False
        except Exception as e:
            print(f"  {C.R}Send OTP error: {e}{C.END}")
            if sms_try < 2:
                time.sleep(1)
                continue
            return False
    else:
        return False

    send_time = int(time.time() * 1000)

    def _sms_resend(body, extra, site_key, label):
        print(f"  {C.Y}{label}: no OTP, resend...{C.END}")
        tok = get_cf_token_registration(site_key, PAGE_URL) or get_cf_token_registration(SITE_KEY, PAGE_URL)
        if tok:
            extra["cf-token"] = tok
            body["cf-token"] = tok
        r = post_signed(session, "/api/v2/sms/send/short/msg", body, extra)
        try:
            data = r.json() if r is not None else {}
        except Exception:
            data = {}
        code = data.get("code")
        if code in (200, "200"):
            print(f"  {C.G}{label} resent successfully{C.END}")
        if code == 1 and "limit" in str(data.get("msg", "")).lower():
            print(f"  {C.R}Rate limited, stop resend{C.END}")
            return False
        if code == 104100:
            tok = get_cf_token_registration(site_key, PAGE_URL)
            if tok:
                extra["cf-token"] = tok
                body["cf-token"] = tok
            r = post_signed(session, "/api/v2/sms/send/short/msg", body, extra)
            try:
                data = r.json() if r is not None else {}
            except Exception:
                data = {}
            code = data.get("code")
            if code in (200, "200"):
                print(f"  {C.G}{label} resent successfully{C.END}")
        return code in (200, "200")

    if otp_waiter:
        print(f"  {C.Y}Waiting HeroSMS OTP for {phone}...{C.END}")
        otp1 = otp_waiter(phone)
        if otp1:
            print(f"  {C.G}Using OTP1 for {phone}: {otp1}{C.END}")
    elif manual_otp:
        print(f"  {C.Y}SMS sent to {phone}. Type the OTP.{C.END}")
        otp1 = ask_otp_manual(phone, "FIRST")
    else:
        print(f"  {C.Y}Waiting for OTP...{C.END}")
        otp1 = get_latest_otp(phone, after_timestamp=send_time - 2000, max_age_seconds=90, wait_seconds=30)
        for n in range(1, 3):
            if otp1:
                break
            if not _sms_resend(body1, extra, WITHDRAW_SITE_KEY, "OTP1"):
                break
            send_time = int(time.time() * 1000)
            print(f"  {C.Y}Waiting OTP after resend {n}/2...{C.END}")
            otp1 = get_latest_otp(phone, after_timestamp=send_time - 2000, max_age_seconds=90, wait_seconds=25)
        if not otp1 and otp_prompt:
            otp1 = input(f"  {C.Y}>>> Enter FIRST OTP for {phone}: {C.END}").strip()
        if otp1:
            print(f"  {C.G}Using OTP1 for {phone}: {otp1}{C.END}")
    if not otp1:
        print(f"  {C.R}No OTP1 for {phone}{C.END}")
        return False

    print(f"  {C.Y}Registering account...{C.END}")
    import uuid
    # Register uses COMMON_INVISABLE scene (WITHDRAW_SITE_KEY)
    sess_proxy = None
    if session.proxies:
        sess_proxy = {"http": session.proxies.get("http"), "https": session.proxies.get("https")}
    reg_cf = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)
    if not reg_cf:
        reg_cf = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)
    body2 = {
        "appChannel": "h5",
        "appPackageName": "com.playmate.playtime",
        "deviceId": device_id,
        "deviceModel": "WEB",
        "deviceVersion": "WEB",
        "appVersion": "2.10.3.1",
        "sysTimezone": "null",
        "sysLanguage": "null",
        "source": "4",
        "isNative": "0",
        "telephoneCode": "+63",
        "registration_channel": "H5",
        "phone": phone,
        "verifyCode": otp1,
        "referral_code": "",
        "type": "2",
        "cf-scene": "COMMON_INVISABLE",
        "idfa": str(uuid.uuid4()),
        "gclid": "",
        "gbraid": "",
        "wbraid": "",
        "version": "",
        "twclid": "",
    }
    if reg_cf:
        body2["cf-token"] = reg_cf
    extra2 = dict(console_headers, dudd=device_id, **{"cf-scene": "COMMON_INVISABLE"})
    if reg_cf:
        extra2["cf-token"] = reg_cf
    r2 = post_registration_direct_first(session, "/api/v2/player/sign-in", body2, extra2, max_retry=2, timeout=10)
    if r2 is None:
        print(f"  {C.Y}Registration sign-in returned no response; trying a fresh route{C.END}")
        session, _, new_ip = open_unique_session(phone, load_proxy())
        print(f"  {phone} fresh route IP={new_ip}")
        r2 = post_signed(session, "/api/v2/player/sign-in", body2, extra2, max_retry=1, timeout=8)

    token = suid = None
    user_id = None
    try:
        data = _register_response_json(session, r2)
        if data.get("code") == 200:
            token = data["data"]["token"]
            suid = data["data"]["user_info"].get("suid", "")
            user_id = data["data"]["user_info"]["user_id"]
            if error_context is not None:
                error_context.update({
                    "token": token, "suid": suid, "device_id": device_id, "user_id": user_id,
                })
            claim_new_account_bonus(session, token, suid, device_id)
            bonus_account = {
                "phone": phone, "session": session, "token": token,
                "suid": suid, "device_id": device_id,
            }
            claim_one_register20(bonus_account)
            balance_text = None
            bonus_balance = None
            for bonus_try in range(3):
                balance_text = get_balance(
                    session, token, suid, device_id, phone=phone,
                    max_retry=1, purge_expired=False,
                )
                bonus_balance = parse_balance_pesos(balance_text)
                if bonus_balance is not None and float(bonus_balance) == 20.0:
                    break
                if bonus_try < 2:
                    time.sleep(1)
            if bonus_balance is None or float(bonus_balance) != 20.0:
                print(f"  {C.R}Registration rejected: exact integer bonus 20 is required; wallet={balance_text}{C.END}")
                if error_context is not None:
                    error_context["message"] = "Exact bonus 20 is required"
                    error_context["terminal"] = True
                _REGISTER_PASSWORD_PENDING.pop(phone_key(phone), None)
                mark_cypherlink_status(phone, "Failed")
                return False
            print(f"  {C.G}Bonus 20 verified{C.END}")
            _REGISTER_PASSWORD_PENDING[phone_key(phone)] = {
                "token": token, "suid": suid, "device_id": device_id,
                "user_id": user_id, "password_ready": False,
            }
            if after_register is not None:
                after_register(session, token, suid, device_id)
        else:
            if error_context is not None:
                error_context["message"] = str(data.get("msg") or data.get("message") or data)
            print(f"  {C.R}Register failed: {data.get('msg')}{C.END}")
            return False
    except Exception as e:
        if error_context is not None:
            error_context["message"] = str(e)
        print(f"  {C.R}Register error: {e}{C.END}")
        return False

    print(f"  {C.Y}Sending second OTP (type 22 set-password)...{C.END}")
    sms_cf2 = get_cf_token_registration(WITHDRAW_SITE_KEY, PAGE_URL)
    body3 = {
        "phone": phone_short,
        "telephoneCode": "+63",
        "type": "22",
        "deviceId": device_id,
        "token": token,
    }
    extra3 = dict(console_headers, dudd=device_id, suid=suid, **{"cf-scene": "COMMON_INVISABLE"})
    if sms_cf2:
        extra3["cf-token"] = sms_cf2
    send_time2 = int(time.time() * 1000)
    r3 = post_registration_direct_first(session, "/api/v2/sms/send/short/msg", body3, extra3)
    try:
        second_send = _register_response_json(session, r3)
        if second_send.get("code") in (200, "200"):
            print(f"  {C.G}Second OTP sent successfully{C.END}")
        if second_send.get("code") not in (200, "200"):
            print(f"  {C.R}Second OTP was not sent{C.END}")
            if not defer_persistence:
                save_account(phone, password, token, user_id, device_id)
                save_session(phone, session, token, suid, device_id)
            mark_cypherlink_status(phone, "Failed")
            return False
    except Exception:
        print(f"  Second OTP send raw: {getattr(r3, 'text', '')[:180]}")

    second_otp_retry = 0
    while True:
        if otp_waiter:
            print(f"  {C.Y}Waiting HeroSMS OTP2 for {phone}...{C.END}")
            otp2 = otp_waiter(phone)
            if otp2:
                print(f"  {C.G}Using OTP2 for {phone}: {otp2}{C.END}")
        elif manual_otp:
            otp2 = ask_otp_manual(phone, "SECOND")
        else:
            print(f"  {C.Y}Waiting for second OTP for {phone}...{C.END}")
            otp2 = get_latest_otp(phone, after_timestamp=send_time2 - 2000, exclude_otp=otp1, max_age_seconds=90, wait_seconds=30)
            for n in range(1, 3):
                if otp2:
                    break
                if not _sms_resend(body3, extra3, WITHDRAW_SITE_KEY, "OTP2"):
                    break
                send_time2 = int(time.time() * 1000)
                print(f"  {C.Y}Waiting OTP2 after resend {n}/2...{C.END}")
                otp2 = get_latest_otp(
                    phone, after_timestamp=send_time2 - 2000, exclude_otp=otp1,
                    max_age_seconds=90, wait_seconds=25,
                )
            if not otp2 and otp_prompt:
                otp2 = input(f"  {C.Y}>>> Enter SECOND OTP for {phone}: {C.END}").strip()
            if otp2:
                print(f"  {C.G}Using OTP2 for {phone}: {otp2}{C.END}")
        if not otp2:
            print(f"  {C.R}No OTP2{C.END}")
            if not defer_persistence:
                save_account(phone, password, token, user_id, device_id)
                save_session(phone, session, token, suid, device_id)
            mark_cypherlink_status(phone, "Failed")
            return False

        print(f"  {C.Y}Verifying second OTP...{C.END}")
        body4 = {
            "token": token,
            "phone": phone_short,
            "telephoneCode": "+63",
            "code": otp2,
            "type": "22",
        }
        r4 = post_registration_direct_first(session, "/api/v2/sms/verify/short/msg/code", body4, {"dudd": device_id, "suid": suid, "client-version": "2.10.4"}, max_retry=1, timeout=10, keep_direct=True)
        if r4 is None:
            print(f"  {C.Y}Second OTP verify returned no response; trying a fresh route{C.END}")
            session, _, new_ip = open_unique_session(phone, load_proxy())
            print(f"  {phone} OTP verify fresh route IP={new_ip}")
            r4 = post_signed(session, "/api/v2/sms/verify/short/msg/code", body4, {"dudd": device_id, "suid": suid, "client-version": "2.10.4"}, max_retry=1, timeout=8)
        try:
            vdata = _register_response_json(session, r4)
            print(f"  Verify response: {vdata}")
            if vdata.get("code") not in (200, "200"):
                verify_message = str(vdata.get("msg") or vdata.get("message") or vdata)
                if error_context is not None:
                    error_context["message"] = verify_message
                print(f"  {C.R}Verify failed: {verify_message}{C.END}")
                if otp_waiter and second_otp_retry < 2:
                    second_otp_retry += 1
                    print(f"  {C.Y}Requesting a fresh second OTP, recovery {second_otp_retry}/2{C.END}")
                    if _sms_resend(body3, extra3, WITHDRAW_SITE_KEY, "OTP2 recovery"):
                        continue
                if not defer_persistence:
                    save_account(phone, password, token, user_id, device_id)
                    save_session(phone, session, token, suid, device_id)
                mark_cypherlink_status(phone, "Failed")
                return False
        except Exception as exc:
            if error_context is not None:
                error_context["message"] = str(exc)
            print(f"  Verify raw: {r4.text[:200] if r4 else 'No response'}")
            if not defer_persistence:
                save_account(phone, password, token, user_id, device_id)
                save_session(phone, session, token, suid, device_id)
            mark_cypherlink_status(phone, "Failed")
            return False
        break

    pending = _REGISTER_PASSWORD_PENDING.get(phone_key(phone))
    if pending:
        pending["password_ready"] = True
    return complete_registration_password(
        session, phone, password, device_id, token, suid, user_id, console_headers,
        error_context=error_context, defer_persistence=defer_persistence,
    )

def login_with_security_check(session, phone, password, device_id, cfg, force_otp=False, existing_token=None, existing_suid=None, cf_page=None, skip_otp=True, quiet=False, cf_first=True, _pw_fallback=True):
    # Prefer saved token first
    if existing_token and not force_otp:
        try:
            body = {"token": existing_token}
            extra = {"dudd": device_id, "suid": existing_suid or ""}
            r = post_signed(session, "/api/v2/jili/backhall", body, extra)
            if r and r.json().get("code") == 200:
                if not quiet:
                    print(f"  {C.G}Using saved token for {phone}{C.END}")
                return existing_token, existing_suid or "", None
        except Exception:
            pass

    hashed = md5(password)
    phone_norm = normalize_phone(phone)
    # Match HAR: appVersion 2.10.3.1, cf-token in BODY, idfa present
    import uuid
    base_body = {
        "appChannel": "h5",
        "appPackageName": "com.playmate.playzone",
        "deviceId": device_id,
        "deviceModel": "WEB",
        "deviceVersion": "WEB",
        "appVersion": "2.10.3.1",
        "sysTimezone": "null",
        "sysLanguage": "null",
        "source": "4",
        "isNative": "0",
        "telephoneCode": "+63",
        "registration_channel": "H5",
        "phone": phone_norm,
        "idfa": str(uuid.uuid4()),
        "gclid": "",
        "gbraid": "",
        "wbraid": "",
        "version": "",
        "twclid": "",
    }

    # ---- 1) Password login: CapSolver CF first. ----
    page_for_cf = cf_page or PAGE_URL
    body = dict(base_body)
    body["password"] = hashed
    extra = {"dudd": device_id}

    def apply_login_cf(cf_token):
        if not cf_token:
            return
        body["cf-token"] = cf_token
        body["cf-scene"] = "COMMON_INVISABLE"
        extra["cf-scene"] = "COMMON_INVISABLE"
        extra["cf-token"] = cf_token

    def save_login_ok(payload):
        token = payload["data"]["token"]
        suid = payload["data"]["user_info"].get("suid", "")
        uid = payload["data"]["user_info"]["user_id"]
        save_account(phone, password, token, uid, device_id)
        save_token(phone, password, token, uid, device_id)
        save_session(phone, session, token, suid, device_id)
        session._login_password = password
        session._login_bad_pw = False
        return token, suid, uid

    def sign_in_cf(page):
        cf = get_cf_token_login(WITHDRAW_SITE_KEY, page, quiet=quiet)
        if not cf:
            return None, None, None, None
        apply_login_cf(cf)
        resp = post_signed(session, "/api/v2/player/sign-in", body, extra, max_retry=1)
        if resp is None:
            return None, None, None, None
        try:
            payload = resp.json() if resp is not None else {}
        except Exception:
            return resp, None, None, None
        return resp, payload, payload.get("code"), payload.get("msg")

    data = {}
    code = None
    msg = None
    r = None

    r, data, code, msg = sign_in_cf(page_for_cf)
    if r is None and data is None:
        session._login_net_fail = True
        if not quiet:
            print(f"  {C.R}{phone} captcha/login fail{C.END}")
        return None, None, None
    session._login_net_fail = False
    if not quiet and code is not None:
        print(f"  Password login: code={code} msg={msg}")
    if code == 200:
        return save_login_ok(data)
    if code == 104100:
        r, data, code, msg = sign_in_cf(PAGE_URL)
        if not quiet and code is not None:
            print(f"  Password login retry: code={code} msg={msg}")
        if code == 200:
            return save_login_ok(data)

    # 102122 = Need OTP Login (exact HAR response)
    if code not in (102122, 102124, 104100) and not force_otp:
        if session is not None:
            session._login_code = code
            session._login_msg = msg
        if _pw_fallback and _login_wrong_password(code, msg):
            extras = [p for p in _uniq_passwords(_LOGIN_FALLBACK_PWS) if p != (password or "").strip()]
            for i, nxt in enumerate(extras):
                print(
                    f"  {C.Y}{phone_key(phone)} incorrect password, trying password {i + 2}{C.END}",
                    flush=True,
                )
                tok, suid, uid = login_with_security_check(
                    session, phone, nxt, device_id, cfg,
                    force_otp=force_otp, existing_token=None, existing_suid=None,
                    cf_page=cf_page, skip_otp=skip_otp, quiet=quiet, cf_first=cf_first,
                    _pw_fallback=False,
                )
                if tok:
                    return tok, suid, uid
            if session is not None:
                session._login_bad_pw = True
        if not quiet:
            print(f"  {C.R}Login failed: {msg}{C.END}")
        return None, None, None

    if skip_otp:
        if not quiet:
            print(f"  {C.R}Password login did not land (code={code} msg={msg}). OTP skipped.{C.END}")
        return None, None, None

    print(f"  {C.Y}Need OTP for {phone}{C.END}")

    # ---- 2) Send SMS type=2 ----
    print(f"  {C.Y}Sending SMS (SCENE_SMS)...{C.END}")
    sms_cf = get_cf_token(SITE_KEY, PAGE_URL)
    body_otp = {
        "phone": phone_norm,
        "telephoneCode": "+63",
        "type": "2",
        "deviceId": device_id,
        "appPackageName": "com.playmate.playzone",
    }
    extra_otp = {"dudd": device_id, "cf-scene": "COMMON_MANAGED"}
    if sms_cf:
        extra_otp["cf-token"] = sms_cf
    send_time = int(time.time() * 1000)
    r_sms = post_signed(session, "/api/v2/sms/send/short/msg", body_otp, extra_otp)
    if r_sms is None:
        session._login_net_fail = True
        print(f"  {C.R}SMS send failed (proxy). Will rotate.{C.END}")
        return None, None, None
    try:
        sms_data = r_sms.json() if r_sms is not None else {}
        print(f"  SMS: code={sms_data.get('code')} msg={sms_data.get('msg')}")
        if sms_data.get("code") not in (200, "200"):
            if sms_data.get("code") in (1, 104100) or "limit" in str(sms_data.get("msg","")).lower():
                session._login_net_fail = True
                print(f"  {C.Y}SMS temporary fail, rotating{C.END}")
                return None, None, None
    except Exception as e:
        print(f"  SMS error: {e}")
        session._login_net_fail = True
        return None, None, None

    # ---- 3) Wait for OTP while fetching CF for final login ----
    pool = ThreadPoolExecutor(max_workers=1)
    cf_job = pool.submit(get_cf_token_login, WITHDRAW_SITE_KEY, PAGE_URL)
    otp = get_latest_otp(phone, after_timestamp=send_time - 3000, max_age_seconds=90, wait_seconds=50)
    login_cf = None
    try:
        login_cf = cf_job.result(timeout=50)
    except Exception:
        login_cf = get_cf_token_login(WITHDRAW_SITE_KEY, PAGE_URL)
    pool.shutdown(wait=False)

    if not otp:
        otp = input(f"{C.Y}>>> Enter OTP for {phone}: {C.END}").strip()
    if not otp:
        return None, None, None
    print(f"  {C.G}Using OTP {otp}{C.END}")

    # ---- 4) OTP login matching HAR exactly: verifyCode only, NO password, cf-token in body ----
    body2 = dict(base_body)
    body2["verifyCode"] = otp
    body2["referral_code"] = ""
    body2["type"] = "2"
    if login_cf:
        body2["cf-token"] = login_cf
        body2["cf-scene"] = "COMMON_INVISABLE"
    extra2 = {"dudd": device_id, "cf-scene": "COMMON_INVISABLE"}
    if login_cf:
        extra2["cf-token"] = login_cf

    r2 = post_signed(session, "/api/v2/player/sign-in", body2, extra2)
    try:
        data2 = r2.json() if r2 is not None else {}
    except Exception:
        print(f"  {C.R}OTP login not JSON: {getattr(r2, 'text', '')[:200]}{C.END}")
        return None, None, None

    code2 = data2.get("code")
    msg2 = data2.get("msg")
    print(f"  OTP login: code={code2} msg={msg2}")

    if code2 == 200:
        token = data2["data"]["token"]
        suid = data2["data"]["user_info"].get("suid", "")
        uid = data2["data"]["user_info"]["user_id"]
        save_account(phone, password, token, uid, device_id)
        save_token(phone, password, token, uid, device_id)
        save_session(phone, session, token, suid, device_id)
        session._login_password = password
        session._login_bad_pw = False
        print(f"  {C.G}Login OK {phone}{C.END}")
        return token, suid, uid

    print(f"  {C.Y}Retry with password + verifyCode...{C.END}")
    body3 = dict(base_body)
    body3["password"] = hashed
    body3["verifyCode"] = otp
    body3["type"] = "2"
    body3["referral_code"] = ""
    if login_cf:
        body3["cf-token"] = login_cf
        body3["cf-scene"] = "COMMON_INVISABLE"
    r3 = post_signed(session, "/api/v2/player/sign-in", body3, extra2)
    try:
        data3 = r3.json() if r3 is not None else {}
        print(f"  Fallback: code={data3.get('code')} msg={data3.get('msg')}")
        if data3.get("code") == 200:
            token = data3["data"]["token"]
            suid = data3["data"]["user_info"].get("suid", "")
            uid = data3["data"]["user_info"]["user_id"]
            save_account(phone, password, token, uid, device_id)
            save_token(phone, password, token, uid, device_id)
            save_session(phone, session, token, suid, device_id)
            session._login_password = password
            session._login_bad_pw = False
            print(f"  {C.G}Login OK {phone} (fallback){C.END}")
            return token, suid, uid
    except Exception as e:
        print(f"  Fallback error: {e}")

    print(f"  {C.R}OTP login failed{C.END}")
    return None, None, None


NATIVE_CLIENT_VERSION = "2.10.6"
NATIVE_APP_VERSION = "2.10.6"
NATIVE_UA = "okhttp/4.12.0"
NATIVE_PKG = "com.playmate.playzone"
ANDROID_PROFILES = [
    ("SM-A155F", "14"),
    ("SM-A055F", "14"),
    ("SM-A145F", "14"),
    ("SM-A135F", "13"),
    ("SM-A127F", "13"),
    ("SM-A047F", "13"),
    ("SM-A236E", "14"),
    ("SM-A346E", "14"),
    ("SM-A057F", "14"),
    ("SM-M156B", "14"),
    ("CPH2527", "14"),
    ("CPH2477", "13"),
    ("CPH2387", "13"),
    ("CPH2579", "14"),
    ("CPH2631", "14"),
    ("V2247", "13"),
    ("V2307", "14"),
    ("V2238", "13"),
    ("V2140", "13"),
    ("V2338", "14"),
    ("220733SG", "13"),
    ("22120RN86G", "13"),
    ("23076RN4BI", "14"),
    ("23021RAAEG", "13"),
    ("RMX3760", "13"),
    ("RMX3710", "13"),
    ("X669", "13"),
    ("X6831", "13"),
    ("KJ5", "14"),
    ("LH7n", "14"),
]


def generate_native_device_id():
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=12))


def apply_native_headers(session):
    session.headers["User-Agent"] = NATIVE_UA
    session.headers["Accept"] = "*/*"
    session.headers["Accept-Language"] = "en-PH,en;q=0.9"
    session.headers["Accept-Encoding"] = "gzip, deflate, br"
    session.headers["Cache-Control"] = "no-cache"
    session.headers.pop("Origin", None)
    session.headers.pop("Referer", None)


def sticky_android_profile(phone, row=None, taken_models=None):
    row = row if isinstance(row, dict) else {}
    pk = phone_key(phone)
    did = str(row.get("did") or "").strip()
    if not did:
        did = generate_native_device_id()
    model = str(row.get("device_model") or "").strip()
    version = str(row.get("device_version") or "").strip()
    if not model or not version:
        idx = int(hashlib.md5(pk.encode("utf-8")).hexdigest(), 16) % len(ANDROID_PROFILES)
        model, version = ANDROID_PROFILES[idx]
        if taken_models is not None:
            for i in range(len(ANDROID_PROFILES)):
                m, v = ANDROID_PROFILES[(idx + i) % len(ANDROID_PROFILES)]
                if m not in taken_models:
                    model, version = m, v
                    break
            taken_models.add(model)
    idfa = str(row.get("idfa") or "").strip() or str(uuid.uuid4())
    return {"did": did, "model": model, "version": version, "idfa": idfa}


NATIVE_IP_TRIES = 3
NATIVE_SWEEPS = 3
NATIVE_SIGNIN_SEM = threading.Semaphore(16)
NATIVE_CAPTCHA_SEM = threading.Semaphore(16)


def _native_login_retry(code, msg):
    if _login_needs_cf(code, msg):
        return True
    blob = ("%s %s" % (code, msg or "")).lower()
    return any(x in blob for x in (
        "00006", "incorrect verification", "800", "refresh",
        "no cf", "no response", "timeout", "proxy", "502", "503", "429",
    ))


def _native_hard_fail(code, msg):
    blob = ("%s %s" % (code, msg or "")).lower()
    if "verification" in blob or "captcha" in blob or "cf-token" in blob:
        return False
    if code in (102122, 102124, "102122", "102124"):
        return True
    return any(x in blob for x in (
        "password", "passwd", "wrong pass", "not exist", "does not exist",
        "disabled", "frozen", "banned", "suspend", "blacklist",
        "102111", "102112", "user not", "need otp",
    ))


def native_sign_in_body(phone, password, profile, cf_token=None):
    body = {
        "appChannel": "android",
        "appPackageName": NATIVE_PKG,
        "deviceId": profile["did"],
        "deviceModel": profile["model"],
        "deviceVersion": profile["version"],
        "appVersion": NATIVE_APP_VERSION,
        "sysTimezone": "Asia/Manila",
        "sysLanguage": "en-PH",
        "source": "3",
        "isNative": "1",
        "telephoneCode": "+63",
        "registration_channel": "Android",
        "phone": phone,
        "password": md5(password),
        "idfa": profile["idfa"],
    }
    extra = {
        "dudd": profile["did"],
        "client-version": NATIVE_CLIENT_VERSION,
        "User-Agent": NATIVE_UA,
        "Accept": "*/*",
        "Accept-Language": "en-PH,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "no-cache",
    }
    if cf_token:
        body["cf-token"] = cf_token
        body["cf-scene"] = "COMMON_INVISABLE"
        extra["cf-token"] = cf_token
        extra["cf-scene"] = "COMMON_INVISABLE"
    return body, extra


def persist_native_login(phone, password, uid, token, suid, profile):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    update_account_json(
        phone,
        token=token,
        password=password,
        did=profile["did"],
        suid=suid,
        extra={
            "uid": uid,
            "device_model": profile["model"],
            "device_version": profile["version"],
            "idfa": profile["idfa"],
            "ld_warmup": now,
            "native_login": now,
            "native_channel": "android",
        },
    )
    ok_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "ldplayer_warmup", "warmup_ok.txt",
    )
    try:
        os.makedirs(os.path.dirname(ok_path), exist_ok=True)
        with _account_file_lock:
            with open(ok_path, "a", encoding="utf-8") as f:
                f.write("%s|%s|%s|native\n" % (normalize_phone(phone), password or "", uid or ""))
    except Exception:
        pass


def login_native_android(session, phone, password, profile, quiet=False, _pw_fallback=True):
    """Password sign-in as Android native app. No OTP. CF on every try.

    Returns (token, suid, uid, last_msg). last_msg is set on fail.
    """
    if _pw_fallback:
        extras = [p for p in _uniq_passwords(_LOGIN_FALLBACK_PWS) if p != (password or "").strip()]
        pws = _uniq_passwords(password, extras)
        if len(pws) > 1:
            last_msg = "fail"
            for i, pw in enumerate(pws):
                if i:
                    print(
                        f"  {C.Y}{phone_key(phone)} incorrect password, trying password {i + 1}{C.END}",
                        flush=True,
                    )
                tok, suid, uid, last_msg = login_native_android(
                    session, phone, pw, profile, quiet=quiet, _pw_fallback=False,
                )
                if tok:
                    return tok, suid, uid, last_msg
                if not _login_wrong_password(None, last_msg):
                    return None, None, None, last_msg
            if session is not None:
                session._login_bad_pw = True
            return None, None, None, last_msg
    phone0 = normalize_phone(phone)
    bare = phone0[1:] if phone0.startswith("0") else phone0
    phones = [phone0, bare] if bare != phone0 else [phone0]
    last_msg = ""
    last_code = None
    cf = ""
    for attempt in range(1, 4):
        use_phone = phones[(attempt - 1) % len(phones)]
        if not quiet:
            print(f"  {C.Y}{phone_key(phone0)} native try {attempt}/3 phone={use_phone}{C.END}")
        if not cf and (attempt == 1 or _login_needs_cf(last_code, last_msg)):
            cf = get_cf_token_login_fast(WITHDRAW_SITE_KEY, PAGE_URL, quiet=quiet)
            if not cf:
                last_msg = "no CF token"
                last_code = None
                if not quiet:
                    print(f"  {C.Y}{last_msg}{C.END}")
                break
        body, extra = native_sign_in_body(use_phone, password, profile, cf or None)
        time.sleep(random.uniform(0.2, 0.5))
        with NATIVE_SIGNIN_SEM:
            r = post_signed(session, "/api/v2/player/sign-in", body, extra, max_retry=3)
        if r is None:
            session._login_net_fail = True
            last_msg = getattr(session, "_last_net_error", "") or "no response"
            last_code = None
            if not quiet:
                print(f"  {C.R}native no response {str(last_msg)[:120]}{C.END}")
            time.sleep(1.0)
            continue
        session._login_net_fail = False
        try:
            data = r.json() if r is not None else {}
        except Exception:
            last_msg = (getattr(r, "text", "") or "")[:180] or "not json"
            last_code = None
            if not quiet:
                print(f"  {C.R}native not json {last_msg}{C.END}")
            continue
        last_code = data.get("code")
        msg = data.get("msg")
        last_msg = "%s %s" % (last_code, msg)
        if not quiet:
            print(f"  native login: code={last_code} msg={msg}")
        if last_code in (200, "200"):
            payload = data.get("data") or {}
            token = payload.get("token")
            info = payload.get("user_info") or {}
            suid = info.get("suid", "")
            uid = info.get("user_id")
            if not token:
                last_msg = "200 empty token"
                continue
            try:
                save_account(phone0, password, token, uid, profile["did"])
                save_token(phone0, password, token, uid, profile["did"])
                save_session(phone0, session, token, suid, profile["did"])
            except Exception as e:
                if not quiet:
                    print(f"  {C.Y}native persist {e}{C.END}")
            session._login_password = password
            session._login_bad_pw = False
            return token, suid, uid, "ok"
        if _native_hard_fail(last_code, msg):
            break
        if _native_login_retry(last_code, msg) and attempt < 3:
            cf = ""
            if not quiet:
                print(f"  {C.Y}CF retry {attempt + 1}/3 with fresh token{C.END}")
            time.sleep(1.0)
            continue
        break
    if not quiet:
        print(f"  {C.R}native login failed: {last_msg}{C.END}")
    return None, None, None, last_msg or "fail"


def native_already_warmed(phone, json_acc):
    pk = phone_key(phone)
    row = {}
    if json_acc:
        row = json_acc.get(pk) or json_acc.get(phone_no_zero(phone)) or {}
    return bool(row.get("native_login") or row.get("ld_warmup"))


def native_warmup_pairs(pairs, skip_ok=False, workers=8, log_fn=None):
    """Android native sign-in for pasted accounts. Returns (ok_phones, fail_phones).

    Per account: up to NATIVE_IP_TRIES IPs. Retryable fails get NATIVE_SWEEPS waves.
    """
    say = log_fn or (lambda m: print(m, flush=True))
    if not pairs:
        say("%sAndroid native: no accounts%s" % (C.R, C.END))
        return [], []
    json_acc = load_accounts_json()
    accs = []
    skipped = []
    for phone, password in pairs:
        pk = phone_key(phone)
        if skip_ok and native_already_warmed(phone, json_acc):
            skipped.append(pk)
            continue
        accs.append((normalize_phone(phone), password))
    if skipped:
        say("%sSkip already native/LD %s%s" % (C.G, len(skipped), C.END))
        for pk in skipped:
            say("  skip %s" % pk)
    if not accs:
        say("%sAndroid native: all already warmed%s" % (C.G, C.END))
        return list(skipped), []
    workers = max(1, min(int(workers or 8), 16, len(accs)))
    say("%sAndroid native login %s accounts | workers %s | ip-retry %s | sweeps %s%s" % (
        C.G, len(accs), workers, NATIVE_IP_TRIES, NATIVE_SWEEPS, C.END,
    ))
    used_ips = set()
    ip_lock = threading.Lock()
    proxy = load_proxy()
    taken_models = set()
    for phone, _pw in accs:
        row = json_acc.get(phone_key(phone)) or json_acc.get(phone_no_zero(phone)) or {}
        m = str(row.get("device_model") or "").strip()
        if m:
            taken_models.add(m)
    ok_phones = list(skipped)
    fail_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "ldplayer_warmup", "warmup_fail.txt",
    )

    def one(pair):
        phone, password = pair
        pk = phone_key(phone)
        row = json_acc.get(pk) or json_acc.get(phone_no_zero(phone)) or {}
        with ip_lock:
            profile = sticky_android_profile(phone, row, taken_models=taken_models)
        time.sleep(random.uniform(0.4, 1.8))
        last_msg = ""
        ip = ""
        for ip_try in range(1, NATIVE_IP_TRIES + 1):
            if ip:
                _release_ip(ip, used_ips)
            try:
                session, _, ip = open_unique_session(
                    phone, proxy, used_ips, ip_lock, allow_shared=False,
                    quiet=True, native=True, allow_direct=False,
                    android_ver=profile.get("version"),
                )
            except Exception as e:
                last_msg = "session %s" % e
                say("%s%s IP try %s/%s session fail %s%s" % (
                    C.Y, pk, ip_try, NATIVE_IP_TRIES, e, C.END,
                ))
                time.sleep(1.2 * ip_try)
                continue
            apply_native_headers(session)
            say("%s%s IP=%s %s Android %s try %s/%s%s" % (
                C.C, pk, ip, profile["model"], profile["version"],
                ip_try, NATIVE_IP_TRIES, C.END,
            ))
            try:
                token, suid, uid, last_msg = login_native_android(
                    session, phone, password, profile, quiet=False,
                )
            except Exception as e:
                last_msg = str(e)
                token = None
                say("%s%s native exception %s%s" % (C.R, pk, e, C.END))
            if token:
                password = used_login_password(session, password)
                persist_native_login(phone, password, uid, token, suid, profile)
                say("%s%s native ok uid=%s did=%s%s" % (C.G, pk, uid, profile["did"], C.END))
                return "ok", pk, pair, ""
            if last_msg == "no CF token":
                say("%s%s captcha service unavailable; stop this account%s" % (C.Y, pk, C.END))
                return "service", pk, pair, last_msg
            if _native_hard_fail(None, last_msg):
                say("%s%s hard fail %s%s" % (C.R, pk, last_msg, C.END))
                return "hard", pk, pair, last_msg
            if ip_try < NATIVE_IP_TRIES:
                say("%s%s retry new IP %s/%s (%s)%s" % (
                    C.Y, pk, ip_try + 1, NATIVE_IP_TRIES, last_msg, C.END,
                ))
                time.sleep(1.2 * ip_try)
        say("%s%s native fail after %s IP (%s)%s" % (
            C.R, pk, NATIVE_IP_TRIES, last_msg, C.END,
        ))
        return "fail", pk, pair, last_msg

    def run_wave(batch, wave_no):
        n = len(batch)
        w = max(1, min(workers, n))
        if wave_no > 1:
            say("%sNative sweep %s/%s retry %s fail%s" % (
                C.Y, wave_no, NATIVE_SWEEPS, n, C.END,
            ))
            time.sleep(2.0)
        wave_ok = []
        wave_fail = []
        wave_hard = []
        wave_service = []
        with ThreadPoolExecutor(max_workers=w) as ex:
            futs = {ex.submit(one, pair): pair for pair in batch}
            for fut in as_completed(futs):
                pair = futs[fut]
                try:
                    status, pk, pair, msg = fut.result()
                except Exception as e:
                    say("%snative worker error %s: %s%s" % (C.R, phone_key(pair[0]), e, C.END))
                    wave_fail.append(pair)
                    continue
                if status == "ok":
                    wave_ok.append(pk)
                elif status == "hard":
                    wave_hard.append((pair, msg))
                elif status == "service":
                    wave_service.append((pair, msg))
                else:
                    wave_fail.append(pair)
        return wave_ok, wave_fail, wave_hard, wave_service

    pending = list(accs)
    hard_fail = []
    service_fail = []
    for wave in range(1, NATIVE_SWEEPS + 1):
        if not pending:
            break
        wave_ok, pending, wave_hard, wave_service = run_wave(pending, wave)
        ok_phones.extend(wave_ok)
        hard_fail.extend(wave_hard)
        service_fail.extend(wave_service)
        pending = [p for p in pending if p]

    fail_phones = []
    terminal_fail = [(p, m, "hard") for p, m in hard_fail]
    terminal_fail += [(p, m, "service") for p, m in service_fail]
    for pair, msg, kind in terminal_fail:
        pk = phone_key(pair[0])
        fail_phones.append(pk)
        say("%s%s %s %s%s" % (C.R, pk, kind, msg, C.END))
        try:
            os.makedirs(os.path.dirname(fail_path), exist_ok=True)
            with _account_file_lock:
                with open(fail_path, "a", encoding="utf-8") as f:
                    f.write("%s|%s||%s|%s\n" % (pair[0], pair[1] or "", kind, msg))
        except Exception:
            pass
    for pair in pending:
        pk = phone_key(pair[0])
        fail_phones.append(pk)
        try:
            os.makedirs(os.path.dirname(fail_path), exist_ok=True)
            with _account_file_lock:
                with open(fail_path, "a", encoding="utf-8") as f:
                    f.write("%s|%s||fail\n" % (pair[0], pair[1] or ""))
        except Exception:
            pass
        say("%s%s still fail after %s sweeps%s" % (C.R, pk, NATIVE_SWEEPS, C.END))
    say("%sAndroid native done ok=%s fail=%s%s" % (C.G, len(ok_phones), len(fail_phones), C.END))
    return ok_phones, fail_phones


def _paymongo_secret():
    try:
        s = str((load_config() or {}).get("paymongo_secret") or "").strip()
        if s:
            return s
    except Exception:
        pass
    return PAYMONGO_SECRET


@_timed("paymongo.pay")
def _paymongo_limit_remaining():
    return max(0, int(_paymongo_limit_until - time.time()))


def paymongo_web_pay(payload, amount, phone, ref):
    body = {"qr_string": payload, "amount": float(amount), "reference": ref}

    def accepted(data):
        if not data.get("ok") or not data.get("tid"):
            return None
        tid = str(data["tid"])
        with _paymongo_lock:
            _paid_qr_seen.add(payload)
        _paymongo_local.meta = {
            "ref": ref,
            "tid": tid,
            "amount": amount,
            "phone": phone,
            "qr_hash": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        }
        return True, tid

    if os.name == "posix":
        session = requests.Session()
        session.trust_env = False
        try:
            response = session.post("http://127.0.0.1:7720/pay", json=body, timeout=120)
            data = response.json()
            result = accepted(data)
            if result:
                return result
            return False, "PayMongo VPS browser: %s" % str(data.get("error") or ("HTTP %s" % response.status_code))[:300]
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            pass
        except Exception as exc:
            return False, "PayMongo VPS browser error: %s" % str(exc)[:180]
        finally:
            session.close()
    try:
        response = _tracker_post(
            DEFAULT_TRACKER_URL + "/api/paymongo/qr",
            payload=dict(body, secret=WORKER_REPORT_SECRET),
            timeout=120,
        )
        data = response.json()
    except Exception as exc:
        return False, "PayMongo browser bridge unavailable: %s" % str(exc)[:180]
    result = accepted(data)
    if result:
        return result
    return False, "PayMongo browser: %s" % str(data.get("error") or ("HTTP %s" % response.status_code))[:300]


def paymongo_pay(payload, amount, phone=""):
    """Pay one unique QRPh per account via v3 MPM execute with browser fallback."""
    global _paymongo_last, _paymongo_limit_until
    left = _paymongo_limit_remaining()
    if left > 0:
        return False, "cooldown: PayMongo QRPh limit (%ds left)" % left
    payload = (payload or "").strip()
    if payload.startswith("GCSH"):
        return False, "GCash cashier payload"
    if "000201" in payload and not payload.startswith("000201"):
        payload = payload[payload.find("000201"):]
    if not payload.startswith("000201"):
        return False, "not QRPh (000201)"
    pk = phone_key(phone or "x")[-10:]
    ref = ("pt%s%s" % (pk, uuid.uuid4().hex[:12]))[:35]
    try:
        cents = int(round(float(amount or 0) * 100))
    except Exception:
        cents = 0
    if cents <= 0:
        return False, "amount 0"
    body = {
        "qr_string": payload,
        "amount": cents,
        "reference_number": ref,
    }
    last_err = "paymongo fail"
    for attempt in range(6):
        reserved = False
        try:
            lock_started = time.perf_counter()
            with _paymongo_lock:
                if payload in _paid_qr_seen:
                    return False, "QR already sent"
                if payload in _paymongo_inflight:
                    return False, "QR already in flight"
                wait = 1.2 - (time.time() - _paymongo_last)
                if wait > 0:
                    time.sleep(wait)
                _paymongo_last = time.time()
                _paymongo_inflight.add(payload)
                reserved = True
            _perf_add("paymongo.lock", time.perf_counter() - lock_started)
            request_started = time.perf_counter()
            try:
                r = requests.post(
                    "https://api.paymongo.com/v3/qr/mpm/execute",
                    json=body,
                    auth=(_paymongo_secret(), ""),
                    headers={
                        "accept": "application/json",
                        "Idempotency-Key": ref,
                    },
                    timeout=30,
                )
            finally:
                _perf_add("paymongo.request", time.perf_counter() - request_started)
            try:
                data = r.json()
            except Exception:
                data = {"raw": (r.text or "")[:300]}
            if r.status_code in (200, 201):
                d = data.get("data") or {}
                tid = d.get("transfer_id") or d.get("id") or ref
                with _paymongo_lock:
                    _paid_qr_seen.add(payload)
                    _paymongo_inflight.discard(payload)
                    reserved = False
                _paymongo_local.meta = {
                    "ref": ref,
                    "tid": tid,
                    "amount": amount,
                    "phone": phone,
                    "qr_hash": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
                }
                return True, tid
            first_err = (data.get("errors") or [{}])[0] or {}
            err_code = str(first_err.get("code") or "").strip()
            err = first_err.get("detail") or str(data)
            last_err = f"{r.status_code} {err_code + ': ' if err_code else ''}{err}".strip()
            low_err = (err_code + " " + str(err)).lower()
            if r.status_code == 422 and ("limit" in low_err or "velocity" in low_err):
                _paymongo_limit_until = time.time() + 300.0
                return False, last_err
            if r.status_code in (401, 403, 404):
                return paymongo_web_pay(payload, amount, phone, ref)
            if r.status_code == 429 and attempt < 5:
                time.sleep(min(20.0, 2.0 * (2 ** attempt)) + random.uniform(0.2, 1.0))
                continue
            if r.status_code >= 500 and attempt < 5:
                time.sleep(2.0 * (attempt + 1))
                continue
            return False, last_err
        except Exception as e:
            last_err = str(e)
            if attempt < 5:
                time.sleep(1.5)
                continue
            return False, last_err
        finally:
            if reserved:
                with _paymongo_lock:
                    _paymongo_inflight.discard(payload)
    return False, last_err


def paymongo_transfer_status(tid):
    """Live PayMongo status: succeeded / pending / failed. None if unread."""
    tid = str(tid or "").strip()
    if not tid:
        return None
    try:
        r = requests.get(
            "https://api.paymongo.com/v2/transfers/" + tid,
            auth=(_paymongo_secret(), ""),
            headers={"accept": "application/json"},
            timeout=15,
        )
        data = r.json() if r.content else {}
        attrs = ((data.get("data") or {}).get("attributes") or {})
        st = str(attrs.get("status") or data.get("data", {}).get("status") or "").strip().lower()
        return st or None
    except Exception:
        return None


def _chrome_exe():
    for p in (
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ):
        if p and os.path.isfile(p):
            return p
    return ""


_QR_POS_LOCK = threading.Lock()
_QR_POS_I = 0
_QR_WIN_W = 400
_QR_WIN_H = 540
_QR_COLORS = ("#1a1a2e", "#16213e", "#1b4332", "#3d1f1f", "#2d2a1e", "#1e1b4b", "#3b1d3b", "#12343b")


def _qr_next_slot():
    global _QR_POS_I
    try:
        sw = int(ctypes.windll.user32.GetSystemMetrics(0) or 1920)
        sh = int(ctypes.windll.user32.GetSystemMetrics(1) or 1080)
    except Exception:
        sw, sh = 1920, 1080
    cols = max(1, sw // _QR_WIN_W)
    rows = max(1, sh // _QR_WIN_H)
    with _QR_POS_LOCK:
        i = _QR_POS_I
        _QR_POS_I += 1
    col = i % cols
    row = (i // cols) % rows
    x = col * _QR_WIN_W
    y = row * _QR_WIN_H
    return i, x, y, _QR_WIN_W, _QR_WIN_H


def _qr_move_hwnd(title, x, y, w, h):
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, _lp):
        if not user32.IsWindowVisible(hwnd):
            return True
        buf = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, buf, 512)
        if title and title in (buf.value or ""):
            found.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    SWP_SHOWWINDOW = 0x0040
    ok = False
    for hwnd in found:
        user32.SetWindowPos(hwnd, 0, int(x), int(y), int(w), int(h), SWP_SHOWWINDOW)
        ok = True
    return ok


def _qr_chrome_close(acc):
    proc = None
    if isinstance(acc, dict):
        proc = acc.pop("_qr_chrome", None)
    if not proc:
        return
    try:
        proc.terminate()
    except Exception:
        pass
    try:
        if proc.poll() is None:
            time.sleep(0.2)
            proc.kill()
    except Exception:
        pass


def _qr_chrome_open(path, phone, amount=None):
    chrome = _chrome_exe()
    if not chrome or not path or not os.path.isfile(path):
        return None
    abs_png = os.path.abspath(path)
    slot, x, y, ww, wh = _qr_next_slot()
    pesos = int(float(amount or 0))
    title = "%s  P%s" % (phone or "", pesos)
    bg = _QR_COLORS[slot % len(_QR_COLORS)]
    html_path = os.path.splitext(abs_png)[0] + ".html"
    src = os.path.basename(abs_png)
    try:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(
                "<!doctype html><html><head><meta charset=utf-8><title>%s</title>"
                "<style>html,body{margin:0;background:%s;color:#fff;font:20px/1.4 sans-serif;text-align:center}"
                ".n{font-size:28px;font-weight:700;padding:14px 8px 0}"
                "img{width:340px;height:340px;background:#fff;padding:10px;margin:10px auto;display:block}</style>"
                "</head><body><div class=n>%s</div><div>P%s</div>"
                "<img src=\"%s\" alt=qr></body></html>"
                % (title, bg, phone or "", pesos, src)
            )
    except Exception:
        html_path = abs_png
    file_url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    ud = os.path.join(
        os.environ.get("TEMP") or ".",
        "justine_qr_" + re.sub(r"\D", "", str(phone or "x"))[-10:],
    )
    try:
        os.makedirs(ud, exist_ok=True)
        proc = subprocess.Popen(
            [
                chrome,
                "--user-data-dir=" + ud,
                "--no-first-run",
                "--no-default-browser-check",
                "--window-size=%s,%s" % (ww, wh),
                "--window-position=%s,%s" % (x, y),
                "--app=" + file_url,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        def _place():
            for _ in range(20):
                time.sleep(0.15)
                if _qr_move_hwnd(title, x, y, ww, wh):
                    return
        threading.Thread(target=_place, daemon=True).start()
        print(f"  {C.G}{phone} QR Chrome slot {slot + 1} @ {x},{y}{C.END}")
        return proc
    except Exception as e:
        print(f"  {C.Y}{phone} Chrome QR miss: {e}{C.END}")
        return None


def _acc_password(acc):
    pw = str((acc or {}).get("password") or "").strip()
    if pw:
        return pw
    phone = phone_key((acc or {}).get("phone") or "")
    if not phone:
        return ""
    try:
        for row in load_accounts():
            if phone_key(row.get("phone") or "") == phone:
                return str(row.get("password") or "").strip()
    except Exception:
        pass
    return ""

_recharge_tier_lock = threading.Lock()
_recharge_tier_cond = threading.Condition(_recharge_tier_lock)
_recharge_tier_cache = {"at": 0.0, "data": None, "refreshing": False}


def _recharge_blob(data):
    blob = (data or {}).get("data") or {}
    if isinstance(blob, dict) and isinstance(blob.get("recharge"), dict):
        blob = blob["recharge"]
    return blob if isinstance(blob, dict) else {}


def _parse_recharge_tiers(data):
    rows = _recharge_blob(data).get("config")
    out = []
    if not isinstance(rows, list):
        return out
    for it in rows:
        if not isinstance(it, dict):
            continue
        try:
            lo = float(it.get("amount_min") or 0)
            hi = float(it.get("amount_max") or 0)
        except Exception:
            continue
        cid = it.get("id")
        if cid is None:
            continue
        extra = it.get("extra_amount")
        bonus = it.get("bonus")
        try:
            back = str(int(round(float(extra if extra not in (None, "") else bonus or 0))))
        except Exception:
            back = str(bonus or "0")
        out.append((lo, hi, str(cid), back))
    return out


def _parse_recharge_options(data):
    blob = _recharge_blob(data)
    options = []
    for channel in blob.get("recharge_options_channel") or []:
        if not isinstance(channel, dict):
            continue
        identifier = str(channel.get("channel") or channel.get("name") or channel.get("identifier") or "")
        if identifier.lower() in ("mayaqrph", "qrph", "qr"):
            options = channel.get("options") or []
            break
    if not options:
        options = (blob.get("options") or {}).get("recharge_options") or []
    parsed = set()
    for item in options:
        try:
            value = int(float(item.get("amount") or item.get("price") or 0)) if isinstance(item, dict) else int(float(item))
        except (TypeError, ValueError):
            continue
        if value > 0:
            parsed.add(value)
    return sorted(parsed)


def _recharge_tier_match(rows, amount):
    a = float(amount or 0)
    for lo, hi, cid, back in rows or []:
        if lo <= a <= hi:
            return cid, back
    return None


def _recharge_config(session, token, extra):
    with _recharge_tier_cond:
        cached = _recharge_tier_cache["data"]
        if cached is not None and time.time() - float(_recharge_tier_cache["at"] or 0) < 60:
            return cached
        if _recharge_tier_cache["refreshing"]:
            while _recharge_tier_cache["refreshing"]:
                _recharge_tier_cond.wait()
            cached = _recharge_tier_cache["data"]
            if cached is not None:
                return cached
            raise ValueError("PT deposit options are unavailable")
        _recharge_tier_cache["refreshing"] = True
    try:
        try:
            response = post_signed(
                session, "/api/v2/global-config/recharge",
                {"token": token, "api_compat": "1"}, extra,
            )
        except Exception as exc:
            raise ValueError("Could not read PT deposit options") from exc
        try:
            data = response.json() if response is not None else {}
        except Exception as exc:
            raise ValueError("PT deposit options returned an invalid response") from exc
        if data.get("code") not in (200, "200"):
            raise ValueError("PT deposit options failed: code=%s msg=%s" % (data.get("code"), data.get("msg")))
        config = {"tiers": _parse_recharge_tiers(data), "options": _parse_recharge_options(data)}
        if not config["options"]:
            raise ValueError("PT returned no QRPh deposit amounts")
    finally:
        with _recharge_tier_cond:
            _recharge_tier_cache["refreshing"] = False
            _recharge_tier_cond.notify_all()
    with _recharge_tier_cond:
        _recharge_tier_cache["data"] = config
        _recharge_tier_cache["at"] = time.time()
    return config


def _recharge_cashin_parameters(session, token, extra, amount):
    config = _recharge_config(session, token, extra)
    amount = int(amount)
    options = config["options"]
    if amount in options:
        amount_per, amount_num = amount, 1
    else:
        amount_per = next((value for value in reversed(options) if amount % value == 0), None)
        if amount_per is None:
            raise ValueError("Deposit amount does not match QRPh increments: %s" % ", ".join(map(str, options)))
        amount_num = amount // amount_per
    config_id, back_bonus = _recharge_tier_match(config["tiers"], amount) or ("0", "0")
    return config_id, back_bonus, amount_per, amount_num


def deposit_and_save_qr(session, token, suid, device_id, amount, phone=None, auto_pay=False, acc=None):
    amount = int(round(float(amount or 0)))
    if amount <= 0:
        print(f"  {C.R}Deposit amount invalid{C.END}")
        return None
    if auto_pay and _paymongo_limit_remaining() > 0:
        if acc is not None:
            acc["quota_skip"] = True
            acc["limit_skip"] = True
        print(f"  {C.R}{phone or ''} PayMongo limit cooldown ({_paymongo_limit_remaining()}s left), no new QR{C.END}")
        return "payfail_limit"
    extra = {"dudd": device_id, "suid": suid}
    try:
        config_id, back_bonus, amount_per, amount_num = _recharge_cashin_parameters(
            session, token, extra, amount,
        )
    except ValueError as exc:
        if acc is not None:
            acc["_deposit_error"] = str(exc)
        print(f"  {C.R}{exc}{C.END}")
        return "rejected"
    body = {
        "token": token,
        "appPackageName": "com.playmate.playzone",
        "appVersion": "2.10.3",
        "amount": str(amount),
        "identifier": "mayaqrph",
        "config_id": str(config_id),
        "amount_per": str(amount_per),
        "amount_num": str(amount_num),
        "back_bonus": str(back_bonus),
        "ratio_to_bonus": "1",
        "platform": "windows_1",
        "api_compat": "1",
    }
    r = None
    cf_refreshed = False
    cf_direct_retry = False
    for dep_try in range(3):
        r = post_signed(session, "/api/v2/payment/balance-add", body, extra)
        if r is not None:
            try:
                preview = r.json()
            except Exception:
                preview = {}
            if preview.get("code") == 104100 and not cf_refreshed:
                cf_refreshed = True
                print(f"  {C.Y}CF 104100, requesting managed token before deposit retry{C.END}")
                if _refresh_cf_headers(extra, body):
                    continue
            if preview.get("code") == 104100 and not cf_direct_retry:
                cf_direct_retry = True
                _set_session_proxy(session, no_proxy())
                print(f"  {C.Y}CF 104100 persists, one direct deposit retry{C.END}")
                continue
            break
        print(f"  {C.Y}Deposit no response, retry {dep_try + 1}/3{C.END}")
        time.sleep(2)
    if r is None:
        print(f"  {C.R}Deposit failed: no response after retries{C.END}")
        return None
    try:
        raw = r.text or ""
        head = raw.lstrip()[:80].lower()
        if r.status_code == 403 or head.startswith("<!doctype") or head.startswith("<html") or "cloudflare" in head:
            print(f"  {C.Y}Deposit CF 403, rotate IP{C.END}")
            return "cf403"
        data = r.json()
        if data.get("code") == 200:
            block = data.get("data") or {}
            qr = (block.get("qrcodeContent") or "").strip()
            order = block.get("orderId", str(int(time.time())))
            if "000201" in qr and not qr.startswith("000201"):
                qr = qr[qr.find("000201"):]
            if not qr.startswith("000201"):
                print(f"  {C.Y}No QRPh in deposit response{C.END}")
                return None
            if not auto_pay and acc is not None:
                acc["_manual_qr_created"] = True
                acc["_manual_qr_order"] = str(order)
            os.makedirs(QR_FOLDER, exist_ok=True)
            path = f"{QR_FOLDER}/{order}.png"
            qrcode.make(qr).save(path)
            block["_qr_path"] = os.path.abspath(path)
            if not auto_pay:
                if acc is not None:
                    _qr_chrome_close(acc)
                    acc["_qr_chrome"] = _qr_chrome_open(path, phone, amount)
                    acc["_qr_path"] = block["_qr_path"]
                else:
                    _qr_chrome_open(path, phone, amount)
            if auto_pay:
                if not worker_claim_slot(amount, phone):
                    try:
                        os.remove(path)
                    except Exception:
                        pass
                    if getattr(_worker_claim_local, "last_block_reason", "") == "tracker_offline":
                        return "tracker_offline"
                    return "quota"
                ok_pay, pay_msg = paymongo_pay(qr, amount, phone=phone)
                if ok_pay:
                    block["_paymongo_tid"] = pay_msg
                    if acc is not None:
                        meta = getattr(_paymongo_local, "meta", {}) or {}
                        acc["paymongo_ref"] = meta.get("ref") or ""
                        acc["deposit_amount"] = float(amount)
                    try:
                        worker_commit_slot(phone, amount, tid=pay_msg)
                    except Exception as e:
                        print(f"  {C.Y}send log miss (PayMongo already sent): {e}{C.END}")
                    try:
                        os.remove(path)
                    except Exception:
                        pass
                    return block
                worker_release_slot(amount)
                print(f"  {C.R}PayMongo failed: {pay_msg}. QR kept at {path}{C.END}")
                msg_l = str(pay_msg).lower()
                if "wallet_type_invalid" in msg_l:
                    return "wallet_type_invalid"
                if "http 429" in msg_l:
                    return "payfail_limit"
                if "limit" in msg_l or "velocity" in msg_l or str(pay_msg).startswith("429"):
                    return "payfail_limit"
                if str(pay_msg).startswith("401") or str(pay_msg).startswith("403") or "failed to get organization" in msg_l:
                    return "payfail_auth"
                if "route does not exist" in msg_l:
                    return "payfail_route"
                return "payfail"
            return block
        if data.get("code") == 400 and "Expired" in str(data.get("msg", "")):
            print(f"  {C.R}Token expired{C.END}")
            if phone:
                add_to_retoken(phone)
            return "expired"
        detail = "PT deposit rejected: code=%s msg=%s" % (data.get("code"), data.get("msg"))
        if acc is not None:
            acc["_deposit_error"] = detail
        print(f"  {C.R}{detail}{C.END}")
        if data.get("code") in (103012, 103029):
            return "rejected"
    except Exception as e:
        print(f"  {C.R}Deposit error: {e}{C.END}")
    return None

def deposit_qr_rotate(acc, amount, auto_pay=False, used_ips=None, ip_lock=None, allow_shared=True, cfg=None, force=False):
    """QR + PayMongo. Rotate on CF/pay fail. Relogin on expired token. Returns data or None."""
    phone = acc["phone"]
    cfg = cfg or load_config()
    if not auto_pay and (acc.get("_manual_qr_created") or acc.get("_qr_path")):
        acc["dep_ok"] = True
        print(f"  {C.G}{phone} manual QR already generated; keep using it, no 2nd QR{C.END}")
        return {"_already": True, "_manual": True, "_qr_path": acc.get("_qr_path") or ""}
    if not force and acc.get("deposit_seen"):
        print(f"  {C.G}{phone} already deposited, no 2nd PayMongo{C.END}")
        return {"_already": True}
    if not force and not acc.get("fresh_deposit") and acc.get("session") and acc.get("token"):
        paid, hist = fetch_recharge_paid(acc, min_pesos=max(100.0, float(amount) - 30.0))
        if paid is True:
            _mark_funded(
                acc, acc.get("pt_balance"), amount,
                "live SUCCESS %.0f, no 2nd PayMongo" % hist,
            )
            return {"_already": True, "_live_success": hist}
        if int(acc.get("_recharge_pending") or 0) > 0:
            pend_age = acc.get("_recharge_pending_age")
            if (pend_age is not None and pend_age < 120) or _worker_live_tid_for_phone(phone):
                acc["dep_ok"] = True
                acc["_hold_qr"] = True
                print(
                    f"  {C.Y}{phone} live PENDING {float(acc.get('_recharge_pending_amt') or 0):.0f}, "
                    f"waiting first QR (no 2nd){C.END}"
                )
                return {"_already": True, "_pending": True}
            print(
                f"  {C.Y}{phone} stale unpaid PENDING {float(acc.get('_recharge_pending_amt') or 0):.0f} "
                f"(>10m, no PayMongo tid), new QR ok{C.END}"
            )
    if acc.get("paymongo_tid"):
        acc["fresh_deposit"] = True
        print(f"  {C.Y}{phone} PayMongo already sent, no 2nd QR{C.END}")
        return {"_paymongo_tid": acc.get("paymongo_tid"), "_already": True}
    for qr_try in range(5):
        if acc.get("paymongo_tid"):
            acc["fresh_deposit"] = True
            print(f"  {C.Y}{phone} PayMongo already sent, no 2nd QR{C.END}")
            return {"_paymongo_tid": acc.get("paymongo_tid"), "_already": True}
        dep = deposit_and_save_qr(
            acc["session"], acc["token"], acc.get("suid") or "", acc["device_id"],
            amount, phone=phone, auto_pay=auto_pay, acc=acc,
        )
        if dep == "tracker_offline":
            acc["quota_skip"] = True
            acc["tracker_skip"] = True
            print(f"  {C.R}{phone} tracker unreachable, skip PayMongo{C.END}")
            return None
        if dep == "quota":
            acc["quota_skip"] = True
            print(f"  {C.Y}{phone} daily deposit cap hit, skip{C.END}")
            return None
        if dep == "wallet_type_invalid":
            acc["_deposit_error"] = "PayMongo wallet type does not allow outgoing transfers"
            print(f"  {C.R}{phone} PayMongo wallet type does not allow outgoing transfers. Upgrade the wallet/account first.{C.END}")
            return None
        if dep == "payfail_auth":
            print(
                f"  {C.R}{phone} FAIL  PayMongo 401 organization — not IP. "
                f"New sk_live_ in config.json paymongo_secret{C.END}"
            )
            return None
        if dep == "payfail_limit":
            acc["quota_skip"] = True
            acc["limit_skip"] = True
            print(f"  {C.R}{phone} PayMongo QRPh limit reached - stop retry, wait for limit reset{C.END}")
            return None
        if dep == "payfail_route":
            print(f"  {C.R}{phone} PayMongo route dead, stop QR rotate{C.END}")
            return None
        if dep == "rejected":
            print(f"  {C.R}{phone} PT rejected this amount/tier, stop QR rotate{C.END}")
            return None
        if dep and dep not in ("cf403", "payfail", "expired"):
            acc["fresh_deposit"] = True
            tid = dep.get("_paymongo_tid") if isinstance(dep, dict) else None
            if tid:
                acc["paymongo_tid"] = tid
                acc["paymongo_at"] = time.time()
            return dep
        if dep == "expired":
            pw = _acc_password(acc)
            if not pw:
                print(f"  {C.R}{phone} token expired, no password to relogin{C.END}")
                return None
            print(f"  {C.Y}{phone} token dead, relogin then new QR{C.END}")
            token, suid, _uid = login_with_security_check(
                acc["session"], phone, pw, acc["device_id"], cfg,
                skip_otp=True, quiet=True, cf_first=True,
            )
            if not token:
                print(f"  {C.R}{phone} relogin failed{C.END}")
                return None
            acc["token"] = token
            acc["suid"] = suid or ""
            acc["password"] = pw
            continue
        if qr_try >= 4:
            break
        reason = "CF 403" if dep == "cf403" else ("PayMongo" if dep == "payfail" else "QR fail")
        old_ip = acc.get("ip")
        print(f"  {C.Y}{phone} {reason}, new IP ({qr_try + 2}/5){C.END}")
        _release_ip(old_ip, used_ips)
        session, proxy, ip = open_unique_session(
            phone, load_proxy(), used_ips, ip_lock, allow_shared=allow_shared,
        )
        if not session:
            print(f"  {C.R}{phone} no IP after {reason}{C.END}")
            return None
        acc["session"] = session
        acc["proxy"] = proxy
        acc["ip"] = ip
    return None

def _ph_today():
    return datetime.now(PH_TZ).strftime("%Y-%m-%d")

def load_deposit_done_today():
    today = _ph_today()
    done = set()
    if not os.path.exists(DEPOSIT_DONE_FILE):
        return done
    try:
        with _deposit_done_lock:
            with open(DEPOSIT_DONE_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    parts = [p.strip() for p in (line or "").strip().split("|")]
                    if len(parts) < 2:
                        continue
                    if parts[0] != today:
                        continue
                    k = phone_key(parts[1])
                    if k:
                        done.add(k)
    except Exception:
        return done
    return done

def mark_deposit_done(phone, amount=0):
    k = phone_key(phone)
    if not k:
        return
    today = _ph_today()
    with _deposit_done_lock:
        have = set()
        rows = []
        if os.path.exists(DEPOSIT_DONE_FILE):
            try:
                with open(DEPOSIT_DONE_FILE, "r", encoding="utf-8") as f:
                    for line in f:
                        s = (line or "").strip()
                        if not s:
                            continue
                        parts = [p.strip() for p in s.split("|")]
                        if len(parts) >= 2 and parts[0] == today:
                            pk = phone_key(parts[1])
                            if pk:
                                have.add(pk)
                        rows.append(s)
            except Exception:
                rows = []
        if k in have:
            return
        rows.append("%s|%s|%s" % (today, k, int(round(float(amount or 0)))))
        with open(DEPOSIT_DONE_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(rows) + "\n")

_RECHARGE_OK = {
    "finished", "success", "paid", "complete", "completed", "done",
}
_RECHARGE_NOT_OK = (
    "pending", "process", "wait", "unpaid", "paying", "created", "init",
    "fail", "failed", "cancel", "canceled", "cancelled", "expire", "timeout",
)
_RECHARGE_FAILED = ("fail", "cancel", "expire", "timeout", "reject", "refund", "suspend")


def _recharge_row_status(row):
    raw = row.get("raw") if isinstance((row or {}).get("raw"), dict) else (row or {})
    return str(
        (row or {}).get("status_name")
        or (row or {}).get("status")
        or (raw.get("status_name") if isinstance(raw, dict) else "")
        or ""
    ).strip()


def _recharge_row_success(row):
    """SUCCESS in live history only. Pending/fail/empty = not deposited."""
    if not isinstance(row, dict) or row.get("isEnd"):
        return False
    name = _recharge_row_status(row).lower()
    if not name:
        return False
    if any(k in name for k in _RECHARGE_NOT_OK):
        return False
    if name in _RECHARGE_OK:
        return True
    if any(k in name for k in _RECHARGE_OK):
        return True
    return False


def _parse_recharge_dt(raw):
    s = str(raw or "").strip()
    for fmt in ("%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s[:19], fmt).replace(tzinfo=PH_TZ)
        except Exception:
            pass
    return None


def _worker_live_tid_for_phone(phone):
    pk = phone_key(phone or "")
    if not pk:
        return ""
    today = _ph_today()
    for row in reversed(_load_worker_log() or []):
        if not isinstance(row, dict):
            continue
        if phone_key(row.get("phone") or "") != pk:
            continue
        if str(row.get("date") or "") != today:
            continue
        if str(row.get("status") or "submitted").lower() in ("failed", "cancelled", "canceled"):
            continue
        tid = str(row.get("tid") or "").strip()
        if tid:
            return tid
    return ""


def _recharge_row_pesos(row):
    coins = (row or {}).get("coins")
    try:
        if coins not in (None, ""):
            return float(coins)
        return float((row or {}).get("amount") or 0) / 100.0
    except Exception:
        return 0.0


def fetch_recharge_paid(acc, min_pesos=100, max_retry=2, timeout=15):
    """Live PT recharge today. SUCCESS rows only. (True, amt) / (False, amt) / (None, 0)."""
    session = acc.get("session")
    token = acc.get("token") or ""
    if not session or not token:
        return None, 0.0
    body = {
        "token": token,
        "page": "1",
        "page_number": "10",
        "date_type": "0",
        "status": "1",
    }
    extra = {"dudd": acc.get("device_id") or "", "suid": acc.get("suid") or ""}
    try:
        r = post_signed(session, "/api/v2/get/recharge/record", body, extra, max_retry=max_retry, timeout=timeout)
        data = r.json() if r is not None else {}
    except Exception:
        return None, 0.0
    if not data or data.get("code") not in (200, "200"):
        return None, 0.0
    payload = data.get("data")
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("list") or []
    else:
        rows = []
    best = 0.0
    best_st = ""
    pend_n = 0
    pend_amt = 0.0
    pend_st = ""
    pend_age = None
    now_ts = datetime.now(PH_TZ)
    for it in rows:
        pesos = _recharge_row_pesos(it)
        st = _recharge_row_status(it)
        if _recharge_row_success(it):
            if pesos > best:
                best = pesos
                best_st = st or "success"
            continue
        if any(k in st.lower() for k in _RECHARGE_FAILED):
            continue
        pend_n += 1
        if pesos >= pend_amt:
            pend_amt = pesos
            pend_st = st or "pending"
        dt = _parse_recharge_dt((it or {}).get("created_at"))
        if dt is not None:
            age = max(0, int((now_ts - dt).total_seconds()))
            pend_age = age if pend_age is None else min(pend_age, age)
    acc["_recharge_status"] = best_st
    acc["_recharge_pending"] = pend_n
    acc["_recharge_pending_amt"] = pend_amt
    acc["_recharge_pending_status"] = pend_st
    acc["_recharge_pending_age"] = pend_age
    if best + 0.001 >= float(min_pesos):
        return True, best
    return False, best

def poll_one_deposit(acc, amount, used_ips=None, ip_lock=None, tag="depo", cfg=None):
    """True when the deposit amount has credited. Does not claim the 50."""
    if acc.get("deposit_seen"):
        return True
    phone = acc["phone"]
    session = acc["session"]
    token = acc["token"]
    suid = acc.get("suid") or ""
    device_id = acc["device_id"]
    try:
        bal_txt = get_balance(session, token, suid, device_id, phone=phone, max_retry=1)
        if not bal_txt:
            if getattr(session, "_last_token_dead", False):
                relogin_attempts = int(acc.get("_dead_token_relogins") or 0)
                if relogin_attempts < 1:
                    acc["_dead_token_relogins"] = relogin_attempts + 1
                    print(f"  {C.Y}{phone} token expired; one automatic relogin{C.END}")
                    if _relogin_deposit_acc(acc, cfg or load_config(), used_ips, ip_lock):
                        acc["dep_ok"] = True
                        acc["fail"] = 0
                        return False
                acc["dep_ok"] = False
                acc["_deposit_error"] = "token expired after relogin"
                print(f"  {C.R}{phone} token expired again; removed from deposit wait{C.END}")
                return False
            err = str(getattr(session, "_last_net_error", "") or "")
            dead = any(x in err.lower() for x in ("502", "offline", "proxy", "tunnel", "timed out", "disconnected", "connection"))
            acc["fail"] = acc.get("fail", 0) + 1
            if dead or acc["fail"] >= 2:
                old = acc.get("ip")
                print(f"  {C.Y}{phone} sticky dead ({old}), rotating{C.END}", flush=True)
                rotate_account_ip(acc, tag=tag)
                if old and old not in ("direct", None):
                    _release_ip(old, used_ips)
                new_ip = acc.get("ip")
                if new_ip and new_ip not in ("direct", None) and not _ip_is_taken(new_ip, used_ips, ip_lock):
                    _claim_ip(new_ip, used_ips, ip_lock, acc.get("proxy"))
                acc["fail"] = 0
            else:
                print(f"  {C.Y}{phone} balance check failed (will retry){C.END}")
            return False
        acc["fail"] = 0
        pesos = parse_balance_pesos(bal_txt)
        if acc.get("start_bal") is None:
            acc["start_bal"] = pesos
            print(f"  {C.Y}{phone} baseline bal={pesos:.2f}, waiting +{float(amount):.0f}{C.END}")
            return False
        start = float(acc.get("start_bal") or 0)
        gained = pesos - start
        if gained >= float(amount) - 5:
            acc["deposit_seen"] = True
            acc["pt_balance"] = pesos
            _flow_ok(phone, "deposit")
            _qr_chrome_close(acc)
            mark_deposit_done(phone, gained)
            return True
        print(f"  {C.Y}{phone} waiting deposit... bal={pesos:.2f} (+{gained:.2f}) IP={acc.get('ip')}{C.END}")
        return False
    except Exception as e:
        print(f"  {C.R}{phone} deposit check error: {e}{C.END}")
        return False

def wait_all_deposits(accounts, amount, poll_secs, workers, used_ips=None, ip_lock=None, tag="depo", timeout=None, cfg=None, auto_pay=True):
    """Wait for credit with automatic token recovery and a bounded wait."""
    waiting = [a for a in accounts if a.get("dep_ok", True) and not a.get("deposit_seen")]
    if not waiting:
        return [a for a in accounts if a.get("deposit_seen")]
    wait_mode = "new QR after 5 pending polls" if auto_pay else "manual QR fixed; no regeneration"
    print(f"\n{C.G}=== Phase 2: Wait deposit credit ({wait_mode}) ==={C.END}")
    print(f"{C.C}{len(waiting)} accounts | poll every {poll_secs}s | until PT credits{C.END}")
    max_wait = 1800.0 if timeout is None else max(0.01, float(timeout))
    deadline = time.monotonic() + max_wait
    try:
        pool_workers = max(1, min(workers, len(waiting)))
        with ThreadPoolExecutor(max_workers=pool_workers) as ex:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    timed_out = [a for a in accounts if a.get("dep_ok", True) and not a.get("deposit_seen")]
                    for acc in timed_out:
                        acc["dep_ok"] = False
                        acc["_deposit_error"] = "deposit wait timeout"
                    print(f"  {C.Y}Deposit wait timed out; {len(timed_out)} left unpaid{C.END}")
                    break
                still = [a for a in accounts if a.get("dep_ok", True) and not a.get("deposit_seen")]
                if not still:
                    break
                print(f"\n{C.M}[{datetime.now().strftime('%H:%M:%S')}] Deposit wait {len(still)}{C.END}")
                list(ex.map(lambda a: poll_one_deposit(a, amount, used_ips, ip_lock, tag, cfg), still))
                in_n = sum(1 for a in accounts if a.get("deposit_seen"))
                print(f"  {C.C}Progress: {in_n}/{len(accounts)} deposit in{C.END}")
                still = [a for a in accounts if a.get("dep_ok", True) and not a.get("deposit_seen")]
                if not still:
                    break
                retry = []
                for acc in still:
                    acc["_pending_polls"] = int(acc.get("_pending_polls") or 0) + 1
                    if acc["_pending_polls"] >= 5:
                        acc["_pending_polls"] = 0
                        if auto_pay:
                            retry.append(acc)
                if retry:
                    print(f"  {C.Y}Pending after 5 polls; redeposit {len(retry)} account(s){C.END}")
                    list(ex.map(
                        lambda a: retry_unpaid_deposit(
                            a, amount, used_ips, ip_lock, cfg or load_config(),
                            auto_pay=auto_pay, tag=tag, force_redeposit=True,
                        ),
                        retry,
                    ))
                time.sleep(min(poll_secs, max(0.01, deadline - time.monotonic())))
    except KeyboardInterrupt:
        print(f"\n{C.Y}Deposit wait stopped.{C.END}")
        raise
    return [a for a in accounts if a.get("deposit_seen")]

def _mark_funded(acc, pesos, amount, why):
    acc["deposit_seen"] = True
    acc["dep_ok"] = True
    _qr_chrome_close(acc)
    if pesos is not None:
        acc["pt_balance"] = pesos
        if acc.get("start_bal") is None:
            acc["start_bal"] = round(max(0.0, float(pesos) - float(amount)), 2)
    _flow_ok(acc.get("phone"), "deposit")
    mark_deposit_done(acc.get("phone"), amount)
    print(f"  {C.G}{acc['phone']} skip deposit ({why}){C.END}")
    return True

def _read_acc_bal(acc):
    if not acc.get("session") or not acc.get("token"):
        return None
    try:
        bal_txt = get_balance(
            acc["session"], acc["token"], acc.get("suid") or "", acc.get("device_id") or "",
            phone=acc.get("phone"), max_retry=1,
        )
    except Exception:
        return None
    if not bal_txt:
        return None
    return parse_balance_pesos(bal_txt)

def _wallet_gained_deposit(acc, amount):
    """True only when this run's selected deposit actually landed in the wallet."""
    pesos = _read_acc_bal(acc)
    if pesos is None:
        return False
    acc["pt_balance"] = pesos
    start = acc.get("start_bal")
    if start is None:
        return False
    gained = pesos - float(start)
    if gained < float(amount) - 5:
        return False
    acc["deposit_seen"] = True
    _qr_chrome_close(acc)
    acc["dep_ok"] = True
    mark_deposit_done(acc.get("phone"), gained)
    _flow_ok(acc.get("phone"), "deposit")
    return True

def _paymongo_in_flight(acc, amount):
    """First PayMongo still PENDING or SUCCESS-not-in-wallet. Do not send a second deposit."""
    if acc.get("deposit_seen"):
        return False
    tid = acc.get("paymongo_tid")
    started = float(acc.get("paymongo_at") or 0)
    age = (time.time() - started) if started else 9999.0
    if tid:
        st = paymongo_transfer_status(tid)
        if st in ("pending", "processing"):
            worker_report_status(acc, "pending")
            acc["dep_ok"] = True
            print(
                f"  {C.Y}{acc.get('phone')} PayMongo {tid} {st} {age:.0f}s, waiting (no 2nd QR){C.END}"
            )
            return True
        if st in ("succeeded", "paid", "success"):
            worker_report_status(acc, "succeeded")
            acc["dep_ok"] = True
            print(
                f"  {C.Y}{acc.get('phone')} PayMongo {tid} succeeded, waiting wallet (no 2nd PayMongo){C.END}"
            )
            return True
        if st in ("failed", "cancelled", "canceled"):
            worker_report_status(acc, "failed" if st == "failed" else "cancelled")
            acc["paymongo_tid"] = None
            print(
                f"  {C.Y}{acc.get('phone')} PayMongo {tid} FAILED, new QR ok{C.END}"
            )
            return False
    paid, hist = fetch_recharge_paid(acc, min_pesos=max(100.0, float(amount) - 30.0))
    phone = acc.get("phone")
    if paid is True:
        if acc.get("paymongo_tid") or acc.get("paymongo_ref"):
            worker_report_status(acc, "succeeded")
        acc["dep_ok"] = True
        print(
            f"  {C.Y}{phone} live SUCCESS {hist:.0f}, waiting wallet (no 2nd PayMongo){C.END}"
        )
        return True
    pend_n = int(acc.get("_recharge_pending") or 0)
    pend_amt = float(acc.get("_recharge_pending_amt") or 0)
    waits = int(acc.get("_pending_waits") or 0)
    if pend_n > 0:
        pend_age = acc.get("_recharge_pending_age")
        if (pend_age is not None and pend_age < 120) or _worker_live_tid_for_phone(phone):
            acc["dep_ok"] = True
            print(
                f"  {C.Y}{phone} live PENDING {pend_amt:.0f}, waiting (no 2nd QR){C.END}"
            )
            return True
    if paid is None and (acc.get("paymongo_tid") or _worker_live_tid_for_phone(phone)):
        acc["dep_ok"] = True
        print(f"  {C.Y}{phone} live history unread, waiting (no 2nd PayMongo){C.END}")
        return True
    return False

def _deposit_already_in(acc, amount):
    """Skip PayMongo when live PT recharge history already has the selected deposit.

    Re-running option 11/18 after a previous deposit (even if baccarat
    emptied the wallet) must not send a second deposit. Pending is not SUCCESS.
    Wallet >= 150 also skips.
    """
    if acc.get("deposit_seen"):
        return True
    phone = phone_key(acc.get("phone") or "")
    pesos = _read_acc_bal(acc)
    if pesos is not None:
        acc["pt_balance"] = pesos
        if acc.get("start_bal") is None:
            acc["start_bal"] = pesos
    start = acc.get("start_bal")
    if pesos is not None and start is not None and pesos - float(start) >= float(amount) - 5:
        acc["deposit_seen"] = True
        acc["pt_balance"] = pesos
        mark_deposit_done(phone, pesos - float(start))
        _flow_ok(phone, "deposit")
        return True
    paid, hist_amt = fetch_recharge_paid(acc, min_pesos=max(100.0, float(amount) - 30.0))
    st = (acc.get("_recharge_status") or "").strip()
    pend_n = int(acc.get("_recharge_pending") or 0)
    pend_amt = float(acc.get("_recharge_pending_amt") or 0)
    pend_st = (acc.get("_recharge_pending_status") or "pending").strip() or "pending"
    if paid is True:
        why = "live SUCCESS %s %.0f" % (st or "success", hist_amt)
        if pesos is not None:
            why += " bal=%.2f" % pesos
        return _mark_funded(acc, pesos, amount, why)
    if pesos is not None and pesos + 0.001 >= 150:
        return _mark_funded(acc, pesos, amount, "bal=%.2f" % pesos)
    if pend_n:
        acc["dep_ok"] = True
        acc["_hold_qr"] = True
        print(
            f"  {C.Y}{acc.get('phone')} live history PENDING {pend_amt:.0f} ({pend_st}), waiting (no 2nd QR){C.END}"
        )
        return False
    return False

def _relogin_deposit_acc(acc, cfg, used_ips, ip_lock):
    phone = acc["phone"]
    pw = _acc_password(acc)
    if not pw:
        print(f"  {C.R}{phone} no password, cannot relogin{C.END}")
        acc["_relogin_fails"] = int(acc.get("_relogin_fails") or 0) + 1
        return False
    json_row = {}
    try:
        json_row = (load_accounts_json() or {}).get(phone_key(phone)) or {}
    except Exception:
        json_row = {}
    profile = sticky_android_profile(phone, {
        "did": acc.get("device_id") or json_row.get("did") or "",
        "device_model": acc.get("device_model") or json_row.get("device_model") or "",
        "device_version": acc.get("device_version") or json_row.get("device_version") or "",
        "idfa": acc.get("idfa") or json_row.get("idfa") or "",
    })
    old = acc.get("ip")
    _release_ip(old, used_ips)
    session, proxy, ip = open_unique_session(
        phone, load_proxy(), used_ips, ip_lock, native=True,
        android_ver=profile.get("version"),
        probe_site=False, ip_timeout=4,
        sticky_salt=random.randint(1, 99),
    )
    if not session:
        print(f"  {C.R}{phone} no session for relogin{C.END}")
        acc["_relogin_fails"] = int(acc.get("_relogin_fails") or 0) + 1
        return False
    apply_native_headers(session)
    acc["session"] = session
    acc["proxy"] = proxy
    acc["ip"] = ip
    acc["device_id"] = profile["did"]
    token, suid, uid, last_msg = login_native_android(
        session, phone, pw, profile, quiet=True,
    )
    if not token:
        acc["_relogin_fails"] = int(acc.get("_relogin_fails") or 0) + 1
        print(f"  {C.R}{phone} relogin failed IP={ip} ({last_msg or 'fail'}){C.END}")
        return False
    pw = used_login_password(session, pw)
    persist_native_login(phone, pw, uid, token, suid, profile)
    acc["token"] = token
    acc["suid"] = suid or ""
    acc["password"] = pw
    acc["_relogin_fails"] = 0
    print(f"  {C.G}{phone} relogin OK IP={ip}{C.END}")
    return True

def retry_unpaid_deposit(acc, amount, used_ips, ip_lock, cfg, auto_pay=True, tag="redepo", force_redeposit=False):
    """Retry PayMongo deposits; manual mode keeps its first QR."""
    if not auto_pay and (acc.get("_manual_qr_created") or acc.get("_qr_path")):
        if _wallet_gained_deposit(acc, amount):
            return True
        acc["dep_ok"] = True
        print(f"  {C.G}{acc.get('phone')} keep first manual QR; no relogin or regeneration{C.END}")
        return True
    if acc.get("quota_skip"):
        return False
    if _paymongo_limit_remaining() > 0:
        acc["quota_skip"] = True
        acc["limit_skip"] = True
        acc["dep_ok"] = False
        print(f"  {C.R}{acc.get('phone')} PayMongo limit cooldown ({_paymongo_limit_remaining()}s left), skip redeposit{C.END}")
        return False
    phone = acc["phone"]
    print(f"  {C.Y}{phone} retry deposit (relogin + new QR){C.END}")
    if _wallet_gained_deposit(acc, amount):
        return True
    if not acc.get("paymongo_tid"):
        saved_tid = _worker_live_tid_for_phone(phone)
        if saved_tid:
            acc["paymongo_tid"] = saved_tid
    if _paymongo_in_flight(acc, amount):
        return True
    sent_this_run = bool(acc.get("fresh_deposit") or acc.get("dep_ok"))
    if not force_redeposit and not sent_this_run and acc.get("session") and acc.get("token") and _deposit_already_in(acc, amount):
        return True
    if not _relogin_deposit_acc(acc, cfg, used_ips, ip_lock):
        return False
    if _wallet_gained_deposit(acc, amount):
        return True
    if _paymongo_in_flight(acc, amount):
        return True
    if not force_redeposit and not sent_this_run and _deposit_already_in(acc, amount):
        return True
    if force_redeposit:
        acc["paymongo_tid"] = None
        acc["paymongo_ref"] = ""
        acc["fresh_deposit"] = False
        acc["_hold_qr"] = False
        acc["_recharge_pending"] = 0
        acc["_recharge_pending_amt"] = 0
        acc["_recharge_pending_status"] = ""
    acc["dep_ok"] = False
    dep = deposit_qr_rotate(
        acc, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock, cfg=cfg,
        force=force_redeposit,
    )
    acc["dep_ok"] = bool(dep)
    if dep:
        acc["fresh_deposit"] = True
        print(f"  {C.G}{phone} retry PayMongo OK, waiting credit{C.END}")
        return True
    print(f"  {C.R}{phone} retry QR/PayMongo failed{C.END}")
    return False

def ensure_all_deposits(
    accounts, amount, poll_secs, workers, used_ips, ip_lock, cfg,
    auto_pay=True, tag="depo", rounds=12, wait_timeout=None,
):
    """Hold invite until credit. Manual QR stays fixed; PayMongo can retry."""
    if not accounts:
        return []
    try:
        unpaid = [a for a in accounts if not a.get("deposit_seen") and not a.get("quota_skip")]
        for a in unpaid:
            if a.get("fresh_deposit") or a.get("_qr_path") or a.get("dep_ok"):
                a["dep_ok"] = True
        waiting = [a for a in unpaid if a.get("dep_ok")]
        if waiting:
            wait_hint = "new QR after 5 pending polls" if auto_pay else "same manual QR only; no regeneration"
            print(f"\n{C.Y}Scan the first QR. Waiting for PT credit; {wait_hint}: {len(waiting)}{C.END}")
            wait_all_deposits(
                waiting, amount, poll_secs, workers, used_ips, ip_lock, tag,
                timeout=None, cfg=cfg, auto_pay=auto_pay,
            )
    except KeyboardInterrupt:
        print(f"\n{C.Y}Deposit wait stopped. Invite still held.{C.END}")
    credited = [a for a in accounts if a.get("deposit_seen")]
    unpaid = [a for a in accounts if not a.get("deposit_seen") and not a.get("quota_skip")]
    skipped_q = [a for a in accounts if a.get("quota_skip")]
    tracker_skipped = [a for a in skipped_q if a.get("tracker_skip")]
    limit_skipped = [a for a in skipped_q if a.get("limit_skip") and not a.get("tracker_skip")]
    if tracker_skipped:
        print(f"  {C.R}Tracker unreachable skip {len(tracker_skipped)} (owner tracker offline/unreachable){C.END}")
    if limit_skipped:
        print(f"  {C.R}PayMongo limit skip {len(limit_skipped)} (PayMongo QRPh limit reached){C.END}")
    other_skipped = len(skipped_q) - len(tracker_skipped) - len(limit_skipped)
    if other_skipped:
        print(f"  {C.Y}Quota skip {other_skipped} (owner daily deposit cap){C.END}")
    if unpaid:
        print(
            f"  {C.R}Invite held. Still unpaid: {', '.join(a['phone'] for a in unpaid)}{C.END}"
        )
    else:
        print(f"  {C.G}Ready for invite: {len(credited)} credited ({len(skipped_q)} skipped). Invite can start.{C.END}")
    return credited

def _mark_bonus_done(acc, why, pesos=None):
    acc["claimed"] = True
    acc["bonus_wait"] = False
    phone = acc.get("phone") or ""
    if pesos is not None:
        acc["pt_balance"] = pesos
    _flow_ok(phone, "claim")
    return True

def _bonus_wallet(acc):
    phone = acc.get("phone")
    try:
        bal_txt = get_balance(
            acc["session"], acc["token"], acc.get("suid") or "", acc.get("device_id") or "",
            phone=phone, max_retry=1,
        )
    except Exception:
        bal_txt = None
    if not bal_txt:
        return acc.get("pt_balance")
    pesos = parse_balance_pesos(bal_txt)
    if pesos is not None:
        acc["pt_balance"] = pesos
    return pesos

def claim_one_bonus50(acc):
    """Claim first-deposit 50. Proxy/104002: check wallet, rotate, retry. No 8-round fake wait."""
    if acc.get("claimed"):
        acc["bonus_wait"] = False
        return True
    if not acc.get("deposit_seen"):
        return False
    phone = acc["phone"]
    session = acc["session"]
    token = acc["token"]
    suid = acc.get("suid") or ""
    device_id = acc["device_id"]

    pesos0 = acc.get("pt_balance")
    try:
        pesos0 = float(pesos0) if pesos0 is not None else None
    except Exception:
        pesos0 = None
    if pesos0 is not None and pesos0 + 0.001 >= 190:
        return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos0)
    pesos0 = _bonus_wallet(acc)
    if pesos0 is not None and float(pesos0) + 0.001 >= 190:
        return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos0)

    def try_claim(ids=None):
        return claim_cashback(
            acc["session"], acc["token"], acc.get("suid") or "", acc["device_id"], ids=ids,
        )

    items = fetch_cashback_list(session, token, suid, device_id)
    if items is None:
        rotate_account_ip(acc, tag="claim50")
        items = fetch_cashback_list(
            acc["session"], acc["token"], acc.get("suid") or "", acc["device_id"],
        )
    if items is None:
        pesos = _bonus_wallet(acc)
        if pesos is not None and float(pesos) + 0.001 >= 190:
            return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos)
        acc["bonus_wait"] = True
        print(f"  {C.Y}{phone} cashback fetch miss, rotate retry{C.END}")
        return False
    ready = cashback_claimable_ids(items, pred=_is_deposit_bonus50)
    if cashback_already_claimed(items) and not ready:
        return _mark_bonus_done(acc, "bonus 50 already claimed, skip")
    if ready:
        claimed_amt = try_claim(ready)
        if claimed_amt is None:
            pesos = _bonus_wallet(acc)
            if pesos is not None and float(pesos) + 0.001 >= 190:
                return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos)
            print(f"  {C.Y}{phone} claim 50 proxy/104002, new IP{C.END}")
            rotate_account_ip(acc, tag="claim50")
            claimed_amt = try_claim(ready)
        if claimed_amt is not None:
            pesos2 = _bonus_wallet(acc)
            why = "bonus 50 already claimed, skip" if claimed_amt == 0 else ("CLAIMED bonus %s" % claimed_amt)
            return _mark_bonus_done(acc, why, pesos2)
        pesos = _bonus_wallet(acc)
        if pesos is not None and float(pesos) + 0.001 >= 190:
            return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos)
        acc["bonus_wait"] = True
        print(f"  {C.Y}{phone} claim 50 still pending, retry{C.END}")
        return False
    pesos = _bonus_wallet(acc)
    if pesos is not None and float(pesos) + 0.001 >= 190:
        return _mark_bonus_done(acc, "bonus 50 already in wallet", pesos)
    if not acc.get("fresh_deposit"):
        return _mark_bonus_done(acc, "bonus 50 already claimed, skip")
    acc["bonus_wait"] = True
    print(f"  {C.Y}{phone} bonus 50 not ready yet{C.END}")
    return False

def claim_bonus50_all(accounts, poll_secs, workers, rounds=8):
    """Claim first-deposit 50. Already claimed skips to invite. Wait only if bonus is pending."""
    todo = [a for a in accounts if a.get("deposit_seen") and not a.get("claimed")]
    if not todo:
        print(f"  {C.G}Bonus 50 already done, next.{C.END}")
        return
    print(f"\n{C.G}=== Phase 3: Claim bonus 50 ==={C.END}")
    print(f"{C.C}{len(todo)} accounts{C.END}")
    try:
        pool_workers = max(1, min(workers, len(todo)))
        with ThreadPoolExecutor(max_workers=pool_workers) as ex:
            for rnd in range(rounds):
                still = [a for a in accounts if a.get("deposit_seen") and not a.get("claimed")]
                if not still:
                    break
                print(f"\n{C.M}[{datetime.now().strftime('%H:%M:%S')}] Bonus 50 {len(still)} (round {rnd + 1}/{rounds}){C.END}")
                list(ex.map(claim_one_bonus50, still))
                ok_n = sum(1 for a in accounts if a.get("claimed"))
                print(f"  {C.C}Progress: {ok_n}/{len(accounts)} bonus 50{C.END}")
                waiting = [
                    a for a in accounts
                    if a.get("deposit_seen") and not a.get("claimed") and a.get("bonus_wait")
                ]
                if not waiting:
                    break
                time.sleep(poll_secs)
    except KeyboardInterrupt:
        print(f"\n{C.Y}Bonus 50 wait stopped.{C.END}")
    missed = [a["phone"] for a in accounts if a.get("deposit_seen") and not a.get("claimed")]
    if missed:
        print(f"  {C.Y}Bonus 50 miss: {', '.join(missed)}{C.END}")
    else:
        print(f"  {C.G}Bonus 50 done, next.{C.END}")


def _register20_already_claimed(items):
    for it in items or []:
        if not isinstance(it, dict) or not _is_register_bonus20(it):
            continue
        st = str(it.get("status") or "").strip().lower()
        name = str(it.get("status_name") or it.get("status_text") or it.get("msg") or "").lower()
        if st in ("2", "3", "4", "claimed", "received", "done", "finished"):
            return True
        if any(k in name for k in ("claim", "received", "already", "done", "success", "finish")):
            return True
    return False


def _mark_reg20_done(acc, pesos=None):
    acc["reg20"] = True
    if pesos is not None:
        acc["pt_balance"] = pesos
    _flow_ok(acc.get("phone") or "", "reg20")
    return True


def claim_one_register20(acc):
    """New-register +20. Wallet already 20+ or already claimed → OK."""
    if acc.get("reg20"):
        return True
    phone = acc.get("phone") or ""
    pesos = _bonus_wallet(acc)
    if pesos is not None and float(pesos) + 0.001 >= 20:
        return _mark_reg20_done(acc, pesos)
    session = acc.get("session")
    token = acc.get("token")
    if not session or not token:
        return False
    suid = acc.get("suid") or ""
    device_id = acc.get("device_id") or ""
    items = fetch_cashback_list(session, token, suid, device_id)
    if items is None:
        pesos = _bonus_wallet(acc)
        if pesos is not None and float(pesos) + 0.001 >= 20:
            return _mark_reg20_done(acc, pesos)
        print(f"  {C.Y}{phone} reg20 fetch miss{C.END}")
        return False
    if _register20_already_claimed(items):
        pesos = _bonus_wallet(acc)
        return _mark_reg20_done(acc, pesos)
    ready = cashback_claimable_ids(items, pred=_is_register_bonus20)
    if ready:
        amt = claim_cashback(session, token, suid, device_id, ids=ready)
        pesos = _bonus_wallet(acc)
        if amt is not None or (pesos is not None and float(pesos) + 0.001 >= 20):
            return _mark_reg20_done(acc, pesos)
        print(f"  {C.Y}{phone} reg20 claim pending{C.END}")
        return False
    pesos = _bonus_wallet(acc)
    if pesos is not None and float(pesos) + 0.001 >= 20:
        return _mark_reg20_done(acc, pesos)
    print(f"  {C.Y}{phone} reg20 none (no +20 item, bal={pesos}){C.END}")
    return False


def claim_register20_all(accounts, workers, rounds=3):
    """Option 11: claim new-register 20. Already 20 in wallet or claimed → OK."""
    todo = [a for a in accounts if not a.get("reg20")]
    if not todo:
        print(f"  {C.G}Register 20 already done, next.{C.END}")
        return
    print(f"\n{C.G}=== Claim register 20 ==={C.END}")
    print(f"{C.C}{len(todo)} accounts{C.END}")
    pool_workers = max(1, min(workers, len(todo)))
    with ThreadPoolExecutor(max_workers=pool_workers) as ex:
        for rnd in range(rounds):
            still = [a for a in accounts if not a.get("reg20")]
            if not still:
                break
            print(f"\n{C.M}[{datetime.now().strftime('%H:%M:%S')}] Register 20 {len(still)} (round {rnd + 1}/{rounds}){C.END}")
            list(ex.map(claim_one_register20, still))
            ok_n = sum(1 for a in accounts if a.get("reg20"))
            print(f"  {C.C}Progress: {ok_n}/{len(accounts)} register 20{C.END}")
            if ok_n == len(accounts):
                break
            time.sleep(1.2)
    miss = [a["phone"] for a in accounts if not a.get("reg20")]
    if miss:
        print(f"  {C.Y}Register 20 miss: {', '.join(miss)}{C.END}")
    else:
        print(f"  {C.G}Register 20 done, next.{C.END}")

def _session_proxy_dict(session):
    proxies = getattr(session, "proxies", None) or {}
    if not isinstance(proxies, dict):
        inner = getattr(session, "_s", None)
        proxies = getattr(inner, "proxies", None) if inner is not None else None
        proxies = proxies if isinstance(proxies, dict) else {}
    http = proxies.get("http") or proxies.get("https")
    if not http:
        return None
    return {"http": http, "https": proxies.get("https") or http}


def _requests_proxy(session=None, proxy=None):
    """Chrome GameLaunch must use PacketStream. Empty session.proxies used to go direct IPv6."""
    for src in (proxy,):
        if isinstance(src, dict):
            raw = src.get("http") or src.get("https") or ""
            if raw:
                return {"http": raw, "https": src.get("https") or raw}
    d = _session_proxy_dict(session) if session is not None else None
    if d:
        return d
    g = get_proxy() or {}
    raw = g.get("http") or g.get("https") or ""
    if raw:
        return {"http": raw, "https": g.get("https") or raw}
    return None

def help_account(session, token, suid, device_id, share_token, cf_token=None):
    """Help requires Cloudflare token. HAR: cf-scene COMMON_INVISABLE on /bmp-treasure/v1/help."""
    if not cf_token:
        cf_token = get_cf_token_login(WITHDRAW_SITE_KEY, PAGE_URL, quiet=True)
    if not cf_token:
        print(f"  {C.R}No CF token — skip help post{C.END}")
        return None
    extra = {"cf-token": cf_token, "cf-scene": "COMMON_INVISABLE"}
    body = {"token": token, "share_token": share_token}
    return post_json(session, "/bmp-treasure/v1/help", body, token, suid, device_id, extra)

def share_chest_info(session, token, suid, device_id, share_token):
    body = {"token": token, "share_token": share_token}
    return post_json(session, "/bmp-treasure/v1/share-chest-info", body, token, suid, device_id)

def _chest_is_claimed(chest):
    """True only when invite 50 is already taken. CLAIMABLE is not CLAIMED."""
    if not isinstance(chest, dict):
        return False
    for k in ("status", "claim_status", "current_chest_status", "chest_status"):
        st = str(chest.get(k) or "").strip().upper()
        if st in ("CLAIMED", "RECEIVED", "FINISHED"):
            return True
    try:
        got = float(chest.get("claimed_amount") or 0)
    except Exception:
        got = 0
    return got >= 40


def chest_snapshot(session, token, suid, device_id, level=1):
    body = {"token": token, "helper_limit": 4, "leaderboard_limit": 10}
    try:
        r = post_json(session, "/bmp-treasure/v1/dashboard", body, token, suid, device_id)
    except Exception:
        return None
    if r is None:
        return None
    try:
        data = r.json()
    except Exception:
        return None
    if data.get("code") not in (0, 200, "0", "200"):
        return None
    blob = data.get("data") or {}
    chests = blob.get("chest_list") or blob.get("chests") or []
    for c in chests:
        if not isinstance(c, dict):
            continue
        lv = c.get("level", c.get("chest_level"))
        if str(lv) == str(level):
            return c
    return chests[0] if chests else None

def _json_or_empty(resp):
    if resp is None:
        return {}
    try:
        return resp.json()
    except Exception:
        return {}

def ensure_invite_ip(helper, host, used_ips=None, ip_lock=None):
    """Helper and host on live sessions. Rotate helper if they share an exit IP."""
    if not helper.get("session"):
        session, proxy, ip = open_pt_session(helper["phone"])
        helper["session"] = session
        helper["proxy"] = proxy
        helper["ip"] = ip
    if not host.get("session"):
        session, proxy, ip = open_pt_session(host["phone"])
        host["session"] = session
        host["proxy"] = proxy
        host["ip"] = ip
    h_ip = helper.get("ip")
    o_ip = host.get("ip")
    if h_ip and o_ip and h_ip == o_ip and h_ip not in ("direct",):
        pass
        old = helper.get("ip")
        _release_ip(old, used_ips)
        session, proxy, ip = open_unique_session(
            helper["phone"], load_proxy(), used_ips, ip_lock, allow_shared=False,
        )
        if session:
            helper["session"] = session
            helper["proxy"] = proxy
            helper["ip"] = ip
    return True

def _invite_post(s, path, body, used_ips=None, ip_lock=None, deadline=None):
    last_err = None
    for attempt in range(3):
        if deadline is not None and time.monotonic() >= deadline:
            break
        try:
            r = post_json(
                s["session"], path, body, s["token"], s.get("suid") or "", s["device_id"],
                max_retry=2, deadline=deadline,
            )
            if r is not None:
                return r
        except Exception as e:
            last_err = e
            print(f"  {s['phone']} {path.split('/')[-1]} proxy down ({attempt + 1}/3)")
        if deadline is not None and time.monotonic() >= deadline:
            break
        session, proxy, ip = open_pt_session(s["phone"], quiet=True)
        if not session:
            print(f"  {C.R}{s['phone']} gateway retry failed{C.END}")
            break
        s["session"] = session
        s["proxy"] = proxy
        s["ip"] = ip
        print(f"  {s['phone']} new IP={ip}")
    if last_err:
        print(f"  {s['phone']} {path.split('/')[-1]} error: {last_err}")
    return None


def _share_token(s, act_id, used_ips=None, ip_lock=None):
    if s.get("got_help"):
        return ""
    deadline = time.monotonic() + 90
    for attempt in range(3):
        if time.monotonic() >= deadline:
            break
        r = _invite_post(s, "/bmp-treasure/v1/share", {
            "token": s["token"], "activity_id": act_id, "chest_level": 1, "channel": 6,
        }, used_ips, ip_lock, deadline=deadline)
        tok = ((_json_or_empty(r).get("data") or {}).get("share_token") or "").strip()
        if tok:
            return tok
        if time.monotonic() < deadline:
            rotate_account_ip(s, tag="share")
    return ""


_HELP_POST_LOCK = threading.Lock()
_iv_mark_lock = threading.Lock()


def _iv_ok(acc):
    phone = acc.get("phone") if isinstance(acc, dict) else acc
    if isinstance(acc, dict):
        with _iv_mark_lock:
            if acc.get("_iv_shown"):
                return
            acc["_iv_shown"] = True
    print(f"  {C.G}{phone}  OK{C.END}", flush=True)


def _iv_fail(acc, why=""):
    phone = acc.get("phone") if isinstance(acc, dict) else acc
    extra = ("  " + why) if why else ""
    if isinstance(acc, dict):
        with _iv_mark_lock:
            if acc.get("_iv_shown") or acc.get("_iv_fail_shown"):
                return
            acc["_iv_fail_shown"] = True
    print(f"  {C.R}{phone}  FAIL{extra}{C.END}", flush=True)


def _flow_ok(phone, step=""):
    tag = ("  " + step) if step else ""
    print(f"  {C.G}{phone}  OK{tag}{C.END}", flush=True)


def _chest_elig_bits(idata):
    bits = []
    if not isinstance(idata, dict):
        return bits
    for k in (
        "can_help", "canHelp", "is_can_help", "qualified", "is_qualified",
        "remain_help_count", "remain_count", "help_remain",
    ):
        if k in idata:
            bits.append("%s=%s" % (k, idata.get(k)))
    return bits


def _invite_credit_ok(host):
    """True if wallet moved ~+50 vs pre-invite. False if snapshot exists and it did not. None = unknown."""
    before = host.get("_pre_invite_bal")
    try:
        before = float(before) if before is not None else None
    except Exception:
        before = None
    pesos = _bonus_wallet(host)
    if pesos is None:
        return None
    try:
        pesos = float(pesos)
    except Exception:
        return None
    host["pt_balance"] = pesos
    if before is None:
        return None
    if pesos + 0.001 >= before + 40:
        return True
    return False


def _invite_mark_claimed(host):
    """Dashboard CLAIMED is not enough — wallet must show the +50."""
    cred = _invite_credit_ok(host)
    if cred is False:
        time.sleep(0.8)
        cred = _invite_credit_ok(host)
    if cred is False:
        return False
    host["claimed_chest"] = True
    return True


def _claim_invite_chest(host, act_id, level=1, tries=12):
    """Poll L1 dashboard and claim. True only when chest is CLAIMED (+50 in wallet)."""
    if host.get("claimed_chest"):
        return True
    session = host.get("session")
    token = host.get("token")
    if not session or not token:
        return False
    suid = host.get("suid") or ""
    did = host.get("device_id")
    misses = 0
    for _ in range(max(1, int(tries))):
        try:
            chest = chest_snapshot(session, token, suid, did, level)
        except Exception:
            chest = None
        if chest is None:
            misses += 1
            if misses >= 3:
                break
            time.sleep(0.35)
            continue
        misses = 0
        status = str((chest or {}).get("status") or "").upper()
        if _chest_is_claimed(chest) or status == "CLAIMED":
            if _invite_mark_claimed(host):
                return True
            time.sleep(0.35)
            continue
        full = False
        try:
            cur_a = (chest or {}).get("current_amount")
            tgt_a = (chest or {}).get("target_amount")
            full = cur_a is not None and tgt_a is not None and int(cur_a) >= int(tgt_a)
        except Exception:
            full = False
        if status == "CLAIMABLE" or full:
            try:
                claim_chest(session, token, suid, did, act_id, level)
            except Exception:
                time.sleep(0.35)
                continue
            time.sleep(0.3)
            try:
                chest2 = chest_snapshot(session, token, suid, did, level)
            except Exception:
                chest2 = None
            st2 = str((chest2 or {}).get("status") or "").upper()
            if _chest_is_claimed(chest2) or st2 == "CLAIMED":
                if _invite_mark_claimed(host):
                    return True
        time.sleep(0.35)
    return bool(host.get("claimed_chest"))


def apply_help(helper, host, share_token, act_id, level=1):
    """Real invite. Returns True, 'claimed', 'limited', 'spent', or False.
    Per account: 1 help given, 1 invite received. Never a second CF help.
    21007 means that helper is done for the day — do not spend another CF token.
    21014 is requirements/rate, not daily limit. Do not mark help_blocked.
    """
    if helper.get("helped") or helper.get("help_blocked"):
        return "spent" if helper.get("helped") else "limited"
    if host.get("claimed_chest"):
        return "claimed"
    if host.get("got_help"):
        if _claim_invite_chest(host, act_id, level, tries=12):
            _iv_ok(host)
            return "claimed"
        return False
    try:
        info = _json_or_empty(share_chest_info(
            helper["session"], helper["token"], helper["suid"], helper["device_id"], share_token
        ))
    except Exception as e:
        print(f"  {helper['phone']} chest-info error: {e}")
        return False
    idata = info.get("data") or {}
    elig = _chest_elig_bits(idata)
    msg = str(info.get("message") or info.get("msg") or "")
    code = info.get("code")
    if code in (401, 400, "401", "400") or "unauthorized" in msg.lower():
        return "auth"
    if code not in (0, 200) or not idata:
        return False

    # 21014 is rate/requirements, not CF. Reuse one token across wait-waves.
    # help_account() with cf_token=None buys a new CapSolver token each call.
    cf_token = get_cf_token_login_fast(WITHDRAW_SITE_KEY, PAGE_URL, quiet=True)
    if not cf_token:
        return False

    hj = {}
    for wave in range(4):
        hj = {}
        for attempt in range(2):
            rh = help_account(
                helper["session"], helper["token"], helper["suid"], helper["device_id"], share_token,
                cf_token=cf_token,
            )
            hj = _json_or_empty(rh)
            if hj.get("code") == 104100 and attempt == 0:
                cf_token = get_cf_token_login_fast(WITHDRAW_SITE_KEY, PAGE_URL, quiet=True)
                if not cf_token:
                    return False
                continue
            break
        hdata = hj.get("data") or {}
        help_amt = hdata.get("help_amount")
        code = hj.get("code")
        if code in (0, 200, "0", "200"):
            break
        if code in (21007, "21007"):
            helper["help_blocked"] = True
            helper["help_error"] = str(hj.get("message") or hj.get("msg") or "daily limit")
            print(f"  {C.Y}{helper['phone']} help code=21007 msg={helper['help_error']}{C.END}", flush=True)
            return "limited"
        if code in (21014, "21014") and wave < 3:
            time.sleep(2.5 + wave)
            continue
        if code in (21014, "21014"):
            return "blocked"
        break
    hdata = hj.get("data") or {}
    help_amt = hdata.get("help_amount")
    if hj.get("code") not in (0, 200, "0", "200"):
        return False
    if not help_amt and not hdata.get("current_amount"):
        return False
    helper["helped"] = True
    host["got_help"] = True
    if _claim_invite_chest(host, act_id, level, tries=12):
        _iv_ok(host)
        return True
    return False


def _invite_cashback_claimed(items):
    for it in items or []:
        if not isinstance(it, dict):
            continue
        name = str(it.get("activity_name") or "").lower()
        if "first deposit" in name or "first-deposit" in name:
            continue
        if not any(k in name for k in ("invite", "treasure", "chest", "help friend")):
            continue
        st = str(it.get("status") or "").strip().lower()
        sn = str(it.get("status_name") or it.get("status_text") or "").strip().lower()
        if st in ("2", "3", "4", "claimed", "received", "done", "finished"):
            return True
        if sn in ("claimed", "received", "done", "finished", "already claimed"):
            return True
    return False


def stamp_invite_flags(acc, cfg=None):
    """Print live chest status. Do not skip — mutual invite still runs."""
    if acc.get("claimed_chest") or acc.get("got_help"):
        return acc
    session = acc.get("session")
    token = acc.get("token")
    if not session or not token:
        return acc
    suid = acc.get("suid") or ""
    did = acc.get("device_id") or ""
    phone = acc.get("phone") or ""
    try:
        cfg = cfg or load_config()
        aid = cfg.get("activity_id") or LIVE_ACTIVITY_ID
        treasure_join(acc, aid, cfg)
        chest = chest_snapshot(session, token, suid, did, 1)
        if chest is None:
            treasure_join(acc, aid, cfg)
            chest = chest_snapshot(session, token, suid, did, 1)
        st = str((chest or {}).get("status") or (chest or {}).get("claim_status") or "")
        try:
            cur = (chest or {}).get("current_amount")
            tgt = (chest or {}).get("target_amount")
        except Exception:
            cur = tgt = None
        pass
    except Exception as e:
        print(f"  {C.Y}{phone} invite check: {e}{C.END}")
    return acc

def invite_one_way(helper, host, share_token, act_id, used_ips=None, ip_lock=None):
    """One help from helper onto host. Skips if helper already helped or host already invited."""
    if host.get("claimed_chest"):
        return "claimed"
    if host.get("got_help"):
        if _claim_invite_chest(host, act_id, tries=12):
            _iv_ok(host)
            return "claimed"
        return False
    if helper.get("helped") or helper.get("help_blocked"):
        return "spent" if helper.get("helped") else "limited"
    if not share_token:
        return False
    if not ensure_invite_ip(helper, host, used_ips, ip_lock):
        return False
    res = apply_help(helper, host, share_token, act_id)
    if res in ("blocked", "limited", "spent", "claimed", "auth"):
        return res
    if res is False and not helper.get("helped") and not helper.get("help_blocked"):
        rotate_account_ip(helper, tag="help")
        if not ensure_invite_ip(helper, host, used_ips, ip_lock):
            return False
        res = apply_help(helper, host, share_token, act_id)
    return res

def claim_chest(session, token, suid, device_id, activity_id, chest_level=1):
    body = {"token": token, "activity_id": activity_id, "chest_level": chest_level}
    return post_json(session, "/bmp-treasure/v1/claim", body, token, suid, device_id)

def check_chest_status(session, token, suid, device_id, activity_id, chest_level=1):
    """Return True if chest already claimed, False otherwise, None on error."""
    chest = chest_snapshot(session, token, suid, device_id, chest_level)
    if not chest:
        return None
    return _chest_is_claimed(chest)

def fetch_cashback_list(session, token, suid, device_id, max_retry=3, timeout=15):
    """activity-cashback/fetch. [] = empty ok. None = net/token fail."""
    extra = {"dudd": device_id, "suid": suid}
    r = post_signed(session, "/api/v2/activity-cashback/fetch", {"token": token}, extra, max_retry=max_retry, timeout=timeout)
    if r is None:
        return None
    try:
        data = r.json()
    except Exception:
        return None
    if data.get("code") != 200:
        print(f"  {C.Y}fetch cashback code={data.get('code')} msg={data.get('msg')}{C.END}")
        _mark_token_dead(session, data.get("code"), data.get("msg"))
        return None
    items = data.get("data") or []
    return items if isinstance(items, list) else []

def _is_deposit_bonus50(it):
    name = str((it or {}).get("activity_name") or "").lower()
    if "first deposit" in name or "first-deposit" in name:
        return True
    if str((it or {}).get("update_type") or "") == "122":
        return True
    try:
        cash = float((it or {}).get("cashback") or 0)
    except Exception:
        cash = 0
    return cash == 50 and "invite" not in name

def _is_register_bonus20(it):
    """New-registered +20 cashback. Not first-deposit 50, not invite, not download +10."""
    if not isinstance(it, dict):
        return False
    name = str(it.get("activity_name") or it.get("name") or it.get("title") or "").lower()
    if "first deposit" in name or "first-deposit" in name:
        return False
    if "invite" in name or "treasure" in name or "download" in name:
        return False
    try:
        cash = float(it.get("cashback") or it.get("bonus") or it.get("amount") or 0)
    except Exception:
        cash = 0
    if cash == 20:
        return True
    return cash in (0, 20) and any(
        k in name for k in ("register", "sign up", "signup", "new user", "new player", "welcome")
    )


def cashback_claimable_ids(items, pred=None):
    ids = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if str(it.get("status")) not in ("1",):
            continue
        if pred is not None and not pred(it):
            continue
        cid = it.get("id")
        if cid is None:
            continue
        ids.append(str(cid))
    return ids

def cashback_already_claimed(items):
    for it in items or []:
        if not isinstance(it, dict) or not _is_deposit_bonus50(it):
            continue
        st = str(it.get("status") or "").strip().lower()
        name = str(it.get("status_name") or it.get("status_text") or it.get("msg") or "").lower()
        if st in ("2", "3", "4", "claimed", "received", "done", "finished"):
            return True
        if any(k in name for k in ("claim", "received", "already", "done", "success", "finish")):
            return True
    return False

def _cashback_msg_already(code, msg):
    s = str(msg or "").lower()
    return any(k in s for k in ("already", "claimed", "received", "duplicate", "repeat"))

def list_cashback_ids(session, token, suid, device_id, max_retry=3, timeout=15):
    """Claimable cashback IDs (status 1)."""
    items = fetch_cashback_list(session, token, suid, device_id, max_retry=max_retry, timeout=timeout)
    if items is None:
        return []
    ids = cashback_claimable_ids(items)
    for s in ids:
        hit = next((it for it in items if str(it.get("id")) == s), {})
        print(f"  {C.C}claimable id={s} cashback={hit.get('cashback')} name={hit.get('activity_name')}{C.END}")
    return ids


def claim_bet250_bonus(session, token, suid, device_id):
    """First Deposit Extra 50. Server shows it only after yesterday's bet is at least 250, from 10am."""
    extra = {"dudd": device_id, "suid": suid}
    r = post_signed(session, "/api/v2/activity-cashback/fetch", {"token": token}, extra)
    if r is None:
        return None, "bad"
    try:
        data = r.json()
    except Exception:
        return None, "bad"
    if data.get("code") != 200:
        print(f"  {C.Y}bonus fetch code={data.get('code')} {data.get('msg')}{C.END}", flush=True)
        return None, "bad"
    claimed = None
    for it in data.get("data") or []:
        if not isinstance(it, dict) or str(it.get("status")) != "1":
            continue
        name = str(it.get("activity_name") or "")
        detail = it.get("detail") if isinstance(it.get("detail"), dict) else {}
        try:
            bet = float(detail.get("bet") or 0)
        except Exception:
            bet = 0
        try:
            cash = float(it.get("cashback") or 0)
        except Exception:
            cash = 0
        is_50 = str(it.get("update_type")) == "122" or "first deposit" in name.lower() or (cash == 50 and bet >= 250)
        if not is_50 or it.get("id") is None:
            continue
        rr = post_signed(
            session,
            "/api/v2/activity-cashback/receive",
            {"token": token, "activity_cashback_id": it.get("id")},
            extra,
        )
        if rr is None:
            print(f"  {C.Y}50 bonus no response{C.END}", flush=True)
            continue
        try:
            res = rr.json()
        except Exception:
            continue
        if res.get("code") == 200:
            amt = (res.get("data") or {}).get("cashback", 50)
            print(f"  {C.G}claimed First Deposit Extra {amt} (yesterday bet {bet:g}){C.END}", flush=True)
            claimed = amt
        else:
            print(f"  {C.Y}50 bonus not claimed code={res.get('code')} {res.get('msg')}{C.END}", flush=True)
    if claimed is None:
        return None, "wait"
    return claimed, "ok"

def claim_cashback(session, token, suid, device_id, cashback_id=None, ids=None, max_retry=3, timeout=15):
    extra = {"dudd": device_id, "suid": suid}
    ids_to_try = []
    if ids:
        for x in ids:
            if x and str(x) not in ids_to_try:
                ids_to_try.append(str(x))
    else:
        discovered = list_cashback_ids(session, token, suid, device_id, max_retry=max_retry, timeout=timeout)
        for x in discovered:
            if x and str(x) not in ids_to_try:
                ids_to_try.append(str(x))
        if not ids_to_try and cashback_id:
            ids_to_try.append(str(cashback_id))

    last_fail = None
    saw_already = False
    for cid in ids_to_try:
        body = {"token": token, "activity_cashback_id": cid}
        r = post_signed(session, "/api/v2/activity-cashback/receive", body, extra, max_retry=max_retry, timeout=timeout)
        if r is None:
            last_fail = ("no response", None)
            continue
        try:
            data = r.json()
            code = data.get("code")
            if code == 200:
                amount = data.get("data", {}).get("cashback", 50)
                if amount is None:
                    amount = 50
                print(f"  {C.G}claimed cashback id={cid} amount={amount}{C.END}")
                return amount
            msg = data.get("msg") or data.get("message") or data
            last_fail = (code, msg)
            if _cashback_msg_already(code, msg):
                saw_already = True
                continue
            if _mark_token_dead(session, code, msg):
                break
            if code in (104002, "104002"):
                last_fail = (104002, msg)
                continue
        except Exception as e:
            last_fail = (str(e), getattr(r, "text", "")[:200])
            continue

    if saw_already:
        return 0
    if last_fail:
        print(f"  {C.Y}claim_cashback fail last code={last_fail[0]} msg={last_fail[1]}{C.END}")
    return None

def get_pp_wallet_balance(jsession, proxies=None):
    url = (
        "https://games.pragmaticplaylive.net/api/wallet/balance?JSESSIONID="
        + urllib.parse.quote(jsession or "", safe="")
    )
    tries = [None]
    if proxies:
        tries.append(proxies)
    for px in tries:
        try:
            r = requests.get(url, timeout=8, verify=False, proxies=px)
            if r.status_code != 200:
                continue
            data = r.json()
            if not isinstance(data, dict) or "balance" not in data:
                continue
            if data.get("error") or data.get("errorCode"):
                continue
            return float(data.get("balance") or 0)
        except Exception:
            continue
    return None

def _balance_busy(code, msg):
    """Hall 801 / retry — not a dead token, not unread wallet."""
    if code in (801, 802, 429, 1):
        return True
    s = str(msg or "").lower()
    return "error.801" in s or "error.802" in s or "busy" in s or "try again" in s


def get_balance(session, token, suid, device_id, phone=None, max_retry=3, purge_expired=True, timeout=15, allow_cf_refresh=True):
    body = {"token": token}
    extra = {"dudd": device_id, "suid": suid or ""}
    tries = max(1, int(max_retry or 1))
    last_code = None
    last_msg = ""
    cf_refreshed = False
    cf_direct_retry = False
    for attempt in range(tries + 2):
        if attempt >= tries:
            break
        r = post_signed(session, "/api/v2/jili/backhall", body, extra, max_retry=2 if attempt == 0 else 1, timeout=timeout)
        if r is None:
            time.sleep(0.5 + attempt * 0.3)
            continue
        try:
            data = r.json()
        except Exception as e:
            last_msg = str(e)
            time.sleep(0.4)
            continue
        if data.get("code") == 104100 and allow_cf_refresh and not cf_refreshed:
            cf_refreshed = True
            print(f"  {C.Y}CF 104100, requesting managed token before balance retry{C.END}")
            if _refresh_cf_headers(extra, body):
                tries = max(tries, attempt + 2)
                continue
        if data.get("code") == 104100 and not cf_direct_retry:
            cf_direct_retry = True
            _set_session_proxy(session, no_proxy())
            print(f"  {C.Y}CF 104100 persists, one direct balance retry{C.END}")
            tries = max(tries, attempt + 2)
            continue
        if data.get("code") == 200:
            if session is not None:
                session._last_token_dead = False
            coins = data.get("balance") or data.get("data", {}).get("balance", 0)
            pesos = coins / 100
            return f"{pesos:.2f} (coins: {coins})"
        last_code = data.get("code")
        last_msg = str(data.get("msg") or "")
        if _mark_token_dead(session, last_code, last_msg):
            print(f"  {C.R}Token dead code={last_code} {last_msg}{C.END}")
            if purge_expired and phone:
                add_to_retoken(phone)
                remove_expired_from_accounts(phone)
            return None
        if _balance_busy(last_code, last_msg):
            time.sleep(0.6 + attempt * 0.4)
            continue
        time.sleep(0.35)
    if last_code is not None:
        print(f"  {C.Y}Balance miss code={last_code} {last_msg}{C.END}")
    return None

def get_jsession_http(session, token, suid, device_id, game_id="404", phone="", proxy=None):
    tag = phone or "game"
    body = {"token": token, "third_game_id": str(game_id), "company_id": "10"}
    extra = {
        "dudd": device_id,
        "suid": suid or "",
        "CaType": "PragmaticPlay",
        "token": token,
        "client-version": "2.10.5",
    }
    ua = ""
    try:
        ua = str((getattr(session, "headers", None) or {}).get("User-Agent") or "")
    except Exception:
        ua = ""
    if ua == NATIVE_UA:
        extra["User-Agent"] = NATIVE_UA
        extra["client-version"] = NATIVE_CLIENT_VERSION
    r = post_signed(session, "/api/v2/jili/login", body, extra, max_retry=2, timeout=15)
    if r is None:
        err = str(getattr(session, "_last_net_error", "") or "no response")[:160]
        print(f"  {C.R}{tag} jili/login {err}{C.END}")
        return "proxy"
    st = int(getattr(r, "status_code", 0) or 0)
    if st == 403:
        print(f"  {C.Y}{tag} jili/login HTTP 403 — new IP{C.END}")
        return "proxy"
    if r.status_code >= 500:
        print(f"  {C.R}{tag} PP HTTP {r.status_code} Laravel — baccarat launch down{C.END}")
        return "server"
    raw = r.text or ""
    low = raw[:800].lower()
    if (
        "<!doctype" in low
        or "<html" in low
        or "cloudflare" in low
        or "blocked by" in low
        or "gateway" in low
    ):
        print(f"  {C.Y}{tag} CF gateway — new IP{C.END}")
        return "proxy"
    try:
        data = r.json()
    except Exception:
        print(f"  {C.Y}{tag} login not JSON HTTP {r.status_code}{C.END}")
        return "proxy"
    game_url = data.get("game_url") or ""
    if not game_url:
        code = data.get("code")
        msg = str(data.get("msg") or "")
        print(f"  {C.R}{tag} no game_url code={code} msg={msg}{C.END}")
        if _balance_busy(code, msg):
            return "proxy"
        token_dead = code in (102010, 109005, 400) or "token" in msg.lower() or "expired" in msg.lower() or "abnormal" in msg.lower()
        if token_dead:
            return "expired"
        return "proxy"

    # Playtime: HTTP GameLaunch on PH proxy. Direct IPv6 to CloudFront hangs / 403s.
    hdr = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.ptgaming.ph/",
        "Upgrade-Insecure-Requests": "1",
    }
    launch_px = _requests_proxy(session, proxy)
    b_px = requests.Session()
    b_px.headers.update(hdr)
    b_px.trust_env = False
    b_px.verify = False
    if launch_px:
        b_px.proxies.update(launch_px)
    browsers = [b_px]

    html = ""
    launch = None
    last_err = None
    used = None
    with _pp_game_launch_gate:
        time.sleep(0.05 + random.random() * 0.12)
        for b in browsers:
            try:
                r1 = _pp_browser_get(b, game_url, session, allow_redirects=True, timeout=(6, 12))
            except Exception as e:
                last_err = e
                continue
            html = r1.text or ""
            loc1 = r1.headers.get("Location") or r1.headers.get("location") or ""
            if "GameLaunch" in loc1:
                launch = loc1
            else:
                m = re.search(r'componentLaunchUrl["\s:=]+["\']?(https:[^"\']+)', html)
                if not m:
                    m = re.search(r'(https://[^"\'\s]*GameLaunch[^"\'\s]*)', html)
                launch = m.group(1) if m else None
            if launch:
                used = b
                try:
                    b.headers["Referer"] = r1.url or game_url
                except Exception:
                    pass
                break
            st = getattr(r1, "status_code", "?")
            last_err = "playGame %s %s" % (st, (getattr(r1, "url", "") or "")[:60])
        if not launch:
            print(f"  {C.Y}{tag} {last_err or 'playGame fail'}{C.END}")
            return "launch"

        launch = (
            launch.replace("\\u0026", "&")
            .replace("\\/", "/")
            .replace("\\u003d", "=")
            .replace("\\u003a", ":")
            .replace("&amp;", "&")
        )

        r2 = None
        loc = ""
        js = None
        table = None
        ws = None
        for attempt in range(2):
            try:
                r2 = _pp_browser_get(used, launch, session, allow_redirects=False, timeout=(6, 12))
                if r2 is not None and r2.status_code == 403:
                    r2 = _pp_browser_get(used, launch, session, allow_redirects=True, timeout=(6, 12))
            except Exception as e:
                last_err = e
                r2 = None
            if r2 is None:
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                return "launch"
            loc = r2.headers.get("Location") or r2.headers.get("location") or ""
            blob = " ".join([
                loc or "",
                getattr(r2, "url", "") or "",
                (r2.text or "")[:5000],
            ])
            js = re.search(r"JSESSIONID=([^&\"'\s]+)", blob)
            table = re.search(r"table_id=([^&\"'\s]+)", blob)
            ws = re.search(r"socket_server=([^&\"'\s]+)", blob)
            if js:
                break
            if r2.status_code == 403 and attempt == 0:
                time.sleep(1.1 + random.random() * 0.4)
                continue
            return "js403" if r2.status_code == 403 else "launch"
        if not js:
            return "js403"
    jsession = urllib.parse.unquote(js.group(1))
    if table:
        table_id = urllib.parse.unquote(table.group(1))
    elif str(game_id) == RL_GAME_ID:
        table_id = RL_TABLE_ID
    elif str(game_id) == "402":
        table_id = "pwnhicogrzeodk79"
    elif str(game_id) == "4001":
        table_id = "ge49e4os88bp4bi6"
    else:
        table_id = "h22z8qhp17sa0vkh"
    ws_base = urllib.parse.unquote(ws.group(1)) if ws else "wss://gs14.pragmaticplaylive.net/game"
    return {"jsession": jsession, "table_id": table_id, "ws": ws_base, "game_id": str(game_id)}

def _pp_json_headers():
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://client.pragmaticplaylive.net",
        "Referer": "https://client.pragmaticplaylive.net/",
        "X-Requested-With": "XMLHttpRequest",
    }


def get_pp_uid(jsession, proxies=None):
    url = (
        "https://games.pragmaticplaylive.net/api/config/preferences?JSESSIONID="
        + urllib.parse.quote(jsession or "", safe="")
    )
    headers = _pp_json_headers()
    last = None
    routes = [None, proxies, proxies, None] if proxies else [None, None, None]
    skip_proxy = False
    session = requests.Session()
    session.trust_env = False
    session.verify = False
    try:
        for attempt, px in enumerate(routes):
            if px is not None and skip_proxy:
                continue
            if attempt:
                time.sleep(0.2 + random.random() * 0.3)
            try:
                r = session.get(url, headers=headers, timeout=(4, 8), proxies=px)
                body = (r.text or "").strip()
                if r.status_code != 200 or not body.startswith("{"):
                    last = "HTTP %s non-JSON (%dB)" % (r.status_code, len(body))
                    continue
                data = r.json()
                if not isinstance(data, dict):
                    last = "invalid preferences payload"
                    continue
                uid = data.get("userId") or data.get("user_id")
                nocomm = (data.get("params") or {}).get("isnocommission")
                if uid:
                    return uid, nocomm
                last = "no userId %s" % str(data)[:120]
            except Exception as e:
                last = e
                if _sticky_offline_err(e) and px:
                    skip_proxy = True
    finally:
        session.close()
    if last:
        print(f"  {C.Y}preferences error: {last}{C.END}")
    return None, None

def wait_for_result(meta, timeout=90):
    try:
        import websocket
    except ImportError:
        return None
    jsession = meta["jsession"]
    table_id = meta["table_id"]
    ws_base = meta["ws"]
    token_enc = urllib.parse.quote(jsession, safe="")
    ws_url = f"{ws_base}?JSESSIONID={token_enc}&tableId={table_id}&type=json"
    headers = [
        "Origin: https://client.pragmaticplaylive.net",
        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    ]
    try:
        ws = pp_ws_connect(ws_url, headers, timeout=15)
    except Exception as e:
        print(f"  {C.R}Result WS error: {e}{C.END}")
        return None
    print(f"  {C.Y}Waiting for round result...{C.END}")
    start = time.time()
    result = None
    while time.time() - start < timeout:
        try:
            ws.settimeout(5)
            msg = ws.recv()
        except Exception as e:
            if _ws_timeout(e):
                continue
            break
        if not isinstance(msg, str):
            continue
        if '"gameresult"' in msg:
            m = re.search(r'"result"\s*:\s*"(\w+)"', msg)
            if m:
                result = m.group(1).lower()
                print(f"  {C.G}Round result: {result}{C.END}")
                break
    ws.close()
    return result

def set_commission_mode(jsession, proxies=None):
    """Force commission baccarat. bc=10/11 on this table = 1058."""
    headers = _pp_json_headers()
    headers["Content-Type"] = "application/json"
    url = "https://games.pragmaticplaylive.net/api/ui/savePlayerConfigGeneric"
    routes = [proxies, proxies, None] if proxies else [None, None]
    skip_proxy = False
    session = requests.Session()
    session.trust_env = False
    session.verify = False
    try:
        for attempt, px in enumerate(routes):
            if px is not None and skip_proxy:
                continue
            if attempt:
                time.sleep(0.3 + random.random() * 0.4)
            try:
                r = session.post(
                    url,
                    params={"JSESSIONID": jsession, "ck": str(int(time.time() * 1000))},
                    json={"isnocommission": False},
                    headers=headers,
                    timeout=(6, 12),
                    proxies=px,
                )
                if r.status_code == 200:
                    return True
            except Exception as e:
                if _sticky_offline_err(e) and px:
                    skip_proxy = True
    finally:
        session.close()
    return False


def _bac_probe_seat(phone, meta):
    """Before any bet: commission on, uid live, PP wallet readable."""
    js = (meta or {}).get("jsession")
    px = (meta or {}).get("proxy")
    if not js:
        print(f"  {C.Y}{phone} sit — no jsession{C.END}")
        return False
    uid = meta.get("u_id")
    if not uid:
        set_commission_mode(js, px)
        uid, _nocomm = get_pp_uid(js, px)
        if not uid:
            print(f"  {C.Y}{phone} sit — table preferences dead{C.END}")
            return False
        meta["u_id"] = uid
    meta["nocomm"] = False
    bal = get_pp_wallet_balance(js, px)
    if bal is None:
        time.sleep(0.12)
        bal = get_pp_wallet_balance(js, px)
    if bal is None:
        print(f"  {C.Y}{phone} PP wallet unread, retry later{C.END}")
        return False
    return True

def place_baccarat_bet(meta, amount, bet_type, phone):
    try:
        import websocket
    except ImportError:
        print(f"  {C.R}Install: pip install websocket-client{C.END}")
        return False
    jsession = meta["jsession"]
    table_id = meta["table_id"]
    ws_base = meta["ws"]
    px = meta.get("proxy")

    # cache uId + commission on meta so pair partner doesn't double-wait
    u_id = meta.get("u_id")
    if not u_id:
        set_commission_mode(jsession, px)
        u_id, _ = get_pp_uid(jsession, px)
        if u_id:
            meta["u_id"] = u_id
    if not u_id:
        print(f"  {C.R}No uId, skip bet{C.END}")
        return False

    token_enc = urllib.parse.quote(jsession, safe="")
    ws_url = f"{ws_base}?JSESSIONID={token_enc}&tableId={table_id}&type=json"
    headers = [
        "Origin: https://client.pragmaticplaylive.net",
        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
    ]
    try:
        ws = pp_ws_connect(ws_url, headers, timeout=10)
    except Exception as e:
        print(f"  {C.R}WS connect {phone}: {e}{C.END}")
        return False

    # Bet as soon as timer is open (>= 5). Old threshold 15 caused late locks.
    MIN_TIMER = 6
    g_id = None
    timer_val = None
    told = False
    deadline = time.time() + 45
    while time.time() < deadline:
        try:
            ws.settimeout(2)
            msg = ws.recv()
        except Exception as e:
            if _ws_timeout(e):
                continue
            ws.close()
            return False
        if not isinstance(msg, str):
            continue
        if '"betsclosed"' in msg or '"gameresult"' in msg:
            g_id = None
            timer_val = None
            continue
        m_gid = re.search(r'"game"\s*:\s*\{[^}]*"id"\s*:\s*"(\d+)"', msg)
        if m_gid:
            g_id = m_gid.group(1)
        m_timer = re.search(r'"timer"\s*:\s*\{"id"\s*:\s*"(\d+)".*?"value"\s*:\s*"(-?\d+)"', msg)
        if m_timer:
            g_id = m_timer.group(1)
            timer_val = int(m_timer.group(2))
        if timer_val is not None and timer_val < MIN_TIMER and not told:
            print(f"  {phone} waiting for next round")
            told = True
        if g_id and timer_val is not None and timer_val >= MIN_TIMER:
            break
    else:
        print(f"  {C.R}{phone} no betting window{C.END}")
        ws.close()
        return False

    ts = str(int(time.time() * 1000))
    side = "Blue" if str(bet_type) == "0" else "Red"
    bc = "0" if str(bet_type) == "0" else "1"
    fallback_bc = "11" if str(bet_type) == "0" else "10"
    bet_amt = int(amount)
    bet_xml = (
        f'<command channel="table-{table_id}">'
        f'<lpbet gm="baccarat_desktop" gId="{g_id}" uId="{u_id}" ck="{ts}"  >'
        f'<bet amt="{bet_amt}" bc="{bc}" ck="{ts}"/>'
        f"</lpbet></command>"
    )
    ws.send(bet_xml)
    confirmed = False
    locked = False
    retried = False
    start = time.time()
    while time.time() - start < 28:
        try:
            ws.settimeout(2)
            resp = ws.recv()
        except Exception as e:
            if _ws_timeout(e):
                continue
            break
        if not isinstance(resp, str):
            continue
        # Debug: show first 100 chars of unrecognized responses
        if not any(k in resp for k in ["betValidationError", "bets", "betAccepted", "betResult", "betsclosed", "gameresult", "timer"]):
            if len(resp) > 20:
                print(f"  [debug] {phone} resp: {resp[:100]}")
        if '"betValidationError"' in resp:
            print(f"  {C.R}{phone} bet rejected{C.END}")
            if '"1057"' in resp and not locked and not retried:
                retried = True
                ts = str(int(time.time() * 1000))
                bet_xml = (
                    f'<command channel="table-{table_id}">'
                    f'<lpbet gm="baccarat_desktop" gId="{g_id}" uId="{u_id}" ck="{ts}"  >'
                    f'<bet amt="{bet_amt}" bc="{fallback_bc}" ck="{ts}"/>'
                    f"</lpbet></command>"
                )
                ws.send(bet_xml)
                continue
            confirmed = False
            break
        m_amt = re.search(r'"bets"\s*:\s*\{.*?"amount"\s*:\s*"(\d+)"', resp)
        if m_amt and not locked:
            print(f"  {phone} {side} {bet_amt} locked (t={timer_val})")
            locked = True
            confirmed = True
            # don't wait full result here — balance poll handles settlement
            break
        if '"gameresult"' in resp:
            if locked:
                confirmed = True
            else:
                confirmed = False
            break
        if '"betsclosed"' in resp and not locked:
            # late — try one emergency resend if still same g_id
            if not retried:
                retried = True
                ts = str(int(time.time() * 1000))
                bet_xml = (
                    f'<command channel="table-{table_id}">'
                    f'<lpbet gm="baccarat_desktop" gId="{g_id}" uId="{u_id}" ck="{ts}"  >'
                    f'<bet amt="{bet_amt}" bc="{bc}" ck="{ts}"/>'
                    f"</lpbet></command>"
                )
                ws.send(bet_xml)
                continue
            confirmed = False
            break
    ws.close()
    if confirmed:
        meta["settled"] = True
    else:
        print(f"  {C.R}{phone} bet missed{C.END}")
    return confirmed

def run_register_mode(cfg):
    proxy = load_proxy()
    while True:
        phone = input(f"\n{C.C}Phone (0955...): {C.END}").strip()
        if not phone:
            break
        password = input(f"{C.C}Password (Enter = auto): {C.END}").strip() or generate_password()
        device_id = input(f"{C.C}deviceId (Enter = auto): {C.END}").strip() or generate_device_id()
        session, use_proxy, ip = open_unique_session(phone, proxy)
        register_one(session, phone, password, device_id)
        if input(f"{C.Y}Register another? (y/n): {C.END}").strip().lower() not in ("y", "yes"):
            break

def run_cypherlink_register(cfg):
    try:
        target = int(input(f"{C.C}How many accounts total? {C.END}").strip() or "0")
        concurrent = int(input(f"{C.C}Concurrent (1-32): {C.END}").strip() or "1")
        concurrent = max(1, min(32, concurrent))
    except Exception:
        print(f"{C.R}Invalid input{C.END}")
        return
    if target <= 0:
        print(f"{C.R}Target must be > 0{C.END}")
        return

    password = input(f"{C.C}Password for all (Enter = auto): {C.END}").strip() or generate_password()
    ensure_cypherlink_ready()
    proxy = load_proxy()
    done = 0
    attempted = set()
    used_ips = set()
    ip_lock = __import__("threading").Lock()

    print(f"\n{C.B}Target: {target} | Concurrent: {concurrent}{C.END}")
    print(f"{C.Y}Auto-detecting new SIMs...{C.END}\n")

    while done < target:
        phones = [p for p in get_cypherlink_phones() if phone_key(p) not in attempted]
        if not phones:
            print(f"{C.Y}Waiting for new SIMs... Done: {done}/{target}{C.END}")
            time.sleep(5)
            continue

        batch = phones[:concurrent]
        print(f"{C.C}Batch: {len(batch)} phones | Done: {done}/{target}{C.END}")
        if farm_available():
            print(f"  {C.G}Captcha: VPS farm {farm_stack_line()} + CapSolver fallback{C.END}")
        else:
            print(f"  {C.Y}Farm down {farm_base_url()}; using CapSolver{C.END}")

        def worker(phone):
            attempted.add(phone_key(phone))
            error_context = {}
            try:
                session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
                device_id = generate_device_id()
                success = register_one(
                    session, phone, password, device_id, otp_prompt=False,
                    error_context=error_context,
                )
                return phone, success, bool(error_context.get("terminal"))
            except Exception as exc:
                print(f"  {C.R}{phone} worker error: {exc}; will retry{C.END}", flush=True)
                return phone, False, False

        with ThreadPoolExecutor(max_workers=concurrent) as ex:
            futures = [ex.submit(worker, p) for p in batch]
            for fut in as_completed(futures):
                phone, ok, terminal = fut.result()
                color = C.G if ok else C.R
                status = "OK" if ok else "FAIL"
                print(f"  {color}{phone} -> {status}{C.END}")
                if ok:
                    done += 1
                elif terminal:
                    print(f"  {C.R}{phone} terminal failure; not retried{C.END}", flush=True)
                else:
                    attempted.discard(phone_key(phone))
                    print(f"  {C.Y}{phone} queued for automatic retry{C.END}", flush=True)
                if done >= target:
                    break

        if done < target:
            time.sleep(3)

    print(f"\n{C.G}Finished. Created {done} accounts.{C.END}")

def _herosms_ask_key(cfg):
    import herosms as hs
    key = (cfg.get("herosms_api_key") or "").strip()
    if not key:
        key = input(f"{C.C}HeroSMS API key (hero-sms.com profile): {C.END}").strip()
    if not key:
        print(f"{C.R}No API key{C.END}")
        return None
    client = hs.HeroSMS(key)
    try:
        bal = client.get_balance()
    except hs.HeroSMSError as e:
        print(f"{C.R}HeroSMS key rejected ({e.code}). Old SMS-Activate keys do not work.{C.END}")
        print(f"{C.Y}hero-sms.com -> login -> Profile -> API key. Paste the new key.{C.END}")
        key = input(f"{C.C}New HeroSMS API key: {C.END}").strip()
        if not key:
            return None
        client = hs.HeroSMS(key)
        try:
            bal = client.get_balance()
        except hs.HeroSMSError as e2:
            print(f"{C.R}Still rejected: {e2.code}{C.END}")
            return None
    cfg["herosms_api_key"] = key
    save_config(cfg)
    return client, bal

def run_herosms_register(cfg):
    """Menu 25: order PlayTime OTP from HeroSMS, then same register_one path."""
    import herosms as hs
    got = _herosms_ask_key(cfg)
    if not got:
        return
    client, bal = got
    service = (cfg.get("herosms_service") or hs.SERVICE_PLAYTIME).strip() or hs.SERVICE_PLAYTIME
    country = int(cfg.get("herosms_country") or hs.COUNTRY_PH)
    operator = (cfg.get("herosms_operator") or hs.PH_OPERATORS).strip()
    max_price = float(cfg.get("herosms_max_price") or hs.PUBLIC_PLAYTIME_FLOOR_USD)
    rate = hs.live_usd_php()
    svc_name = "Any Other" if service == "ot" else "PlayTime"
    print(f"\n{C.M}HEROSMS {svc_name.upper()} REGISTER{C.END}")
    print(f"  service={service} ({svc_name})  country={country} (PH +63)")
    print(f"  balance {hs.format_cost(bal, rate)}")
    print(f"  loyalty cap {hs.format_cost(max_price, rate)}")
    skip_floor = 0.03 if service == "ot" else hs.SAFE_FLOOR_USD
    keep = "/".join("0" + p[2:] for p in hs.KEEP_STARTS)
    print(f"  skip lots under {hs.format_cost(skip_floor, rate)}  + 0975/0977/0997 dump")
    print(f"  kepkep prefixes {keep}")
    try:
        info = client.get_prices(service, country)
        live = float(info["cost"] or 0)
        print(f"  PH live min {hs.format_cost(live, rate)}  stock={info['count']}  physical={info.get('physical', 0)}")
        if live > max_price:
            print(f"  {C.Y}rank 0 — paying live {hs.format_cost(live, rate)}, $0.06 locked{C.END}")
    except Exception as e:
        print(f"  {C.Y}PH live price unavailable: {e}{C.END}")
    try:
        target = int(input(f"{C.C}How many accounts: {C.END}").strip() or "0")
        concurrent = int(input(f"{C.C}Concurrent (1-8, 2 safe / 4 ok): {C.END}").strip() or "2")
        concurrent = max(1, min(8, concurrent, target or 1))
    except Exception:
        print(f"{C.R}Invalid input{C.END}")
        return
    if target <= 0:
        print(f"{C.R}Target must be > 0{C.END}")
        return
    password = input(f"{C.C}Password for all (Enter = {DEFAULT_LOGIN_PW}): {C.END}").strip() or DEFAULT_LOGIN_PW
    proxy = load_proxy()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    done = 0
    fail = 0
    print(f"\n{C.B}Target {target} | Concurrent {concurrent} | OTP from HeroSMS{C.END}\n")

    def one_account():
        op = operator
        for n in range(8):
            try:
                act = client.order_playtime_number(operator=op, target_price=max_price, service=service)
            except hs.HeroSMSError as e:
                if e.code in ("NO_BALANCE", "BAD_KEY"):
                    raise
                print(f"  {C.Y}getNumber {e.code}, retry Globe/TM only{C.END}")
                time.sleep(2)
                continue
            phone = act.phone_local
            cost_txt = hs.format_cost(act.cost, rate) if act.cost else ""
            print(f"  {C.C}Ordered {phone} id={act.id} {act.operator} {cost_txt}{C.END}")
            if not looks_like_phone(phone):
                print(f"  {C.R}Bad PH format {act.phone_intl}, cancel{C.END}")
                client.cancel_now(act)
                continue
            try:
                client.ready(act.id)
            except Exception:
                pass
            got_otp = {"codes": []}

            def waiter(_p, _act=act, _got=got_otp):
                if not _got["codes"]:
                    try:
                        client.ready(_act.id)
                    except Exception:
                        pass
                    code = client.wait_code(_act.id, wait_seconds=120)
                    if code:
                        _got["codes"].append(code)
                    else:
                        print(f"  {C.R}{_act.phone_local} HeroSMS empty {getattr(client, 'last_status', '')}{C.END}")
                    return code
                try:
                    client.request_another_sms(_act.id)
                except Exception:
                    pass
                prev = _got["codes"][-1]
                code = client.wait_code(_act.id, wait_seconds=90, exclude=prev)
                if code:
                    _got["codes"].append(code)
                else:
                    print(f"  {C.R}{_act.phone_local} HeroSMS OTP2 empty {getattr(client, 'last_status', '')}{C.END}")
                return code

            session, _, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
            ok = register_one(session, phone, password, generate_device_id(), otp_waiter=waiter)
            if len(got_otp["codes"]) >= 2 or ok:
                client.complete(act.id)
            else:
                client.cancel_now(act)
            if ok:
                return phone, True
            print(f"  {C.Y}{phone} register miss, next number{C.END}")
        return None, False

    def worker(slot):
        if slot:
            time.sleep(min(float(slot) * 2.0, 12.0))
        try:
            return one_account()
        except hs.HeroSMSError as e:
            return f"ERR:{e.code}", False
        except Exception as e:
            return str(e), False

    while done < target:
        batch = min(concurrent, target - done)
        with ThreadPoolExecutor(max_workers=batch) as ex:
            futs = [ex.submit(worker, i) for i in range(batch)]
            stop = False
            for fut in as_completed(futs):
                phone, ok = fut.result()
                if ok:
                    done += 1
                    print(f"  {C.G}{phone} -> OK  {done}/{target}{C.END}")
                else:
                    fail += 1
                    print(f"  {C.R}{phone} -> FAIL{C.END}")
                    if isinstance(phone, str) and phone.startswith("ERR:NO_BALANCE"):
                        print(f"{C.R}HeroSMS balance empty. Top up on hero-sms.com{C.END}")
                        stop = True
                    if isinstance(phone, str) and phone.startswith("ERR:BAD_KEY"):
                        print(f"{C.R}HeroSMS key dead.{C.END}")
                        stop = True
            if stop:
                break
        if done < target:
            time.sleep(1)
    print(f"\n{C.G}HeroSMS done. Created {done}/{target}  fail={fail}{C.END}")

def _print_copyable_phones(title, phones):
    rows = []
    seen = set()
    for phone in phones:
        normalized = normalize_phone(phone)
        key = phone_key(normalized)
        if not key or key in seen:
            continue
        seen.add(key)
        rows.append(normalized)
    if rows:
        print(f"\n{C.Y}{title} ({len(rows)}) — copy these numbers:{C.END}")
        for phone in rows:
            print(phone)
    return rows


def check_one(phone, all_acc, proxy, cfg, retries=2, used_ips=None, ip_lock=None, fill_pw="", json_acc=None):
    if json_acc is None:
        json_acc = load_accounts_json()
    acc, token, suid, password, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    fill_pw = (fill_pw or "").strip() or DEFAULT_LOGIN_PW
    password = (password or "").strip() or fill_pw
    device_id = device_id or generate_device_id()
    session, use_proxy, ip = open_unique_session(
        phone, proxy, used_ips, ip_lock,
        ip_timeout=5, overall_timeout=max(15, int(retries or 2) * 15),
    )
    print(f"  {phone} IP={ip}", flush=True)

    def run_claim_bal(tok, sid):
        if session is not None:
            session._last_token_dead = False
        print(f"  {phone} checking cashback", flush=True)
        claimed = claim_cashback(
            session, tok, sid, device_id,
            max_retry=1, timeout=8,
        )
        if claimed is not None:
            print(f"  {C.G}{phone}: claim bonus {claimed}{C.END}")
        else:
            print(f"  {C.Y}{phone}: no bonus (see claim_cashback log above){C.END}")
        print(f"  {phone} checking balance", flush=True)
        bal = get_balance(
            session, tok, sid, device_id, phone=phone, purge_expired=False,
            max_retry=1, timeout=8, allow_cf_refresh=False,
        )
        dead = bool(getattr(session, "_last_token_dead", False))
        return claimed, bal, dead

    claimed, bal, dead = 0, None, True
    if token:
        claimed, bal, dead = run_claim_bal(token, suid)
    else:
        print(f"  {C.Y}{phone} no token, password login{C.END}")

    if (not token or dead or bal is None) and password:
        print(f"  {C.Y}{phone} relogin (no OTP){C.END}")
        session, token, suid = _relogin_account(session, phone, password, device_id, cfg)
        if token:
            password = used_login_password(session, password)
            try:
                update_account_json(phone, token=token, password=password, did=device_id, suid=suid)
            except Exception:
                pass
            claimed, bal, dead = run_claim_bal(token, suid)
        else:
            print(f"  {C.R}{phone} relogin failed{C.END}")
            return phone, 0.0, None
    elif not token:
        print(f"  {C.R}{phone} no token/password{C.END}")
        return phone, 0.0, None

    pesos = parse_balance_pesos(bal)
    if bal is None:
        print(f"  {C.R}{phone}: balance unread after login{C.END}")
        return phone, 0.0, None
    recharge_probe = {
        "session": session, "token": token, "suid": suid, "device_id": device_id,
    }
    funded, _ = fetch_recharge_paid(recharge_probe, min_pesos=1, max_retry=1, timeout=8)
    deposit_note = "yes" if funded is True else ("no" if funded is False else "unknown")
    print(f"  {C.G}{phone}: balance {bal} | deposit {deposit_note}{C.END}")
    return phone, pesos, funded

def check_and_claim_all(cfg):
    print(f"""
{C.M}CHECK + CLAIM{C.END}
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
""")
    choice = input(f"{C.Y}Account source [2/3] (3): {C.END}").strip() or "3"
    phones = []
    pasted_pw = {}
    if choice == "2":
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            raw = line.replace(",", "|").replace(":", "|")
            bits = [x.strip() for x in raw.split("|") if x.strip()]
            if not bits:
                continue
            pk = phone_key(bits[0])
            phones.append(pk)
            if len(bits) > 1 and bits[1] and not bits[1].isdigit():
                pasted_pw[pk] = bits[1]
    else:
        phones = [phone_key(a["phone"]) for a in load_accounts()]

    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return

    fill_pw = prompt_login_passwords(missing_pw=len(phones), default=DEFAULT_LOGIN_PW)
    try:
        conc_raw = input(f"{C.Y}Concurrent (1-32) [16]: {C.END}").strip() or "16"
        concurrent = int(conc_raw)
        concurrent = max(1, min(32, concurrent))
    except Exception:
        concurrent = 16

    print(f"{C.G}{len(phones)} accounts ready | Concurrent: {concurrent} | pw {fill_pw}{C.END}")
    proxy = load_proxy()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()
    for pk, pw in pasted_pw.items():
        row = all_acc.get(pk) or {"phone": normalize_phone(pk)}
        row["password"] = pw
        all_acc[pk] = row
    total_pesos = 0.0
    not_deposited = []
    used_ips = set()
    ip_lock = __import__("threading").Lock()

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        futs = [
            ex.submit(check_one, p, all_acc, proxy, cfg, 2, used_ips, ip_lock, fill_pw, json_acc)
            for p in phones
        ]
        for fut in as_completed(futs):
            phone, pesos, funded = fut.result()
            total_pesos += pesos
            if funded is False:
                not_deposited.append(phone)

    print(f"\n{C.B}Total estimated: PHP {total_pesos:.2f}{C.END}")
    _print_copyable_phones("NO DEPOSIT FOUND - copy for deposit", not_deposited)

def _run_option3_mutual_invite(invite_ready, cfg, used_ips, ip_lock):
    print(f"\n{C.G}=== Phase 4: Mutual invite (1 help / 1 invite each) ==={C.END}")
    act_id = cfg.get("activity_id", LIVE_ACTIVITY_ID)
    if len(invite_ready) < 2:
        print(f"  {C.Y}No accounts ready for invite{C.END}")
        return
    act_id = refresh_activity_id(
        invite_ready[0]["session"], invite_ready[0]["token"],
        invite_ready[0].get("suid") or "", invite_ready[0]["device_id"], cfg,
    ) or act_id
    print(f"{C.Y}Using activity_id: {act_id}{C.END}")
    n = len(invite_ready)
    pairs = []
    for i in range(0, n - 1, 2):
        pairs.append((invite_ready[i], invite_ready[i + 1]))
    if n % 2 == 1:
        leftover = invite_ready[-1]
        print(f"  {C.Y}{leftover['phone']} sit this invite (odd){C.END}")
    print(f"{C.Y}{len(pairs)} pair(s){C.END}")
    failed_pairs = _invite_pair_waves(pairs, act_id, used_ips, ip_lock, cfg, err_tag="Mutual invite error")
    if failed_pairs:
        print(f"  {C.Y}Retry {len(failed_pairs)} pair(s){C.END}")
        time.sleep(0.2)
        for a, b in failed_pairs:
            print(f"  retry-claim {a['phone']} <-> {b['phone']}", flush=True)
            if a.get("claimed_chest") and b.get("claimed_chest"):
                drop_invite_left(a["phone"], b["phone"])
                continue
            for s in (a, b):
                if s.get("got_help") and not s.get("claimed_chest"):
                    if _invite_claim_safe(s, act_id, 8):
                        _iv_ok(s)
            if a.get("claimed_chest") and b.get("claimed_chest"):
                _iv_ok(a)
                _iv_ok(b)
                drop_invite_left(a["phone"], b["phone"])
    _invite_close_gaps(invite_ready, act_id, used_ips, ip_lock, cfg)


def mutual_invite(cfg):
    print(f"""
{C.M}MUTUAL INVITE{C.END}
  1 help and 1 invite per account.
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
""")
    choice = input(f"{C.Y}Account source [2/3] (3): {C.END}").strip() or "3"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    phones = []
    if choice == "2":
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        if first_line:
            phones.append(phone_key(first_line.split("|")[0].split(":")[0]))
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(":")[0]))
    else:
        phones = [phone_key(a["phone"]) for a in load_accounts()]

    if len(phones) < 2:
        print(f"{C.R}Need 2+ accounts{C.END}")
        if phones:
            add_invite_left(phones[0])
        return

    try:
        concurrent = int(input(f"{C.Y}Concurrent (1-32): {C.END}").strip() or "4")
        concurrent = max(1, min(32, concurrent))
    except Exception:
        concurrent = 4

    print(f"{C.G}{len(phones)} accounts ready | Concurrent: {concurrent}{C.END}")
    proxies = load_proxies()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    used_ips = set()
    ip_lock = __import__("threading").Lock()

    def login_one(phone):
        acc = all_acc.get(phone) or all_acc.get(phone_key(phone)) or all_acc.get(normalize_phone(phone))
        if not acc:
            print(f"  {C.R}No account data for {phone}{C.END}")
            print(f"  Available keys: {list(all_acc.keys())[:10]}")
            return None
        session, use_proxy, ip = open_unique_session(
            acc["phone"], load_proxy(), used_ips, ip_lock, quiet=True,
        )
        sess = load_session(acc["phone"])
        existing_token = acc.get("token") or (sess.get("token") if sess else None)
        existing_suid = (sess.get("suid") if sess else "") or ""
        token, suid, uid = login_with_security_check(
            session, acc["phone"], acc["password"], acc["device_id"], cfg,
            existing_token=existing_token, existing_suid=existing_suid
        )
        if not token:
            print(f"  {C.R}Login failed {phone}{C.END}")
            return None
        print(f"  {C.G}Logged in {phone} IP={ip}{C.END}")
        row = {
            "session": session, "token": token, "suid": suid,
            "device_id": acc["device_id"], "phone": phone,
            "ip": ip, "proxy": use_proxy,
            "password": acc.get("password") or "",
        }
        stamp_invite_flags(row)
        return row

    sessions = []
    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        futs = [ex.submit(login_one, p) for p in phones]
        for fut in as_completed(futs):
            res = fut.result()
            if res:
                sessions.append(res)

    if len(sessions) < 2:
        print(f"{C.R}Not enough logged-in{C.END}")
        if sessions:
            add_invite_left(sessions[0]["phone"])
        return

    _run_option3_mutual_invite(sessions, cfg, used_ips, ip_lock)
    print(f"{C.G}Mutual invite + claim done{C.END}")


def do_mutual_invite_pair(a, b, act_id, used_ips=None, ip_lock=None, cfg=None):
    """Run mutual invite between two accounts. Join/share/help both sides together."""
    label_a = a["phone"]
    label_b = b["phone"]
    live_box = [str(act_id or "")]
    ended = []

    def _join(s):
        try:
            live, code, msg = treasure_join(s, live_box[0], cfg)
        except Exception as e:
            print(f"    {C.Y}{s.get('phone')} join: {e}{C.END}", flush=True)
            return
        if code == 10001:
            ended.append(s)
            return
        if live:
            live_box[0] = str(live)

    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(_join, (a, b)))
    if ended:
        print(f"    {C.R}Activity ended. Update activity_id.{C.END}")
        return False
    act_id = live_box[0]
    shares = {}

    def _sh(s):
        try:
            tok = _share_token(s, act_id, used_ips, ip_lock)
        except Exception as e:
            print(f"    {C.Y}{s.get('phone')} share: {e}{C.END}", flush=True)
            return
        if tok:
            shares[s["phone"]] = tok

    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(_sh, (a, b)))
    res = [None, None]

    def _ha():
        try:
            res[0] = invite_one_way(b, a, shares.get(label_a), act_id, used_ips, ip_lock)
        except Exception as e:
            print(f"    {C.Y}{label_b}->{label_a}: {e}{C.END}", flush=True)
            res[0] = False

    def _hb():
        try:
            res[1] = invite_one_way(a, b, shares.get(label_b), act_id, used_ips, ip_lock)
        except Exception as e:
            print(f"    {C.Y}{label_a}->{label_b}: {e}{C.END}", flush=True)
            res[1] = False

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_ha), ex.submit(_hb)]
        for fut in futs:
            try:
                fut.result()
            except Exception:
                pass
    res_a, res_b = res[0], res[1]
    claim_targets = [s for s in (a, b) if s.get("got_help") and not s.get("claimed_chest")]
    if claim_targets:
        with ThreadPoolExecutor(max_workers=len(claim_targets)) as claim_ex:
            claim_results = list(claim_ex.map(lambda s: _invite_claim_safe(s, act_id, 8), claim_targets))
        for s, claimed in zip(claim_targets, claim_results):
            if claimed:
                _iv_ok(s)
    a_ok = bool(a.get("claimed_chest"))
    b_ok = bool(b.get("claimed_chest"))
    if a_ok:
        _iv_ok(a)
    if b_ok:
        _iv_ok(b)
    if a_ok and b_ok:
        drop_invite_left(label_a, label_b)
        return True
    if res_a == "limited" and res_b == "limited":
        for account, claimed in ((a, a_ok), (b, b_ok)):
            if not claimed:
                detail = str(account.get("help_error") or "daily limit")
                _iv_fail(account, detail)
        return "limited"
    return False


def do_invite_triangle(a, b, c, act_id, used_ips=None, ip_lock=None, cfg=None):
    """A<-B, B<-C, C<-A. Join all, share all, then help. OK only if chest claimed."""
    live_box = [str(act_id or "")]
    ended = []

    def _join(s):
        try:
            live, code, msg = treasure_join(s, live_box[0], cfg)
        except Exception as e:
            print(f"    {C.Y}{s.get('phone')} join: {e}{C.END}", flush=True)
            return
        if code == 10001:
            ended.append(s)
            return
        if live:
            live_box[0] = str(live)

    try:
        with ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(_join, (a, b, c)))
        if ended:
            print(f"    {C.R}Activity ended. Update activity_id.{C.END}")
            return False
        act_id = live_box[0]
        shares = {}

        def _sh(s):
            try:
                tok = _share_token(s, act_id, used_ips, ip_lock)
            except Exception as e:
                print(f"    {C.Y}{s.get('phone')} share: {e}{C.END}", flush=True)
                return
            if tok:
                shares[s["phone"]] = tok

        with ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(_sh, (a, b, c)))
        legs = ((b, a), (c, b), (a, c))

        def _leg(helper, host):
            try:
                return invite_one_way(
                    helper, host, shares.get(host["phone"]), act_id, used_ips, ip_lock,
                )
            except Exception as e:
                print(f"    {C.Y}{helper.get('phone')}->{host.get('phone')}: {e}{C.END}", flush=True)
                return False

        with ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(lambda p: _leg(*p), legs))
        for s in (a, b, c):
            if s.get("got_help") and not s.get("claimed_chest"):
                _invite_claim_safe(s, act_id, 8)
        ok = True
        for s in (a, b, c):
            if s.get("claimed_chest"):
                _iv_ok(s)
            else:
                _iv_fail(s, "no chest")
                ok = False
        if ok:
            drop_invite_left(a["phone"], b["phone"], c["phone"])
        return ok
    except Exception as e:
        print(f"  {C.R}triangle error: {e}{C.END}")
        return False


def run_baccarat_with_sessions(sessions, cfg, max_bal=3000, max_diff=9999, workers=4):
    """
    2v2 all-in style. Split accounts into Player/Banker, bet all on same round.
    Sticky IP throughout. No rotation.
    """
    if len(sessions) < 2:
        print(f"  {C.Y}Not enough sessions{C.END}")
        return

    print(f"\n{C.M}=== 2v2 ALL-IN ({len(sessions)} accounts) ==={C.END}")

    # Refresh balances
    for s in sessions:
        bal_txt = get_balance(s["session"], s["token"], s["suid"], s["device_id"], phone=s["phone"])
        s["balance"] = parse_balance_pesos(bal_txt) if bal_txt else 0.0
        print(f"  {s['phone']}: {s['balance']:.2f} IP={s.get('ip')}")

    active = [s for s in sessions if s["balance"] >= 10]
    if len(active) < 2:
        print(f"  {C.Y}Not enough with balance{C.END}")
        return

    # Split into Player (Blue) and Banker (Red)
    mid = len(active) // 2
    players = active[:mid]
    bankers = active[mid:]
    print(f"  Player: {[p['phone'] for p in players]}")
    print(f"  Banker: {[b['phone'] for b in bankers]}")

    game_id = str(cfg.get("third_game_id", "404"))

    # Connect all WS
    print(f"  Connecting WS...")
    metas = {}
    for acc in active:
        meta = get_jsession_http(acc["session"], acc["token"], acc["suid"], acc["device_id"], game_id)
        if meta:
            meta["proxy"] = acc.get("proxy")
            metas[acc["phone"]] = meta
            acc["jsession"] = meta["jsession"]
            print(f"  {acc['phone']} WS connected")
        else:
            print(f"  {C.R}{acc['phone']} WS failed{C.END}")

    if len(metas) < 2:
        print(f"  {C.R}Not enough WS connections{C.END}")
        return

    # Get game ID from first connected
    first_meta = list(metas.values())[0]
    ws, uid = _prep_ws_uid(first_meta, "probe")
    if not ws:
        print(f"  {C.R}Probe WS failed{C.END}")
        return
    state = {"g": None, "t": None}
    stop = __import__("threading").Event()
    th = __import__("threading").Thread(target=_track_window, args=(ws, state, "g", "t", stop), daemon=True)
    th.start()
    deadline = time.time() + 15
    while time.time() < deadline and not state["g"]:
        time.sleep(0.05)
    stop.set()
    th.join(1)
    try:
        ws.close()
    except Exception:
        pass
    g_id = state["g"]
    if not g_id:
        print(f"  {C.R}No game ID{C.END}")
        return
    print(f"  Round {g_id}")

    # Bet all simultaneously
    bet_amt = min(int(s["balance"]) for s in active if s["phone"] in metas)
    print(f"  Betting {bet_amt} all-in...")

    def do_bet(acc, side):
        meta = metas.get(acc["phone"])
        if not meta:
            return False
        ws2, uid2 = _prep_ws_uid(meta, acc["phone"])
        if not ws2:
            return False
        bc = "0" if side == "player" else "1"
        try:
            ws2.send(_build_bet_xml(meta["table_id"], g_id, uid2, bet_amt, bc))
        except Exception as e:
            print(f"  {acc['phone']} send fail: {e}")
            return False
        ok = _confirm_lock(ws2, meta["table_id"], g_id, uid2, bet_amt, bc, acc["phone"], timeout=10)
        try:
            ws2.close()
        except Exception:
            pass
        return ok

    results = {}
    with ThreadPoolExecutor(max_workers=len(active)) as ex:
        futs = {}
        for acc in players:
            if acc["phone"] in metas:
                futs[ex.submit(do_bet, acc, "player")] = acc["phone"]
        for acc in bankers:
            if acc["phone"] in metas:
                futs[ex.submit(do_bet, acc, "banker")] = acc["phone"]
        for fut in as_completed(futs):
            phone = futs[fut]
            try:
                results[phone] = fut.result()
            except Exception:
                results[phone] = False

    confirmed = sum(1 for v in results.values() if v)
    print(f"  Confirmed: {confirmed}/{len(results)}")

    # Wait for settlement
    print(f"  Waiting for result...")
    time.sleep(15)
    for acc in active:
        if acc["phone"] in metas:
            bal = get_pp_wallet_balance(acc.get("jsession"), acc.get("proxy"))
            if bal is not None:
                acc["balance"] = bal
            print(f"  {acc['phone']}: {acc['balance']:.2f}")

    print(f"{C.G}2v2 done{C.END}")



def _json_acc_row(json_acc, phone):
    k = phone_key(phone)
    z = phone_no_zero(phone)
    n = normalize_phone(phone)
    for key in (k, z, n, phone, "0" + z if z and not str(z).startswith("0") else ""):
        if key and json_acc.get(key):
            row = json_acc.get(key)
            if isinstance(row, dict):
                return row
    return {}


def run_deposit_mode(cfg):
    print(f"""
{C.M}DEPOSIT {OPTION3_DEPOSIT_AMOUNT} + CLAIM 50 + INVITE{C.END}
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt

  Flow:
  1) Deposit QR (PayMongo / manual)
  2) Wait until deposit credits
  3) Claim bonus 50
  4) Mutual invite — 1 help and 1 invite per account
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    to_deposit = []

    if choice == "2":
        print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
        lines = []
        if first_line:
            lines.append(first_line)
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
        for line in lines:
            if "|" in line:
                p, pw = line.split("|", 1)
                to_deposit.append((normalize_phone(p.strip()), pw.strip()))
            elif ":" in line:
                p, pw = line.split(":", 1)
                to_deposit.append((normalize_phone(p.strip()), pw.strip()))
            else:
                to_deposit.append((normalize_phone(line), ""))
    else:
        if not os.path.exists(DEPOT_FILE):
            print(f"{C.R}depo.txt missing{C.END}")
            return
        with open(DEPOT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|")
                if len(parts) >= 2:
                    to_deposit.append((normalize_phone(parts[0]), parts[1].strip()))
                elif ":" in line:
                    p, pw = line.split(":", 1)
                    to_deposit.append((normalize_phone(p.strip()), pw.strip()))
                elif looks_like_phone(line):
                    to_deposit.append((normalize_phone(line), ""))

    if not to_deposit:
        print(f"{C.R}No accounts{C.END}")
        return
    missing_pw = sum(1 for _, pw in to_deposit if not pw)
    fill_pass = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    to_deposit = [(p, pw if pw else fill_pass) for p, pw in to_deposit]

    print(f"{C.G}{len(to_deposit)} accounts ready{C.END}")
    try:
        default_w = min(16, len(to_deposit))
        workers = int(input(f"{C.C}Concurrent (1-32) [{default_w}]: {C.END}").strip() or str(default_w))
        workers = max(1, min(32, len(to_deposit), workers))
    except Exception:
        workers = 1

    try:
        poll_secs = int(input(f"{C.C}Poll interval seconds (10): {C.END}").strip() or "10")
        poll_secs = max(2, min(60, poll_secs))
    except Exception:
        poll_secs = 10

    proxy = load_proxy()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    amount = cfg.get("deposit_amount", OPTION3_DEPOSIT_AMOUNT)
    auto_ans = input(f"{C.C}Auto pay via PayMongo? [Y/n]: {C.END}").strip().lower()
    auto_pay = auto_ans not in ("n", "no")
    invite_ans = input(f"{C.C}Run mutual invite (1 help / 1 invite per account)? [Y/n]: {C.END}").strip().lower()
    do_invite = invite_ans not in ("n", "no")
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    pending = []
    pending_lock = __import__("threading").Lock()

    def one(item):
        phone, password = item
        acc = all_acc.get(phone_key(phone))
        device_id = (acc.get("device_id") if acc else None) or generate_device_id()
        rec = {
            "phone": phone,
            "session": None,
            "token": "",
            "suid": "",
            "device_id": device_id,
            "proxy": None,
            "ip": "",
            "password": password or (acc.get("password") if acc else "") or "",
            "start_bal": None,
            "deposit_amount": float(amount),
            "deposit_seen": False,
            "claimed": False,
            "dep_ok": False,
        }
        with pending_lock:
            pending.append(rec)
        session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock, quiet=True)
        rec["session"] = session
        rec["proxy"] = use_proxy
        rec["ip"] = ip
        token = None
        suid = ""
        if acc and acc.get("token"):
            token = acc["token"]
            rec["device_id"] = acc.get("device_id", device_id)
            sess = load_session(phone)
            if sess:
                suid = sess.get("suid", "")
        else:
            pw = rec["password"]
            if not pw:
                print(f"  {C.R}{phone}  FAIL  no password{C.END}", flush=True)
                return
            token, suid, uid = login_with_security_check(
                session, phone, pw, rec["device_id"], cfg, quiet=True,
            )
        rec["token"] = token or ""
        rec["suid"] = suid or ""
        if not token:
            print(f"  {C.Y}{phone}  FAIL  login{C.END}", flush=True)
            return
        _flow_ok(phone, "login")
        bal_txt = get_balance(session, token, suid, rec["device_id"], phone=phone)
        rec["start_bal"] = parse_balance_pesos(bal_txt) if bal_txt else None
        if rec["start_bal"] is None:
            print(f"  {C.Y}{phone}  FAIL  balance unread{C.END}", flush=True)
        if _deposit_already_in(rec, amount):
            rec["dep_ok"] = True
            return
        if rec.get("_hold_qr"):
            rec["dep_ok"] = True
            return
        dep = deposit_qr_rotate(rec, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock, cfg=cfg)
        rec["dep_ok"] = bool(dep)
        if not dep:
            print(f"  {C.Y}{phone}  FAIL  QR/PayMongo{C.END}", flush=True)
            return
        _flow_ok(phone, "pay")

    print(f"\n{C.Y}=== Phase 1: Generate QRs ==={C.END}")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, to_deposit))

    if not pending:
        print(f"{C.R}No accounts.{C.END}")
        return

    qr_wait_hint = "New QR after 5 pending polls." if auto_pay else "One QR per account; no regeneration."
    print(f"{C.Y}Scan the first QR. {qr_wait_hint} Invite after all credited.{C.END}\n")
    credited = ensure_all_deposits(
        pending, amount, poll_secs, workers, used_ips, ip_lock, cfg,
        auto_pay=auto_pay, tag="depo", wait_timeout=15,
    )
    _print_copyable_phones(
        "NOT DEPOSITED - copy for re-deposit",
        [a["phone"] for a in pending if not a.get("deposit_seen")],
    )
    unpaid = [a for a in pending if not a.get("deposit_seen") and not a.get("quota_skip")]
    if unpaid:
        print(f"  {C.R}Invite not started. Unpaid still: {', '.join(a['phone'] for a in unpaid)}{C.END}")
        return
    claim_bonus50_all(credited, poll_secs, workers)

    invite_ready = list(credited)
    have = {phone_key(a["phone"]) for a in invite_ready}

    act_id = cfg.get("activity_id", LIVE_ACTIVITY_ID)
    if do_invite:
        _run_option3_mutual_invite(invite_ready, cfg, used_ips, ip_lock)
    else:
        print(f"\n{C.Y}Skip mutual invite (user chose no).{C.END}")

    done = sum(1 for a in pending if a.get("claimed"))
    print(f"\n{C.G}=== DEPOSIT + BONUS 50 + INVITE DONE === {done}/{len(pending)}{C.END}")
    for a in pending:
        status = f"{C.G}OK{C.END}" if a.get("claimed") else f"{C.R}pending{C.END}"
        help_s = "helped" if a.get("helped") else "no-help"
        inv_s = "invited" if a.get("claimed_chest") else "no-invite"
        print(f"  {a['phone']}: {status} {help_s}/{inv_s} (IP={a.get('ip')})")




def run_redeposit_mode(cfg):
    print(f"""
{C.M}RE-DEPOSIT ONLY{C.END}
  New deposit even with older deposit history. Auto claim after credit. No invite.
  Manual mode: one QR per account, no regeneration.
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    lines = []
    if choice == "2":
        print(f"{C.C}Paste accounts. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
    else:
        if not os.path.exists(DEPOT_FILE):
            print(f"{C.R}depo.txt missing{C.END}")
            return []
        with open(DEPOT_FILE, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    pairs = _parse_account_lines(lines)
    if not pairs:
        print(f"{C.R}No accounts{C.END}")
        return []
    missing_pw = sum(1 for _, password in pairs if not (password or "").strip())
    fill = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    pairs = [(phone, password or fill) for phone, password in pairs]
    try:
        amount = int(input(f"{C.C}Deposit amount (110): {C.END}").strip() or "110")
        if amount < 1:
            raise ValueError("amount")
        default_w = min(16, len(pairs))
        workers = int(input(f"{C.C}Concurrent (1-32) [{default_w}]: {C.END}").strip() or str(default_w))
        workers = max(1, min(32, len(pairs), workers))
        poll_secs = int(input(f"{C.C}Poll interval seconds (10): {C.END}").strip() or "10")
        poll_secs = max(2, min(60, poll_secs))
    except Exception:
        print(f"{C.R}Bad number{C.END}")
        return []
    auto_ans = input(f"{C.C}Auto pay via PayMongo? [Y/n]: {C.END}").strip().lower()
    auto_pay = auto_ans not in ("n", "no")
    cfg = cfg or load_config()
    used_ips = set()
    ip_lock = threading.Lock()
    print(f"  {C.G}{len(pairs)} accounts | redeposit {amount} | workers {workers} | auto_pay={auto_pay}{C.END}")
    print(f"\n{C.M}=== 1) Login ==={C.END}")
    accounts = ap_login_accounts(pairs, workers, used_ips, ip_lock, cfg)
    ready = [acc for acc in accounts if acc.get("token") and acc.get("session")]
    if not ready:
        print(f"{C.R}No logged-in accounts{C.END}")
        return []

    for acc in ready:
        _tarya_reset_flags(acc)
        _qr_chrome_close(acc)
        acc.pop("_manual_qr_created", None)
        acc.pop("_manual_qr_order", None)
        acc.pop("_qr_path", None)
        acc["deposit_amount"] = float(amount)
        pesos = _read_acc_bal(acc)
        if pesos is None:
            acc["dep_ok"] = False
            print(f"  {C.R}{acc['phone']} balance unread; deposit skipped{C.END}")
            continue
        acc["start_bal"] = float(pesos)
        acc["pt_balance"] = float(pesos)

    def one_dep(acc):
        if acc.get("start_bal") is None:
            return
        dep = deposit_qr_rotate(
            acc, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock,
            cfg=cfg, force=True,
        )
        acc["dep_ok"] = bool(dep)
        if dep:
            _flow_ok(acc["phone"], "pay")
        else:
            print(f"  {C.Y}{acc['phone']} redeposit QR/PayMongo failed{C.END}", flush=True)

    print(f"\n{C.M}=== 2) New deposit {amount} ==={C.END}")
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(ready)))) as ex:
        list(ex.map(one_dep, ready))
    waiting = [acc for acc in ready if acc.get("dep_ok") and not acc.get("deposit_seen") and not acc.get("quota_skip")]
    if waiting:
        print(f"\n{C.M}=== 3) Wait new deposit credit ==={C.END}")
        try:
            wait_all_deposits(
                waiting, amount, poll_secs, workers, used_ips, ip_lock, tag="redepo",
                cfg=cfg, auto_pay=auto_pay,
            )
        except KeyboardInterrupt:
            print(f"\n{C.Y}Re-deposit wait stopped.{C.END}")
    credited = [acc for acc in ready if acc.get("deposit_seen")]
    if credited:
        print(f"\n{C.M}=== 4) Auto claim bonus ==={C.END}")
        claim_bonus50_all(credited, poll_secs, workers)
    unpaid = [acc for acc in ready if not acc.get("deposit_seen") and not acc.get("quota_skip")]
    claimed = sum(1 for acc in credited if acc.get("claimed"))
    print(f"\n{C.G}=== RE-DEPOSIT + AUTO CLAIM DONE === {len(credited)}/{len(ready)} credited | {claimed} claimed{C.END}")
    for acc in ready:
        print(
            f"  {acc['phone']}: {'IN' if acc.get('deposit_seen') else 'pending'} "
            f"amount={amount} bonus={'claimed' if acc.get('claimed') else 'no'}"
        )
    if unpaid:
        print(f"  {C.Y}Still unpaid: {', '.join(acc['phone'] for acc in unpaid)}{C.END}")
    return credited


DEPOSIT10_AMOUNT = 10


def run_deposit10_mode(cfg):
    """Menu [38]: deposit 10, claim register 20 + first-deposit cashback. No invite."""
    print(f"""
{C.M}DEPOSIT 10 + CLAIM BONUS{C.END}
  Deposit 10 only. No mutual invite.
  Claim register 20, then first-deposit cashback (listed 10 / 20 / 50).
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    lines = []
    if choice == "2":
        print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
        if first_line:
            lines.append(first_line)
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
    else:
        if not os.path.exists(DEPOT_FILE):
            print(f"{C.R}depo.txt missing{C.END}")
            return
        with open(DEPOT_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
    pairs = _parse_account_lines(lines)
    if not pairs:
        print(f"{C.R}No accounts{C.END}")
        return
    missing_pw = sum(1 for _, pw in pairs if not (pw or "").strip())
    fill = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    pairs = [(p, pw or fill) for p, pw in pairs]
    try:
        default_w = min(16, len(pairs))
        workers = int(input(f"{C.C}Concurrent (1-32) [{default_w}]: {C.END}").strip() or str(default_w))
        workers = max(1, min(32, len(pairs), workers))
    except Exception:
        workers = 1
    auto_ans = input(f"{C.C}Auto pay via PayMongo? [y/N]: {C.END}").strip().lower()
    auto_pay = auto_ans in ("y", "yes")
    amount = DEPOSIT10_AMOUNT
    print(f"{C.G}{len(pairs)} accounts | deposit {amount} | no invite | auto_pay={auto_pay}{C.END}")
    cfg = cfg or load_config()
    used_ips = set()
    ip_lock = threading.Lock()
    print(f"\n{C.M}=== 1) Login ==={C.END}")
    accounts = ap_login_accounts(pairs, workers, used_ips, ip_lock, cfg)
    ready = [a for a in accounts if a.get("token") and a.get("session")]
    print(f"{C.G}Ready {len(ready)}/{len(pairs)}{C.END}")
    if not ready:
        return
    print(f"\n{C.M}=== 2) Claim register 20 ==={C.END}")
    claim_register20_all(ready, workers)
    for acc in ready:
        _tarya_reset_flags(acc)
        pesos = _bonus_wallet(acc)
        if pesos is not None:
            acc["start_bal"] = float(pesos)
            acc["pt_balance"] = float(pesos)
        elif acc.get("pt_balance") is not None:
            acc["start_bal"] = float(acc.get("pt_balance") or 0)

    def one_dep(acc):
        phone = acc.get("phone")
        dep = deposit_qr_rotate(
            acc, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock,
            cfg=cfg, force=True,
        )
        acc["dep_ok"] = bool(dep)
        if not dep:
            print(f"  {C.Y}{phone}  FAIL  QR/PayMongo{C.END}", flush=True)
            return
        _flow_ok(phone, "pay")

    print(f"\n{C.M}=== 3) Deposit {amount} ==={C.END}")
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(ready)))) as ex:
        list(ex.map(one_dep, ready))
    waiting = [a for a in ready if a.get("dep_ok") and not a.get("deposit_seen") and not a.get("quota_skip")]
    if waiting:
        wait_all_deposits(
            waiting, amount, 5, workers, used_ips, ip_lock, tag="dep10",
            cfg=cfg, auto_pay=auto_pay,
        )
    credited = [a for a in ready if a.get("deposit_seen")]
    unpaid = [a for a in ready if not a.get("deposit_seen") and not a.get("quota_skip")]
    print(f"{C.G}Deposited {len(credited)}/{len(ready)}{C.END}")
    if unpaid:
        print(f"  {C.R}Unpaid still: {', '.join(a['phone'] for a in unpaid)}{C.END}")
    if credited:
        print(f"\n{C.M}=== 4) Claim first-deposit bonus ==={C.END}")
        claim_bonus50_all(credited, 5, workers)
    print(f"\n{C.G}=== DEPOSIT 10 + CLAIM DONE === {len(credited)}/{len(ready)}{C.END}")
    for a in ready:
        pesos = a.get("pt_balance")
        bal_s = ("%.2f" % float(pesos)) if pesos is not None else "?"
        dep_s = "IN" if a.get("deposit_seen") else "no-dep"
        bon_s = "claimed" if a.get("claimed") else "no-bonus"
        print(f"  {a['phone']}: {dep_s}/{bon_s} bal={bal_s} IP={a.get('ip')}")


def run_relogin(cfg):
    print(f"""
{C.M}LOGIN{C.END}
  Password only. No OTP. Balance check after login.
  {C.G}[2]{C.END} Paste accounts (phone|password)
  {C.G}[3]{C.END} Load from .txt file
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    accounts_to_login = []

    if choice == "2":
        print(f"{C.C}Paste accounts. Empty line to finish:{C.END}")
        lines = []
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
    else:
        path = input(f"{C.Y}File path (retoken.txt): {C.END}").strip() or RETOKEN_FILE
        if not os.path.exists(path):
            print(f"{C.R}File not found{C.END}")
            return
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        phone_raw, pw = line, ""
        for sep in ["|", ",", ":"]:
            if sep in line:
                phone_raw, pw = line.split(sep, 1)
                break
        phone_raw = phone_raw.strip()
        pw = pw.strip()
        if not looks_like_phone(phone_raw):
            continue
        accounts_to_login.append((normalize_phone(phone_raw), pw))

    seen = {}
    for phone, pw in accounts_to_login:
        key = phone_key(phone)
        if key not in seen:
            seen[key] = (normalize_phone(phone), pw)
    accounts_to_login = list(seen.values())

    if not accounts_to_login:
        print(f"{C.R}No accounts{C.END}")
        return

    missing_pw = sum(1 for _, pw in accounts_to_login if not pw)
    fill_pass = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    accounts_to_login = [(p, pw if pw else fill_pass) for p, pw in accounts_to_login]

    try:
        concurrent = int(input(f"{C.Y}Concurrent (1-64) (16): {C.END}").strip() or "16")
        concurrent = max(1, min(64, concurrent))
    except Exception:
        concurrent = 16

    total = len(accounts_to_login)
    print(f"{C.G}{total} accounts ready | Concurrent: {concurrent}{C.END}")
    src = cf_source_name()
    if src == "solverify":
        print(f"  {C.G}Captcha: Solverify{C.END}")
    elif src == "capsolver":
        print(f"  {C.G}Captcha: CapSolver{C.END}")
    elif farm_available():
        print(f"  {C.G}Captcha farm up {farm_base_url()}  {farm_stack_line()}{C.END}")
    else:
        print(f"  {C.Y}Farm down {farm_base_url()}. Run solver.py / run_solver.bat.{C.END}")
    proxy = load_proxy()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    count_lock = __import__("threading").Lock()
    counts = {"done": 0, "ok": 0, "fail": 0, "pesos": 0.0}
    failed = []

    def worker(item):
        phone, password = item
        acc, saved_token, saved_suid, saved_pw, device_id = resolve_saved_auth(
            phone, all_acc, json_acc,
        )
        pw = (password or saved_pw or (acc or {}).get("password") or "").strip()
        if not pw and not saved_token:
            return phone, False, "No password", 0.0
        session = None
        ip = None
        try:
            session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
            token, suid, uid = login_with_security_check(
                session, phone, pw, device_id, cfg, force_otp=False, skip_otp=True,
                existing_token=saved_token or None, existing_suid=saved_suid or None,
            )
            if not token and session is not None and getattr(session, "_login_net_fail", False):
                _release_ip(ip, used_ips)
                try:
                    session.close()
                except Exception:
                    pass
                session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
                token, suid, uid = login_with_security_check(
                    session, phone, pw, device_id, cfg, force_otp=False, skip_otp=True,
                    existing_token=saved_token or None, existing_suid=saved_suid or None,
                )
            if not token:
                return phone, False, "Failed", 0.0
            pw = used_login_password(session, pw)
            save_account(phone, pw, token, uid or "", device_id)
            bal = get_balance(session, token, suid, device_id, phone=phone, max_retry=2)
            pesos = parse_balance_pesos(bal) if bal else 0.0
            if bal:
                update_account_json(phone, balance=pesos)
                return phone, True, "OK bal=%.2f IP=%s" % (pesos, ip), pesos
            return phone, True, "OK bal=unread IP=%s" % ip, 0.0
        except Exception as e:
            return phone, False, "err %s" % e, 0.0
        finally:
            _release_ip(ip, used_ips)
            try:
                if session is not None:
                    session.close()
            except Exception:
                pass

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        futures = [ex.submit(worker, item) for item in accounts_to_login]
        for fut in as_completed(futures):
            phone, ok, msg, pesos = fut.result()
            with count_lock:
                counts["done"] += 1
                if ok:
                    counts["ok"] += 1
                    counts["pesos"] += pesos
                else:
                    counts["fail"] += 1
                    failed.append(phone)
                n = counts["done"]
            color = C.G if ok else C.R
            print(f"  {color}[{n}/{total}] {phone} -> {msg}{C.END}", flush=True)

    print(f"\n{C.M}RELOGIN DONE{C.END}")
    print(f"  ok={counts['ok']}  fail={counts['fail']}  total={total}  balance=PHP {counts['pesos']:.2f}")
    if failed:
        fail_path = "relogin_fail.txt"
        with open(fail_path, "w", encoding="utf-8") as f:
            for p in failed:
                f.write(p + "\n")
        print(f"  {C.R}Failed {len(failed)} -> {fail_path}{C.END}")

WINNER_FILE = "winner.txt"

def parse_balance_pesos(bal_str):
    if not bal_str:
        return 0.0
    try:
        return float(str(bal_str).split()[0])
    except Exception:
        return 0.0

def save_winner(phone, balance):
    line = f"{phone}|{balance:.2f}|{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    with open(WINNER_FILE, "a", encoding="utf-8") as f:
        f.write(line)
    print(f"  {C.G}Saved to winner.txt: {phone} = {balance:.2f}{C.END}")

def read_has_balance():
    out = {}
    if not os.path.exists(HAS_BALANCE_FILE):
        return out
    try:
        with open(HAS_BALANCE_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|")
                if len(parts) < 2:
                    continue
                try:
                    out[phone_key(parts[0])] = float(parts[1])
                except Exception:
                    continue
    except Exception:
        pass
    return out

def write_has_balance(overlay, min_bal=10.0, replace=False):
    """Highest-first phone|balance. overlay updates (or replaces) has_balance.txt. Drops empty."""
    data = {} if replace else read_has_balance()
    for p, b in (overlay or {}).items():
        try:
            data[phone_key(p)] = float(b)
        except Exception:
            continue
    rows = [(p, b) for p, b in data.items() if b >= min_bal]
    rows.sort(key=lambda x: -x[1])
    with open(HAS_BALANCE_FILE, "w", encoding="utf-8") as f:
        for p, b in rows:
            f.write("%s|%.2f\n" % (p, b))
    return rows

def run_baccarat_crossbet(cfg):
    print(f"""
{C.M}BACCARAT CROSS-BET (game 404, HTTP session){C.END}
  {C.G}[2]{C.END} Paste phones (2 accounts)
  {C.G}[3]{C.END} Load from accounts.txt (first 2)
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    phones = []

    if choice == "2":
        print(f"{C.C}Paste 2 phones (A then B). Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(":")[0]))
    else:
        phones = [phone_key(a["phone"]) for a in load_accounts()[:2]]

    if len(phones) < 2:
        print(f"{C.R}Need 2 accounts{C.END}")
        return

    print(f"{C.G}Accounts: {phones[0]} (Blue) vs {phones[1]} (Red){C.END}")
    proxy = load_proxy()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    sessions = []
    used_ips = set()
    ip_lock = __import__("threading").Lock()

    for phone in phones[:2]:
        acc = all_acc.get(phone_key(phone))
        if not acc:
            print(f"  {C.R}No account data for {phone}{C.END}")
            continue
        session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
        sess = load_session(phone)
        existing_token = acc.get("token") or (sess.get("token") if sess else None)
        existing_suid = (sess.get("suid") if sess else "") or ""
        token, suid, uid = login_with_security_check(
            session, phone, acc["password"], acc["device_id"], cfg,
            existing_token=existing_token, existing_suid=existing_suid,
        )
        if token:
            sessions.append({
                "session": session,
                "token": token,
                "suid": suid,
                "device_id": acc["device_id"],
                "phone": phone,
                "password": acc["password"],
                "proxy": use_proxy,
                "ip": ip,
            })
            print(f"  {C.G}Logged in {phone} IP={ip}{C.END}")
        else:
            print(f"  {C.R}Login failed {phone}{C.END}")

    if len(sessions) < 2:
        print(f"{C.R}Not enough logged-in{C.END}")
        return

    a, b = sessions[0], sessions[1]
    bal_a = get_balance(a["session"], a["token"], a["suid"], a["device_id"], phone=a["phone"])
    bal_b = get_balance(b["session"], b["token"], b["suid"], b["device_id"], phone=b["phone"])
    print(f"  Balance A: {bal_a}")
    print(f"  Balance B: {bal_b}")

    try:
        amt_a = int(float(str(bal_a).split()[0])) if bal_a else 10
        amt_b = int(float(str(bal_b).split()[0])) if bal_b else 10
    except Exception:
        amt_a = amt_b = 10
    amt_a = max(10, amt_a)
    amt_b = max(10, amt_b)

    game_id = str(cfg.get("third_game_id", "404"))
    print(f"{C.Y}Ready: {a['phone']}={amt_a} Blue, {b['phone']}={amt_b} Red | game {game_id}{C.END}")

    # Fresh sticky IP right before game connect
    rotate_account_ip(a, tag="xb")
    rotate_account_ip(b, tag="xb")
    meta_a = get_jsession_http(a["session"], a["token"], a["suid"], a["device_id"], game_id)
    meta_b = get_jsession_http(b["session"], b["token"], b["suid"], b["device_id"], game_id)
    if meta_a:
        meta_a["proxy"] = a.get("proxy")
    if meta_b:
        meta_b["proxy"] = b.get("proxy")

    bet_jobs = []
    if meta_a:
        bet_jobs.append((meta_a, amt_a, "0", a["phone"]))
    else:
        print(f"  {C.R}No session for A{C.END}")
    if meta_b:
        bet_jobs.append((meta_b, amt_b, "1", b["phone"]))
    else:
        print(f"  {C.R}No session for B{C.END}")
    if len(bet_jobs) > 1:
        with ThreadPoolExecutor(max_workers=len(bet_jobs)) as ex:
            list(ex.map(lambda job: place_baccarat_bet(job[0], job[1], job[2], job[3]), bet_jobs))
    elif bet_jobs:
        place_baccarat_bet(bet_jobs[0][0], bet_jobs[0][1], bet_jobs[0][2], bet_jobs[0][3])

    result = None
    if not (meta_a and meta_a.get("settled")) and not (meta_b and meta_b.get("settled")):
        if meta_a:
            result = wait_for_result(meta_a)
        elif meta_b:
            result = wait_for_result(meta_b)

    if result:
        color = C.G if result == "player" else C.R if result == "banker" else C.Y
        side = "Blue" if result == "player" else "Red" if result == "banker" else "Tie"
        print(f"  {color}Winner: {side} ({result}){C.END}")
    else:
        print(f"  {C.Y}No result received{C.END}")

    print(f"  {C.C}Checking balances...{C.END}")
    bal_a2 = get_balance(a["session"], a["token"], a["suid"], a["device_id"], phone=a["phone"])
    bal_b2 = get_balance(b["session"], b["token"], b["suid"], b["device_id"], phone=b["phone"])
    print(f"  {C.G}Balance A: {bal_a2}{C.END}")
    print(f"  {C.G}Balance B: {bal_b2}{C.END}")

def login_one_account(phone, all_acc, proxy, cfg, max_bal, used_ips=None, ip_lock=None):
    acc = all_acc.get(phone_key(phone))
    if not acc:
        print(f"  {C.R}{phone} not in accounts.txt{C.END}")
        return None
    session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
    sess = load_session(phone)
    existing_token = acc.get("token") or (sess.get("token") if sess else None)
    existing_suid = (sess.get("suid") if sess else "") or ""
    password = acc.get("password") or ""
    device_id = acc.get("device_id") or generate_device_id()
    token = suid = None
    for _try in range(2):
        if _try:
            session = make_session(use_proxy)
        token, suid, uid = login_with_security_check(
            session, phone, password, device_id, cfg,
            existing_token=existing_token, existing_suid=existing_suid,
            skip_otp=True,
        )
        if token:
            break
        existing_token = None
        time.sleep(1)
    if not token:
        print(f"  {C.R}{phone} login failed{C.END}")
        return None
    bal = get_balance(session, token, suid, device_id, phone=phone)
    pesos = parse_balance_pesos(bal)
    print(f"  {phone}: {pesos:.2f} IP={ip}")
    return {
        "session": session,
        "token": token,
        "suid": suid,
        "device_id": device_id,
        "phone": phone,
        "password": password,
        "balance": pesos,
        "proxy": use_proxy,
        "ip": ip,
    }


def resolve_saved_auth(phone, all_acc, json_acc=None):
    """Pull token/suid/password/did from txt, json, or sessions. Phone 0-prefix safe."""
    pk = phone_key(phone)
    acc = None
    if all_acc:
        acc = all_acc.get(pk) or all_acc.get(normalize_phone(phone))
        if not acc:
            for k, v in all_acc.items():
                if phone_key(k) == pk:
                    acc = v
                    break
    row = {}
    if json_acc is None:
        json_acc = load_accounts_json()
    if json_acc:
        row = json_acc.get(pk) or json_acc.get(phone_no_zero(phone)) or {}
    sess = load_session(phone)
    token = ""
    for src in (acc, row, sess):
        if src and src.get("token"):
            token = src.get("token")
            break
    suid = ""
    if sess and sess.get("suid"):
        suid = sess.get("suid") or ""
    elif row.get("suid"):
        suid = row.get("suid") or ""
    password = (acc or {}).get("password") or row.get("password") or ""
    device_id = (
        (acc or {}).get("device_id")
        or row.get("did")
        or (sess or {}).get("device_id")
        or generate_device_id()
    )
    return acc, token, suid, password, device_id


def scan_merge_account(phone, all_acc, proxy, cfg, json_acc=None, max_attempts=4, balance_timeout=15, balance_retries=2, relogin_limit=4):
    """Same as refresh_one_account: backhall then password relogin. Keep session for merge."""
    acc, token, suid, password, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    if not token and (not password or int(relogin_limit) <= 0):
        print(f"  {C.Y}{phone} no saved token, skip{C.END}")
        return None
    last = "unread"
    live_sess = (acc or {}).get("session")
    live_proxy = (acc or {}).get("proxy")
    live_ip = (acc or {}).get("ip") or ""
    for attempt in range(1, max(1, int(max_attempts)) + 1):
        if attempt == 1 and live_sess:
            session, use_proxy, ip = live_sess, live_proxy, live_ip
        elif attempt == 1:
            session, use_proxy, ip = open_pt_session(phone, quiet=True)
        else:
            session, use_proxy, ip = open_rotate_session(phone, proxy, n=attempt)
        pesos = None
        kind = "fail"
        detail = "no token"
        if token:
            pesos, kind, detail = _balance_via_token(
                session, token, suid, device_id,
                timeout=balance_timeout, max_retry=balance_retries,
            )
        if pesos is None and password and attempt <= max(0, int(relogin_limit)):
            session, token, suid = _relogin_account(session, phone, password, device_id, cfg)
            if token:
                pesos, kind, detail = _balance_via_token(
                    session, token, suid, device_id,
                    timeout=balance_timeout, max_retry=balance_retries,
                )
        if pesos is not None:
            try:
                update_account_json(phone, token=token, balance=pesos, did=device_id, suid=suid)
            except Exception:
                pass
            print(f"  {phone}: {pesos:.2f}")
            return {
                "session": session,
                "token": token,
                "suid": suid,
                "device_id": device_id,
                "phone": phone,
                "password": password,
                "balance": pesos,
                "proxy": use_proxy,
                "ip": ip,
            }
        last = detail or kind
        if kind == "dead" and (not password or int(relogin_limit) <= 0):
            print(f"  {C.R}{phone} token dead {last}{C.END}")
            add_to_retoken(phone)
            return None
        print(f"  {C.Y}{phone} scan retry {attempt}/{max(1, int(max_attempts))} ({last}){C.END}")
        time.sleep(0.45)
    print(f"  {C.R}{phone} scan fail ({last}){C.END}")
    return None


def run_extract_balances(cfg):
    print(f"""
{C.M}EXTRACT BALANCE (may laman only){C.END}
  Saved token scan. No CF. Highest → lowest → {HAS_BALANCE_FILE}
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt (tokened only)
""")
    choice = input(f"{C.Y}Account source [2/3] (3): {C.END}").strip() or "3"
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    phones = []
    if choice == "2":
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(":")[0]))
    else:
        skipped = 0
        for a in load_accounts():
            p = phone_key(a["phone"])
            if _account_has_token(p, all_acc.get(p)):
                phones.append(p)
            else:
                skipped += 1
        if skipped:
            print(f"  skip {skipped} with no saved token")
    phones = list(dict.fromkeys(phones))
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    try:
        min_bal = float(input(f"{C.C}Min balance to save (10): {C.END}").strip() or "10")
    except Exception:
        min_bal = 10.0

    print(f"  {C.Y}Scanning {len(phones)} (token only)...{C.END}")
    proxy = load_proxy()
    json_acc = load_accounts_json()
    scan_n = min(64, max(16, len(phones)))
    rows = []
    fail_n = 0
    empty_n = 0
    with ThreadPoolExecutor(max_workers=scan_n) as ex:
        futs = {
            ex.submit(scan_merge_account, p, all_acc, proxy, cfg, json_acc): p
            for p in phones
        }
        for fut in as_completed(futs):
            try:
                res = fut.result()
            except Exception as e:
                print(f"  {C.R}scan error: {e}{C.END}")
                fail_n += 1
                continue
            if not res:
                fail_n += 1
                continue
            if res["balance"] >= min_bal:
                rows.append(res)
            else:
                empty_n += 1

    rows.sort(key=lambda x: -x["balance"])
    total = sum(a["balance"] for a in rows)
    write_has_balance({a["phone"]: a["balance"] for a in rows}, replace=True)
    print(f"\n{C.M}EXTRACT DONE{C.END}")
    print(f"  with money {len(rows)}  empty {empty_n}  fail {fail_n}  total {total:.2f}")
    for a in rows[:30]:
        print(f"  {a['phone']}  {a['balance']:.2f}")
    if len(rows) > 30:
        print(f"  ... +{len(rows) - 30}")
    print(f"  {C.G}saved {HAS_BALANCE_FILE}  (highest first){C.END}")


def _token_dead(code, msg):
    msg = str(msg or "")
    low = msg.lower()
    return code in (400, 102010, 109005) or "expired" in low or "token" in low or "abnormal" in low


def _mark_token_dead(session, code=None, msg=""):
    dead = _token_dead(code, msg)
    if session is not None:
        session._last_token_dead = dead
    return dead


def _coins_to_pesos(data):
    coins = 0
    if isinstance(data, dict):
        coins = data.get("balance")
        if coins is None:
            coins = (data.get("data") or {}).get("balance", 0)
    try:
        return float(coins or 0) / 100.0
    except Exception:
        return 0.0


def _balance_via_token(session, token, suid, device_id, timeout=15, max_retry=2):
    extra = {"dudd": device_id, "suid": suid or ""}
    r = post_signed(session, "/api/v2/jili/backhall", {"token": token}, extra, max_retry=max_retry, timeout=timeout)
    if r is None:
        return None, "net", "no response"
    try:
        data = r.json()
    except Exception:
        return None, "net", "not json"
    code = data.get("code")
    msg = data.get("msg") or ""
    if code == 200:
        return _coins_to_pesos(data), "ok", ""
    if _token_dead(code, msg):
        return None, "dead", "code=%s %s" % (code, msg)
    return None, "fail", "code=%s %s" % (code, msg)


def _relogin_account(session, phone, password, device_id, cfg):
    token, suid, uid = login_with_security_check(
        session, phone, password, device_id, cfg, force_otp=False, skip_otp=True, quiet=True,
    )
    if not token and session is not None and getattr(session, "_login_net_fail", False):
        try:
            session.close()
        except Exception:
            pass
        session, _, _ = open_rotate_session(phone)
        token, suid, uid = login_with_security_check(
            session, phone, password, device_id, cfg, force_otp=False, skip_otp=True, quiet=True,
        )
    return session, token, suid or ""


def refresh_one_account(phone, all_acc, json_acc, cfg):
    """PlaytimeConsole do_refresh._ref — balance first, auto-relogin on dead token."""
    acc, token, suid, password, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    session = None
    relogged = False
    try:
        session, _, host = open_pt_session(phone, quiet=True)
        pesos = None
        kind = "fail"
        detail = "no token"
        if token:
            pesos, kind, detail = _balance_via_token(session, token, suid, device_id)
        if pesos is None and password:
            session, token, suid = _relogin_account(session, phone, password, device_id, cfg)
            if token:
                relogged = True
                pesos, kind, detail = _balance_via_token(session, token, suid, device_id)
        if pesos is not None:
            try:
                update_account_json(phone, token=token, balance=pesos, did=device_id, suid=suid)
            except Exception:
                pass
            tag = "relogin" if relogged else "ok"
            return phone, True, tag, pesos, host
        if kind == "dead" or not token:
            add_to_retoken(phone)
            why = detail or ("no password" if not password else "relogin failed")
            return phone, False, "logout", 0.0, why
        return phone, False, "fail", 0.0, detail or "unread"
    except Exception as e:
        return phone, False, "fail", 0.0, str(e)[:80]
    finally:
        try:
            if session is not None:
                session.close()
        except Exception:
            pass


def _load_refresh_phones(choice):
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    phones = []
    if choice == "2":
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            raw = line.split("|")[0].split(":")[0].split(",")[0]
            if looks_like_phone(raw):
                phones.append(phone_key(raw))
    else:
        for a in load_accounts():
            phones.append(phone_key(a["phone"]))
        json_acc = load_accounts_json()
        for k in json_acc.keys():
            if looks_like_phone(str(k)):
                phones.append(phone_key(str(k)))
    seen = []
    got = set()
    for p in phones:
        if p in got:
            continue
        got.add(p)
        seen.append(p)
    return seen, all_acc


def run_refresh_balances(cfg):
    print(f"""
{C.M}REFRESH BALANCES (#24){C.END}
  Token check. Dead token auto-relogin. Logout phones written out.
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt + accounts.json
""")
    choice = input(f"{C.Y}Account source [2/3] (3): {C.END}").strip() or "3"
    phones, all_acc = _load_refresh_phones(choice)
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    try:
        concurrent = int(input(f"{C.Y}Concurrent (1-200) (96): {C.END}").strip() or "96")
        concurrent = max(1, min(200, concurrent))
    except Exception:
        concurrent = 96
    json_acc = load_accounts_json()
    total = len(phones)
    print(f"{C.G}{total} accounts | workers {concurrent} | auto-relogin on fail{C.END}")
    counts = {"ok": 0, "relogin": 0, "logout": 0, "fail": 0, "pesos": 0.0}
    count_lock = __import__("threading").Lock()
    rows = {}
    logout = []
    failed = []

    def worker(p):
        return refresh_one_account(p, all_acc, json_acc, cfg)

    done = 0
    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        futs = [ex.submit(worker, p) for p in phones]
        for fut in as_completed(futs):
            phone, ok, tag, pesos, extra = fut.result()
            with count_lock:
                done += 1
                n = done
                if tag == "ok":
                    counts["ok"] += 1
                    counts["pesos"] += pesos
                    rows[phone] = pesos
                elif tag == "relogin":
                    counts["relogin"] += 1
                    counts["ok"] += 1
                    counts["pesos"] += pesos
                    rows[phone] = pesos
                elif tag == "logout":
                    counts["logout"] += 1
                    logout.append("%s|%s" % (phone, extra))
                else:
                    counts["fail"] += 1
                    failed.append("%s|%s" % (phone, extra))
            if ok:
                mark = "relogin" if tag == "relogin" else "in"
                print(f"  {C.G}[{n}/{total}] {phone} {mark} {pesos:.2f}{C.END}", flush=True)
            elif tag == "logout":
                print(f"  {C.R}[{n}/{total}] {phone} LOGOUT {extra}{C.END}", flush=True)
            else:
                print(f"  {C.Y}[{n}/{total}] {phone} FAIL {extra}{C.END}", flush=True)

    if rows:
        write_has_balance(rows, replace=False)
    if logout:
        with open(REFRESH_LOGOUT_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(logout) + "\n")
    if failed:
        with open(REFRESH_FAIL_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(failed) + "\n")
    print(f"\n{C.M}REFRESH DONE{C.END}")
    print(
        f"  in={counts['ok']}  relogin={counts['relogin']}  logout={counts['logout']}  "
        f"fail={counts['fail']}  total={total}  balance=PHP {counts['pesos']:.2f}"
    )
    if logout:
        print(f"  {C.R}logout {len(logout)} -> {REFRESH_LOGOUT_FILE}{C.END}")
    if failed:
        print(f"  {C.Y}fail {len(failed)} -> {REFRESH_FAIL_FILE}{C.END}")
    print(f"  {C.G}{HAS_BALANCE_FILE} updated{C.END}")


def _ph_now():
    return datetime.now(PH_TZ)


def _ph_today_at(hour, minute, second=0):
    n = _ph_now()
    return n.replace(hour=hour, minute=minute, second=second, microsecond=0)


def _wait_until_ph(target, label):
    last_bucket = -1
    while True:
        now = _ph_now()
        left = (target - now).total_seconds()
        if left <= 0:
            return
        bucket = int(left) // 60
        if bucket != last_bucket:
            last_bucket = bucket
            print(f"  {C.C}{label} in {int(left)}s  ({target.strftime('%I:%M:%S %p')} PH){C.END}", flush=True)
        time.sleep(1 if left < 20 else min(5, left))


def _ampao_sign_headers(body, token, suid, device_id, content_json=False):
    ts = str(int(time.time()))
    params = dict(body or {})
    params["terminal"] = "128"
    params["ts"] = ts
    sign = make_sign(params)
    h = {
        "ts": ts,
        "sign": sign,
        "s": md5(sign),
        "terminal": "128",
        "dudd": device_id or "",
        "suid": suid or "",
        "token": token or "",
        "client-version": "2.10.1.1",
        "User-Agent": "okhttp/4.12.0",
        "Accept": "*/*",
    }
    if content_json:
        h["Content-Type"] = "application/json"
    return h


def ampao_fetch_sessions(session, token, suid, device_id):
    body = {"token": token}
    h = _ampao_sign_headers(body, token, suid, device_id)
    url = BASE_URL + "/bmp-activity-redpacket/v1/activity/sessions"
    last = None
    for _t in range(3):
        try:
            r = session.get(url, params=body, headers=h, timeout=12)
            last = r
            if r is None:
                continue
            rj = r.json()
            d = rj.get("data") if isinstance(rj, dict) else None
            sessions = []
            if isinstance(d, list):
                sessions = d
            elif isinstance(d, dict):
                sessions = d.get("sessions") or d.get("list") or d.get("records") or []
            elif isinstance(rj, list):
                sessions = rj
            now_ts = int(time.time())
            active = []
            for s in sessions or []:
                if not isinstance(s, dict):
                    continue
                sid = s.get("activity_session_id") or s.get("id") or s.get("session_id")
                if not sid:
                    continue
                st = int(s.get("start_time") or 0)
                et = int(s.get("end_time") or 0)
                if st and st > now_ts:
                    continue
                if et and now_ts > et:
                    continue
                active.append(str(sid))
            return active
        except Exception as e:
            last = e
            time.sleep(0.4)
    return []


def ampao_grab_one(session, token, suid, device_id, session_ids):
    claimed = 0
    total_amt = 0.0
    last_msg = "no session"
    for sid in session_ids:
        body = {"activity_session_id": str(sid), "token": token}
        ok_sid = False
        for _try in range(3):
            h = _ampao_sign_headers(body, token, suid, device_id, content_json=True)
            url = BASE_URL + "/bmp-activity-redpacket/v1/activity/redpackets/grab"
            try:
                r = session.post(url, data=json.dumps(body), headers=h, timeout=12)
                if r is None:
                    last_msg = "no response"
                    time.sleep(0.3)
                    continue
                rj = r.json() if r.content else {}
                rd = rj.get("data") if isinstance(rj.get("data"), dict) else rj
                success = False
                amt = 0
                if isinstance(rd, dict):
                    success = bool(
                        rd.get("success")
                        or rd.get("GRAB_RESULT_SUCCESS")
                        or str(rd.get("result") or "") == "GRAB_RESULT_SUCCESS"
                        or rj.get("code") in (0, 200)
                    )
                    amt = rd.get("redpacket_amount") or rd.get("amount") or 0
                msg = str((rj.get("msg") if isinstance(rj, dict) else "") or "")
                low = msg.lower()
                if "already" in low or "claimed" in low or "received" in low:
                    last_msg = msg or "already"
                    ok_sid = True
                    break
                if success:
                    try:
                        pesos = float(amt) / (100.0 if float(amt) >= 100 else 1.0)
                    except Exception:
                        pesos = 0.0
                    claimed += 1
                    total_amt += pesos
                    last_msg = "claimed %.2f" % pesos
                    ok_sid = True
                    break
                last_msg = msg or ("code=%s" % rj.get("code"))
            except Exception as e:
                last_msg = str(e)[:80]
            time.sleep(0.3)
        if not ok_sid and last_msg == "no session":
            last_msg = "grab fail"
    return claimed, total_amt, last_msg


def _ampao_prelogin(cfg, phones, all_acc, workers, tag="9:30"):
    json_acc = load_accounts_json()
    workers = max(1, min(int(workers or 48), 96, len(phones) or 1))
    print(f"  {C.Y}{tag} in/out check {len(phones)} accs | workers {workers}{C.END}")
    inn = []
    out = []
    fail = []
    relog_ok = []

    def one(p):
        return refresh_one_account(p, all_acc, json_acc, cfg)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(one, p): p for p in phones}
        for fut in as_completed(futs):
            phone, ok, tag2, pesos, extra = fut.result()
            if ok:
                if tag2 == "relogin":
                    relog_ok.append(phone)
                inn.append(phone)
                print(f"  {C.G}{phone} IN {pesos:.2f}{C.END}", flush=True)
            elif tag2 == "logout":
                out.append("%s|%s" % (phone, extra))
                print(f"  {C.R}{phone} OUT {extra}{C.END}", flush=True)
            else:
                fail.append("%s|%s" % (phone, extra))
                print(f"  {C.Y}{phone} FAIL {extra}{C.END}", flush=True)
    if out:
        with open(AMPAO_LOGOUT_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")
    print(
        f"  {C.G}IN {len(inn)}  relogin {len(relog_ok)}  OUT {len(out)}  fail {len(fail)}{C.END}"
    )
    if out:
        print(f"  {C.R}still out {len(out)} -> {AMPAO_LOGOUT_FILE}{C.END}")
    return inn, out


def _ampao_ready_rows(phones, all_acc):
    json_acc = load_accounts_json()
    rows = []
    for p in phones:
        acc, token, suid, password, device_id = resolve_saved_auth(p, all_acc, json_acc)
        if not token:
            continue
        rows.append((p, token, suid, device_id))
    return rows


def _fire_ampao(phones, all_acc, speed):
    rows = _ampao_ready_rows(phones, all_acc)
    if not rows:
        print(f"  {C.R}No accounts to grab ampao{C.END}")
        return [], 0.0
    workers = max(8, min(int(speed or 100), 200, len(rows)))
    print(f"  {C.R}FIRING AMPAO {len(rows)} accounts workers {workers}{C.END}")
    session_ids = []
    for p, token, suid, device_id in rows[:5]:
        sess, _, _ = open_pt_session(p, quiet=True)
        try:
            session_ids = ampao_fetch_sessions(sess, token, suid, device_id)
        finally:
            try:
                sess.close()
            except Exception:
                pass
        if session_ids:
            print(f"  {C.C}active ampao sessions {len(session_ids)} via {p}{C.END}")
            break
    if not session_ids:
        print(f"  {C.Y}No active ampao session ids, each account fetches own{C.END}")

    claimed_n = 0
    total_amt = 0.0
    none = []

    def one(row):
        p, token, suid, device_id = row
        sess, _, _ = open_pt_session(p, quiet=True)
        try:
            sids = session_ids
            if not sids:
                sids = ampao_fetch_sessions(sess, token, suid, device_id)
            if not sids:
                return p, 0, 0.0, "no session"
            return p, *ampao_grab_one(sess, token, suid, device_id, sids)
        except Exception as e:
            return p, 0, 0.0, str(e)[:80]
        finally:
            try:
                sess.close()
            except Exception:
                pass

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, row) for row in rows]
        for fut in as_completed(futs):
            p, claimed, amt, msg = fut.result()
            if claimed:
                claimed_n += 1
                total_amt += amt
                print(f"  {C.G}{p} claimed {amt:.2f}{C.END}", flush=True)
            else:
                none.append(p)
                print(f"  {C.Y}{p} {msg}{C.END}", flush=True)
    print(f"  {C.G}pass claimed {claimed_n}  amount {total_amt:.2f}  none {len(none)}{C.END}")
    return none, total_amt


def _auto_ampao_scheduler(cfg, phones, speed):
    global _auto_ampao_running
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    try:
        while _auto_ampao_running:
            now = _ph_now()
            check_at = _ph_today_at(9, 15)
            relog_at = _ph_today_at(9, 30)
            fire_at = _ph_today_at(10, 0)
            retry_until = _ph_today_at(10, 10)
            if now >= retry_until:
                check_at = check_at + timedelta(days=1)
                relog_at = relog_at + timedelta(days=1)
                fire_at = fire_at + timedelta(days=1)
                retry_until = retry_until + timedelta(days=1)
            print(f"  {C.C}next check {check_at.strftime('%Y-%m-%d %I:%M %p')} PH{C.END}")
            print(f"  {C.C}next 9:30 relogin {relog_at.strftime('%I:%M %p')}  fire {fire_at.strftime('%I:%M %p')}{C.END}")
            now = _ph_now()
            if now < check_at:
                _wait_until_ph(check_at, "in/out check")
            if not _auto_ampao_running:
                break
            all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
            _ampao_prelogin(cfg, phones, all_acc, min(48, speed), tag="pre-9:30")
            now = _ph_now()
            if now < relog_at:
                _wait_until_ph(relog_at, "9:30 relogin")
            if not _auto_ampao_running:
                break
            all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
            _ampao_prelogin(cfg, phones, all_acc, min(48, speed), tag="9:30")
            now = _ph_now()
            if now < fire_at:
                _wait_until_ph(fire_at, "ampao fire")
            elif now >= retry_until:
                print(f"  {C.Y}Past 10:10 PH, waiting for next day{C.END}")
                continue
            else:
                print(f"  {C.Y}Past 10AM, firing now{C.END}")
            if not _auto_ampao_running:
                break
            all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
            none, total_amt = _fire_ampao(phones, all_acc, speed)
            while none and _auto_ampao_running and _ph_now() < retry_until:
                print(f"  {C.Y}retry {len(none)} no ampao...{C.END}")
                time.sleep(8)
                none, extra = _fire_ampao(none, all_acc, speed)
                total_amt += extra
            print(f"  {C.G}AMPAO DONE total {total_amt:.2f}  leftover {len(none) if none else 0}{C.END}")
            nxt = _ph_today_at(9, 15) + timedelta(days=1)
            _wait_until_ph(nxt, "next day 9:15")
    except Exception as e:
        print(f"  {C.R}auto ampao scheduler: {e}{C.END}")
    finally:
        _auto_ampao_running = False


def run_auto_ampao(cfg):
    global _auto_ampao_running
    print(f"""
{C.M}AUTO AMPAO 10AM (#6){C.END}
  Keep this script open. 9:15 in/out check. 9:30 relogin leftover. 10:00 grab.
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt + accounts.json
""")
    if _auto_ampao_running:
        print(f"{C.Y}Auto ampao already running{C.END}")
        return
    choice = input(f"{C.Y}Account source [2/3] (3): {C.END}").strip() or "3"
    phones, all_acc = _load_refresh_phones(choice)
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    saved = int(cfg.get("ampao_speed") or 250)
    try:
        speed = int(input(f"{C.Y}Speed / threads (100-500) ({saved}): {C.END}").strip() or str(saved))
        speed = max(100, min(500, speed))
    except Exception:
        speed = max(100, min(500, saved))
    cfg["ampao_speed"] = speed
    save_config(cfg)
    print(f"{C.G}{len(phones)} accounts | fire threads {speed}{C.END}")
    print(f"  {C.Y}DO NOT CLOSE THIS SCRIPT{C.END}")
    go = input(f"{C.Y}Start auto ampao scheduler? (y/n): {C.END}").strip().lower()
    if go not in ("y", "yes"):
        return
    now = _ph_now()
    json_acc = load_accounts_json()
    inn = sum(1 for p in phones if resolve_saved_auth(p, all_acc, json_acc)[1])
    print(f"  {C.C}{inn}/{len(phones)} currently have a saved token{C.END}")
    print(f"  {C.C}now {now.strftime('%I:%M:%S %p')} PH{C.END}")
    _auto_ampao_running = True
    t = __import__("threading").Thread(
        target=_auto_ampao_scheduler, args=(cfg, phones, speed), daemon=True,
    )
    t.start()
    print(f"{C.G}Auto ampao scheduler started in background{C.END}")


def _bac_pt_relogin(acc, cfg=None, used_ips=None, ip_lock=None):
    """Fresh PT password login when GameLaunch 403 / no JSESSIONID."""
    phone = acc.get("phone") or ""
    pw = acc.get("password") or last_saved_password() or ""
    if not pw:
        print(f"  {C.R}{phone} JSESSION 403, no password to relogin{C.END}")
        return False
    cfg = cfg or load_config()
    did = acc.get("device_id") or generate_device_id()
    session, px, ip = open_pt_session(phone, quiet=True)
    if not session:
        print(f"  {C.R}{phone} relogin session fail{C.END}")
        return False
    print(f"  {C.Y}{phone} PT relogin (no JSESSIONID 403){C.END}")
    tok, suid, _uid = login_with_security_check(
        session, phone, pw, did, cfg,
        existing_token=None,
        skip_otp=True,
        quiet=True,
        cf_first=True,
        cf_page=WITHDRAW_PAGE,
    )
    if not tok:
        print(f"  {C.R}{phone} PT relogin miss{C.END}")
        return False
    acc["session"] = session
    acc["proxy"] = px
    acc["ip"] = ip
    acc["token"] = tok
    acc["suid"] = suid or acc.get("suid") or ""
    acc["device_id"] = did
    acc["jsession"] = None
    acc["table_id"] = None
    acc["ws"] = None
    try:
        update_account_json(phone, token=tok, suid=acc["suid"], did=did)
    except Exception:
        pass
    print(f"  {C.G}{phone} PT relogin OK, retry game{C.END}")
    return True


def connect_one_game(acc, game_id, cfg=None, force_new_ip=False, round_tag="", used_ips=None, ip_lock=None, proxy=None):
    phone = acc["phone"]
    if (
        not force_new_ip
        and acc.get("jsession")
        and acc.get("table_id")
        and acc.get("ws")
    ):
        bal = get_pp_wallet_balance(acc.get("jsession"), acc.get("proxy"))
        if bal is not None:
            acc["_js403"] = 0
            return phone, {
                "jsession": acc["jsession"],
                "table_id": acc["table_id"],
                "ws": acc["ws"],
                "proxy": acc.get("proxy"),
                "u_id": acc.get("u_id"),
            }
        print(f"  {C.Y}{phone} table session stale, relaunch{C.END}")
        for k in ("jsession", "table_id", "ws"):
            acc.pop(k, None)
    proxy = proxy or load_proxy()

    auths = []
    seen_tok = set()
    # Token that just passed backhall first. Old 0-prefix files are often already invalid.
    cur = (
        acc.get("token") or "",
        acc.get("suid") or "",
        acc.get("device_id"),
        {},
    )
    if cur[0]:
        auths.append(cur)
        seen_tok.add(cur[0])
    for data in load_session_candidates(phone):
        tok = data.get("token") or ""
        if not tok or tok in seen_tok:
            continue
        seen_tok.add(tok)
        auths.append((
            tok,
            data.get("suid") or "",
            data.get("device_id") or acc.get("device_id"),
            data.get("cookies") or {},
        ))
    if not auths:
        auths.append(cur)

    def finish(session, px, meta):
        meta["proxy"] = px if px is not None else (session.proxies or None)
        try:
            uid, nocomm = get_pp_uid(meta["jsession"], meta.get("proxy"))
            if uid:
                meta["u_id"] = uid
            if meta.get("game_id") != "4001" and nocomm is not False:
                set_commission_mode(meta["jsession"], meta.get("proxy"))
        except Exception:
            pass
        acc["session"] = session
        acc["proxy"] = px
        acc["jsession"] = meta["jsession"]
        acc["table_id"] = meta["table_id"]
        acc["ws"] = meta["ws"]
        if meta.get("u_id"):
            acc["u_id"] = meta["u_id"]
        return phone, meta

    def routes():
        base = acc.get("proxy") or proxy or get_proxy()
        live = acc.get("session")
        android_ver = acc.get("device_version") or None
        if live is not None and not force_new_ip:
            yield "live", live, acc.get("proxy")
        if not base:
            if live is None:
                yield "direct", make_session(None), None
            return
        for n in range(3):
            label = "pp%s%s%s" % (phone_key(phone)[-6:], round_tag or "0", n)
            px = sticky_proxy(base, label)
            sess = make_session(px, native=True, android_ver=android_ver)
            apply_native_headers(sess)
            yield "pt", sess, px

    last_kind = None

    def try_routes(cookies=None):
        kind = "fail"
        for name, session, px in routes():
            if cookies:
                try:
                    session.cookies.update(cookies)
                except Exception:
                    pass
            meta = get_jsession_http(
                session, acc["token"], acc["suid"], acc["device_id"],
                game_id, phone=phone, proxy=px,
            )
            if isinstance(meta, dict):
                return finish(session, px, meta)
            kind = meta if isinstance(meta, str) else "fail"
            if kind == "expired":
                return "expired"
        return kind

    for token, suid, did, cookies in auths:
        if not token:
            continue
        acc["token"] = token
        acc["suid"] = suid or acc.get("suid") or ""
        if did:
            acc["device_id"] = did
        got = try_routes(cookies)
        if isinstance(got, tuple):
            acc["_js403"] = 0
            return got
        last_kind = got
        if got == "expired":
            continue
        if got in ("js403", "launch", "proxy"):
            old_js = acc.get("jsession")
            if old_js and acc.get("table_id") and acc.get("ws"):
                bal = get_pp_wallet_balance(old_js, acc.get("proxy"))
                if bal is not None:
                    acc["_js403"] = 0
                    keep_px = acc.get("proxy")
                    return finish(
                        acc.get("session") or make_session(keep_px),
                        keep_px,
                        {
                            "jsession": old_js,
                            "table_id": acc["table_id"],
                            "ws": acc["ws"],
                            "u_id": acc.get("u_id"),
                        },
                    )
            acc["_js403"] = acc.get("_js403", 0) + 1
            print(f"  {C.Y}{phone} PP launch fail — retry{C.END}")
            return phone, None
        if got in ("server", "fail"):
            acc["pp_dead"] = True
            print(f"  {C.R}{phone} sit — {got}{C.END}")
            return phone, None
    acc["pp_dead"] = True
    why = "token dead" if last_kind == "expired" else "connect failed"
    print(f"  {C.R}{phone} {why}{C.END}")
    return phone, None

def bet_one(acc, meta, amount, side):
    if not meta:
        print(f"  {C.R}No session {acc['phone']}{C.END}")
        return acc["phone"], False
    ok = place_baccarat_bet(meta, amount, side, acc["phone"])
    return acc["phone"], ok

def _pp_table_ping(ws, table_id):
    """PlaytimeConsole _pp_ping. Protocol ping is not enough; PP drops unpinged table sockets ~8s."""
    if not ws or not table_id:
        return False
    ts = str(int(time.time() * 1000))
    try:
        ws.send(f'<ping channel="table-{table_id}" time="{ts}"/>')
        return True
    except Exception:
        return False


def _pp_ws_url(jsession, table_id, ws_base, extra_q=""):
    token_enc = urllib.parse.quote(jsession or "", safe="")
    base = (ws_base or "wss://gs14.pragmaticplaylive.net/game").rstrip("/")
    url = f"{base}?JSESSIONID={token_enc}&tableId={table_id}&type=json&launchSource=lcLobby"
    extra_q = extra_q or ""
    if extra_q and not extra_q.startswith("&"):
        extra_q = "&" + extra_q
    return url + extra_q


def _prep_ws_uid(meta, phone, acc=None):
    """Open WS + resolve uId. Reuse the live Playtime-style table socket."""
    try:
        import websocket
    except ImportError:
        print(f"  {C.R}Install: pip install websocket-client{C.END}")
        return None, None
    jsession = meta.get("jsession") or (acc or {}).get("jsession")
    table_id = meta.get("table_id") or (acc or {}).get("table_id")
    ws_base = meta.get("ws") or (acc or {}).get("ws")
    px = meta.get("proxy") or (acc or {}).get("proxy")
    if not jsession or not table_id or not ws_base:
        return None, None
    u_id = meta.get("u_id") or (acc or {}).get("u_id")
    if not u_id:
        if meta.get("game_id") != "4001":
            set_commission_mode(jsession, px)
        u_id, _ = get_pp_uid(jsession, px)
        if u_id:
            meta["u_id"] = u_id
            if acc is not None:
                acc["u_id"] = u_id
    if not u_id:
        print(f"  {C.R}{phone} no uId{C.END}")
        return None, None
    old = (acc or {}).get("pp_ws")
    if old is not None:
        if _pp_table_ping(old, table_id):
            return old, u_id
        try:
            old.close()
        except Exception:
            pass
        if acc is not None:
            acc.pop("pp_ws", None)
    headers = [
        "Origin: https://client.pragmaticplaylive.net",
        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
    ]
    extra_q = (meta or {}).get("ws_q") or (acc or {}).get("ws_q") or ""
    ws_url = _pp_ws_url(jsession, table_id, ws_base, extra_q)
    try:
        ws = pp_ws_connect(ws_url, headers, timeout=10)
    except Exception as e:
        print(f"  {C.R}WS {phone}: {e}{C.END}")
        return None, None
    _pp_table_ping(ws, table_id)
    if acc is not None:
        acc["pp_ws"] = ws
        acc["pp_ws_url"] = ws_url
    return ws, u_id

def _parse_timer_msg(msg):
    """Extract (g_id, timer_val). Huge goodroad prefix is ignored — slice from 'timer'."""
    if not isinstance(msg, str):
        return None, None
    g_id = None
    timer_val = None
    m_gid = re.search(r'"game"\s*:\s*\{[^}]*"id"\s*:\s*"(\d+)"', msg)
    if m_gid:
        g_id = m_gid.group(1)
    low = msg.lower()
    idx = low.find('"timer"')
    if idx >= 0:
        chunk = msg[idx:idx + 700]
        if not re.match(r'"timer"\s*:\s*null', chunk, re.I):
            m_id = re.search(r'"id"\s*:\s*"(\d+)"', chunk)
            m_val = re.search(r'"value"\s*:\s*"?(-?\d+)"?', chunk)
            if not m_val:
                m_val = re.search(
                    r'"(?:timeLeft|countdown|remain(?:ing)?)"\s*:\s*"?(-?\d+)"?',
                    chunk,
                    re.I,
                )
            if m_id:
                g_id = m_id.group(1)
            if m_val:
                try:
                    timer_val = int(m_val.group(1))
                except Exception:
                    timer_val = None
    return g_id, timer_val


def _bac_ws_closed(msg):
    if not isinstance(msg, str):
        return False
    if re.search(r'"command"\s*:\s*"(?:betsclosed|gameresult)"', msg, re.I):
        return True
    if re.search(r'"betsclosed"\s*:\s*(?:true|\{)', msg, re.I):
        return True
    if '"topCardGr"' in msg or '"gameresult"' in msg:
        return True
    return False

def _build_bet_xml(table_id, g_id, u_id, amount, bet_type, bc=None, game_mode="baccarat"):
    if bc is None:
        if game_mode == "topcard":
            bc = "1" if str(bet_type) == "0" else "2"
        else:
            bc = "0" if str(bet_type) == "0" else "1"
    game_name = "topcard_desktop" if game_mode == "topcard" else "baccarat_desktop"
    ts = str(int(time.time() * 1000))
    return (
        f'<command channel="table-{table_id}">'
        f'<lpbet gm="{game_name}" gId="{g_id}" uId="{u_id}" ck="{ts}"  >'
        f'<bet amt="{int(amount)}" bc="{bc}" ck="{ts}"/>'
        f"</lpbet></command>"
    )

def _track_window(ws, state, key_g, key_t, stop_evt):
    """Background: keep latest g_id/timer updated until stop."""
    while not stop_evt.is_set():
        try:
            ws.settimeout(1.0)
            msg = ws.recv()
        except Exception as e:
            if _ws_timeout(e):
                continue
            return
        g, t = _parse_timer_msg(msg)
        if t == -999:
            state[key_g] = None
            state[key_t] = None
            continue
        if g:
            state[key_g] = g
        if t is not None:
            state[key_t] = t

def _bac_ack_kind(text, amount=None):
    """PP live ack: command success right away, chip lock after betsclosed."""
    if not isinstance(text, str) or not text:
        return None
    if '"betValidationError"' in text:
        m = re.search(r'"code"\s*:\s*"?(\d+)"?', text)
        return "err:" + (m.group(1) if m else "x")
    if '"betAccepted"' in text or '"betResult"' in text or '"betPlaced"' in text:
        return "ok"
    if re.search(r'"bet"\s*:\s*\{', text) and "betcode" in text:
        m = re.search(r'"amount"\s*:\s*"(\d+)"', text)
        if amount is None or (m and int(m.group(1)) == int(amount)):
            return "ok"
        return None
    if '"bc":"true"' in text and "betcode" in text and re.search(r'"bet"\s*:\s*\{', text):
        m = re.search(r'"amount"\s*:\s*"(\d+)"', text)
        if amount is None or (m and int(m.group(1)) == int(amount)):
            return "ok"
        return None
    if re.search(r'"bets"\s*:\s*\{', text) and re.search(r'"amount"\s*:\s*"(\d+)"', text):
        return "ok"
    if '"command"' in text and '"success"' in text and "channel" in text:
        return "cmd"
    if '"betsclosed"' in text:
        return "closed"
    if '"gameresult"' in text or '"topCardGr"' in text:
        return "result"
    return None


class _BacWsFeed:
    """One reader thread per seat. Confirm never recvs on the same socket."""

    def __init__(self, ws, phone, table_id=None):
        self.ws = ws
        self.phone = phone
        self.table_id = table_id
        self.g = None
        self.t = None
        self.msgs = []
        self.head = 0
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def _run(self):
        last_ping = 0.0
        while not self.stop.is_set():
            now = time.time()
            if now - last_ping >= 3.0:
                if not _pp_table_ping(self.ws, self.table_id):
                    try:
                        self.ws.ping()
                    except Exception:
                        pass
                last_ping = now
            try:
                self.ws.settimeout(0.4)
                msg = self.ws.recv()
            except Exception as e:
                if _ws_timeout(e):
                    continue
                return
            if isinstance(msg, bytes):
                try:
                    msg = msg.decode("utf-8", "ignore")
                except Exception:
                    continue
            if not isinstance(msg, str) or not msg:
                continue
            g, t = _parse_timer_msg(msg)
            closed = _bac_ws_closed(msg)
            with self.lock:
                if g:
                    self.g = g
                if t is not None and t > 0:
                    self.t = t
                elif closed or (t is not None and t <= 0):
                    self.t = None
                self.msgs.append(msg)
                if len(self.msgs) > 200:
                    cut = len(self.msgs) - 100
                    del self.msgs[:cut]
                    self.head += cut

    def snap(self):
        with self.lock:
            return self.g, self.t

    def last_msg(self):
        with self.lock:
            return self.msgs[-1] if self.msgs else ""

    def timer_snip(self):
        with self.lock:
            for msg in reversed(self.msgs[-16:]):
                i = msg.lower().find('"timer"')
                if i >= 0:
                    return msg[i:i + 200].replace("\n", " ")
            last = self.msgs[-1] if self.msgs else ""
            return last[:160].replace("\n", " ")

    def since(self, idx):
        with self.lock:
            rel = idx - self.head
            if rel < 0:
                rel = 0
            batch = list(self.msgs[rel:])
            return batch, self.head + rel + len(batch)

    def mark(self):
        with self.lock:
            return self.head + len(self.msgs)

    def close(self, kill_ws=False):
        self.stop.set()
        if kill_ws:
            try:
                self.ws.close()
            except Exception:
                pass
        th = getattr(self, "th", None)
        if th is not None and th is not threading.current_thread():
            th.join(timeout=1.2)


def _confirm_lock(
    ws, table_id, g_id, u_id, amount, bet_type, phone,
    timer_val=None, timeout=22, feed=None, start_idx=0,
    jsession=None, proxy=None, old_bal=None,
    side_label=None, skip_fallback=False,
):
    side = side_label or ("Blue" if str(bet_type) == "0" else "Red")
    fallback_bc = "11" if str(bet_type) == "0" else "10"
    bet_amt = int(amount)
    retried = False
    start = time.time()
    idx = start_idx
    saw_closed = False
    saw_cmd = False
    last_wal = 0.0
    wal_hits = [0]

    def _hit():
        tinfo = f" t={timer_val}" if timer_val is not None else ""
        print(f"  {phone} {side} {bet_amt} locked{tinfo}")
        return True

    def _wallet_down():
        if not jsession or old_bal is None:
            return False
        bal = get_pp_wallet_balance(jsession, proxy)
        if bal is not None and bal < float(old_bal) - 3:
            wal_hits[0] += 1
            return wal_hits[0] >= 2
        wal_hits[0] = 0
        return False

    while time.time() - start < timeout:
        now = time.time()
        if now - start >= 0.5 and now - last_wal >= 0.5:
            last_wal = now
            if _wallet_down():
                return _hit()
        if feed is not None:
            batch, idx = feed.since(idx)
            if not batch:
                time.sleep(0.04)
                continue
        else:
            try:
                ws.settimeout(0.5)
                resp = ws.recv()
            except Exception as e:
                if _ws_timeout(e):
                    continue
                break
            if isinstance(resp, bytes):
                try:
                    resp = resp.decode("utf-8", "ignore")
                except Exception:
                    continue
            if not isinstance(resp, str):
                continue
            batch = [resp]
        for resp in batch:
            kind = _bac_ack_kind(resp, bet_amt)
            if kind and kind.startswith("err:"):
                code = kind.split(":", 1)[1]
                if code == "1058":
                    print(f"  {C.R}{phone} 1058 commission table — banker bc=1 only{C.END}")
                    return False
                if code == "1057":
                    if skip_fallback:
                        print(f"  {C.R}{phone} bet rejected 1057{C.END}")
                        return False
                    if saw_cmd:
                        continue
                    if not retried:
                        retried = True
                        try:
                            ws.send(_build_bet_xml(
                                table_id, g_id, u_id, bet_amt, bet_type, bc=fallback_bc,
                            ))
                        except Exception:
                            return False
                    continue
                if code == "1007":
                    print(f"  {C.Y}{phone} 1007 bets closed{C.END}")
                    return False
                print(f"  {C.R}{phone} bet rejected: {resp[:220].replace(chr(10), ' ')}{C.END}")
                return False
            if kind == "ok":
                return _hit()
            if kind == "cmd":
                saw_cmd = True
                if _wallet_down():
                    return _hit()
                continue
            if kind == "closed":
                saw_closed = True
                continue
            if kind == "result":
                if _wallet_down() or saw_cmd:
                    return _hit()
                return False
    if _wallet_down():
        return _hit()
    return False

def bet_pair_synced(a, meta_a, amt_a, b, meta_b, amt_b, max_attempts=2):
    """
    Fast bet: fire as soon as game ID is available (table open).
    No timer sync wait — bet immediately on both sides.
    """
    if not meta_a or not meta_b:
        return False, False

    threading = __import__("threading")

    for attempt in range(1, max_attempts + 1):
        ws_a, uid_a = _prep_ws_uid(meta_a, a["phone"])
        ws_b, uid_b = _prep_ws_uid(meta_b, b["phone"])
        if not ws_a or not ws_b:
            for w in (ws_a, ws_b):
                if w:
                    try:
                        w.close()
                    except Exception:
                        pass
            if attempt < max_attempts:
                time.sleep(0.3)
                continue
            break

        # Quick grab of game ID — don't wait for timer sync
        state = {"ga": None, "ta": None, "gb": None, "tb": None}
        stop = threading.Event()
        th_a = threading.Thread(target=_track_window, args=(ws_a, state, "ga", "ta", stop), daemon=True)
        th_b = threading.Thread(target=_track_window, args=(ws_b, state, "gb", "tb", stop), daemon=True)
        th_a.start()
        th_b.start()

        # Wait max 8s for any game ID (table open)
        g_a = g_b = None
        deadline = time.time() + 8
        while time.time() < deadline:
            if state["ga"] and state["gb"]:
                g_a, g_b = state["ga"], state["gb"]
                break
            time.sleep(0.02)
        stop.set()
        th_a.join(0.5)
        th_b.join(0.5)

        if not g_a or not g_b:
            print(f"  {C.Y}{a['phone']}/{b['phone']} no game ID (try {attempt}){C.END}")
            for w in (ws_a, ws_b):
                try:
                    w.close()
                except Exception:
                    pass
            continue

        print(f"  {a['phone']}/{b['phone']} FIRE g={g_a}/{g_b}")
        try:
            ws_a.send(_build_bet_xml(meta_a["table_id"], g_a, uid_a, amt_a, "0"))
            ws_b.send(_build_bet_xml(meta_b["table_id"], g_b, uid_b, amt_b, "1"))
        except Exception as e:
            print(f"  {C.R}send fail: {e}{C.END}")
            for w in (ws_a, ws_b):
                try:
                    w.close()
                except Exception:
                    pass
            continue

        # Quick confirm (shorter timeout)
        ok_box = {"a": False, "b": False}

        def conf_a():
            ok_box["a"] = _confirm_lock(ws_a, meta_a["table_id"], g_a, uid_a, amt_a, "0", a["phone"], timeout=12)

        def conf_b():
            ok_box["b"] = _confirm_lock(ws_b, meta_b["table_id"], g_b, uid_b, amt_b, "1", b["phone"], timeout=12)

        t1 = threading.Thread(target=conf_a)
        t2 = threading.Thread(target=conf_b)
        t1.start()
        t2.start()
        t1.join(14)
        t2.join(14)
        ok_a, ok_b = ok_box["a"], ok_box["b"]

        for w in (ws_a, ws_b):
            try:
                w.close()
            except Exception:
                pass

        # Fallback: check if balance was deducted (bet accepted even without WS confirm)
        if not ok_a or not ok_b:
            time.sleep(1)
            for acc, meta, ok_key in ((a, meta_a, "a"), (b, meta_b, "b")):
                if ok_box[ok_key]:
                    continue
                bal = get_pp_wallet_balance(meta.get("jsession"), acc.get("proxy"))
                if bal is not None and bal < acc.get("balance", 999) - 5:
                    ok_box[ok_key] = True
                    print(f"  {acc['phone']} balance dropped to {bal:.2f} — bet accepted")
            ok_a, ok_b = ok_box["a"], ok_box["b"]

        if ok_a and ok_b:
            meta_a["settled"] = True
            meta_b["settled"] = True
            return True, True

        print(f"  {C.Y}{a['phone']}={ok_a} {b['phone']}={ok_b} miss{C.END}")
        if ok_a or ok_b:
            break
        time.sleep(0.3)

    return False, False



def _bac_drop_game(acc):
    ws = acc.pop("pp_ws", None)
    if ws is not None:
        try:
            ws.close()
        except Exception:
            pass
    for k in ("jsession", "table_id", "ws", "u_id", "pp_ws_url"):
        acc.pop(k, None)


def _bac_free_ip(acc, used_ips=None):
    ip = acc.get("ip")
    if ip:
        _release_ip(ip, used_ips)
    acc["ip"] = None
    _bac_drop_game(acc)


def ensure_merge_ip(acc, proxy, used_ips, ip_lock):
    if acc.get("ip") and acc.get("session"):
        return True
    session, use_proxy, ip = open_pt_session(acc["phone"])
    acc["session"] = session
    acc["proxy"] = use_proxy
    acc["ip"] = ip
    _bac_drop_game(acc)
    return True


def _bac_closest_pairs(accs, max_diff):
    """Closest unique pairs within max_diff. Returns (pairs, sit_outs)."""
    ordered = sorted(accs, key=lambda x: x["balance"], reverse=True)
    pairs = []
    used = set()
    for i in range(len(ordered)):
        if i in used:
            continue
        best_j = None
        best_d = None
        for j in range(i + 1, len(ordered)):
            if j in used:
                continue
            d = abs(ordered[i]["balance"] - ordered[j]["balance"])
            if d <= max_diff and (best_d is None or d < best_d):
                best_j = j
                best_d = d
        if best_j is not None:
            pairs.append((ordered[i], ordered[best_j]))
            used.add(i)
            used.add(best_j)
    sit = [ordered[i] for i in range(len(ordered)) if i not in used]
    return pairs, sit


def _bac_allin_amt(acc):
    """True all-in: every whole peso. Leftover is cents only."""
    n = int(float(acc.get("balance") or 0))
    return n if n >= 10 else 0


def _bac_same_amt_bands(accs):
    """One stake per group. Never mix 200 with 280 on the same table."""
    by_amt = {}
    for acc in accs or []:
        k = int(float(acc.get("balance") or 0) + 1e-9)
        if k < 10:
            continue
        by_amt.setdefault(k, []).append(acc)
    fight, sit = [], []
    for k in sorted(by_amt.keys(), reverse=True):
        g = list(by_amt[k])
        if len(g) % 2 == 1:
            sit.append(g.pop())
        if len(g) >= 2:
            fight.append(g)
        elif g:
            sit.extend(g)
    return fight, sit


def _bac_closest_one_pair(accs, max_diff):
    """Closest 1v1 with |a-b| <= max_diff. Bottom of pyramid first on a tie."""
    items = [a for a in (accs or []) if float(a.get("balance") or 0) >= 10]
    cap = float(max_diff or 0) + 0.001
    best = None
    n = len(items)
    for i in range(n):
        bi = float(items[i].get("balance") or 0)
        for j in range(i + 1, n):
            bj = float(items[j].get("balance") or 0)
            d = abs(bi - bj)
            if d > cap:
                continue
            lo = min(bi, bj)
            if best is None or d < best[0] or (abs(d - best[0]) < 1e-9 and lo < best[1]):
                best = (d, lo, i, j)
    if best is None:
        return None, items
    i, j = best[2], best[3]
    pair = [items[i], items[j]]
    sit = [items[k] for k in range(n) if k != i and k != j]
    return pair, sit


def _bac_pick_bands(alive, max_diff, stuck_fallback=False):
    """All even same-amount tables, then every leftover closest pair within max_diff.
    One synced round fires every matched group together. Sit = odd / no partner."""
    same, sit = _bac_same_amt_bands(alive)
    same = list(same or [])
    same.sort(key=lambda g: (-len(g), -float(g[0].get("balance") or 0)))
    pairs, sit2 = _bac_closest_pairs(sit, max_diff)
    fight = list(same)
    for a, b in pairs:
        ba = float(a.get("balance") or 0)
        bb = float(b.get("balance") or 0)
        if ba < bb:
            a, b = b, a
        fight.append([a, b])
    if not fight and stuck_fallback:
        pair, sit2 = _bac_closest_one_pair(alive, float("inf"))
        if pair:
            a, b = pair
            ba = float(a.get("balance") or 0)
            bb = float(b.get("balance") or 0)
            kind = "stuck fallback %.0f vs %.0f (diff %.0f > max %.0f)" % (
                min(ba, bb), max(ba, bb), abs(ba - bb), float(max_diff),
            )
            return [pair], sit2, kind
    if not fight:
        return [], sit2, "stop"
    if same and pairs:
        kind = "same+ladder %s pairs" % len(pairs)
    elif same:
        kind = "same"
    elif len(pairs) == 1:
        a, b = pairs[0]
        ba = float(a.get("balance") or 0)
        bb = float(b.get("balance") or 0)
        kind = "ladder %.0f vs %.0f (diff %.0f)" % (min(ba, bb), max(ba, bb), abs(ba - bb))
    else:
        kind = "ladder %s pairs" % len(pairs)
    return fight, sit2, kind


def _bac_group_sides(group):
    """Half Player (0/Blue), half Banker (1/Red). Same split as coin toss even/odd."""
    ordered = sorted(group, key=lambda a: str(a.get("phone") or ""))
    if len(ordered) < 2 or len(ordered) % 2:
        return None
    half = len(ordered) // 2
    sides = {}
    for a in ordered[:half]:
        sides[a["phone"]] = "0"
    for a in ordered[half:]:
        sides[a["phone"]] = "1"
    return sides


def _bac_print_bands(active, max_diff, max_bal, stuck_fallback=False):
    bands, sit, kind = _bac_pick_bands(active, max_diff, stuck_fallback=stuck_fallback)
    print(f"  pool {len(active)}  (max diff {max_diff:.0f} / max {max_bal:.0f} / all-in)")
    for g in bands:
        bals = [float(a.get("balance") or 0) for a in g]
        print(f"    band {min(bals):.0f}-{max(bals):.0f}   n={len(g)}  {kind}")
    if sit:
        print(f"    sit {len(sit)} (odd / waiting ladder)")


def _account_has_token(phone, acc):
    if acc and acc.get("token"):
        return True
    sess = load_session(phone)
    return bool(sess and sess.get("token"))


def _bac_parse_result(text):
    if not isinstance(text, str):
        return None
    if '"topCardGr"' in text:
        try:
            result = (json.loads(text).get("topCardGr") or {})
            spots = {
                int(item.get("betSpot"))
                for item in result.get("betSpots") or []
                if isinstance(item, dict) and item.get("betSpot") is not None
            }
            if 1 in spots:
                return "player"
            if 2 in spots:
                return "banker"
            if 3 in spots:
                return "tie"
        except Exception:
            return None
        return None
    low = text.lower()
    if "gameresult" not in low:
        return None

    def _norm(v):
        v = (v or "").lower()
        if v in ("t", "tie", "tied", "equal", "draw"):
            return "tie"
        if v in ("p", "player", "blue"):
            return "player"
        if v in ("b", "banker", "red"):
            return "banker"
        return v

    for key in ("winner", "result", "winningspot", "winspot", "outcome"):
        m = re.search(r'"%s"\s*:\s*"(\w+)"' % key, text, re.I)
        if m:
            return _norm(m.group(1))
    return None


def _bac_hall_bal(acc):
    try:
        txt = get_balance(
            acc.get("session"), acc.get("token") or "",
            acc.get("suid") or "", acc.get("device_id") or "",
            phone=acc.get("phone"), max_retry=2,
        )
        if not txt:
            return None
        return parse_balance_pesos(txt)
    except Exception:
        return None


def _bac_reconcile_hall(accs, polls=3, delay=0.5):
    pending = list(accs or [])
    if not pending:
        return
    rounds = max(1, int(polls or 1))
    with ThreadPoolExecutor(max_workers=max(1, min(8, len(pending)))) as ex:
        for attempt in range(rounds):
            halls = list(ex.map(_bac_hall_bal, pending))
            retry = []
            for acc, hall in zip(pending, halls):
                pp_value = acc.get("_pp_bal")
                pp_bal = float(acc.get("balance") or 0) if pp_value is None else float(pp_value)
                if hall is None:
                    if attempt + 1 < rounds:
                        retry.append(acc)
                    else:
                        print(f"  {C.Y}{acc['phone']} PT hall unread; keeping PP {pp_bal:.2f}{C.END}")
                    continue
                if abs(hall - pp_bal) > 0.75 and attempt + 1 < rounds:
                    retry.append(acc)
                    continue
                if abs(hall - pp_bal) > 0.75:
                    print(f"  {C.Y}{acc['phone']} PT hall {hall:.2f} / PP {pp_bal:.2f} — using PT hall{C.END}")
                acc["balance"] = hall
                acc["_pp_bal"] = hall
            pending = retry
            if not pending:
                break
            if attempt + 1 < rounds:
                time.sleep(delay)


def _bac_reconcile_settled_bets(accs, old_bals, bet_results):
    for acc in accs or []:
        phone = acc.get("phone") or ""
        if phone not in bet_results:
            continue
        previous = float(old_bals.get(phone, acc.get("balance") or 0))
        if abs(float(acc.get("balance") or 0) - previous) > 5:
            bet_results[phone] = True


def _bac_refresh_pp(accs, metas, old_bals=None, polls=28, delay=1.0, result=None):
    """Wait until winner credit, not chip-lock 0. Hall is truth if PP stays 0."""
    need = [a for a in accs if a.get("phone") in metas]
    if not need:
        return
    n = min(32, len(need))
    old = old_bals or {}
    result = (result or "").lower()
    tie = result in ("tie", "equal", "draw")

    def one(acc):
        js = acc.get("jsession") or ((metas.get(acc["phone"]) or {}).get("jsession"))
        bal = get_pp_wallet_balance(js, acc.get("proxy"))
        if bal is not None:
            acc["_pp_bal"] = bal

    def _prev(acc):
        return float(old.get(acc["phone"], acc.get("balance") or 0))

    def _dust(acc):
        prev = _prev(acc)
        return max(0.0, prev - float(int(prev)))

    def _paid(acc):
        got = acc.get("_pp_bal")
        return got is not None and got > _prev(acc) + 5

    def _lost(acc):
        got = acc.get("_pp_bal")
        if got is None:
            return False
        return (not _paid(acc)) and got <= _dust(acc) + 1.05 and _prev(acc) >= 10

    def _locked(acc):
        got = acc.get("_pp_bal")
        if got is None or _paid(acc) or _lost(acc) or _tied(acc):
            return False
        return _prev(acc) >= 10 and got < _dust(acc) - 0.5

    def _tied(acc):
        got = acc.get("_pp_bal")
        return got is not None and abs(got - _prev(acc)) <= 5

    def _commit_pp():
        for acc in need:
            if acc.get("_pp_bal") is not None:
                acc["balance"] = acc["_pp_bal"]

    def _hall_fill(why=""):
        pending = []
        for acc in need:
            if _paid(acc) or _lost(acc) or _tied(acc):
                if acc.get("_pp_bal") is not None:
                    acc["balance"] = acc["_pp_bal"]
            else:
                pending.append(acc)
        if not pending:
            return
        with ThreadPoolExecutor(max_workers=max(1, min(8, len(pending)))) as hall_ex:
            halls = list(hall_ex.map(_bac_hall_bal, pending))
        for acc, hall in zip(pending, halls):
            if hall is None:
                if acc.get("_pp_bal") is not None:
                    acc["balance"] = acc["_pp_bal"]
                continue
            print(
                f"  {acc['phone']} PT hall {hall:.2f} (PP {acc.get('_pp_bal') if acc.get('_pp_bal') is not None else '-'}{why})"
            )
            acc["_pp_bal"] = hall
            acc["balance"] = hall

    hi = 0.0
    rounds = max(8, int(polls or 8))
    with ThreadPoolExecutor(max_workers=n) as ex:
        for i in range(rounds):
            list(ex.map(one, need))
            bals = [
                float(a.get("_pp_bal") if a.get("_pp_bal") is not None else a.get("balance") or 0)
                for a in need
            ]
            hi = max(bals) if bals else 0.0
            lo = min(bals) if bals else 0.0
            n_paid = sum(1 for a in need if _paid(a))
            n_lost = sum(1 for a in need if _lost(a))
            n_lock = sum(1 for a in need if _locked(a))
            n_tied = sum(1 for a in need if _tied(a))
            settled = n_paid + n_lost
            if n_paid and settled >= len(need):
                _commit_pp()
                print(f"  {C.G}payout {hi:.0f} / {lo:.0f}{C.END}")
                return
            if n_paid and n_lock == 0 and i >= 4:
                lag = [a for a in need if not _paid(a) and not _lost(a)]
                if lag:
                    _hall_fill(" payout lag")
                    n_paid = sum(1 for a in need if _paid(a))
                    n_lost = sum(1 for a in need if _lost(a))
                    if n_paid + n_lost >= len(need):
                        _commit_pp()
                        print(f"  {C.G}payout {hi:.0f} / {lo:.0f}{C.END}")
                        return
            if (tie or n_tied == len(need)) and i >= 2:
                _commit_pp()
                print(f"  {C.G}tie — stake returned{C.END}")
                return
            if n_paid == 0 and n_lost == 0 and n_lock == len(need) and i >= 8:
                _hall_fill(" still locked")
                if any(_paid(a) for a in need):
                    continue
                if all(_tied(a) for a in need):
                    print(f"  {C.G}tie — stake returned{C.END}")
                    return
            time.sleep(delay)
    lag = [a for a in need if not _paid(a) and not _lost(a)]
    if lag:
        _hall_fill(" after wait")
    if any(_paid(a) for a in need) or any(_lost(a) for a in need):
        _commit_pp()
        bals = [float(a.get("balance") or 0) for a in need]
        print(f"  {C.G}payout {max(bals):.0f} / {min(bals):.0f}{C.END}")
        return
    _commit_pp()
    if all(_tied(a) for a in need):
        print(f"  {C.G}tie — stake returned{C.END}")
        return
    stuck = [a["phone"] for a in need if abs(float(a.get("balance") or 0) - _prev(a)) <= 5]
    if stuck:
        print(f"  {C.Y}hall/PP lag {', '.join(stuck)} — using live wallet{C.END}")


def _bac_synced_round(groups, metas, min_timer=6, wait_s=80, game_id="404", cfg=None, used_ips=None, ip_lock=None):
    """
    Drain timer on every seat. Fire a span-cluster only when every member
    sees the same g_id with timer >= min_timer. All-in. Returns
    (results, fired_groups, opened).
    """
    seats = []
    game_mode = "topcard" if str(game_id) == "4001" else "baccarat"
    sides = {}
    seen = set()
    ready_groups = []
    for group in groups:
        sm = _bac_group_sides(group)
        if not sm:
            continue
        ready_groups.append(list(group))
        for acc in group:
            phone = acc["phone"]
            if phone in seen:
                continue
            seen.add(phone)
            seats.append(acc)
            sides[phone] = sm[phone]

    lock = threading.Lock()
    ws_box = {}
    feeds = {}

    def open_one(acc):
        phone = acc["phone"]
        if phone in ws_box:
            return
        meta = metas.get(phone)
        if not meta:
            return
        time.sleep(random.uniform(0.0, 0.35))
        ws, uid = _prep_ws_uid(meta, phone, acc)
        if not ws and not acc.get("pp_dead") and cfg is not None:
            print(f"  {C.Y}{phone} ws retry — fresh game session{C.END}")
            _p, fresh = connect_one_game(acc, game_id, cfg, True, "wsre", used_ips, ip_lock)
            if fresh:
                fresh["proxy"] = acc.get("proxy")
                metas[phone] = fresh
                acc["_js403"] = 0
                ws, uid = _prep_ws_uid(fresh, phone, acc)
        if not ws:
            return
        feed = _BacWsFeed(ws, phone, metas[phone].get("table_id"))
        with lock:
            ws_box[phone] = (ws, uid, metas[phone])
            feeds[phone] = feed

    def _drop_ws(phone):
        try:
            if phone in feeds:
                feeds[phone].close(kill_ws=False)
        except Exception:
            pass
        ws_box.pop(phone, None)
        feeds.pop(phone, None)

    def _probe_box():
        phones = list(ws_box.keys())

        def _one(phone):
            ws, uid, meta = ws_box[phone]
            if _bac_probe_seat(phone, meta):
                if meta.get("u_id") and meta["u_id"] != uid:
                    with lock:
                        ws_box[phone] = (ws, meta["u_id"], meta)
                return phone, True
            return phone, False

        with ThreadPoolExecutor(max_workers=max(1, len(phones))) as ex:
            rows = list(ex.map(_one, phones))
        for phone, ok in rows:
            if not ok:
                print(f"  {C.Y}{phone} sit — game not ready{C.END}")
                _drop_ws(phone)

    def close_all(kill_ws=False):
        for feed in list(feeds.values()):
            try:
                feed.close(kill_ws=False)
            except Exception:
                pass
        if kill_ws:
            for item in list(ws_box.values()):
                try:
                    item[0].close()
                except Exception:
                    pass

    for fill in range(4):
        missing = [a for a in seats if a["phone"] not in ws_box]
        if not missing and fill:
            break
        if fill:
            print(f"  ws hold {len(ws_box)}/{len(seats)}, retry {len(missing)}")
            time.sleep(0.6 + random.random() * 0.6)
        with ThreadPoolExecutor(max_workers=max(1, len(missing) or 1)) as ex:
            list(ex.map(open_one, missing or seats))
        _probe_box()
        if len(ws_box) == len(seats):
            break

    opened = set(ws_box.keys())
    print(f"  table {len(ws_box)}/{len(seats)}")
    if len(ws_box) < len(seats):
        left = [a["phone"] for a in seats if a["phone"] not in ws_box]
        print(f"  {C.Y}no fire — ws {len(ws_box)}/{len(seats)} miss {', '.join(left)}{C.END}")
        close_all(kill_ws=False)
        return {}, [], opened, None

    complete = []
    for g in ready_groups:
        ok = [a for a in g if a["phone"] in ws_box]
        if len(ok) == len(g) and len(ok) >= 2:
            complete.append(ok)
        else:
            names = ", ".join(a["phone"] for a in g if a["phone"] not in ws_box) or "ws miss"
            print(f"  {C.Y}no fire — band incomplete {names}{C.END}")
            close_all(kill_ws=False)
            return {}, [], opened, None

    g_id = None
    fire_groups = []
    deadline = time.time() + wait_s
    wait_started = time.time()
    backup_tried = False
    last_print = 0.0
    dbg_timer = False
    while time.time() < deadline:
        snap = {}
        for phone, feed in feeds.items():
            g, t = feed.snap()
            snap[phone] = {"g": g, "t": t}
        if (
            game_mode == "baccarat" and str(game_id) == "404" and not backup_tried
            and time.time() - wait_started >= 12
            and not any(st.get("t") is not None for st in snap.values())
        ):
            backup_tried = True
            print("  [timer] launch table silent; switching to backup live table", flush=True)
            close_all(kill_ws=True)
            ws_box.clear()
            feeds.clear()
            for acc in seats:
                meta = metas.get(acc["phone"])
                if meta:
                    meta["table_id"] = "h22z8qhp17sa0vkh"
                    acc["table_id"] = "h22z8qhp17sa0vkh"
            with ThreadPoolExecutor(max_workers=max(1, len(seats))) as ex:
                list(ex.map(open_one, seats))
            _probe_box()
            continue
        counts = {}
        for st in snap.values():
            if st.get("g") and st.get("t") is not None and st["t"] >= min_timer:
                counts[st["g"]] = counts.get(st["g"], 0) + 1
        now = time.time()
        if now - last_print > 4:
            live = sum(1 for st in snap.values() if st.get("g"))
            ts_vals = [st["t"] for st in snap.values() if st.get("t") is not None]
            gs_vals = [st["g"] for st in snap.values() if st.get("g")]
            print(
                "  [standby] ws=%s live_g=%s t_n=%s t=%s g=%s"
                % (
                    len(ws_box),
                    live,
                    len(ts_vals),
                    min(ts_vals) if ts_vals else "-",
                    gs_vals[0] if gs_vals else "-",
                )
            )
            if not ts_vals and not dbg_timer and (now + wait_s - deadline) > 16:
                dbg_timer = True
                feed0 = next(iter(feeds.values()), None)
                snip = (feed0.timer_snip() if feed0 else "") or ""
                if "timer" in snip.lower():
                    print("  [standby] timer field %s" % snip[:160])
            last_print = now
        good = []
        best_g = None
        tmin = None
        if counts:
            best_g = max(counts, key=counts.get)
            for g in complete:
                ok = True
                tmin_g = None
                for acc in g:
                    st = snap.get(acc["phone"])
                    if not st or st.get("g") != best_g:
                        ok = False
                        break
                    if st.get("t") is None or st["t"] < min_timer:
                        ok = False
                        break
                    tmin_g = st["t"] if tmin_g is None else min(tmin_g, st["t"])
                if ok:
                    good.append(g)
                    tmin = tmin_g if tmin is None else min(tmin, tmin_g)
        fire_min = 6
        all_hot = True
        tmin_f = None
        g_ok = None
        for acc in seats:
            st = snap.get(acc["phone"]) or {}
            t = st.get("t")
            g = st.get("g")
            if t is None or g is None:
                all_hot = False
                break
            if g_ok is None:
                g_ok = g
            elif str(g) != str(g_ok):
                all_hot = False
                break
            if t < fire_min:
                all_hot = False
                break
            tmin_f = t if tmin_f is None else min(tmin_f, t)
        if all_hot and g_ok and tmin_f is not None:
            g_id = g_ok
            fire_groups = complete
            print(
                f"  [timer] TABLE OPEN g={g_id} t={tmin_f} seats={len(seats)}/{len(seats)} — FIRE"
            )
            break
        time.sleep(0.02)

    result = None
    bet_results = {}
    fire_accs = [a for g in fire_groups for a in g if _bac_allin_amt(a) >= 10]
    if not g_id or not fire_accs:
        print(f"  {C.Y}No synced window. Sit this round.{C.END}")
        close_all()
        return {}, [], opened, None

    n = len(fire_accs)
    barrier = threading.Barrier(n)
    ack_from = {}

    def send_one(acc):
        phone = acc["phone"]
        if phone not in ws_box or phone not in feeds:
            try:
                barrier.abort()
            except Exception:
                pass
            return phone, False
        ws, uid, meta = ws_box[phone]
        amt = _bac_allin_amt(acc)
        ack_from[phone] = feeds[phone].mark()
        try:
            barrier.wait(timeout=0.6)
        except Exception:
            return phone, False
        try:
            ws.send(_build_bet_xml(meta["table_id"], g_id, uid, amt, sides[phone], game_mode=game_mode))
            return phone, True
        except Exception as e:
            print(f"  {C.R}{phone} send fail: {e}{C.END}")
            return phone, False

    sent = {}
    with ThreadPoolExecutor(max_workers=max(2, n)) as ex:
        futs = [ex.submit(send_one, acc) for acc in fire_accs]
        for fut in as_completed(futs):
            try:
                phone, ok = fut.result()
                sent[phone] = ok
            except Exception:
                pass

    def conf_one(acc):
        phone = acc["phone"]
        if not sent.get(phone):
            return phone, False
        ws, uid, meta = ws_box[phone]
        amt = _bac_allin_amt(acc)
        ok = _confirm_lock(
            ws, meta["table_id"], g_id, uid, amt, sides[phone], phone,
            timeout=2.0, feed=feeds.get(phone), start_idx=ack_from.get(phone, 0),
            jsession=meta.get("jsession"), proxy=acc.get("proxy"),
            old_bal=acc.get("balance"),
            skip_fallback=(game_mode == "topcard"),
        )
        return phone, ok

    with ThreadPoolExecutor(max_workers=max(2, n)) as ex:
        futs = [ex.submit(conf_one, acc) for acc in fire_accs]
        for fut in as_completed(futs):
            try:
                phone, ok = fut.result()
                bet_results[phone] = ok
            except Exception:
                pass

    def _timer_left():
        ts = []
        for a in fire_accs:
            feed = feeds.get(a["phone"])
            if not feed:
                continue
            g, t = feed.snap()
            if g == g_id and t is not None and t > 0:
                ts.append(t)
        return min(ts) if ts else -1

    def _wallet_miss():
        miss = [
            a for a in fire_accs
            if not bet_results.get(a["phone"])
        ]
        if not miss:
            return []
        def _wal(acc):
            phone = acc["phone"]
            js = ws_box[phone][2].get("jsession") if phone in ws_box else None
            js = js or acc.get("jsession")
            return acc, get_pp_wallet_balance(js, acc.get("proxy"))
        still = []
        with ThreadPoolExecutor(max_workers=max(2, len(miss))) as ex:
            rows = list(ex.map(_wal, miss))
        cand = []
        for acc, bal in rows:
            if bal is not None and bal < acc["balance"] - 3:
                cand.append((acc, bal))
            elif (
                sent.get(acc["phone"])
                and bal is not None
                and bal > acc["balance"] + 5
            ):
                bet_results[acc["phone"]] = True
                print(f"  {acc['phone']} wallet {acc['balance']:.0f}->{bal:.0f} paid")
            else:
                still.append(acc)
        if cand:
            time.sleep(0.3)
            with ThreadPoolExecutor(max_workers=max(2, len(cand))) as ex:
                rows2 = list(ex.map(_wal, [a for a, _ in cand]))
            hit = {a["phone"]: b for a, b in rows2}
            for acc, bal0 in cand:
                bal1 = hit.get(acc["phone"])
                if bal1 is not None and bal1 < acc["balance"] - 3:
                    bet_results[acc["phone"]] = True
                    print(f"  {acc['phone']} wallet {acc['balance']:.0f}->{bal1:.0f} locked")
                else:
                    still.append(acc)
        return still

    miss = _wallet_miss()
    for _try in range(2):
        if not miss:
            break
        time.sleep(0.2)
        miss = _wallet_miss()

    wave = 0
    while True:
        miss = [a for a in fire_accs if not bet_results.get(a["phone"])]
        tleft = _timer_left()
        if not miss or tleft < 8 or wave >= 8:
            break
        wave += 1
        print(f"  {C.Y}resend {len(miss)} t={tleft}{C.END}")
        for acc in miss:
            phone = acc["phone"]
            if phone not in ws_box:
                print(f"  {C.Y}{phone} miss — no ws{C.END}")
                continue
            ws, uid, meta = ws_box[phone]
            if not _pp_table_ping(ws, meta.get("table_id")):
                ws2, uid2 = _prep_ws_uid(meta, phone, acc)
                if ws2:
                    ws_box[phone] = (ws2, uid2 or uid, meta)
                    ws, uid = ws2, uid2 or uid
                    print(f"  {C.Y}{phone} ws reconnect{C.END}")
            amt = _bac_allin_amt(acc)
            try:
                if phone in feeds:
                    ack_from[phone] = feeds[phone].mark()
                ws.send(_build_bet_xml(meta["table_id"], g_id, uid, amt, sides[phone], game_mode=game_mode))
                sent[phone] = True
            except Exception as e:
                print(f"  {C.R}{phone} resend fail: {e}{C.END}")
        with ThreadPoolExecutor(max_workers=max(2, len(miss))) as ex:
            futs = [ex.submit(conf_one, acc) for acc in miss]
            for fut in as_completed(futs):
                try:
                    phone, ok = fut.result()
                    if ok:
                        bet_results[phone] = True
                except Exception:
                    pass
        miss = _wallet_miss()
        for _try in range(4):
            if not miss:
                break
            time.sleep(0.25)
            miss = _wallet_miss()

    if any(bet_results.get(a["phone"]) for a in fire_accs) or any(sent.get(a["phone"]) for a in fire_accs):
        print("  [settling] wait gameresult...")
        result = None
        idx = {p: ack_from.get(p, feeds[p].mark()) if p in feeds else 0 for p in feeds}
        end = time.time() + 36
        last_wal = 0.0
        saw_drop = set()
        settled = False
        while time.time() < end and not settled:
            for p, feed in list(feeds.items()):
                batch, idx[p] = feed.since(idx.get(p, 0))
                for msg in batch:
                    parsed = _bac_parse_result(msg)
                    if parsed and not result:
                        result = parsed
                        print(f"  [result] {parsed}")
            now = time.time()
            if now - last_wal >= 1.0:
                last_wal = now

                def _wb(acc):
                    meta = (ws_box.get(acc["phone"]) or (None, None, {}))[2]
                    js = (meta or {}).get("jsession") or acc.get("jsession")
                    return acc, get_pp_wallet_balance(js, acc.get("proxy"))

                with ThreadPoolExecutor(max_workers=max(2, len(fire_accs))) as ex:
                    rows = list(ex.map(_wb, fire_accs))
                n_paid = 0
                n_back = 0
                n_lock = 0
                for acc, bal in rows:
                    if bal is None:
                        continue
                    pre = float(acc.get("balance") or 0)
                    if bal < pre - 3:
                        saw_drop.add(acc["phone"])
                    if bal > pre + 5:
                        n_paid += 1
                    elif pre >= 10 and bal < 10:
                        n_lock += 1
                    elif acc["phone"] in saw_drop and abs(bal - pre) <= 5:
                        n_back += 1
                if n_paid >= 1:
                    if not result:
                        result = "ok"
                    settled = True
                    break
                if saw_drop and n_back == len(fire_accs):
                    result = "tie"
                    settled = True
                    break
            time.sleep(0.12)
        if not result:
            print(f"  {C.Y}no gameresult packet, wallet poll anyway{C.END}")
        time.sleep(0.5)

    close_all(kill_ws=False)
    return bet_results, fire_groups, opened, result


def run_baccarat_merge(cfg, phones=None, workers=None, max_diff=None, extra_acc=None, max_bal=None, game_engine="pp"):
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    if extra_acc:
        for row in extra_acc:
            k = phone_key((row or {}).get("phone") or "")
            if not k:
                continue
            cur = dict(all_acc.get(k) or {})
            if row.get("password"):
                cur["password"] = row["password"]
            if row.get("token"):
                cur["token"] = row["token"]
            if row.get("suid"):
                cur["suid"] = row["suid"]
            if row.get("device_id"):
                cur["device_id"] = row["device_id"]
            if row.get("session"):
                cur["session"] = row["session"]
            if row.get("proxy"):
                cur["proxy"] = row["proxy"]
            if row.get("ip"):
                cur["ip"] = row["ip"]
            cur["phone"] = row.get("phone") or cur.get("phone") or k
            all_acc[k] = cur
    auto = phones is not None
    if auto:
        phones = list(dict.fromkeys(phone_key(p) for p in phones if p))
        if len(phones) < 2:
            print(f"{C.R}Need at least 2 accounts{C.END}")
            return []
        workers = max(1, min(32, int(workers or min(16, len(phones))), len(phones)))
        max_diff = 500.0 if max_diff is None else max(0.0, float(max_diff))
        max_bal = 5000.0 if max_bal is None else max(10.0, float(max_bal))
    else:
        print(f"""
{C.M}{'KING MIDAS FAN TAN EXPERT PYRAMID' if game_engine == 'fantan' else ('EVO NO COMMISSION BACCARAT PYRAMID' if game_engine == 'evo' else ('FOOTBALL BLITZ TOP CARD PYRAMID' if game_engine == 'topcard' else ('PP SPEED BACCARAT 1 PYRAMID' if game_engine == 'pp_speed' else 'BACCARAT PYRAMID')))}  (all-in, same as coin toss){C.END}
  {'Expert table only: minimum 150, half Odd / half Even.' if game_engine == 'fantan' else 'Empty (<10) skip.'} Scan all bals first. Same-amount tables plus every close pair
  within max diff. All matched groups fire on the same game (barrier + thread pool).
  {'Half Odd / Even per Expert group.' if game_engine == 'fantan' else 'Half Player / Banker per group.'} Hit max → winner.txt.
  Scan uses saved tokens. No CF.
  Live bals auto-write {HAS_BALANCE_FILE} after every round.
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt (tokened only)
  {C.G}[4]{C.END} merge_left.txt
""")
        choice = input(f"{C.Y}Account source [2/3/4] (3): {C.END}").strip() or "3"
        phones = []

        if choice == "2":
            print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
            while True:
                line = input().strip()
                if not line:
                    break
                phones.append(phone_key(line.split("|")[0].split(":")[0]))
        elif choice == "4":
            if not os.path.exists(MERGE_LEFT_FILE):
                print(f"{C.R}{MERGE_LEFT_FILE} missing{C.END}")
                return
            with open(MERGE_LEFT_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    phones.append(phone_key(line.split("|")[0]))
        else:
            raw = [phone_key(a["phone"]) for a in load_accounts()]
            skipped = 0
            for p in raw:
                if _account_has_token(p, all_acc.get(p)):
                    phones.append(p)
                else:
                    skipped += 1
            if skipped:
                print(f"  skip {skipped} with no saved token")

        if len(phones) < 2:
            print(f"{C.R}Need at least 2 accounts{C.END}")
            return []

        try:
            default_workers = min(8, max(2, len(phones)))
            workers = int(input(f"{C.C}Concurrent (1-8) [{default_workers}]: {C.END}").strip() or str(default_workers))
            workers = max(1, min(8, workers))
            max_diff = float(input(f"{C.C}Max pair difference [500]: {C.END}").strip() or "500")
            max_diff = max(0.0, max_diff)
            max_bal = float(input(f"{C.C}Max balance winner.txt [5000]: {C.END}").strip() or "5000")
        except Exception:
            print(f"{C.R}Invalid input{C.END}")
            return

    print(
        f"{C.G}{len(phones)} accounts | concurrent {workers} | max diff {max_diff:.0f} (all-in, fire together){C.END}"
    )
    proxy = load_proxy()

    print(f"  {C.Y}Scanning balances (saved token only, no CF)...{C.END}")
    logged = {}
    active = []
    empty_n = 0
    win_n = 0
    fail_n = 0
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    json_acc = load_accounts_json()
    scan_n = min(12, max(4, len(phones)))
    scan_waves = 2
    scan_options = {}
    if game_engine in ("evo", "pp_speed", "topcard", "fantan"):
        scan_waves = 2 if game_engine == "pp_speed" else 1
        scan_options = {
            "max_attempts": 2,
            "balance_timeout": 7,
            "balance_retries": 1,
            "relogin_limit": 0,
        }
        recovery = "; failed accounts get 3 extra attempts at 12s" if game_engine == "pp_speed" else ""
        print(f"  {C.C}Option 10 fast scan: 2 attempts, 7s timeout, token only (no CF){recovery}{C.END}")
    pending = list(phones)
    for wave in range(scan_waves):
        if not pending:
            break
        if wave:
            print(f"  {C.Y}scan retry wave {wave + 1} n={len(pending)}{C.END}")
            time.sleep(0.8)
        wave_options = dict(scan_options)
        if wave and game_engine == "pp_speed":
            wave_options.update({"max_attempts": 3, "balance_timeout": 12})
        still = []
        with ThreadPoolExecutor(max_workers=scan_n) as ex:
            futs = {
                ex.submit(scan_merge_account, p, all_acc, proxy, cfg, json_acc, **wave_options): p
                for p in pending
            }
            for fut in as_completed(futs):
                p = futs[fut]
                try:
                    res = fut.result()
                except Exception as e:
                    print(f"  {C.R}{p} scan error: {e}{C.END}")
                    still.append(p)
                    continue
                if not res:
                    still.append(p)
                    continue
                logged[res["phone"]] = res
                if res["balance"] >= max_bal:
                    save_winner(res["phone"], res["balance"])
                    win_n += 1
                elif res["balance"] >= (150 if game_engine == "fantan" else 10):
                    active.append(res)
                else:
                    empty_n += 1
        pending = [p for p in still if phone_key(p) not in logged]
    fail_n = len(pending)
    for p in pending:
        print(f"  {C.R}{p} scan fail after retry{C.END}")

    print(f"\n{C.M}SCAN{C.END}")
    print(f"  scanned {len(logged)}  pool {len(active)}  empty {empty_n}  already-max {win_n}  fail {fail_n}")
    _bac_print_bands(active, max_diff, max_bal, stuck_fallback=(game_engine == "pp_speed"))

    known_bal = {phone_key(p): res["balance"] for p, res in logged.items()}

    def flush_has_balance():
        for a in active:
            known_bal[phone_key(a["phone"])] = a["balance"]
        rows = write_has_balance(known_bal)
        print(f"  {C.G}{HAS_BALANCE_FILE} {len(rows)} with money{C.END}")

    def show_final():
        for a in active:
            ws = a.pop("pp_ws", None)
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass
        left = [a for a in active if a["balance"] >= 10]
        print(f"\n{C.M}MERGE DONE{C.END}")
        print(f"  pool-left {len(left)}  empty {empty_n}  winners {win_n}  fail {fail_n}")
        flush_has_balance()
        if left:
            left.sort(key=lambda x: -x["balance"])
            prev = {}
            if os.path.exists(MERGE_LEFT_FILE):
                try:
                    with open(MERGE_LEFT_FILE, "r", encoding="utf-8") as f:
                        for line in f:
                            line = (line or "").strip()
                            if not line or line.startswith("#"):
                                continue
                            p = phone_key(line.split("|")[0])
                            if not p:
                                continue
                            try:
                                prev[p] = float(line.split("|")[1])
                            except Exception:
                                prev[p] = 0.0
                except Exception:
                    prev = {}
            this_run = set(phone_key(a["phone"]) for a in active)
            for p in this_run:
                prev.pop(p, None)
            for a in left:
                prev[phone_key(a["phone"])] = float(a["balance"])
            rows = sorted(prev.items(), key=lambda kv: -kv[1])
            with open(MERGE_LEFT_FILE, "w", encoding="utf-8") as f:
                for p, bal in rows:
                    if bal >= 10:
                        f.write("%s|%.2f\n" % (p, bal))
            show = left[:40]
            for a in show:
                print(f"  {a['phone']}: {a['balance']:.2f}")
            if len(left) > 40:
                print(f"  ... +{len(left) - 40} more")
            print(f"  leftover saved {MERGE_LEFT_FILE} ({len(rows)} total)")
        return left

    if len(active) < 2:
        print(f"{C.Y}Not enough accounts to pair{C.END}")
        return show_final()

    if not auto:
        go = input(f"{C.Y}Start merge? [Y/n]: {C.END}").strip().lower()
        if go in ("n", "no"):
            return show_final()

    if game_engine in ("evo", "fantan"):
        engine_label = "Fan Tan" if game_engine == "fantan" else "EVO"
        if game_engine == "fantan":
            ensure_kingmidas_fantan_module()
            from kingmidas_fantan import play_groups, FANTAN_MODULE_VERSION, close_sessions
            engine_version = FANTAN_MODULE_VERSION
        else:
            ensure_evo_baccarat_module()
            from evo_baccarat import play_groups_browser as play_groups, EVO_MODULE_VERSION
            engine_version = EVO_MODULE_VERSION

        print(f"  {C.C}{engine_label} engine {engine_version}{C.END}")
        round_num = 0
        empty_streak = 0
        while len(active) >= 2:
            min_balance = 150 if game_engine == "fantan" else 10
            active = [a for a in active if a["balance"] >= min_balance and not a.get("pp_dead")]
            if len(active) < 2:
                break
            round_num += 1
            if round_num > 24:
                print(f"{C.Y}stopped after 24 rounds{C.END}")
                break

            miss = [a for a in active if a.get("missed_fire")]
            for acc in miss:
                print(f"  {C.Y}{acc['phone']} sit bal={acc['balance']:.2f} (missed last {engine_label} bet){C.END}")
                acc["missed_fire"] = False
            alive = [a for a in active if a not in miss]
            if len(alive) < 2:
                break

            bands, sit_band, kind = _bac_pick_bands(alive, max_diff)
            if kind != "same":
                print(f"  {C.C}{kind}{C.END}")
            if sit_band:
                print(f"  sit {len(sit_band)} (waiting / odd)")
            if not bands:
                print(f"  {C.Y}No pair within max diff {max_diff:.0f}. Stop.{C.END}")
                break

            involved = []
            seen = set()
            for group in bands:
                for acc in group:
                    if acc["phone"] not in seen:
                        involved.append(acc)
                        seen.add(acc["phone"])
            print(f"\n{C.M}=== {engine_label.upper()} ROUND {round_num} | {len(involved)} seats | {len(bands)} bands | pool {len(active)} ==={C.END}")
            for group in bands:
                amounts = [_bac_allin_amt(acc) for acc in group]
                sides = _bac_group_sides(group) or {}
                player_count = sum(1 for acc in group if sides.get(acc["phone"]) == "0")
                side_names = ("Odd", "Even") if game_engine == "fantan" else ("Player", "Banker")
                print(
                    f"  {C.G}all-in {min(amounts)}-{max(amounts)} | "
                    f"{side_names[0]} {player_count} / {side_names[1]} {len(group) - player_count}{C.END}"
                )

            hold = set(acc["phone"] for acc in involved)
            for acc in active:
                if acc["phone"] not in hold and acc.get("ip"):
                    _bac_free_ip(acc, used_ips)

            old_bals = {acc["phone"]: float(acc.get("balance") or 0) for acc in involved}
            unresolved = []
            try:
                if game_engine == "fantan":
                    bet_results, round_result, unresolved = play_groups(bands, workers=workers)
                else:
                    bet_results, round_result = play_groups(bands, workers=workers)
            except Exception as exc:
                print(f"  {C.R}{engine_label} round error: {exc}{C.END}")
                bet_results, round_result = {acc["phone"]: False for acc in involved}, ""

            if round_result:
                print(f"  {C.C}{engine_label} result: {round_result}{C.END}")
            confirmed = sum(1 for value in bet_results.values() if value)
            print(f"  {engine_label} accepted {confirmed}/{len(involved)}")
            if unresolved and game_engine == "fantan":
                for message in unresolved:
                    print(f"  {C.Y}{message}{C.END}")
                if any("Settlement not confirmed" in message for message in unresolved):
                    print(f"  {C.R}Fan Tan stopped: accepted bet has unconfirmed settlement.{C.END}")
                    break
            if confirmed == 0:
                empty_streak += 1
                for acc in involved:
                    acc["missed_fire"] = True
                if empty_streak >= 5:
                    print(f"  {C.Y}5 empty {engine_label} rounds. Stop.{C.END}")
                    break
                time.sleep(2)
                continue
            empty_streak = 0

            moved = []
            stuck = []
            for acc in involved:
                previous = old_bals.get(acc["phone"], 0.0)
                if abs(float(acc.get("balance") or 0) - previous) > 0.75:
                    moved.append(acc)
                    acc["missed_fire"] = False
                else:
                    stuck.append(acc)
            if not moved and round_result in ("tie", "equal", "draw"):
                print(f"  {C.G}EVO tie — wallets returned{C.END}")
                for acc in involved:
                    acc["missed_fire"] = False
            else:
                for acc in involved:
                    acc["missed_fire"] = not bool(bet_results.get(acc["phone"])) or acc in stuck
                if stuck:
                    print(f"  {C.Y}EVO unchanged / missed: {', '.join(a['phone'] for a in stuck)}{C.END}")

            balance_changes = {}
            for acc in involved:
                known_bal[phone_key(acc["phone"])] = acc["balance"]
                balance_changes[acc["phone"]] = {"balance": acc["balance"]}
            try:
                update_accounts_json(balance_changes)
            except Exception:
                pass

            still = []
            for acc in active:
                known_bal[phone_key(acc["phone"])] = acc["balance"]
                if acc["balance"] >= max_bal:
                    save_winner(acc["phone"], acc["balance"])
                    win_n += 1
                    _bac_free_ip(acc, used_ips)
                elif acc["balance"] >= 10 and not acc.get("pp_dead"):
                    still.append(acc)
                else:
                    empty_n += 1
                    _bac_free_ip(acc, used_ips)
            active = still
            print(f"  {C.C}pool {len(active)}  winners {win_n}  empty {empty_n}{C.END}")
            flush_has_balance()
        if game_engine == "fantan":
            close_sessions()
        return show_final()

    game_id = "4001" if game_engine == "topcard" else ("402" if game_engine == "pp_speed" else "404")
    round_num = 0
    empty_streak = 0

    while len(active) >= 2:
        active = [a for a in active if a["balance"] >= 10 and not a.get("pp_dead")]
        if len(active) < 2:
            break
        round_num += 1
        if round_num > 24:
            print(f"{C.Y}stopped after 24 rounds{C.END}")
            break

        miss = [a for a in active if a.get("missed_fire")]
        for acc in miss:
            print(
                f"  {C.Y}{acc['phone']} sit bal={acc['balance']:.2f} (missed last bet){C.END}"
            )
            acc["missed_fire"] = False
        alive = [a for a in active if a not in miss]
        if len(alive) < 2:
            break

        bands, sit_band, kind = _bac_pick_bands(
            alive, max_diff, stuck_fallback=(game_engine == "pp_speed")
        )
        if kind != "same":
            print(f"  {C.C}{kind}{C.END}")
        if sit_band:
            print(f"  sit {len(sit_band)} (waiting / odd)")
        if not bands:
            print(f"  {C.Y}No pair within max diff {max_diff:.0f}. Stop.{C.END}")
            break

        involved = []
        seen = set()
        for g in bands:
            for acc in g:
                if acc["phone"] not in seen:
                    involved.append(acc)
                    seen.add(acc["phone"])

        t_start = time.time()
        print(
            f"\n{C.M}=== ROUND {round_num} | {len(involved)} seats | {len(bands)} bands | pool {len(active)} ==={C.END}"
        )
        for g in bands:
            bals = [float(a.get("balance") or 0) for a in g]
            print(
                f"  {C.G}band {min(bals):.2f}-{max(bals):.2f} n={len(g)} all-in{C.END}"
            )
            sm = _bac_group_sides(g)
            n_p = sum(1 for a in g if sm and sm.get(a["phone"]) == "0")
            amts = sorted(set(_bac_allin_amt(a) for a in g))
            amt_s = str(amts[0]) if len(amts) == 1 else "%s-%s" % (amts[0], amts[-1])
            print(f"  all-in {amt_s}  Player {n_p} / Banker {len(g) - n_p}")

        hold = set(acc["phone"] for acc in involved)
        for acc in active:
            if acc["phone"] not in hold and acc.get("ip"):
                _bac_free_ip(acc, used_ips)

        metas = {}

        def _take_meta(fut, acc):
            try:
                phone, meta = fut.result()
            except Exception as e:
                print(f"  {C.R}{acc['phone']} connect error: {e}{C.END}")
                return
            if meta:
                meta["proxy"] = acc.get("proxy")
                if acc.get("u_id") and not meta.get("u_id"):
                    meta["u_id"] = acc["u_id"]
                metas[phone] = meta
                acc["_js403"] = 0
            elif acc.get("pp_dead"):
                _bac_drop_game(acc)

        for fill in range(3):
            missed = [
                a for a in involved
                if not metas.get(a["phone"]) and not a.get("pp_dead")
            ]
            if not missed:
                break
            if fill:
                print(f"  hold {len(metas)}/{len(involved)}, retry {len(missed)}")
                time.sleep(0.8)
            tag = str(round_num) if fill == 0 else "%sr%s" % (round_num, fill)
            with ThreadPoolExecutor(max_workers=min(workers, len(missed))) as ex:
                futs = {
                    ex.submit(
                        connect_one_game, acc, game_id, cfg, fill > 0, tag,
                        used_ips, ip_lock, proxy,
                    ): acc
                    for acc in missed
                }
                for fut in as_completed(futs):
                    _take_meta(fut, futs[fut])

        print(f"  [timer] game session in {time.time() - t_start:.1f}s ({len(metas)}/{len(involved)})")
        if any(a.get("pp_dead") for a in involved):
            dead = [a["phone"] for a in involved if a.get("pp_dead")]
            print(f"  drop {', '.join(dead)}")
            active = [a for a in active if not a.get("pp_dead")]
        if len(metas) < len(involved):
            left = [a["phone"] for a in involved if not metas.get(a["phone"])]
            print(f"  {C.Y}no fire — {len(metas)}/{len(involved)}  miss {', '.join(left)}{C.END}")
            empty_streak += 1
            if empty_streak >= 8:
                print(f"  {C.Y}table never full. Stop.{C.END}")
                break
            time.sleep(2)
            continue

        print(f"  {C.G}{len(involved)} connected{C.END}")
        bet_results, fire_groups, opened, round_result = _bac_synced_round(
            bands, metas, game_id=game_id, cfg=cfg, used_ips=used_ips, ip_lock=ip_lock
        )
        for acc in involved:
            if acc["phone"] not in opened and acc.get("pp_dead"):
                _bac_drop_game(acc)

        fire_accs = [a for g in fire_groups for a in g]
        if not fire_accs:
            empty_streak += 1
            if empty_streak >= 5:
                print(f"  {C.Y}5 empty rounds. Stop.{C.END}")
                break
            time.sleep(2)
            continue
        empty_streak = 0

        time.sleep(0.8)

        def fallback_one(acc):
            if bet_results.get(acc["phone"]):
                return
            if acc["phone"] not in metas:
                return
            bal = get_pp_wallet_balance(acc.get("jsession"), acc.get("proxy"))
            if bal is not None and bal < acc["balance"] - 5:
                bet_results[acc["phone"]] = True
                acc["missed_fire"] = False
                print(f"  {acc['phone']} balance {acc['balance']:.0f} -> {bal:.0f} — bet accepted")

        with ThreadPoolExecutor(max_workers=min(workers, len(involved))) as ex:
            list(ex.map(fallback_one, involved))

        confirmed = sum(1 for v in bet_results.values() if v)
        old_bals = {acc["phone"]: acc["balance"] for acc in involved}
        _bac_refresh_pp(
            involved, metas, old_bals=old_bals, polls=28, delay=1.0,
            result=round_result,
        )
        _bac_reconcile_settled_bets(involved, old_bals, bet_results)
        _bac_reconcile_hall(involved)
        confirmed = sum(1 for v in bet_results.values() if v)
        if confirmed != len(bet_results):
            print(f"  {C.Y}locked {confirmed}/{len(bet_results)} after settlement{C.END}")
        moved = []
        stuck = []
        for acc in involved:
            prev = float(old_bals.get(acc["phone"], acc.get("balance") or 0))
            if abs(float(acc.get("balance") or 0) - prev) > 5:
                moved.append(acc)
                acc["missed_fire"] = False
            else:
                stuck.append(acc)
        if not moved:
            if confirmed == 0:
                print(f"  {C.Y}no locks — drop table session, retry next round{C.END}")
                for acc in fire_accs:
                    acc["missed_fire"] = True
                    _bac_drop_game(acc)
            else:
                print(f"  {C.G}void/tie — wallets unchanged, keep table session{C.END}")
                for acc in fire_accs:
                    acc["missed_fire"] = False
        else:
            for acc in fire_accs:
                if acc in stuck:
                    acc["missed_fire"] = True
                else:
                    acc["missed_fire"] = False
            if stuck:
                print(
                    f"  {C.Y}missed bet {', '.join(a['phone'] for a in stuck)}{C.END}"
                )

        for g in fire_groups:
            line = " | ".join("%s: %.2f" % (a["phone"], a["balance"]) for a in g)
            print(f"  {line}")

        balance_changes = {}
        for a in involved:
            known_bal[phone_key(a["phone"])] = a["balance"]
            balance_changes[a["phone"]] = {"balance": a["balance"]}
        try:
            update_accounts_json(balance_changes)
        except Exception:
            pass

        still = []
        for a in active:
            known_bal[phone_key(a["phone"])] = a["balance"]
            if a["balance"] >= max_bal:
                save_winner(a["phone"], a["balance"])
                win_n += 1
                _bac_free_ip(a, used_ips)
            elif a["balance"] >= 10 and not a.get("pp_dead"):
                still.append(a)
            else:
                empty_n += 1
                _bac_free_ip(a, used_ips)
        active = still
        print(f"  {C.C}pool {len(active)}  winners {win_n}  empty {empty_n}{C.END}")
        flush_has_balance()

    return show_final()


def _rl_build_bet_xml(table_id, g_id, u_id, amount, bc):
    ts = str(int(time.time() * 1000))
    return (
        f'<command channel="table-{table_id}">'
        f'<lpbet gm="roulette_desktop" gId="{g_id}" uId="{u_id}" ck="{ts}"  >'
        f'<bet amt="{int(amount)}" bc="{bc}" ck="{ts}"/>'
        f"</lpbet></command>"
    )


def _rl_parse_result(text):
    if not isinstance(text, str) or "gameresult" not in text.lower():
        return None
    m = re.search(r'"score"\s*:\s*"(\d+)"', text)
    if not m:
        return None
    n = int(m.group(1))
    if n == 0:
        return "zero"
    if 1 <= n <= 12:
        return "1st"
    if 13 <= n <= 24:
        return "2nd"
    if 25 <= n <= 36:
        return "3rd"
    return str(n)


def _rl_same_amt_bands(accs):
    by_amt = {}
    for acc in accs or []:
        k = int(float(acc.get("balance") or 0) + 1e-9)
        if k < 10:
            continue
        by_amt.setdefault(k, []).append(acc)
    fight, sit = [], []
    for k in sorted(by_amt.keys(), reverse=True):
        g = list(by_amt[k])
        rem = len(g) % 3
        if rem:
            sit.extend(g[-rem:])
            g = g[:-rem]
        if len(g) >= 3:
            fight.append(g)
    return fight, sit


def _rl_closest_trio(accs, max_diff):
    items = [a for a in (accs or []) if float(a.get("balance") or 0) >= 10]
    cap = float(max_diff or 0) + 0.001
    best = None
    n = len(items)
    for i in range(n):
        bi = float(items[i].get("balance") or 0)
        for j in range(i + 1, n):
            bj = float(items[j].get("balance") or 0)
            for k in range(j + 1, n):
                bk = float(items[k].get("balance") or 0)
                hi = max(bi, bj, bk)
                lo = min(bi, bj, bk)
                d = hi - lo
                if d > cap:
                    continue
                if best is None or d < best[0] or (abs(d - best[0]) < 1e-9 and lo < best[1]):
                    best = (d, lo, i, j, k)
    if best is None:
        return None, items
    i, j, k = best[2], best[3], best[4]
    pick = {i, j, k}
    trio = [items[i], items[j], items[k]]
    sit = [items[t] for t in range(n) if t not in pick]
    return trio, sit


def _rl_pick_bands(alive, max_diff):
    same, sit = _rl_same_amt_bands(alive)
    if same:
        same.sort(key=lambda g: (-len(g), -float(g[0].get("balance") or 0)))
        wait = list(sit)
        for g in same[1:]:
            wait.extend(g)
        return [same[0]], wait, "same"
    trio, wait = _rl_closest_trio(alive, max_diff)
    if trio:
        bals = [float(a.get("balance") or 0) for a in trio]
        return [trio], wait, "ladder %.0f-%.0f (diff %.0f)" % (
            min(bals), max(bals), max(bals) - min(bals),
        )
    return [], wait, "stop"


def _rl_split_trios(group):
    rows = list(group or [])
    out = []
    while len(rows) >= 3:
        out.append(rows[:3])
        rows = rows[3:]
    return out


def _rl_group_dozens(trio):
    ordered = sorted(trio, key=lambda a: str(a.get("phone") or ""))
    if len(ordered) != 3:
        return None
    sides = {}
    for acc, (bc, label) in zip(ordered, RL_DOZENS):
        sides[acc["phone"]] = (bc, label)
        acc["_rl_bc"] = bc
        acc["_rl_label"] = label
    return sides


def _rl_print_bands(active, max_diff, max_bal):
    bands, sit, kind = _rl_pick_bands(active, max_diff)
    print(f"  pool {len(active)}  (max diff {max_diff:.0f} / max {max_bal:.0f} / all-in dozens)")
    for g in bands:
        bals = [float(a.get("balance") or 0) for a in g]
        print(f"    band {min(bals):.0f}-{max(bals):.0f}   n={len(g)}  {kind}")
    if sit:
        print(f"    sit {len(sit)} (waiting / not-3)")


def _rl_synced_round(groups, metas, min_timer=6, wait_s=80):
    seats = []
    sides = {}
    seen = set()
    ready_groups = []
    for group in groups:
        sm = _rl_group_dozens(group)
        if not sm:
            continue
        ready_groups.append(list(group))
        for acc in group:
            phone = acc["phone"]
            if phone in seen:
                continue
            seen.add(phone)
            seats.append(acc)
            sides[phone] = sm[phone]

    lock = threading.Lock()
    ws_box = {}
    feeds = {}

    def open_one(acc):
        phone = acc["phone"]
        if phone in ws_box:
            return
        meta = metas.get(phone)
        if not meta:
            return
        meta["ws_q"] = meta.get("ws_q") or "version=3"
        ws, uid = _prep_ws_uid(meta, phone, acc)
        if not ws:
            return
        feed = _BacWsFeed(ws, phone, meta.get("table_id"))
        with lock:
            ws_box[phone] = (ws, uid, meta)
            feeds[phone] = feed

    def _drop_ws(phone):
        try:
            if phone in feeds:
                feeds[phone].close(kill_ws=False)
        except Exception:
            pass
        ws_box.pop(phone, None)
        feeds.pop(phone, None)

    def _probe_box():
        phones = list(ws_box.keys())

        def _one(phone):
            ws, uid, meta = ws_box[phone]
            if _bac_probe_seat(phone, meta):
                if meta.get("u_id") and meta["u_id"] != uid:
                    with lock:
                        ws_box[phone] = (ws, meta["u_id"], meta)
                return phone, True
            return phone, False

        with ThreadPoolExecutor(max_workers=max(1, len(phones))) as ex:
            rows = list(ex.map(_one, phones))
        for phone, ok in rows:
            if not ok:
                print(f"  {C.Y}{phone} sit — game not ready{C.END}")
                _drop_ws(phone)

    def close_all(kill_ws=False):
        for feed in list(feeds.values()):
            try:
                feed.close(kill_ws=False)
            except Exception:
                pass
        if kill_ws:
            for item in list(ws_box.values()):
                try:
                    item[0].close()
                except Exception:
                    pass

    for fill in range(4):
        missing = [a for a in seats if a["phone"] not in ws_box]
        if not missing and fill:
            break
        if fill:
            print(f"  ws hold {len(ws_box)}/{len(seats)}, retry {len(missing)}")
            time.sleep(0.6 + random.random() * 0.6)
        with ThreadPoolExecutor(max_workers=max(1, len(missing) or 1)) as ex:
            list(ex.map(open_one, missing or seats))
        _probe_box()
        if len(ws_box) == len(seats):
            break

    opened = set(ws_box.keys())
    print(f"  table {len(ws_box)}/{len(seats)}")
    complete = []
    for g in ready_groups:
        ok = [a for a in g if a["phone"] in ws_box]
        if len(ok) == 3:
            complete.append(ok)
        else:
            names = ", ".join(a["phone"] for a in g if a["phone"] not in ws_box) or "ws miss"
            print(f"  {C.Y}sit trio incomplete {names}{C.END}")
    if not complete:
        print(f"  {C.Y}no fire — no complete trio{C.END}")
        close_all(kill_ws=False)
        return {}, [], opened, None

    g_id = None
    fire_groups = []
    deadline = time.time() + wait_s
    last_print = 0.0
    fire_seats = [a for g in complete for a in g]
    fire_min = 12
    while time.time() < deadline:
        snap = {}
        for phone, feed in feeds.items():
            g, t = feed.snap()
            snap[phone] = {"g": g, "t": t}
        now = time.time()
        if now - last_print > 4:
            live = sum(1 for st in snap.values() if st.get("g"))
            ts_vals = [st["t"] for st in snap.values() if st.get("t") is not None]
            gs_vals = [st["g"] for st in snap.values() if st.get("g")]
            print(
                "  [standby] ws=%s live_g=%s t=%s g=%s"
                % (
                    len(ws_box),
                    live,
                    min(ts_vals) if ts_vals else "-",
                    gs_vals[0] if gs_vals else "-",
                ),
                flush=True,
            )
            last_print = now
        all_hot = True
        tmin_f = None
        g_ok = None
        for acc in fire_seats:
            st = snap.get(acc["phone"]) or {}
            t = st.get("t")
            g = st.get("g")
            if t is None or g is None:
                all_hot = False
                break
            if g_ok is None:
                g_ok = g
            elif str(g) != str(g_ok):
                all_hot = False
                break
            if t < fire_min:
                all_hot = False
                break
            tmin_f = t if tmin_f is None else min(tmin_f, t)
        if all_hot and g_ok and tmin_f is not None:
            g_id = g_ok
            fire_groups = complete
            print(
                f"  [timer] TABLE OPEN g={g_id} t={tmin_f} seats={len(fire_seats)} — FIRE dozens",
                flush=True,
            )
            break
        time.sleep(0.02)

    result = None
    bet_results = {}
    fire_accs = [a for g in fire_groups for a in g if int(a.get("_rl_amt") or _bac_allin_amt(a) or 0) >= 10]
    if not g_id or not fire_accs:
        print(f"  {C.Y}No synced window. Sit this round.{C.END}")
        close_all()
        return {}, [], opened, None

    n = len(fire_accs)
    barrier = threading.Barrier(n)
    ack_from = {}

    def send_one(acc):
        phone = acc["phone"]
        if phone not in ws_box or phone not in feeds:
            try:
                barrier.abort()
            except Exception:
                pass
            return phone, False
        ws, uid, meta = ws_box[phone]
        amt = int(acc.get("_rl_amt") or _bac_allin_amt(acc) or 0)
        bc = (sides.get(phone) or ("43", "1st12"))[0]
        ack_from[phone] = feeds[phone].mark()
        try:
            barrier.wait(timeout=0.6)
        except Exception:
            return phone, False
        try:
            ws.send(_rl_build_bet_xml(meta["table_id"], g_id, uid, amt, bc))
            return phone, True
        except Exception as e:
            print(f"  {C.R}{phone} send fail: {e}{C.END}")
            return phone, False

    sent = {}
    with ThreadPoolExecutor(max_workers=max(3, n)) as ex:
        futs = [ex.submit(send_one, acc) for acc in fire_accs]
        for fut in as_completed(futs):
            try:
                phone, ok = fut.result()
                sent[phone] = ok
            except Exception:
                pass

    def conf_one(acc):
        phone = acc["phone"]
        if not sent.get(phone):
            return phone, False
        ws, uid, meta = ws_box[phone]
        amt = int(acc.get("_rl_amt") or _bac_allin_amt(acc) or 0)
        bc, label = sides.get(phone) or ("43", "1st12")
        ok = _confirm_lock(
            ws, meta["table_id"], g_id, uid, amt, bc, phone,
            timeout=2.0, feed=feeds.get(phone), start_idx=ack_from.get(phone, 0),
            jsession=meta.get("jsession"), proxy=acc.get("proxy"),
            old_bal=acc.get("balance"),
            side_label=label, skip_fallback=True,
        )
        return phone, ok

    with ThreadPoolExecutor(max_workers=max(3, n)) as ex:
        futs = [ex.submit(conf_one, acc) for acc in fire_accs]
        for fut in as_completed(futs):
            try:
                phone, ok = fut.result()
                bet_results[phone] = ok
            except Exception:
                pass

    def _timer_left():
        ts = []
        for a in fire_accs:
            feed = feeds.get(a["phone"])
            if not feed:
                continue
            g, t = feed.snap()
            if g == g_id and t is not None and t > 0:
                ts.append(t)
        return min(ts) if ts else -1

    def _wallet_miss():
        miss = [a for a in fire_accs if not bet_results.get(a["phone"])]
        if not miss:
            return []

        def _wal(acc):
            phone = acc["phone"]
            js = ws_box[phone][2].get("jsession") if phone in ws_box else None
            js = js or acc.get("jsession")
            return acc, get_pp_wallet_balance(js, acc.get("proxy"))

        still = []
        with ThreadPoolExecutor(max_workers=max(2, len(miss))) as ex:
            rows = list(ex.map(_wal, miss))
        cand = []
        for acc, bal in rows:
            if bal is not None and bal < acc["balance"] - 3:
                cand.append((acc, bal))
            elif sent.get(acc["phone"]) and bal is not None and bal > acc["balance"] + 5:
                bet_results[acc["phone"]] = True
                print(f"  {acc['phone']} wallet {acc['balance']:.0f}->{bal:.0f} paid")
            else:
                still.append(acc)
        if cand:
            time.sleep(0.3)
            with ThreadPoolExecutor(max_workers=max(2, len(cand))) as ex:
                rows2 = list(ex.map(_wal, [a for a, _ in cand]))
            hit = {a["phone"]: b for a, b in rows2}
            for acc, bal0 in cand:
                bal1 = hit.get(acc["phone"])
                if bal1 is not None and bal1 < acc["balance"] - 3:
                    bet_results[acc["phone"]] = True
                    print(f"  {acc['phone']} wallet {acc['balance']:.0f}->{bal1:.0f} locked")
                else:
                    still.append(acc)
        return still

    miss = _wallet_miss()
    for _try in range(2):
        if not miss:
            break
        time.sleep(0.2)
        miss = _wallet_miss()

    wave = 0
    while True:
        miss = [a for a in fire_accs if not bet_results.get(a["phone"])]
        tleft = _timer_left()
        if not miss or tleft < 8 or wave >= 8:
            break
        wave += 1
        print(f"  {C.Y}resend {len(miss)} t={tleft}{C.END}")
        for acc in miss:
            phone = acc["phone"]
            if phone not in ws_box:
                print(f"  {C.Y}{phone} miss — no ws{C.END}")
                continue
            ws, uid, meta = ws_box[phone]
            if not _pp_table_ping(ws, meta.get("table_id")):
                ws2, uid2 = _prep_ws_uid(meta, phone, acc)
                if ws2:
                    ws_box[phone] = (ws2, uid2 or uid, meta)
                    ws, uid = ws2, uid2 or uid
                    print(f"  {C.Y}{phone} ws reconnect{C.END}")
            amt = int(acc.get("_rl_amt") or _bac_allin_amt(acc) or 0)
            bc = (sides.get(phone) or ("43", "1st12"))[0]
            try:
                if phone in feeds:
                    ack_from[phone] = feeds[phone].mark()
                ws.send(_rl_build_bet_xml(meta["table_id"], g_id, uid, amt, bc))
                sent[phone] = True
            except Exception as e:
                print(f"  {C.R}{phone} resend fail: {e}{C.END}")
        with ThreadPoolExecutor(max_workers=max(2, len(miss))) as ex:
            futs = [ex.submit(conf_one, acc) for acc in miss]
            for fut in as_completed(futs):
                try:
                    phone, ok = fut.result()
                    if ok:
                        bet_results[phone] = True
                except Exception:
                    pass
        miss = _wallet_miss()
        for _try in range(4):
            if not miss:
                break
            time.sleep(0.25)
            miss = _wallet_miss()

    for g in fire_groups:
        locked = [a["phone"] for a in g if bet_results.get(a["phone"])]
        missed = [a["phone"] for a in g if not bet_results.get(a["phone"])]
        if locked and missed:
            print(
                f"  {C.Y}COVER MISS {len(locked)}/3 locked, missed {', '.join(missed)}{C.END}"
            )

    if any(bet_results.get(a["phone"]) for a in fire_accs) or any(sent.get(a["phone"]) for a in fire_accs):
        print("  [settling] wait gameresult...")
        result = None
        idx = {p: ack_from.get(p, feeds[p].mark()) if p in feeds else 0 for p in feeds}
        end = time.time() + 36
        last_wal = 0.0
        saw_drop = set()
        settled = False
        while time.time() < end and not settled:
            for p, feed in list(feeds.items()):
                batch, idx[p] = feed.since(idx.get(p, 0))
                for msg in batch:
                    parsed = _rl_parse_result(msg)
                    if parsed and not result:
                        result = parsed
                        print(f"  [result] {parsed}")
            now = time.time()
            if now - last_wal >= 1.0:
                last_wal = now

                def _wb(acc):
                    meta = (ws_box.get(acc["phone"]) or (None, None, {}))[2]
                    js = (meta or {}).get("jsession") or acc.get("jsession")
                    return acc, get_pp_wallet_balance(js, acc.get("proxy"))

                with ThreadPoolExecutor(max_workers=max(2, len(fire_accs))) as ex:
                    rows = list(ex.map(_wb, fire_accs))
                n_paid = 0
                n_back = 0
                for acc, bal in rows:
                    if bal is None:
                        continue
                    pre = float(acc.get("balance") or 0)
                    if bal < pre - 3:
                        saw_drop.add(acc["phone"])
                    if bal > pre + 5:
                        n_paid += 1
                    elif acc["phone"] in saw_drop and abs(bal - pre) <= 5:
                        n_back += 1
                if n_paid >= 1:
                    if not result:
                        result = "ok"
                    settled = True
                    break
                if result == "zero" and n_paid == 0 and len(saw_drop) == len(fire_accs):
                    settled = True
                    break
                if saw_drop and n_back == len(fire_accs):
                    result = "tie"
                    settled = True
                    break
            time.sleep(0.12)
        if not result:
            print(f"  {C.Y}no gameresult packet, wallet poll anyway{C.END}")
        time.sleep(2.0)

    close_all(kill_ws=False)
    return bet_results, fire_groups, opened, result


def run_roulette_merge(cfg, phones=None, workers=None, max_diff=None, extra_acc=None):
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    if extra_acc:
        for row in extra_acc:
            k = phone_key((row or {}).get("phone") or "")
            if not k:
                continue
            cur = dict(all_acc.get(k) or {})
            if row.get("password"):
                cur["password"] = row["password"]
            if row.get("token"):
                cur["token"] = row["token"]
            if row.get("suid"):
                cur["suid"] = row["suid"]
            if row.get("device_id"):
                cur["device_id"] = row["device_id"]
            if row.get("session"):
                cur["session"] = row["session"]
            if row.get("proxy"):
                cur["proxy"] = row["proxy"]
            if row.get("ip"):
                cur["ip"] = row["ip"]
            cur["phone"] = row.get("phone") or cur.get("phone") or k
            all_acc[k] = cur
    auto = phones is not None
    if auto:
        phones = list(dict.fromkeys(phone_key(p) for p in phones if p))
        if len(phones) < 3:
            print(f"{C.R}Need at least 3 accounts for roulette dozens{C.END}")
            return
        workers = max(1, min(32, int(workers or min(16, len(phones))), len(phones)))
        max_diff = RL_MAX_DIFF if max_diff is None else max(0.0, float(max_diff))
        max_bal = 5000.0
    else:
        print(f"""
{C.M}ROULETTE DOZEN PYRAMID  (all-in 1st/2nd/3rd 12){C.END}
  Groups of 3. Same-amount first. Leftover trio within max diff {RL_MAX_DIFF:.0f}.
  All-in each own bal (200 vs 250 = 200 and 250). Green 0 = all three empty.
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt (tokened only)
  {C.G}[4]{C.END} merge_left.txt
""")
        choice = input(f"{C.Y}Account source [2/3/4] (3): {C.END}").strip() or "3"
        phones = []
        if choice == "2":
            print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
            while True:
                line = input().strip()
                if not line:
                    break
                phones.append(phone_key(line.split("|")[0].split(":")[0]))
        elif choice == "4":
            if not os.path.exists(MERGE_LEFT_FILE):
                print(f"{C.R}{MERGE_LEFT_FILE} missing{C.END}")
                return
            with open(MERGE_LEFT_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    phones.append(phone_key(line.split("|")[0]))
        else:
            raw = [phone_key(a["phone"]) for a in load_accounts()]
            skipped = 0
            for p in raw:
                if _account_has_token(p, all_acc.get(p)):
                    phones.append(p)
                else:
                    skipped += 1
            if skipped:
                print(f"  skip {skipped} with no saved token")
        if len(phones) < 3:
            print(f"{C.R}Need at least 3 accounts{C.END}")
            return
        try:
            default_workers = min(16, max(3, len(phones)))
            workers = int(input(f"{C.C}Concurrent (1-32) [{default_workers}]: {C.END}").strip() or str(default_workers))
            workers = max(1, min(32, workers))
            max_diff = float(input(f"{C.C}Max trio difference [{RL_MAX_DIFF:.0f}]: {C.END}").strip() or str(int(RL_MAX_DIFF)))
            max_diff = max(0.0, max_diff)
            max_bal = float(input(f"{C.C}Max balance winner.txt [5000]: {C.END}").strip() or "5000")
        except Exception:
            print(f"{C.R}Invalid input{C.END}")
            return

    print(
        f"{C.G}{len(phones)} accounts | concurrent {workers} | max diff {max_diff:.0f} (all-in dozens, fire together){C.END}"
    )
    proxy = load_proxy()
    print(f"  {C.Y}Scanning balances (saved token only, no CF)...{C.END}")
    logged = {}
    active = []
    empty_n = 0
    win_n = 0
    fail_n = 0
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    json_acc = load_accounts_json()
    scan_n = min(12, max(4, len(phones)))
    pending = list(phones)
    for wave in range(2):
        if not pending:
            break
        if wave:
            print(f"  {C.Y}scan retry wave {wave + 1} n={len(pending)}{C.END}")
            time.sleep(0.8)
        still = []
        with ThreadPoolExecutor(max_workers=scan_n) as ex:
            futs = {
                ex.submit(scan_merge_account, p, all_acc, proxy, cfg, json_acc): p
                for p in pending
            }
            for fut in as_completed(futs):
                p = futs[fut]
                try:
                    res = fut.result()
                except Exception as e:
                    print(f"  {C.R}{p} scan error: {e}{C.END}")
                    still.append(p)
                    continue
                if not res:
                    still.append(p)
                    continue
                logged[res["phone"]] = res
                if res["balance"] >= max_bal:
                    save_winner(res["phone"], res["balance"])
                    win_n += 1
                elif res["balance"] >= 10:
                    active.append(res)
                else:
                    empty_n += 1
        pending = [p for p in still if phone_key(p) not in logged]
    fail_n = len(pending)
    for p in pending:
        print(f"  {C.R}{p} scan fail after retry{C.END}")

    print(f"\n{C.M}SCAN{C.END}")
    print(f"  scanned {len(logged)}  pool {len(active)}  empty {empty_n}  already-max {win_n}  fail {fail_n}")
    _rl_print_bands(active, max_diff, max_bal)
    known_bal = {phone_key(p): res["balance"] for p, res in logged.items()}

    def flush_has_balance():
        for a in active:
            known_bal[phone_key(a["phone"])] = a["balance"]
        rows = write_has_balance(known_bal)
        print(f"  {C.G}{HAS_BALANCE_FILE} {len(rows)} with money{C.END}")

    def show_final():
        for a in active:
            ws = a.pop("pp_ws", None)
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass
        left = [a for a in active if a["balance"] >= 10]
        print(f"\n{C.M}ROULETTE MERGE DONE{C.END}")
        print(f"  pool-left {len(left)}  empty {empty_n}  winners {win_n}  fail {fail_n}")
        flush_has_balance()
        if left:
            left.sort(key=lambda x: -x["balance"])
            prev = {}
            if os.path.exists(MERGE_LEFT_FILE):
                try:
                    with open(MERGE_LEFT_FILE, "r", encoding="utf-8") as f:
                        for line in f:
                            line = (line or "").strip()
                            if not line or line.startswith("#"):
                                continue
                            p = phone_key(line.split("|")[0])
                            if not p:
                                continue
                            try:
                                prev[p] = float(line.split("|")[1])
                            except Exception:
                                prev[p] = 0.0
                except Exception:
                    prev = {}
            this_run = set(phone_key(a["phone"]) for a in active)
            for p in this_run:
                prev.pop(p, None)
            for a in left:
                prev[phone_key(a["phone"])] = float(a["balance"])
            rows = sorted(prev.items(), key=lambda kv: -kv[1])
            with open(MERGE_LEFT_FILE, "w", encoding="utf-8") as f:
                for p, bal in rows:
                    if bal >= 10:
                        f.write("%s|%.2f\n" % (p, bal))
            show = left[:40]
            for a in show:
                print(f"  {a['phone']}: {a['balance']:.2f}")
            if len(left) > 40:
                print(f"  ... +{len(left) - 40} more")
            print(f"  leftover saved {MERGE_LEFT_FILE} ({len(rows)} total)")

    if len(active) < 3:
        print(f"{C.Y}Need 3 accounts to cover dozens{C.END}")
        show_final()
        return

    if not auto:
        go = input(f"{C.Y}Start roulette merge? [Y/n]: {C.END}").strip().lower()
        if go in ("n", "no"):
            show_final()
            return

    game_id = RL_GAME_ID
    round_num = 0
    empty_streak = 0

    while len(active) >= 3:
        active = [a for a in active if a["balance"] >= 10 and not a.get("pp_dead")]
        if len(active) < 3:
            break
        round_num += 1
        if round_num > 24:
            print(f"{C.Y}stopped after 24 rounds{C.END}")
            break

        miss = [a for a in active if a.get("missed_fire")]
        for acc in miss:
            print(
                f"  {C.Y}{acc['phone']} sit bal={acc['balance']:.2f} (missed last bet){C.END}"
            )
            acc["missed_fire"] = False
        alive = [a for a in active if a not in miss]
        if len(alive) < 3:
            break

        bands, sit_band, kind = _rl_pick_bands(alive, max_diff)
        if kind.startswith("ladder"):
            print(f"  {C.C}{kind}{C.END}")
        if sit_band:
            print(f"  sit {len(sit_band)} (waiting / not-3)")
        if not bands:
            print(f"  {C.Y}No trio within max diff {max_diff:.0f}. Stop.{C.END}")
            break

        trios = []
        for g in bands:
            trios.extend(_rl_split_trios(g))
        if not trios:
            print(f"  {C.Y}No complete trio. Stop.{C.END}")
            break

        involved = []
        seen = set()
        for g in trios:
            sm = _rl_group_dozens(g)
            line = []
            for acc in g:
                acc["_rl_amt"] = _bac_allin_amt(acc)
                if acc["phone"] not in seen:
                    involved.append(acc)
                    seen.add(acc["phone"])
                if sm:
                    bc, label = sm[acc["phone"]]
                    line.append("%s %s all-in %s" % (label, acc["phone"], acc["_rl_amt"]))
            bals = [float(a.get("balance") or 0) for a in g]
            print(
                f"  {C.G}trio {min(bals):.2f}-{max(bals):.2f}  {' | '.join(line)}{C.END}"
            )

        t_start = time.time()
        print(
            f"\n{C.M}=== ROUND {round_num} | {len(involved)} seats | {len(trios)} trios | pool {len(active)} ==={C.END}"
        )

        hold = set(acc["phone"] for acc in involved)
        for acc in active:
            if acc["phone"] not in hold and acc.get("ip"):
                _bac_free_ip(acc, used_ips)

        metas = {}

        def _take_meta(fut, acc):
            try:
                phone, meta = fut.result()
            except Exception as e:
                print(f"  {C.R}{acc['phone']} connect error: {e}{C.END}")
                return
            if meta:
                meta["proxy"] = acc.get("proxy")
                meta["ws_q"] = "version=3"
                if acc.get("u_id") and not meta.get("u_id"):
                    meta["u_id"] = acc["u_id"]
                metas[phone] = meta
                acc["_js403"] = 0
                acc["ws_q"] = "version=3"
                _flow_ok(phone, "game")
            elif acc.get("pp_dead"):
                _bac_drop_game(acc)

        for fill in range(3):
            missed = [
                a for a in involved
                if not metas.get(a["phone"]) and not a.get("pp_dead")
            ]
            if not missed:
                break
            if fill:
                print(f"  hold {len(metas)}/{len(involved)}, retry {len(missed)}")
                time.sleep(0.8)
            tag = str(round_num) if fill == 0 else "%sr%s" % (round_num, fill)
            with ThreadPoolExecutor(max_workers=min(4, len(missed))) as ex:
                futs = {
                    ex.submit(
                        connect_one_game, acc, game_id, cfg, fill > 0, tag,
                        used_ips, ip_lock, proxy,
                    ): acc
                    for acc in missed
                }
                for fut in as_completed(futs):
                    _take_meta(fut, futs[fut])

        print(f"  [timer] game session in {time.time() - t_start:.1f}s ({len(metas)}/{len(involved)})")
        if any(a.get("pp_dead") for a in involved):
            dead = [a["phone"] for a in involved if a.get("pp_dead")]
            print(f"  drop {', '.join(dead)}")
            active = [a for a in active if not a.get("pp_dead")]
        ready_trios = []
        for g in trios:
            if all(metas.get(a["phone"]) for a in g):
                ready_trios.append(g)
            else:
                left = [a["phone"] for a in g if not metas.get(a["phone"])]
                print(f"  {C.Y}trio sit — miss {', '.join(left)}{C.END}")
        if not ready_trios:
            print(f"  {C.Y}no fire — {len(metas)}/{len(involved)}{C.END}")
            empty_streak += 1
            if empty_streak >= 8:
                print(f"  {C.Y}table never full. Stop.{C.END}")
                break
            time.sleep(2)
            continue

        print(f"  {C.G}{sum(len(g) for g in ready_trios)} connected{C.END}")
        bet_results, fire_groups, opened, round_result = _rl_synced_round(ready_trios, metas)
        for acc in involved:
            if acc["phone"] not in opened and acc.get("pp_dead"):
                _bac_drop_game(acc)

        fire_accs = [a for g in fire_groups for a in g]
        if not fire_accs:
            empty_streak += 1
            if empty_streak >= 5:
                print(f"  {C.Y}5 empty rounds. Stop.{C.END}")
                break
            time.sleep(2)
            continue
        empty_streak = 0

        if round_result == "zero":
            print(f"  {C.R}green 0 — all three miss{C.END}")
        elif round_result:
            print(f"  {C.G}dozen {round_result}{C.END}")

        time.sleep(0.8)

        def fallback_one(acc):
            if bet_results.get(acc["phone"]):
                return
            if acc["phone"] not in metas:
                return
            bal = get_pp_wallet_balance(acc.get("jsession"), acc.get("proxy"))
            if bal is not None and bal < acc["balance"] - 5:
                bet_results[acc["phone"]] = True
                acc["missed_fire"] = False
                print(f"  {acc['phone']} balance {acc['balance']:.0f} -> {bal:.0f} — bet accepted")

        with ThreadPoolExecutor(max_workers=min(workers, len(involved))) as ex:
            list(ex.map(fallback_one, involved))

        confirmed = sum(1 for v in bet_results.values() if v)
        if confirmed != len(bet_results):
            print(f"  {C.Y}locked {confirmed}/{len(bet_results)}{C.END}")
        old_bals = {acc["phone"]: acc["balance"] for acc in involved}
        _bac_refresh_pp(
            involved, metas, old_bals=old_bals, polls=28, delay=1.0,
            result="tie" if round_result == "tie" else round_result,
        )
        moved = []
        stuck = []
        for acc in involved:
            prev = float(old_bals.get(acc["phone"], acc.get("balance") or 0))
            if abs(float(acc.get("balance") or 0) - prev) > 5:
                moved.append(acc)
                acc["missed_fire"] = False
            else:
                stuck.append(acc)
        if not moved:
            print(f"  {C.G}void/tie — wallets unchanged, keep table session{C.END}")
            for acc in fire_accs:
                acc["missed_fire"] = False
        else:
            for acc in fire_accs:
                if acc in stuck:
                    acc["missed_fire"] = True
                else:
                    acc["missed_fire"] = False
            if stuck:
                print(
                    f"  {C.Y}missed bet {', '.join(a['phone'] for a in stuck)}{C.END}"
                )

        for g in fire_groups:
            line = " | ".join(
                "%s %s: %.2f" % (a.get("_rl_label") or "", a["phone"], a["balance"])
                for a in g
            )
            print(f"  {line}")

        balance_changes = {}
        for a in involved:
            known_bal[phone_key(a["phone"])] = a["balance"]
            balance_changes[a["phone"]] = {"balance": a["balance"]}
        try:
            update_accounts_json(balance_changes)
        except Exception:
            pass

        still = []
        for a in active:
            known_bal[phone_key(a["phone"])] = a["balance"]
            if a["balance"] >= max_bal:
                save_winner(a["phone"], a["balance"])
                win_n += 1
                _bac_free_ip(a, used_ips)
            elif a["balance"] >= 10 and not a.get("pp_dead"):
                still.append(a)
            else:
                empty_n += 1
                _bac_free_ip(a, used_ips)
        active = still
        print(f"  {C.C}pool {len(active)}  winners {win_n}  empty {empty_n}{C.END}")
        flush_has_balance()

    show_final()


def form_api(session, path, body, suid, device_id, cf_token=None, cf_scene=None):
    extra = {"suid": suid, "dudd": device_id}
    if cf_token:
        extra["cf-token"] = cf_token
        extra["cf-scene"] = cf_scene or "COMMON_MANAGED"
    r = post_signed(session, path, body, extra)
    if r is None:
        return {"code": 0, "msg": "no response"}
    try:
        return r.json()
    except Exception:
        return {"code": 0, "msg": (r.text or "")[:180]}

def _api_ok(rj):
    return rj.get("code") in (200, "200")

def _captcha_needed(rj):
    msg = str(rj.get("msg") or "").lower()
    code = str(rj.get("code") or "")
    return any(x in msg for x in ("captcha", "verify", "risk", "turnstile")) or code.startswith("104")

def password_md5(password):
    pw = str(password or "").strip()
    if len(pw) == 32 and all(c in "0123456789abcdefABCDEF" for c in pw):
        return pw.lower()
    return md5(pw)

def _cf_for_sitekey(site_key, max_seconds=45):
    return get_cf_token_login_fast(site_key, PAGE_URL, max_seconds=max_seconds)

def otp_on_phone(phone, label, after_timestamp=None, exclude_otp=None):
    print(f"  Waiting OTP on {phone} ({label})", flush=True)
    code = get_latest_otp(
        phone,
        after_timestamp=after_timestamp or int(time.time() * 1000) - 15000,
        exclude_otp=exclude_otp,
        max_age_seconds=60,
        wait_seconds=50,
    )
    if not code:
        code = input(f"  OTP for {phone}: ").strip()
    return code

def verify_sms(session, token, suid, device_id, phone, otp, sms_type, cf_token=None):
    body = {
        "token": token,
        "phone": phone,
        "telephoneCode": "+63",
        "code": otp,
        "type": str(sms_type),
    }
    scene = "COMMON_MANAGED" if cf_token else None
    return form_api(session, "/api/v2/sms/verify/short/msg/code", body, suid, device_id, cf_token, scene)

def send_sms(session, token, suid, device_id, phone, sms_type, cf_token=None):
    if not cf_token:
        cf_token = get_cf_token()
    body = {
        "phone": phone,
        "telephoneCode": "+63",
        "type": str(sms_type),
        "deviceId": device_id,
        "token": token,
    }
    return form_api(session, "/api/v2/sms/send/short/msg", body, suid, device_id, cf_token, "COMMON_MANAGED")

def account_otp_gate(session, token, suid, device_id, account_phone):
    """Old HAR path: type-24 OTP on the logged-in number. PlaytimeConsole bypasses this."""
    phone = phone_no_zero(account_phone)
    print(f"  Step 1: OTP on MAIN {phone} (type 24)", flush=True)
    sent_at = int(time.time() * 1000) - 2000
    sent = send_sms(session, token, suid, device_id, phone, 24)
    print(f"  Main SMS: {sent.get('code')} {sent.get('msg')}", flush=True)
    if not _api_ok(sent):
        return False
    otp = otp_on_phone(phone, "main", after_timestamp=sent_at)
    if not otp:
        return False
    checked = verify_sms(session, token, suid, device_id, phone, otp, 24)
    print(f"  Main verify: {checked.get('code')} {checked.get('msg')}", flush=True)
    return _api_ok(checked)

def verify_login_password(session, token, suid, device_id, password):
    """PlaytimeConsole first-OTP bypass: /api/v2/verify/login/password instead of type 24."""
    if not password:
        return False, "no password"
    print("  Verifying password (skip account OTP)...", flush=True)
    rj = form_api(session, "/api/v2/verify/login/password", {
        "token": token,
        "device_id": device_id,
        "password": password_md5(password),
    }, suid, device_id)
    print(f"  Password verify: {rj.get('code')} {rj.get('msg')}", flush=True)
    return _api_ok(rj), str(rj.get("msg") or "")

def _form_with_cf_keys(session, path, body, suid, device_id, keys, scene, first_plain=True, max_seconds=90):
    """Call form_api, optionally once with no CF, then retry each sitekey."""
    started = time.monotonic()
    if first_plain:
        rj = form_api(session, path, body, suid, device_id)
        if _api_ok(rj):
            return rj
        if not _captcha_needed(rj) and rj.get("code") not in (0, "0"):
            return rj
        last = rj
    else:
        last = {"code": 0, "msg": "no attempt"}
    for sk in keys:
        left = None if max_seconds is None else float(max_seconds) - (time.monotonic() - started)
        if left is not None and left <= 0:
            return {"code": 0, "msg": "captcha solving timed out; run the batch again"}
        cf = _cf_for_sitekey(sk, max_seconds=left)
        if not cf:
            continue
        last = form_api(session, path, body, suid, device_id, cf, scene)
        if _api_ok(last):
            return last
    return last

def bind_gcash(session, token, suid, device_id, account_phone, gcash, password=None, otp_waiter=None, on_event=None, allow_bound_elsewhere=False):
    """PlaytimeConsole bind:
    1) verify_password (bypasses type-24 OTP on the logged-in number)
    2) check/account/info on 0+gcash
    3) OTP type 19 only on the GCash being bound now
    4) add/withdraw/no COMMON_INVISABLE, no OTP in the body
    """
    gcash_0 = normalize_phone(gcash)

    def fail(message):
        print(f"  {C.R}{message}{C.END}", flush=True)
        if on_event:
            on_event({"message": message, "result": "error"})

    if not password:
        fail("No saved password. Bind needs it to skip account OTP")
        return None
    ok, msg = verify_login_password(session, token, suid, device_id, password)
    if not ok:
        fail("Password verification failed: %s" % msg)
        return None

    def direct_cf_request(path, body, site_key, scene):
        print("  Switching bind request to a direct route with a fresh token", flush=True)
        _set_session_proxy(session, {})
        cf = _cf_for_sitekey(site_key)
        if not cf:
            return {"code": 0, "msg": "no direct-route CF token"}
        return form_api(session, path, body, suid, device_id, cf, scene)

    print(f"  Check {gcash_0}", flush=True)
    chk_body = {
        "token": token,
        "account_no": gcash_0,
        "type": "3",
    }
    checked = _form_with_cf_keys(
        session, "/api/v2/check/account/info", chk_body, suid, device_id,
        [SITE_KEY, SMS_SITE_KEY, WITHDRAW_SITE_KEY], "COMMON_INVISABLE",
    )
    print(f"  Check: {checked.get('code')} {checked.get('msg')} {checked.get('data')}", flush=True)
    if not _api_ok(checked):
        fail("Cannot use %s: %s" % (gcash_0, checked.get("msg")))
        return None
    bound_elsewhere = bool((checked.get("data") or {}).get("bonded_by_other"))
    if bound_elsewhere:
        if not allow_bound_elsewhere:
            fail("GCash %s is already bound to another PTGaming account" % gcash_0)
            return None
        print("  Existing binding flag detected; continuing with Console OTP bind", flush=True)
        print(f"  {C.Y}This GCash is linked to another PT account. If verification fails, use a different GCash number.{C.END}", flush=True)

    print(f"  OTP on GCash {gcash_0} only (type 19). No OTP on account.", flush=True)
    sent_at = int(time.time() * 1000) - 2000
    sms_body = {
        "phone": gcash_0,
        "telephoneCode": "+63",
        "type": "19",
        "deviceId": device_id,
        "token": token,
    }
    sent = _form_with_cf_keys(
        session, "/api/v2/sms/send/short/msg", sms_body, suid, device_id,
        [BIND_SITE_KEY, SITE_KEY, SMS_SITE_KEY, WITHDRAW_SITE_KEY], "COMMON_MANAGED",
    )
    print(f"  Bind SMS: {sent.get('code')} {sent.get('msg')}", flush=True)
    if str(sent.get("code") or "") == "104100":
        sent = direct_cf_request(
            "/api/v2/sms/send/short/msg", sms_body, SMS_SITE_KEY, "COMMON_MANAGED",
        )
        print(f"  Bind SMS direct: {sent.get('code')} {sent.get('msg')}", flush=True)
    if not _api_ok(sent):
        sms_error = str(sent.get("msg") or sent.get("code"))
        if bound_elsewhere and str(sent.get("code") or "") == "104100":
            sms_error += ". This GCash is linked to another PT account; use a different GCash number."
        fail("GCash OTP SMS failed: %s" % sms_error)
        return None
    if otp_waiter is None:
        otp = otp_on_phone(gcash_0, "bind", after_timestamp=sent_at)
    else:
        otp = get_latest_otp(gcash_0, after_timestamp=sent_at, max_age_seconds=60, wait_seconds=2)
        if not otp:
            otp = otp_waiter(gcash_0)
    if not otp:
        fail("GCash binding was not completed: no OTP received")
        return None
    print("  Bind OTP received", flush=True)
    verify_body = {
        "token": token,
        "phone": gcash_0,
        "telephoneCode": "+63",
        "code": otp,
        "type": "19",
    }
    verified = _form_with_cf_keys(
        session, "/api/v2/sms/verify/short/msg/code", verify_body, suid, device_id,
        [SITE_KEY, SMS_SITE_KEY, BIND_SITE_KEY, WITHDRAW_SITE_KEY], "COMMON_MANAGED",
    )
    print(f"  Bind verify: {verified.get('code')} {verified.get('msg')}", flush=True)
    if not _api_ok(verified):
        fail("GCash OTP verification failed: %s" % (verified.get("msg") or verified.get("code")))
        return None

    print(f"  Binding GCash {gcash_0}", flush=True)
    body = {
        "token": token,
        "account_no": gcash_0,
        "first_name": "",
        "middle_name": "",
        "last_name": "",
        "pay_code": "GCASH",
        "type": "3",
    }

    def existing_binding():
        accounts, _ = list_bound_gcash(session, token, suid, device_id)
        target = phone_no_zero(gcash_0)
        for item in accounts:
            if phone_no_zero(str(item.get("account_no") or "")) == target and item.get("account_id"):
                return item.get("account_id"), item.get("account_no") or target
        return None

    def added_account(response):
        data = response.get("data") or {}
        if _api_ok(response) and isinstance(data, dict) and data.get("account_id"):
            return data.get("account_id"), data.get("account_no") or phone_no_zero(gcash_0)
        return None

    added = _form_with_cf_keys(
        session, "/api/v2/add/withdraw/no", body, suid, device_id,
        [BIND_SITE_KEY, WITHDRAW_SITE_KEY, SMS_SITE_KEY], "COMMON_INVISABLE",
        first_plain=True,
    )
    print(f"  Bind result: {added.get('code')} {added.get('msg')} {added.get('data')}", flush=True)
    result = added_account(added)
    if result:
        return result
    result = existing_binding()
    if result:
        print("  Bind confirmed from wallet list", flush=True)
        return result
    if str(added.get("code") or "") == "104100":
        print("  Bind verification was rejected; retrying once with a fresh token", flush=True)
        cf = _cf_for_sitekey(WITHDRAW_SITE_KEY)
        if cf:
            added = form_api(
                session, "/api/v2/add/withdraw/no", body, suid, device_id,
                cf, "COMMON_INVISABLE",
            )
            print(f"  Bind retry: {added.get('code')} {added.get('msg')} {added.get('data')}", flush=True)
            result = added_account(added)
            if result:
                return result
        result = existing_binding()
        if result:
            print("  Bind confirmed from wallet list after retry", flush=True)
            return result
    if str(added.get("code") or "") == "104100":
        added = direct_cf_request(
            "/api/v2/add/withdraw/no", body, WITHDRAW_SITE_KEY, "COMMON_INVISABLE",
        )
        print(f"  Bind direct: {added.get('code')} {added.get('msg')} {added.get('data')}", flush=True)
        result = added_account(added)
        if result:
            return result
        result = existing_binding()
        if result:
            print("  Bind confirmed from wallet list after direct retry", flush=True)
            return result
    bind_error = str(added.get("msg") or added.get("code"))
    if bound_elsewhere and str(added.get("code") or "") == "104100":
        bind_error += ". This GCash is linked to another PT account; use a different GCash number."
    fail("GCash binding rejected: %s" % bind_error)
    return None

def list_bound_gcash(session, token, suid, device_id):
    listed = form_api(session, "/api/v2/get/withdraw/list", {
        "type": "3",
        "token": token,
    }, suid, device_id)
    accounts = ((listed.get("data") or {}).get("list") or [])
    default = form_api(session, "/api/v2/get/default/account", {
        "product_type": "3",
        "token": token,
    }, suid, device_id)
    picked = (default.get("data") or {}) if isinstance(default.get("data"), dict) else {}
    if not picked.get("account_id") and accounts:
        for item in accounts:
            if item.get("is_true"):
                picked = item
                break
        if not picked.get("account_id"):
            picked = accounts[0]
    return accounts, picked

def choose_bound_gcash(session, token, suid, device_id, prefer=None):
    accounts, _ = list_bound_gcash(session, token, suid, device_id)
    if not accounts:
        print(f"  {C.R}No GCash bound yet{C.END}")
        return None
    prefer_key = phone_no_zero(prefer) if prefer else ""
    default_idx = 1
    print(f"  {C.C}Withdraw to which GCash?{C.END}")
    for i, item in enumerate(accounts, 1):
        no = str(item.get("account_no") or "")
        mark = ""
        if prefer_key and phone_no_zero(no) == prefer_key:
            default_idx = i
            mark = "  (just bound)"
        elif item.get("is_true"):
            mark = "  (default)"
        print(f"    [{i}] {no}{mark}")
    raw = input(f"  {C.C}Number [1-{len(accounts)}] ({default_idx}): {C.END}").strip() or str(default_idx)
    try:
        idx = int(raw)
    except Exception:
        print(f"  {C.R}Bad choice{C.END}")
        return None
    if idx < 1 or idx > len(accounts):
        print(f"  {C.R}Bad choice{C.END}")
        return None
    return accounts[idx - 1]

def set_withdraw_default(session, token, suid, device_id, account_id):
    body = {
        "token": token,
        "account_id": str(account_id),
        "product_type": "3",
        "type": "3",
    }
    for path in (
        "/api/v2/set/default/account",
        "/api/v2/update/default/account",
        "/api/v2/set/withdraw/account",
    ):
        result = form_api(session, path, body, suid, device_id)
        if result.get("code") in (200, "200"):
            print(f"  Default account set")
            return True
    return False

def withdraw_one(session, token, suid, device_id, account_phone, gcash, amount, forced=None, interactive=True, password=None, track_history=True):
    if forced:
        account_id = forced.get("account_id")
        gcash_no = forced.get("account_no")
    elif gcash:
        gcash = normalize_phone(gcash)
        target = phone_no_zero(gcash)
        accounts, _ = list_bound_gcash(session, token, suid, device_id)
        account_id = None
        gcash_no = None
        for item in accounts:
            if phone_no_zero(str(item.get("account_no") or "")) == target:
                account_id = item.get("account_id")
                gcash_no = item.get("account_no")
                break
        if account_id:
            print(f"  {target} already bound. Using that.")
        else:
            print(f"  Binding {gcash}. Password verify, then OTP on this GCash only.", flush=True)
            bound = bind_gcash(session, token, suid, device_id, account_phone, gcash, password=password)
            if not bound:
                print(f"  {C.R}Bind failed{C.END}")
                return False
            account_id, gcash_no = bound
            print(f"  {C.G}Bound {gcash_no}{C.END}")
    else:
        _, picked = list_bound_gcash(session, token, suid, device_id)
        account_id = picked.get("account_id")
        gcash_no = picked.get("account_no")
        if not account_id:
            print(f"  {C.R}No GCash bound yet{C.END}")
            return False
        print(f"  Using bound {gcash_no}")

    amount = int(amount)
    amount = max_withdrawable(amount) if amount >= 50 else 50
    if amount < 50:
        print(f"  {C.R}Amount too small. Min 50.{C.END}")
        return False
    quantity = min(amount // 50, 100)
    actual = quantity * 50
    price = 50
    print(f"  \033[90mWithdrawing {actual} to {normalize_phone(str(gcash_no))} id={account_id}...{C.END}", flush=True)
    set_withdraw_default(session, token, suid, device_id, account_id)
    _, current = list_bound_gcash(session, token, suid, device_id)
    server_no = phone_no_zero(str(current.get("account_no") or ""))
    want = phone_no_zero(str(gcash_no))
    if server_no and want and server_no != want:
        print(f"  {C.R}Server default is {server_no}, not {want}{C.END}")
        if not interactive:
            print(f"  {C.Y}Sending to {want} anyway{C.END}")
        else:
            go = input(f"  {C.C}Continue anyway? [y/n] (n): {C.END}").strip().lower()
            if go not in ("y", "yes"):
                print(f"  {C.Y}Withdraw cancelled{C.END}")
                return False
    kyc = form_api(session, "/api/v2/get/kyc", {
        "token": token,
        "is_pre_ex_valid": "1",
    }, suid, device_id)
    kyc_data = kyc.get("data") or {}
    print(f"  KYC: skip={kyc_data.get('skip_kyc_flag')} full={kyc_data.get('kyc_is_full')} model={kyc_data.get('kyc_model')}", flush=True)
    bal = form_api(session, "/api/v2/check/balance", {
        "price": str(price),
        "quantity": str(quantity),
        "token": token,
    }, suid, device_id)
    if not _api_ok(bal):
        print(f"  {C.R}Balance check: {bal}{C.END}")
        return False
    ex_body = {
        "id": "2",
        "product_type": "3",
        "g_cash_no": normalize_phone(str(gcash_no)),
        "quantity": str(quantity),
        "account_id": str(account_id),
        "token": token,
    }
    result = _form_with_cf_keys(
        session, "/api/v2/exchange", ex_body, suid, device_id,
        [WITHDRAW_SITE_KEY, BIND_SITE_KEY, SITE_KEY], "COMMON_INVISABLE",
    )
    print(f"  Exchange: {result}", flush=True)
    msg = result.get("msg") or ""
    data = result.get("data") or {}
    if isinstance(data, list) and data:
        data = data[0]
    if _api_ok(result):
        left = data.get("balance") if isinstance(data, dict) else ""
        order = data.get("no") if isinstance(data, dict) else ""
        sent_to = ""
        raw_data = result.get("data")
        if isinstance(raw_data, list) and len(raw_data) > 1:
            sent_to = str(raw_data[1])
        print(f"  {C.Y}pending {order} balance {left}{C.END}")
        if sent_to and phone_no_zero(sent_to) != phone_no_zero(str(gcash_no)):
            print(f"  {C.R}Server paid {sent_to}, not {gcash_no}{C.END}")
        elif sent_to:
            print(f"  {C.G}Paid to {sent_to}{C.END}")
        start_bal = float(left) + actual if left else None
        leftover = amount - actual

        def do_allin():
            print(f"  {C.G}First withdraw success. Auto all-in remaining.{C.END}")
            bal_txt = get_balance(session, token, suid, device_id, phone=account_phone)
            pesos = parse_balance_pesos(bal_txt)
            allin = max_withdrawable(pesos)
            if allin >= 50:
                print(f"  {C.Y}All-in {allin}{C.END}")
                withdraw_one(
                    session, token, suid, device_id, account_phone, None, allin,
                    forced={"account_id": account_id, "account_no": gcash_no},
                    interactive=False, password=password,
                )
            else:
                print(f"  {C.Y}Remaining {pesos} too small for all-in.{C.END}")

        hist_ok = None
        if track_history:
            hist_ok = show_withdraw_history(
                session, token, suid, device_id,
                refresh_secs=15, watch_order=order,
                on_success=do_allin if interactive and leftover < 50 else None,
                start_balance=start_bal,
                max_wait=45 if interactive else 20,
            )
        if leftover >= 50 and hist_ok is not False:
            print(f"  {C.Y}Next shot {leftover} (max 5000 per request){C.END}")
            return withdraw_one(
                session, token, suid, device_id, account_phone, None, leftover,
                forced={"account_id": account_id, "account_no": gcash_no},
                interactive=interactive, password=password,
            )
        return True
    if result.get("code") == 106006:
        print(f"  {C.R}KYC required. This account cannot cashout until ID is verified in the app.{C.END}")
        return False
    extra = ""
    if isinstance(data, dict):
        if data.get("remaining_display"):
            extra = f" need {data.get('remaining_display')} more turnover"
        elif data.get("msg"):
            extra = f" {data.get('msg')}"
    print(f"  {C.R}Withdraw failed: {msg}{extra}{C.END}")
    return False

def max_withdrawable(balance):
    """Largest multiple of 50 <= balance, min 50."""
    try:
        b = int(float(balance))
    except Exception:
        return 0
    if b < 50:
        return 0
    return (b // 50) * 50

def show_withdraw_history(session, token, suid, device_id, limit=5, refresh_secs=15, watch_order=None, on_success=None, start_balance=None, max_wait=45):
    paths = [
        "/api/v2/withdraw/history",
        "/api/v2/exchange/list",
        "/api/v2/get/withdraw/record",
        "/api/v2/withdraw/list",
        "/api/v2/payment/withdraw/history",
        "/api/v2/get/exchange/list",
        "/api/v2/player/withdraw/list",
    ]
    print(f"  {C.Y}Watching {refresh_secs}s, up to {max_wait}s, then next account.{C.END}")
    success_seen = False
    deadline = time.time() + max_wait
    dead = 0
    try:
        while time.time() < deadline:
            found = False
            for path in paths:
                body = {"token": token, "page": "1", "page_size": str(limit), "type": "3"}
                r = form_api(session, path, body, suid, device_id)
                if r.get("code") in (0, "0") and "no response" in str(r.get("msg") or "").lower():
                    dead += 1
                    if dead >= 2:
                        print(f"  {C.Y}Proxy dropped. Withdraw already sent. Next account.{C.END}")
                        return success_seen
                    break
                if r.get("code") in (200, "200", 0) and r.get("msg") != "no response":
                    data = r.get("data") or {}
                    items = data if isinstance(data, list) else data.get("list") or data.get("records") or data.get("items") or []
                    if items:
                        found = True
                        print(f"  [{datetime.now().strftime('%H:%M:%S')}] history:")
                        for it in items[:limit]:
                            if not isinstance(it, dict):
                                continue
                            no = str(it.get("no") or it.get("order_no") or it.get("id") or "")
                            amt = it.get("amount") or it.get("price") or it.get("money") or ""
                            st = str(it.get("status") or it.get("state") or it.get("msg") or "").lower()
                            tm = it.get("created_at") or it.get("time") or it.get("create_time") or ""
                            color = "\033[90m"
                            label = "withdrawing"
                            if any(x in st for x in ("success", "complete", "done", "paid")):
                                color = C.G
                                label = "success"
                            elif any(x in st for x in ("suspend", "reject", "fail", "cancel", "refund")):
                                color = C.R
                                label = "suspended"
                            elif any(x in st for x in ("pending", "process", "wait")):
                                color = C.Y
                                label = "pending"
                            print(f"    {color}{no} | {amt} | {label} | {tm}{C.END}")
                            if watch_order and no == watch_order and label == "success" and not success_seen:
                                success_seen = True
                                if on_success:
                                    on_success()
                                return True
                            if watch_order and no == watch_order and label == "suspended":
                                return False
                        break
            # Balance fallback: if money came back, it was suspended/refunded
            if start_balance is not None:
                bal_txt = get_balance(session, token, suid, device_id)
                pesos = parse_balance_pesos(bal_txt) if bal_txt else None
                if pesos is not None and pesos >= start_balance - 1:
                    print(f"  {C.R}[{datetime.now().strftime('%H:%M:%S')}] suspended (balance back to {pesos:.2f}){C.END}")
                    return False
            if not found:
                print(f"  \033[90m[{datetime.now().strftime('%H:%M:%S')}] withdrawing...{C.END}")
            left = deadline - time.time()
            if left <= 0:
                break
            time.sleep(min(refresh_secs, left))
        print(f"  {C.Y}Still processing. Withdraw already sent. Next account.{C.END}")
    except KeyboardInterrupt:
        print(f"\n  {C.Y}History refresh stopped.{C.END}")
    return success_seen

def probe_turnover(session, token, suid, device_id):
    """Read remaining turnover by probing exchange. Returns pesos remaining, 0 if clear, None on error.
    Safe only when turnover is not yet met (exchange returns 103040 without withdrawing)."""
    _, picked = list_bound_gcash(session, token, suid, device_id)
    account_id = picked.get("account_id")
    gcash_no = picked.get("account_no")
    if not account_id:
        print(f"  {C.R}No GCash bound. Cannot read turnover.{C.END}")
        return None
    result = form_api(session, "/api/v2/exchange", {
        "id": "2",
        "product_type": "3",
        "g_cash_no": phone_no_zero(str(gcash_no)),
        "quantity": "1",
        "account_id": str(account_id),
        "token": token,
    }, suid, device_id)
    code = result.get("code")
    data = result.get("data") or {}
    if isinstance(data, list) and data:
        data = data[0]
    if code == 103040 and isinstance(data, dict):
        remaining = data.get("remaining_amount")
        display = data.get("remaining_display") or ""
        if remaining is not None:
            pesos = int(remaining) / 100
            print(f"  Turnover left: {display or pesos}")
            return pesos
    if code in (200, "200"):
        print(f"  {C.Y}Exchange succeeded. Turnover already clear (a withdraw was sent).{C.END}")
        return 0
    print(f"  {C.R}Turnover probe: {result.get('msg') or code}{C.END}")
    return None

def _pb_varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)

def _pb_var(field, n):
    return bytes([(field << 3) | 0]) + _pb_varint(n)

def _pb_bytes(field, data):
    return bytes([(field << 3) | 2]) + _pb_varint(len(data)) + data

def ge_packet(cmd, inner, token, key):
    body = b""
    if cmd is not None:
        body += _pb_var(1, cmd)
    if inner:
        body += _pb_bytes(2, inner)
    body += _pb_bytes(3, token) + _pb_bytes(4, key)
    return body

def ge_open(session, token, suid, device_id):
    extra = {"dudd": device_id, "suid": suid, "CaType": "JILI", "token": token}
    r = post_signed(session, "/api/v2/jili/login", {
        "token": token,
        "third_game_id": "103",
        "company_id": "1",
    }, extra)
    if not r:
        print(f"  {C.R}JILI login failed{C.END}")
        return None
    try:
        data = r.json()
    except Exception:
        print(f"  {C.R}JILI login not JSON{C.END}")
        return None
    game_url = data.get("game_url") or ""
    if not game_url:
        print(f"  {C.R}No game_url {data}{C.END}")
        return None
    parsed = urllib.parse.urlparse(game_url)
    qs = urllib.parse.parse_qs(parsed.query)
    sso = (qs.get("ssoKey") or [""])[0]
    gs_host = (qs.get("gs") or [""])[0][::-1]
    web_host = (qs.get("be") or [""])[0][::-1]
    if not web_host and parsed.hostname:
        web_host = parsed.hostname.replace("wbgame.", "wbwebapi.", 1)
    if not sso or not gs_host or not web_host or "." not in web_host:
        print(f"  {C.R}Bad game_url {game_url[:180]}{C.END}")
        return None
    origin = f"{parsed.scheme}://{parsed.hostname}"
    print(f"  SSO {web_host}")
    try:
        web = requests.post(
            f"https://{web_host}/sso-login.api",
            data={"key": sso, "lang": "en-US"},
            headers={
                "User-Agent": session.headers.get("User-Agent", "Mozilla/5.0"),
                "Origin": origin,
                "Referer": origin + "/",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=20,
        )
    except Exception as e:
        print(f"  {C.R}SSO connect failed: {e}{C.END}")
        return None
    try:
        info = web.json()
    except Exception:
        print(f"  {C.R}SSO login failed{C.END}")
        return None
    raw_token = info.get("token") or ""
    if len(raw_token) != 40:
        print(f"  {C.R}SSO token missing{C.END}")
        return None
    print(f"  Golden Empire session ok")
    return {
        "url": f"https://{gs_host}/mw2/req",
        "origin": origin,
        "token": bytes.fromhex(raw_token),
        "key": os.urandom(32),
        "ua": session.headers.get("User-Agent", "Mozilla/5.0"),
    }

def ge_send(game, cmd, inner):
    body = ge_packet(cmd, inner, game["token"], game["key"])
    try:
        r = requests.post(
            game["url"],
            data=body,
            headers={
                "User-Agent": game["ua"],
                "Accept": "*/*",
                "Origin": game["origin"],
                "Referer": game["origin"] + "/",
            },
            timeout=20,
        )
        return r.status_code == 200 and len(r.content) > 0
    except Exception as e:
        print(f"  {C.R}Spin request failed: {e}{C.END}")
        return False

def ge_handshake(game):
    lang = _pb_bytes(1, b"en-US")
    browser = (
        _pb_bytes(1, b"Windows")
        + _pb_bytes(2, b"en-US")
        + _pb_bytes(3, _pb_bytes(1, b"chrome") + _pb_bytes(2, b"155.0.0.0") + _pb_bytes(3, b"en-US") + _pb_var(4, 2560) + _pb_var(5, 1440))
        + _pb_bytes(4, b"")
        + _pb_bytes(5, b"")
    )
    steps = [
        (1, browser),
        (58, _pb_var(1, 0)),
        (69, None),
        (51, None),
        (60, lang),
        (58, _pb_var(1, 0)),
        (58, _pb_var(1, 0)),
        (19, _pb_var(1, 17)),
        (10, lang + _pb_var(2, 17)),
        (21, None),
        (33, None),
        (49, lang + _pb_var(2, 17)),
        (25, None),
        (27, None),
        (55, None),
    ]
    for cmd, inner in steps:
        if not ge_send(game, cmd, inner):
            return False
    return True

def ge_spin_one(game, amount):
    payload = b"\x09" + struct.pack("<d", float(amount))
    flags = bytes.fromhex("ca0106080010002000")
    return ge_send(game, None, payload + flags)

def run_turnover_clear(cfg):
    print(f"""
{C.M}TURNOVER CLEAR (Golden Empire){C.END}
  {C.G}[2]{C.END} Paste phone
  {C.G}[3]{C.END} Load from accounts.txt (first)
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    phones = []
    if choice == "3":
        phones = [phone_key(a["phone"]) for a in load_accounts()[:1]]
    else:
        print(f"{C.C}Paste phone. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(":")[0]))
            break
    if not phones:
        print(f"{C.R}No account{C.END}")
        return
    phone = phones[0]
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    acc = all_acc.get(phone_key(phone))
    if not acc:
        print(f"{C.R}{phone} not in accounts.txt{C.END}")
        return
    proxy = load_proxy()
    session, use_proxy, ip = open_unique_session(phone, proxy)
    token, suid, uid = login_with_security_check(session, phone, acc["password"], acc["device_id"], cfg)
    if not token:
        print(f"{C.R}Login failed{C.END}")
        return
    print(f"  Logged in {phone} IP={ip}")
    remaining = probe_turnover(session, token, suid, acc["device_id"])
    if remaining is None:
        return
    if remaining <= 0:
        print(f"  {C.G}No turnover left.{C.END}")
        return
    mode = input(f"{C.C}[1] Clear all turnover  [2] Set spin count (1): {C.END}").strip() or "1"
    bet_txt = input(f"{C.C}Bet amount (1): {C.END}").strip() or "1"
    try:
        bet = float(bet_txt)
    except Exception:
        bet = 1
    if bet <= 0:
        bet = 1
    if mode == "2":
        count_txt = input(f"{C.C}How many spins: {C.END}").strip() or "1"
        try:
            needed = int(count_txt)
        except Exception:
            needed = 1
        clear_all = False
    else:
        needed = int(remaining / bet)
        if remaining - needed * bet > 0.009:
            needed += 1
        clear_all = True
    if needed < 1:
        needed = 1
    print(f"  {needed} spins x {bet}")
    game = ge_open(session, token, suid, acc["device_id"])
    if not game:
        return
    if not ge_handshake(game):
        print(f"  {C.R}Game handshake failed{C.END}")
        return
    placed = 0
    stalled = 0
    start_left = remaining
    while placed < needed:
        if not ge_spin_one(game, bet):
            print(f"  {C.R}Spin failed{C.END}")
            break
        placed += 1
        print(f"  Spin {placed}/{needed} bet {bet}")
        if clear_all and (placed == 3 or placed % 10 == 0):
            left = probe_turnover(session, token, suid, acc["device_id"])
            if left is None:
                break
            if left <= 0:
                print(f"  {C.G}Turnover clear. Withdraw sent.{C.END}")
                return
            dropped = start_left - left
            if dropped < bet * 0.5:
                stalled += 1
            else:
                stalled = 0
                start_left = left
            more = int(left / bet)
            if left - more * bet > 0.009:
                more += 1
            needed = placed + max(more, 1)
            if stalled >= 2:
                print(f"  {C.R}Spins are not counting. Server rejected the bet packet.{C.END}")
                break
        time.sleep(0.4)
    if clear_all:
        left = probe_turnover(session, token, suid, acc["device_id"])
        if left is not None and left <= 0:
            print(f"  {C.G}Turnover clear. Withdraw sent.{C.END}")
            return
        if left is not None:
            print(f"  Turnover left: {left}")
    print(f"  Done. Sent {placed} spins x {bet}.")

def run_withdraw(cfg):
    print(f"""
{C.M}GCASH WITHDRAW{C.END}
  {C.G}[1]{C.END} All-in now. Already bound. No OTP.
  {C.G}[2]{C.END} Bind a new GCash first (OTP on that GCash only), then all-in.
  {C.G}[3]{C.END} Withdraw 50 pesos only. Already bound. No OTP.
""")
    mode = input(f"{C.Y}Mode [1/2/3] (1): {C.END}").strip() or "1"
    bind_mode = mode == "2"
    fixed_amount = 50 if mode == "3" else None
    print(f"""
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    jobs = []
    if choice == "3":
        for acc in load_accounts():
            jobs.append({"phone": phone_key(acc["phone"]), "gcash": None})
    else:
        if bind_mode:
            print(f"{C.C}Paste phone|new GCash. Empty line to finish:{C.END}")
        else:
            print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            parts = [p.strip() for p in line.replace(",", "|").split("|") if p.strip()]
            phone = phone_key(parts[0].split(":")[0])
            gcash = parts[1] if bind_mode and len(parts) > 1 else None
            jobs.append({"phone": phone, "gcash": gcash})
    if not jobs:
        print(f"{C.R}No accounts{C.END}")
        return
    if bind_mode and any(not job["gcash"] for job in jobs):
        same = input(f"{C.Y}One GCash for every account with no number: {C.END}").strip()
        if not same:
            print(f"{C.R}Need a GCash number{C.END}")
            return
        for job in jobs:
            if not job["gcash"]:
                job["gcash"] = same
    try:
        concurrent = int(input(f"{C.C}Concurrent (1-32) ({1 if bind_mode else 8}): {C.END}").strip() or ("1" if bind_mode else "8"))
    except Exception:
        concurrent = 1 if bind_mode else 8
    concurrent = max(1, min(32, concurrent))
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    missing = [job["phone"] for job in jobs if job["phone"] not in all_acc]
    fill_pass = ""
    if missing:
        print(f"  {C.Y}{len(missing)} not in accounts.txt. Will login and save.{C.END}")
        fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
    else:
        fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
    print(f"  {len(jobs)} accounts | {'50 pesos' if fixed_amount else 'all-in'} | workers {concurrent}")
    for job in jobs:
        dest = job["gcash"] or "already bound"
        print(f"    {job['phone']}  {'50' if fixed_amount else 'ALL-IN'}  -> {dest}")
    go = input(f"{C.Y}Start withdraw? [y/n] (y): {C.END}").strip().lower()
    if go in ("n", "no"):
        print(f"  {C.Y}Cancelled{C.END}")
        return

    proxies = load_proxies()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    results = []
    result_lock = __import__("threading").Lock()

    def one(job):
        phone = job["phone"]
        acc = all_acc.get(phone)
        if not acc and not fill_pass:
            print(f"  {C.R}{phone} not in accounts.txt{C.END}", flush=True)
            return
        try:
            token = suid = uid = None
            session = use_proxy = ip = None
            for attempt in range(1, 8):  # more retries for flaky proxies
                session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                if not acc:
                    if attempt == 1:
                        device_id = generate_device_id()
                    password = fill_pass
                    print(f"  {phone} login + save IP={ip}", flush=True)
                else:
                    device_id = acc["device_id"]
                    password = acc["password"]
                    print(f"  {phone} login IP={ip}", flush=True)
                token, suid, uid = login_with_security_check(session, phone, password, device_id, cfg)
                if token:
                    break
                net_fail = getattr(session, "_login_net_fail", False)
                if net_fail:
                    print(f"  {C.Y}{phone} proxy/OTP net fail on {ip}, rotating {attempt}/7{C.END}", flush=True)
                    if ip and ip != "direct":
                        remember_dead_ip(ip)
                        with _proxy_lock:
                            _global_used_ips.add(ip)
                    time.sleep(1.5)
                    continue
                # non-net failure (bad password, etc.)
                if attempt >= 3:
                    print(f"  {C.R}{phone} login failed (non-proxy){C.END}", flush=True)
                    with result_lock:
                        results.append((phone, 0, "-", "LOGIN FAIL"))
                    return
                print(f"  {C.Y}{phone} login retry {attempt}/7{C.END}", flush=True)
                time.sleep(2)
            if not token:
                return
            if not acc:
                password = used_login_password(session, password)
                with result_lock:
                    all_acc[phone] = {"phone": phone, "password": password, "device_id": device_id, "token": token}
            bal_txt = get_balance(session, token, suid, device_id, phone)
            pesos = parse_balance_pesos(bal_txt) if bal_txt else 0
            if fixed_amount:
                amount = fixed_amount
            else:
                amount = max_withdrawable(pesos)
            print(f"  {phone} balance {pesos:.2f} withdraw {amount}", flush=True)
            if amount < 50:
                print(f"  {C.Y}{phone} skip, below 50{C.END}", flush=True)
                with result_lock:
                    results.append((phone, 0, "-", "SKIP"))
                return
            chosen = None
            if job["gcash"]:
                target = phone_no_zero(job["gcash"])
                accounts, _ = list_bound_gcash(session, token, suid, device_id)
                for item in accounts:
                    if phone_no_zero(str(item.get("account_no") or "")) == target:
                        chosen = item
                        break
                if not chosen:
                    print(f"  {phone} binding {normalize_phone(job['gcash'])} (OTP on that GCash only)", flush=True)
                    bound = bind_gcash(session, token, suid, device_id, phone, job["gcash"], password=password)
                    if not bound:
                        print(f"  {C.R}{phone} bind failed{C.END}", flush=True)
                        with result_lock:
                            results.append((phone, amount, job["gcash"], "BIND FAIL"))
                        return
                    chosen = {"account_id": bound[0], "account_no": bound[1]}
            else:
                _, chosen = list_bound_gcash(session, token, suid, device_id)
            if not chosen or not chosen.get("account_id"):
                print(f"  {C.R}{phone} no GCash bound. Run mode 2 for this one.{C.END}", flush=True)
                with result_lock:
                    results.append((phone, amount, "-", "NO BIND"))
                return
            print(f"  {phone} withdraw {amount} -> {chosen.get('account_no')}", flush=True)
            ok = withdraw_one(
                session, token, suid, device_id, phone, None, amount,
                forced=chosen, interactive=False, password=password,
            )
            with result_lock:
                results.append((phone, amount, chosen.get("account_no"), "OK" if ok else "FAIL"))
        except Exception as e:
            print(f"  {C.R}{phone} withdraw error: {e}{C.END}", flush=True)
            with result_lock:
                results.append((phone, 0, job.get("gcash"), "FAIL"))

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, jobs))
    print(f"\n{C.M}WITHDRAW DONE{C.END}")
    for phone, amount, dest, status in results:
        color = C.G if status == "OK" else C.R
        print(f"  {color}{phone} {amount} -> {dest} {status}{C.END}")


def _wd_history_items(blob):
    data = blob.get("data") if isinstance(blob, dict) else blob
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    items = data.get("list") or data.get("records") or data.get("items") or data.get("rows") or []
    return items if isinstance(items, list) else []


def _wd_row_amount(it):
    raw = it.get("total_amount") or it.get("amount") or it.get("price") or it.get("money") or it.get("quantity") or it.get("cash") or ""
    try:
        n = float(str(raw).replace(",", ""))
    except Exception:
        return ""
    if n >= 10000:
        n = n / 100.0
    if n <= 0:
        return ""
    if abs(n - int(n)) < 0.001:
        return str(int(n))
    return "%.2f" % n


def _wd_row_gcash(it):
    if not isinstance(it, dict):
        return ""
    keys = (
        "account_no", "g_cash_no", "gcash_no", "gcash", "gCashNo", "g_cash",
        "pay_account", "payAccount", "receive_account", "receiveAccount",
        "card_no", "cardNo", "bank_account", "bankAccount", "account",
        "to_account", "toAccount", "withdraw_account", "withdrawAccount",
    )
    raw = ""
    for k in keys:
        v = it.get(k)
        if v not in (None, ""):
            raw = str(v).strip()
            break
    if not raw:
        for nest_k in ("account", "pay_info", "payInfo", "extra", "detail"):
            nest = it.get(nest_k)
            if isinstance(nest, dict):
                raw = _wd_row_gcash(nest)
                if raw:
                    return raw
    if not raw:
        return ""
    digits = "".join(c for c in raw if c.isdigit())
    if len(digits) >= 10:
        try:
            return normalize_phone(digits[-10:] if len(digits) > 10 and digits.startswith("63") else digits)
        except Exception:
            return raw
    return raw


def _wd_row_label(it):
    name = str(
        it.get("status_desc") or it.get("status_name") or it.get("status_text") or it.get("state_name") or ""
    ).strip().lower()
    st = str(it.get("status") or it.get("state") or it.get("msg") or it.get("ship_status") or "").strip().lower()
    blob = (name + " " + st).strip()
    if any(x in blob for x in ("success", "complete", "completed", "done", "paid", "finish")):
        return "SUCCESS"
    if any(x in blob for x in ("suspend", "reject", "fail", "cancel", "refund", "refuse")):
        return "FAIL"
    if any(x in blob for x in ("pending", "process", "wait", "review", "audit", "doing")):
        return "PENDING"
    if st in ("2", "success"):
        return "SUCCESS"
    if st in ("3", "4", "5", "-1"):
        return "FAIL"
    if st in ("0", "1", "6", "7"):
        return "PENDING"
    if blob:
        return "PENDING"
    return "PENDING"


def fetch_withdraw_history(session, token, suid, device_id, limit=10):
    """Latest GCash withdraw rows using PlaytimeConsole's signed history request."""
    body = {
        "token": token,
        "page": "1",
        "page_number": str(max(1, int(limit))),
        "date_type": "2",
        "status": "0",
    }
    headers = {
        "suid": suid,
        "dudd": device_id,
        "terminal": "4",
        "client-version": "2.9.0",
        "User-Agent": "PlayTime-mobile/28.94 CFNetwork/3860.300.31 Darwin/25.2.0",
        "Accept": "*/*",
    }
    response = post_signed(
        session, "/api/v2/exchange/list", body, headers,
        require_s=True, max_retry=3,
    )
    if response is None:
        return [], "net"
    try:
        result = response.json()
    except Exception:
        return [], "net"
    code = result.get("code")
    msg = str(result.get("msg") or "")
    if _token_dead(code, msg):
        return None, "dead"
    if code not in (200, "200", 0, "0"):
        return [], "empty"
    items = [item for item in _wd_history_items(result) if isinstance(item, dict)]
    return (items, "ok") if items else ([], "empty")


def check_one_withdraw_history(phone, all_acc, json_acc, proxy):
    acc, token, suid, password, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    if not token:
        return {
            "phone": phone, "label": "NO TOKEN", "amount": "", "gcash": "", "order": "", "when": "",
        }
    last = "net"
    for attempt in range(1, 4):
        if attempt == 1:
            session, use_proxy, ip = open_pt_session(phone, quiet=True)
        else:
            session, use_proxy, ip = open_rotate_session(phone, proxy, n=attempt)
        items, kind = fetch_withdraw_history(session, token, suid, device_id)
        last = kind
        if kind == "dead":
            add_to_retoken(phone)
            return {
                "phone": phone, "label": "TOKEN DEAD", "amount": "", "gcash": "", "order": "", "when": "",
            }
        if kind == "ok":
            it = items[0]
            order = str(it.get("no") or it.get("order_no") or it.get("id") or "")
            when = str(it.get("created_at") or it.get("time") or it.get("create_time") or it.get("updated_at") or "")
            gcash = _wd_row_gcash(it)
            if not gcash:
                try:
                    _, picked = list_bound_gcash(session, token, suid, device_id)
                    gcash = str((picked or {}).get("account_no") or "")
                    if gcash:
                        gcash = normalize_phone(gcash) if "".join(c for c in gcash if c.isdigit()) else gcash
                except Exception:
                    gcash = ""
            return {
                "phone": phone,
                "label": _wd_row_label(it),
                "amount": _wd_row_amount(it),
                "gcash": gcash,
                "order": order,
                "when": when,
            }
        if kind == "empty":
            return {
                "phone": phone, "label": "NONE", "amount": "", "gcash": "", "order": "", "when": "",
            }
        time.sleep(0.35)
    return {
        "phone": phone, "label": "ERROR", "amount": "", "gcash": "", "order": last, "when": "",
    }


def run_check_withdraw_history(cfg):
    print(f"""
{C.M}CHECK WITHDRAW HISTORY{C.END}
  Saved token. No CF. Latest withdraw: SUCCESS / PENDING / FAIL / NONE + GCash number
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} accounts.txt (tokened only)
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    phones = []
    if choice == "2":
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(":")[0]))
    else:
        skipped = 0
        for a in load_accounts():
            p = phone_key(a["phone"])
            if _account_has_token(p, all_acc.get(p)):
                phones.append(p)
            else:
                skipped += 1
        if skipped:
            print(f"  skip {skipped} with no saved token")
    phones = list(dict.fromkeys(p for p in phones if p))
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    try:
        concurrent = int(input(f"{C.C}Concurrent (1-96) [{min(32, len(phones))}]: {C.END}").strip() or str(min(32, len(phones))))
    except Exception:
        concurrent = min(32, len(phones))
    concurrent = max(1, min(96, concurrent, len(phones)))
    print(f"{C.G}{len(phones)} phones | workers {concurrent}{C.END}")
    proxy = load_proxy()
    json_acc = load_accounts_json()
    rows = []
    lock = threading.Lock()
    counts = {"SUCCESS": 0, "PENDING": 0, "FAIL": 0, "NONE": 0, "TOKEN DEAD": 0, "NO TOKEN": 0, "ERROR": 0}

    def one(phone):
        res = check_one_withdraw_history(phone, all_acc, json_acc, proxy)
        label = res.get("label") or "ERROR"
        color = C.G
        if label == "PENDING":
            color = C.Y
        elif label in ("FAIL", "TOKEN DEAD", "ERROR", "NO TOKEN"):
            color = C.R
        elif label == "NONE":
            color = C.C
        extra = " ".join(x for x in (res.get("amount"), res.get("gcash"), res.get("order"), res.get("when")) if x)
        line = ("  %s%s  %s%s%s" % (color, phone, label, ("  " + extra) if extra else "", C.END))
        with lock:
            counts[label] = counts.get(label, 0) + 1
            rows.append(res)
            print(line, flush=True)
        return res

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, phones))

    order = {"PENDING": 0, "FAIL": 1, "SUCCESS": 2, "NONE": 3, "TOKEN DEAD": 4, "NO TOKEN": 5, "ERROR": 6}
    rows.sort(key=lambda r: (order.get(r.get("label"), 9), str(r.get("phone") or "")))
    with open(WITHDRAW_STATUS_FILE, "w", encoding="utf-8") as f:
        for r in rows:
            f.write("%s|%s|%s|%s|%s|%s\n" % (
                r.get("label") or "ERROR",
                r.get("phone") or "",
                r.get("amount") or "",
                r.get("gcash") or "",
                r.get("order") or "",
                r.get("when") or "",
            ))
    print(f"\n{C.M}WITHDRAW CHECK DONE{C.END}")
    print(
        "  success %s  pending %s  fail %s  none %s  dead %s  no-token %s  error %s"
        % (
            counts.get("SUCCESS", 0),
            counts.get("PENDING", 0),
            counts.get("FAIL", 0),
            counts.get("NONE", 0),
            counts.get("TOKEN DEAD", 0),
            counts.get("NO TOKEN", 0),
            counts.get("ERROR", 0),
        )
    )
    pending = [r for r in rows if r.get("label") == "PENDING"]
    if pending:
        print(f"  {C.Y}pending {len(pending)}:{C.END}")
        for r in pending[:40]:
            print(f"    {r['phone']}  {r.get('amount') or ''}  {r.get('gcash') or ''}  {r.get('order') or ''}")
        if len(pending) > 40:
            print(f"    ... +{len(pending) - 40}")
    print(f"  {C.G}saved {WITHDRAW_STATUS_FILE}{C.END}")


def _pb_fields(buf):
    i = 0
    out = []
    while i < len(buf):
        key, i2 = 0, i
        shift = 0
        while i2 < len(buf) and shift < 70:
            c = buf[i2]
            i2 += 1
            key |= (c & 0x7F) << shift
            if not (c & 0x80):
                break
            shift += 7
        if i2 == i:
            break
        i = i2
        fn, wt = key >> 3, key & 7
        if wt == 0:
            n, shift = 0, 0
            while i < len(buf) and shift < 70:
                c = buf[i]
                i += 1
                n |= (c & 0x7F) << shift
                if not (c & 0x80):
                    break
                shift += 7
            out.append((fn, n))
        elif wt == 2:
            ln, shift = 0, 0
            while i < len(buf) and shift < 70:
                c = buf[i]
                i += 1
                ln |= (c & 0x7F) << shift
                if not (c & 0x80):
                    break
                shift += 7
            out.append((fn, buf[i:i + ln]))
            i += ln
        elif wt == 1:
            i += 8
        elif wt == 5:
            i += 4
        else:
            break
    return out


def spark_open(session, token, suid, device_id, game_id, client_version, internal_version, proxy=None, label=""):
    """General SparkGame opener. game_id e.g. 10108/10109/10112."""
    import websocket
    who = f"{label} " if label else ""
    gid = str(game_id)
    extra = {
        "dudd": device_id,
        "suid": suid,
        "CaType": "SparkGame",
        "token": token,
    }
    r = post_signed(session, "/api/v2/jili/login", {
        "token": token,
        "third_game_id": gid,
        "company_id": "12",
    }, extra)
    if not r:
        print(f"  {C.R}{who}{gid} login failed{C.END}")
        return None
    try:
        data = r.json()
    except Exception:
        print(f"  {C.R}{who}{gid} login not JSON{C.END}")
        return None
    game_url = data.get("game_url") or ""
    if not game_url:
        print(f"  {C.R}{who}No game_url {data}{C.END}")
        return None
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(game_url).query)
    ops = (qs.get("ops") or [""])[0]
    if not ops:
        print(f"  {C.R}{who}No ops in game_url{C.END}")
        return None
    device = json.dumps({
        "device_browser": "chrome",
        "device_browser_version": "159.0.0.0",
        "device_os": "Windows",
        "device_os_version": "",
        "device_user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
    }, separators=(",", ":"))
    body = {
        "op_token": "Playmate",
        "op_player_session": ops,
        "op_param": "",
        "game_id": int(game_id),
        "platform": "1",
        "dev_mode": 0,
        "client_version": client_version,
        "internal_client_version": internal_version,
        "device": device,
    }
    headers = {
        "Content-Type": "application/json;charset=UTF-8",
        "Origin": "https://d3q71u8xipzal6.cloudfront.net",
        "Referer": "https://d3q71u8xipzal6.cloudfront.net/",
    }
    info = None
    for attempt in range(1, 4):
        try:
            lr = session.post("https://api-new.tongitstime.ph/user/login", json=body, headers=headers, timeout=20)
            info = lr.json()
            break
        except Exception as e:
            print(f"  {C.Y}{who}{gid} user login retry {attempt}/3: {e}{C.END}")
            time.sleep(1)
    if not info:
        print(f"  {C.R}{who}{gid} user login failed{C.END}")
        return None
    user = info.get("user") or {}
    game_token = info.get("token")
    user_id = user.get("id")
    if not game_token or not user_id:
        print(f"  {C.R}{who}{gid} user login failed: {str(info)[:220]}{C.END}")
        return None
    bal = int(user.get("balance") or 0)
    print(f"  {who}{gid} in. balance {bal / 100:.2f}")
    ws = None
    for attempt in range(1, 4):
        try:
            ws = websocket.create_connection(
                "wss://game-new.tongitstime.ph/gate",
                timeout=15,
                header=["Origin: https://d3q71u8xipzal6.cloudfront.net"],
                **ws_proxy_kwargs(proxy),
            )
            break
        except Exception as e:
            print(f"  {C.Y}{who}{gid} WS retry {attempt}/3: {e}{C.END}")
            time.sleep(1)
    if not ws:
        print(f"  {C.R}{who}{gid} WS failed{C.END}")
        return None

    def send(frame):
        ws.send(frame, opcode=2)

    def recv_until(match, timeout=6):
        ws.settimeout(timeout)
        start = time.time()
        last = None
        while time.time() - start < timeout:
            try:
                msg = ws.recv()
            except Exception as e:
                if "timed out" in str(e).lower() or "Timeout" in type(e).__name__:
                    continue
                print(f"  {C.R}{who}{gid} gate closed: {e}{C.END}")
                return None
            if isinstance(msg, str):
                msg = msg.encode()
            fields = _pb_fields(msg)
            nums = {f: v for f, v in fields if isinstance(v, int)}
            last = (nums.get(1), nums.get(2))
            if match(nums):
                return fields
        print(f"  {C.Y}{who}{gid} wait timeout last={last}{C.END}")
        return None

    cmd_match = 20000 + int(game_id) % 1000
    cmd_room = 30000 + int(game_id) % 1000
    ts = int(time.time())
    auth_inner = _pb_var(1, 0) + _pb_var(2, int(user_id)) + _pb_bytes(3, game_token.encode()) + _pb_var(4, 10000)
    send(_pb_var(1, 10001) + _pb_var(2, 2001) + _pb_bytes(3, auth_inner) + _pb_var(4, ts))
    if not recv_until(lambda n: n.get(1) == 10001):
        ws.close()
        return None
    room = _pb_var(1, 0) + _pb_var(2, 0) + _pb_var(3, 0) + _pb_var(4, 0) + _pb_bytes(5, b"")
    match_inner = (
        _pb_var(1, 0) + _pb_var(2, int(user_id)) + _pb_var(3, 2) + _pb_var(4, 1)
        + _pb_var(5, 0) + _pb_var(6, 0) + _pb_bytes(7, b"") + _pb_bytes(8, room)
    )
    send(_pb_var(1, cmd_match) + _pb_var(2, 3001) + _pb_bytes(3, match_inner) + _pb_var(4, int(time.time())))
    if not recv_until(lambda n: n.get(1) == cmd_match):
        ws.close()
        return None
    send(_pb_var(1, cmd_room) + _pb_var(2, 0) + _pb_bytes(3, b"") + _pb_var(4, int(time.time())))
    if not recv_until(lambda n: n.get(1) == cmd_room and n.get(2) == 1, timeout=8):
        print(f"  {C.Y}{who}Room not ready{C.END}")
        ws.close()
        return None
    print(f"  {C.G}{who}{gid} table ready{C.END}")
    ws.settimeout(0.2)
    while True:
        try:
            ws.recv()
        except Exception:
            break
    return {"ws": ws, "balance": bal, "send": send, "label": label, "cmd_room": cmd_room, "_debug_spins": 3}


def spark_spin(game, bet_cents):
    ws = game["ws"]
    ts = int(time.time())
    cmd_room = game.get("cmd_room", 30108)
    bet_msg = _pb_var(1, int(bet_cents)) + _pb_var(2, 0) + _pb_var(3, 0)
    try:
        game["send"](_pb_var(1, cmd_room) + _pb_var(2, 2) + _pb_bytes(3, bet_msg) + _pb_var(4, ts))
    except Exception as e:
        print(f"  {C.R}{game.get('label', '')} Spin send failed: {e}{C.END}")
        return None
    ws.settimeout(8)
    start = time.time()
    prev_bal = game.get("balance", 0)
    while time.time() - start < 8:
        try:
            msg = ws.recv()
        except Exception:
            break
        if isinstance(msg, str):
            msg = msg.encode()
        fields = _pb_fields(msg)
        nums = {f: v for f, v in fields if isinstance(v, int)}
        if nums.get(1) != cmd_room or nums.get(2) != 3:
            continue
        inner = b""
        for f, v in fields:
            if f == 3 and isinstance(v, (bytes, bytearray)):
                inner = v
                break
        inner_nums = {f: v for f, v in _pb_fields(inner) if isinstance(v, int)}
        bet = inner_nums.get(3)
        if cmd_room == 30108:
            if bet is None or int(bet) != int(bet_cents):
                continue
            bal = inner_nums.get(6)
        else:
            bet = bet_cents if bet is None else bet
            bal = inner_nums.get(12)
            if bal == prev_bal:
                continue
        win = inner_nums.get(5, 0)
        if bal is None:
            continue
        game["balance"] = bal
        return {"bet": bet, "win": win, "balance": bal}
    return None


def garuda_open(session, token, suid, device_id, proxy=None, label=""):
    return spark_open(session, token, suid, device_id, 10108, "3.1.56", 12, proxy, label)


def garuda_spin(game, bet_cents):
    return spark_spin(game, bet_cents)


def run_garuda(cfg):
    print(f"""
{C.M}GRAND GARUDA (SparkGame 10108){C.END}
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
  Fixed bet 5. Same spin count on every account, up to 32 at once.
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    phones = []
    if choice == "3":
        phones = [phone_key(a["phone"]) for a in load_accounts()]
    else:
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    missing = [p for p in phones if p not in all_acc]
    fill_pass = ""
    if missing:
        print(f"  {C.Y}{len(missing)} not in accounts.txt{C.END}")
        fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
    else:
        fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
    bet_peso = 5
    try:
        spins = int(input(f"{C.C}Spins (10): {C.END}").strip() or "10")
        concurrent = int(input(f"{C.C}Concurrent (1-32) ({min(32, len(phones))}): {C.END}").strip() or str(min(32, len(phones))))
    except Exception:
        print(f"{C.R}Bad number{C.END}")
        return
    if spins < 1:
        print(f"{C.R}Spins must be > 0{C.END}")
        return
    concurrent = max(1, min(32, len(phones), concurrent))
    bet_cents = bet_peso * 100
    print(f"  {len(phones)} accounts | {spins} spins x fixed bet {bet_peso} | workers {concurrent}")
    proxies = load_proxies()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    results = []
    result_lock = __import__("threading").Lock()

    def one(phone):
        acc, saved_token, saved_suid, password, device_id = resolve_saved_auth(phone, all_acc)
        password = password or fill_pass
        if not password and not saved_token:
            print(f"  {C.R}{phone} no password or saved token{C.END}", flush=True)
            with result_lock:
                results.append((phone, "NO AUTH", 0))
            return
        game = None
        done = 0
        try:
            session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
            print(f"  {phone} login IP={ip}", flush=True)
            token, suid, uid = login_with_security_check(
                session, phone, password, device_id, cfg,
                existing_token=saved_token, existing_suid=saved_suid, skip_otp=True,
            )
            if not token:
                print(f"  {C.R}{phone} login failed{C.END}", flush=True)
                with result_lock:
                    results.append((phone, "LOGIN FAIL", 0))
                return
            if not acc:
                password = used_login_password(session, password)
                with result_lock:
                    all_acc[phone] = {"phone": phone, "password": password, "device_id": device_id, "token": token}

            def open_table(rotate=False):
                nonlocal game, session, use_proxy, ip, token, suid
                if game:
                    try:
                        game["ws"].close()
                    except Exception:
                        pass
                    game = None
                if rotate and ip and ip != "direct":
                    remember_dead_ip(ip)
                    with _proxy_lock:
                        _global_used_ips.add(ip)
                    session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                    print(f"  {phone} new IP={ip}", flush=True)

                if rotate:
                    print(f"  {phone} re-login for fresh token...", flush=True)
                    new_token, new_suid, new_uid = login_with_security_check(
                        session, phone, password, device_id, cfg,
                        existing_token=token, existing_suid=suid, skip_otp=True,
                    )
                    if not new_token:
                        print(f"  {C.R}{phone} re-login failed{C.END}", flush=True)
                        return False
                    token, suid = new_token, new_suid or suid
                    print(f"  {C.G}{phone} fresh token ready{C.END}", flush=True)

                for attempt in range(1, 4):
                    game = garuda_open(session, token, suid, device_id, use_proxy, label=phone)
                    if game:
                        return True
                    print(f"  {C.Y}{phone} table retry {attempt}/3{C.END}", flush=True)
                    if attempt < 3 and ip and ip != "direct":
                        remember_dead_ip(ip)
                        with _proxy_lock:
                            _global_used_ips.add(ip)
                        session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                        print(f"  {phone} new IP={ip}", flush=True)
                        print(f"  {phone} re-login after IP rotate...", flush=True)
                        new_token, new_suid, new_uid = login_with_security_check(
                            session, phone, password, device_id, cfg,
                            existing_token=token, existing_suid=suid, skip_otp=True,
                        )
                        if new_token:
                            token, suid = new_token, new_suid or suid
                            print(f"  {C.G}{phone} fresh token after rotate{C.END}", flush=True)
                        else:
                            print(f"  {C.R}{phone} re-login after rotate failed{C.END}", flush=True)
                            return False
                    time.sleep(1)
                return False

            if not open_table():
                with result_lock:
                    results.append((phone, "OPEN FAIL", 0))
                return
            start_bal_cents = game.get("balance", 0)
            start_bal = start_bal_cents / 100
            print(f"  {phone} start bal {start_bal:.2f}", flush=True)
            last_beat = time.time()
            misses = 0
            while done < spins:
                n = done + 1
                if game.get("balance", 0) < bet_cents:
                    print(f"  {C.Y}{phone} balance too low{C.END}", flush=True)
                    break
                if time.time() - last_beat >= 3:
                    try:
                        game["send"](_pb_var(1, 0) + _pb_var(2, 0) + _pb_var(4, int(time.time())))
                    except Exception:
                        pass
                    last_beat = time.time()
                before = game.get("balance", 0)
                result = garuda_spin(game, bet_cents)
                if not result:
                    misses += 1
                    print(f"  {C.Y}{phone} spin {n} failed, retry {misses}/3. left {spins - done}{C.END}", flush=True)
                    if misses < 3:
                        time.sleep(0.6)
                        continue
                    print(f"  {C.Y}{phone} reconnect, continue spin {n}/{spins}{C.END}", flush=True)
                    while not open_table(rotate=True):
                        print(f"  {C.Y}{phone} reconnect retry in 2s{C.END}", flush=True)
                        time.sleep(2)
                    misses = 0
                    last_beat = time.time()
                    if game.get("balance", before) != before:
                        done = n
                        net = (game["balance"] / 100) - start_bal
                        net_color = C.G if net >= 0 else C.R
                        print(f"  {phone} {n}/{spins} counted after reconnect bal {game['balance'] / 100:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
                    continue
                misses = 0
                done = n
                cur_bal = result["balance"] / 100
                net = cur_bal - start_bal
                net_color = C.G if net >= 0 else C.R
                print(
                    f"  {phone} {n}/{spins} bet {result['bet'] / 100:.2f} "
                    f"win {result['win'] / 100:.2f} bal {cur_bal:.2f} "
                    f"net {net_color}{net:+.2f}{C.END}",
                    flush=True,
                )
            bal = game.get("balance", 0) / 100 if game else 0
            net = bal - start_bal
            net_color = C.G if net >= 0 else C.R
            with result_lock:
                results.append((phone, f"{done}/{spins}", bal, net))
            print(f"  {C.G}{phone} done {done}/{spins} bal {bal:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
        except Exception as e:
            print(f"  {C.R}{phone} garuda error: {e}{C.END}", flush=True)
            with result_lock:
                results.append((phone, f"{done}/{spins} FAIL", 0))
        finally:
            if game:
                try:
                    game["ws"].close()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, phones))
    completed = sum(1 for item in results if item[1] == f"{spins}/{spins}")
    print(f"\n{C.M}GARUDA DONE | completed {completed}/{len(phones)}{C.END}")
    total_net = 0.0
    total_final = 0.0
    for item in results:
        phone, status, bal = item[0], item[1], item[2]
        net = item[3] if len(item) > 3 else 0.0
        total_net += net
        total_final += float(bal or 0)
        net_color = C.G if net >= 0 else C.R
        print(f"  {phone} {status} bal {bal:.2f} net {net_color}{net:+.2f}{C.END}")
    total_color = C.G if total_net >= 0 else C.R
    print(f"  {C.BOLD}TOTAL NET (from start bal): {total_color}{total_net:+.2f}{C.END}")
    print(f"  {C.BOLD}TOTAL FINAL: {total_final:.2f}{C.END}")


def run_wild_showdown(cfg):
    print(f"""
{C.M}WILD BOUNTY SHOWDOWN (SparkGame 10112){C.END}
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
  Same spins and bet on every account, at the same time.
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    phones = []
    if choice == "3":
        phones = [phone_key(a["phone"]) for a in load_accounts()]
    else:
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    missing = [p for p in phones if p not in all_acc]
    fill_pass = ""
    if missing:
        print(f"  {C.Y}{len(missing)} not in accounts.txt{C.END}")
        fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
    else:
        fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
    try:
        spins = int(input(f"{C.C}Spins (10): {C.END}").strip() or "10")
        bet_peso = int(input(f"{C.C}Bet pesos (10): {C.END}").strip() or "10")
        concurrent = int(input(f"{C.C}Concurrent (1-32) ({min(10, len(phones))}): {C.END}").strip() or str(min(10, len(phones))))
    except Exception:
        print(f"{C.R}Bad number{C.END}")
        return
    if spins < 1 or bet_peso < 1:
        print(f"{C.R}Spins and bet must be > 0{C.END}")
        return
    concurrent = max(1, min(32, len(phones), concurrent))
    bet_cents = bet_peso * 100
    print(f"  {len(phones)} accounts | {spins} spins x {bet_peso} | workers {concurrent}")
    proxies = load_proxies()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    results = []
    result_lock = __import__("threading").Lock()

    def one(phone):
        acc = all_acc.get(phone)
        password = (acc or {}).get("password") or fill_pass
        device_id = (acc or {}).get("device_id") or generate_device_id()
        if not password:
            print(f"  {C.R}{phone} no password{C.END}", flush=True)
            with result_lock:
                results.append((phone, "NO PASS", 0))
            return
        game = None
        done = 0
        try:
            session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
            print(f"  {phone} login IP={ip}", flush=True)
            token, suid, uid = login_with_security_check(session, phone, password, device_id, cfg)
            if not token:
                print(f"  {C.R}{phone} login failed{C.END}", flush=True)
                with result_lock:
                    results.append((phone, "LOGIN FAIL", 0))
                return
            if not acc:
                password = used_login_password(session, password)
                with result_lock:
                    all_acc[phone] = {"phone": phone, "password": password, "device_id": device_id, "token": token}

            def open_table(rotate=False):
                nonlocal game, session, use_proxy, ip, token, suid
                if game:
                    try:
                        game["ws"].close()
                    except Exception:
                        pass
                    game = None
                if rotate and ip and ip != "direct":
                    remember_dead_ip(ip)
                    with _proxy_lock:
                        _global_used_ips.add(ip)
                    session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                    print(f"  {phone} new IP={ip}", flush=True)

                print(f"  {phone} re-login for fresh token...", flush=True)
                new_token, new_suid, new_uid = login_with_security_check(session, phone, password, device_id, cfg)
                if not new_token:
                    print(f"  {C.R}{phone} re-login failed{C.END}", flush=True)
                    return False
                token, suid = new_token, new_suid or suid
                print(f"  {C.G}{phone} fresh token ready{C.END}", flush=True)

                for attempt in range(1, 4):
                    game = spark_open(session, token, suid, device_id, 10112, "1.0.5", 9, use_proxy, phone)
                    if game:
                        return True
                    print(f"  {C.Y}{phone} table retry {attempt}/3{C.END}", flush=True)
                    if attempt < 3 and ip and ip != "direct":
                        remember_dead_ip(ip)
                        with _proxy_lock:
                            _global_used_ips.add(ip)
                        session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                        print(f"  {phone} new IP={ip}", flush=True)
                        print(f"  {phone} re-login after IP rotate...", flush=True)
                        new_token, new_suid, new_uid = login_with_security_check(session, phone, password, device_id, cfg)
                        if new_token:
                            token, suid = new_token, new_suid or suid
                            print(f"  {C.G}{phone} fresh token after rotate{C.END}", flush=True)
                        else:
                            print(f"  {C.R}{phone} re-login after rotate failed{C.END}", flush=True)
                            return False
                    time.sleep(1)
                return False

            if not open_table():
                with result_lock:
                    results.append((phone, "OPEN FAIL", 0))
                return
            start_bal_cents = game.get("balance", 0)
            start_bal = start_bal_cents / 100
            print(f"  {phone} start bal {start_bal:.2f}", flush=True)
            last_beat = time.time()
            misses = 0
            while done < spins:
                n = done + 1
                if game.get("balance", 0) < bet_cents:
                    print(f"  {C.Y}{phone} balance too low{C.END}", flush=True)
                    break
                if time.time() - last_beat >= 3:
                    try:
                        game["send"](_pb_var(1, 0) + _pb_var(2, 0) + _pb_var(4, int(time.time())))
                    except Exception:
                        pass
                    last_beat = time.time()
                before = game.get("balance", 0)
                result = spark_spin(game, bet_cents)
                if not result:
                    misses += 1
                    print(f"  {C.Y}{phone} spin {n} failed, retry {misses}/3. left {spins - done}{C.END}", flush=True)
                    if misses < 3:
                        time.sleep(0.6)
                        continue
                    print(f"  {C.Y}{phone} reconnect, continue spin {n}/{spins}{C.END}", flush=True)
                    if not open_table(rotate=True):
                        break
                    misses = 0
                    last_beat = time.time()
                    if game.get("balance", before) <= before - bet_cents:
                        done = n
                        net = (game["balance"] / 100) - start_bal
                        net_color = C.G if net >= 0 else C.R
                        print(f"  {phone} {n}/{spins} counted after reconnect bal {game['balance'] / 100:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
                    continue
                misses = 0
                done = n
                cur_bal = result["balance"] / 100
                net = cur_bal - start_bal
                net_color = C.G if net >= 0 else C.R
                print(
                    f"  {phone} {n}/{spins} bet {result['bet'] / 100:.2f} "
                    f"win {result['win'] / 100:.2f} bal {cur_bal:.2f} "
                    f"net {net_color}{net:+.2f}{C.END}",
                    flush=True,
                )
                time.sleep(0.35)
            bal = game.get("balance", 0) / 100 if game else 0
            net = bal - start_bal
            net_color = C.G if net >= 0 else C.R
            with result_lock:
                results.append((phone, f"{done}/{spins}", bal, net))
            print(f"  {C.G}{phone} done {done}/{spins} bal {bal:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
        except Exception as e:
            print(f"  {C.R}{phone} showdown error: {e}{C.END}", flush=True)
            with result_lock:
                results.append((phone, f"{done}/{spins} FAIL", 0))
        finally:
            if game:
                try:
                    game["ws"].close()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, phones))
    print(f"\n{C.M}WILD SHOWDOWN DONE{C.END}")
    CAPITAL_PER_SIM = 150.0
    total_net = 0.0
    total_final = 0.0
    played = 0
    for item in results:
        phone, status, bal = item[0], item[1], item[2]
        net = item[3] if len(item) > 3 else 0.0
        total_net += net
        total_final += float(bal or 0)
        played += 1
        net_color = C.G if net >= 0 else C.R
        profit_vs_capital = float(bal or 0) - CAPITAL_PER_SIM
        p_color = C.G if profit_vs_capital >= 0 else C.R
        print(f"  {phone} {status} bal {bal:.2f} net {net_color}{net:+.2f}{C.END} | vs 150 {p_color}{profit_vs_capital:+.2f}{C.END}")
    total_color = C.G if total_net >= 0 else C.R
    total_capital = played * CAPITAL_PER_SIM
    total_profit = total_final - total_capital
    profit_color = C.G if total_profit >= 0 else C.R
    print(f"  {C.BOLD}TOTAL NET (from start bal): {total_color}{total_net:+.2f}{C.END}")
    print(f"  {C.BOLD}CAPITAL: {played} x {CAPITAL_PER_SIM:.0f} = {total_capital:.2f}{C.END}")
    print(f"  {C.BOLD}TOTAL FINAL: {total_final:.2f}{C.END}")
    print(f"  {C.BOLD}TOTAL PROFIT: {profit_color}{total_profit:+.2f}{C.END}")


def run_royal_ace(cfg):
    print(f"""
{C.M}ROYAL ACE (SparkGame 10109){C.END}
  {C.G}[2]{C.END} Paste phones
  {C.G}[3]{C.END} Load from accounts.txt
  Same spins and bet on every account, at the same time.
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    phones = []
    if choice == "3":
        phones = [phone_key(a["phone"]) for a in load_accounts()]
    else:
        print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
    if not phones:
        print(f"{C.R}No accounts{C.END}")
        return
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    missing = [p for p in phones if p not in all_acc]
    fill_pass = ""
    if missing:
        print(f"  {C.Y}{len(missing)} not in accounts.txt{C.END}")
        fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
    else:
        fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
    try:
        spins = int(input(f"{C.C}Spins (10): {C.END}").strip() or "10")
        bet_peso = int(input(f"{C.C}Bet pesos (10): {C.END}").strip() or "10")
        concurrent = int(input(f"{C.C}Concurrent (1-32) ({min(10, len(phones))}): {C.END}").strip() or str(min(10, len(phones))))
    except Exception:
        print(f"{C.R}Bad number{C.END}")
        return
    if spins < 1 or bet_peso < 1:
        print(f"{C.R}Spins and bet must be > 0{C.END}")
        return
    concurrent = max(1, min(32, len(phones), concurrent))
    bet_cents = bet_peso * 100
    print(f"  {len(phones)} accounts | {spins} spins x {bet_peso} | workers {concurrent}")
    proxies = load_proxies()
    used_ips = set()
    ip_lock = __import__("threading").Lock()
    results = []
    result_lock = __import__("threading").Lock()

    def one(phone):
        acc = all_acc.get(phone)
        password = (acc or {}).get("password") or fill_pass
        device_id = (acc or {}).get("device_id") or generate_device_id()
        if not password:
            print(f"  {C.R}{phone} no password{C.END}", flush=True)
            with result_lock:
                results.append((phone, "NO PASS", 0))
            return
        game = None
        done = 0
        try:
            session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
            print(f"  {phone} login IP={ip}", flush=True)
            token, suid, uid = login_with_security_check(session, phone, password, device_id, cfg)
            if not token:
                print(f"  {C.R}{phone} login failed{C.END}", flush=True)
                with result_lock:
                    results.append((phone, "LOGIN FAIL", 0))
                return
            if not acc:
                password = used_login_password(session, password)
                with result_lock:
                    all_acc[phone] = {"phone": phone, "password": password, "device_id": device_id, "token": token}

            def open_table(rotate=False):
                nonlocal game, session, use_proxy, ip, token, suid
                if game:
                    try:
                        game["ws"].close()
                    except Exception:
                        pass
                    game = None
                if rotate and ip and ip != "direct":
                    remember_dead_ip(ip)
                    with _proxy_lock:
                        _global_used_ips.add(ip)
                    session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                    print(f"  {phone} new IP={ip}", flush=True)

                print(f"  {phone} re-login for fresh token...", flush=True)
                new_token, new_suid, new_uid = login_with_security_check(session, phone, password, device_id, cfg)
                if not new_token:
                    print(f"  {C.R}{phone} re-login failed{C.END}", flush=True)
                    return False
                token, suid = new_token, new_suid or suid
                print(f"  {C.G}{phone} fresh token ready{C.END}", flush=True)

                for attempt in range(1, 4):
                    game = spark_open(session, token, suid, device_id, 10109, "3.1.37", 10, use_proxy, phone)
                    if game:
                        return True
                    print(f"  {C.Y}{phone} table retry {attempt}/3{C.END}", flush=True)
                    if attempt < 3 and ip and ip != "direct":
                        remember_dead_ip(ip)
                        with _proxy_lock:
                            _global_used_ips.add(ip)
                        session, use_proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
                        print(f"  {phone} new IP={ip}", flush=True)
                        print(f"  {phone} re-login after IP rotate...", flush=True)
                        new_token, new_suid, new_uid = login_with_security_check(session, phone, password, device_id, cfg)
                        if new_token:
                            token, suid = new_token, new_suid or suid
                            print(f"  {C.G}{phone} fresh token after rotate{C.END}", flush=True)
                        else:
                            print(f"  {C.R}{phone} re-login after rotate failed{C.END}", flush=True)
                            return False
                    time.sleep(1)
                return False

            if not open_table():
                with result_lock:
                    results.append((phone, "OPEN FAIL", 0))
                return
            start_bal_cents = game.get("balance", 0)
            start_bal = start_bal_cents / 100
            print(f"  {phone} start bal {start_bal:.2f}", flush=True)
            last_beat = time.time()
            misses = 0
            while done < spins:
                n = done + 1
                if game.get("balance", 0) < bet_cents:
                    print(f"  {C.Y}{phone} balance too low{C.END}", flush=True)
                    break
                if time.time() - last_beat >= 3:
                    try:
                        game["send"](_pb_var(1, 0) + _pb_var(2, 0) + _pb_var(4, int(time.time())))
                    except Exception:
                        pass
                    last_beat = time.time()
                before = game.get("balance", 0)
                result = spark_spin(game, bet_cents)
                if not result:
                    misses += 1
                    print(f"  {C.Y}{phone} spin {n} failed, retry {misses}/3. left {spins - done}{C.END}", flush=True)
                    if misses < 3:
                        time.sleep(0.6)
                        continue
                    print(f"  {C.Y}{phone} reconnect, continue spin {n}/{spins}{C.END}", flush=True)
                    if not open_table(rotate=True):
                        break
                    misses = 0
                    last_beat = time.time()
                    if game.get("balance", before) <= before - bet_cents:
                        done = n
                        net = (game["balance"] / 100) - start_bal
                        net_color = C.G if net >= 0 else C.R
                        print(f"  {phone} {n}/{spins} counted after reconnect bal {game['balance'] / 100:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
                    continue
                misses = 0
                done = n
                cur_bal = result["balance"] / 100
                net = cur_bal - start_bal
                net_color = C.G if net >= 0 else C.R
                print(
                    f"  {phone} {n}/{spins} bet {result['bet'] / 100:.2f} "
                    f"win {result['win'] / 100:.2f} bal {cur_bal:.2f} "
                    f"net {net_color}{net:+.2f}{C.END}",
                    flush=True,
                )
                time.sleep(0.35)
            bal = game.get("balance", 0) / 100 if game else 0
            net = bal - start_bal
            net_color = C.G if net >= 0 else C.R
            with result_lock:
                results.append((phone, f"{done}/{spins}", bal, net))
            print(f"  {C.G}{phone} done {done}/{spins} bal {bal:.2f} net {net_color}{net:+.2f}{C.END}", flush=True)
        except Exception as e:
            print(f"  {C.R}{phone} royal ace error: {e}{C.END}", flush=True)
            with result_lock:
                results.append((phone, f"{done}/{spins} FAIL", 0))
        finally:
            if game:
                try:
                    game["ws"].close()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, phones))
    print(f"\n{C.M}ROYAL ACE DONE{C.END}")
    CAPITAL_PER_SIM = 150.0
    total_net = 0.0
    total_final = 0.0
    played = 0
    for item in results:
        phone, status, bal = item[0], item[1], item[2]
        net = item[3] if len(item) > 3 else 0.0
        total_net += net
        total_final += float(bal or 0)
        played += 1
        net_color = C.G if net >= 0 else C.R
        profit_vs_capital = float(bal or 0) - CAPITAL_PER_SIM
        p_color = C.G if profit_vs_capital >= 0 else C.R
        print(f"  {phone} {status} bal {bal:.2f} net {net_color}{net:+.2f}{C.END} | vs 150 {p_color}{profit_vs_capital:+.2f}{C.END}")
    total_color = C.G if total_net >= 0 else C.R
    total_capital = played * CAPITAL_PER_SIM
    total_profit = total_final - total_capital
    profit_color = C.G if total_profit >= 0 else C.R
    print(f"  {C.BOLD}TOTAL NET (from start bal): {total_color}{total_net:+.2f}{C.END}")
    print(f"  {C.BOLD}CAPITAL: {played} x {CAPITAL_PER_SIM:.0f} = {total_capital:.2f}{C.END}")
    print(f"  {C.BOLD}TOTAL FINAL: {total_final:.2f}{C.END}")
    print(f"  {C.BOLD}TOTAL PROFIT: {profit_color}{total_profit:+.2f}{C.END}")


_FOUR_SLOT_PRINT = threading.Lock()


def _four_slot_out(*args, **kwargs):
    kwargs.setdefault("flush", True)
    with _FOUR_SLOT_PRINT:
        print(*args, **kwargs)


def _four_slot_close(game):
    if not game:
        return
    ws = game.get("ws")
    if not ws:
        return
    try:
        ws.close()
    except Exception:
        pass


def _four_slot_ge(phone, session, token, suid, device_id, bet, spins):
    game = ge_open(session, token, suid, device_id)
    if not game:
        return 0
    if not ge_handshake(game):
        _four_slot_out("  %s%s GE handshake failed%s" % (C.R, phone, C.END))
        return 0
    done = 0
    for n in range(1, spins + 1):
        if not ge_spin_one(game, bet):
            _four_slot_out("  %s%s GE spin %s/%s failed%s" % (C.R, phone, n, spins, C.END))
            break
        done = n
        _four_slot_out("  %s GE %s/%s bet %s" % (phone, n, spins, bet))
    return done


def _four_slot_spark(phone, session, token, suid, device_id, proxy, gid, ver, iver, bet_cents, spins, label):
    game = None
    for attempt in range(1, 4):
        game = spark_open(session, token, suid, device_id, gid, ver, iver, proxy, phone)
        if game:
            break
        _four_slot_out("  %s%s %s table retry %s/3%s" % (C.Y, phone, label, attempt, C.END))
        time.sleep(1)
    if not game:
        return 0
    game["_debug_spins"] = 0
    sock = getattr(game.get("ws"), "sock", None)
    if sock is not None:
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass
    done = 0
    misses = 0
    try:
        while done < spins:
            n = done + 1
            if game.get("balance", 0) < bet_cents:
                _four_slot_out("  %s%s %s balance too low%s" % (C.Y, phone, label, C.END))
                break
            result = spark_spin(game, bet_cents)
            if not result:
                misses += 1
                if misses < 3:
                    time.sleep(0.6)
                    continue
                _four_slot_out("  %s%s %s spin %s failed%s" % (C.Y, phone, label, n, C.END))
                break
            misses = 0
            done = n
            _four_slot_out(
                "  %s %s %s/%s bet %.2f win %.2f bal %.2f"
                % (
                    phone,
                    label,
                    n,
                    spins,
                    result["bet"] / 100,
                    result["win"] / 100,
                    result["balance"] / 100,
                )
            )
    finally:
        _four_slot_close(game)
    return done


def run_four_slots(cfg):
    print(
        """
%sFOUR SLOTS%s
  [12] Golden Empire  [13] Grand Garuda  [14] Wild Bounty  [15] Royal Ace
  Same packets as those options. 5 spins each. Accounts concurrent.
  %s[2]%s Paste accounts (phone or phone|pw)
  %s[3]%s Load from accounts.txt
"""
        % (C.M, C.END, C.G, C.END, C.G, C.END)
    )
    choice = input("%sAccount source [2/3] (2): %s" % (C.Y, C.END)).strip() or "2"
    phones = []
    if choice == "3":
        phones = [phone_key(a["phone"]) for a in load_accounts()]
    else:
        print("%sPaste accounts. Empty line to finish:%s" % (C.C, C.END))
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
    phones = list(dict.fromkeys(p for p in phones if p))
    if not phones:
        print("%sNo accounts%s" % (C.R, C.END))
        return
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    missing = [p for p in phones if p not in all_acc]
    if missing:
        print("  %s%s not in accounts.txt%s" % (C.Y, len(missing), C.END))
        fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
    else:
        fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
    try:
        spins = int(input("%sSpins per slot (5): %s" % (C.C, C.END)).strip() or "5")
        bet_peso = int(input("%sBet pesos (1): %s" % (C.C, C.END)).strip() or "1")
        default_n = min(8, len(phones))
        concurrent = int(
            input("%sConcurrent accounts (8-16) (%s): %s" % (C.C, default_n, C.END)).strip() or str(default_n)
        )
    except Exception:
        print("%sBad number%s" % (C.R, C.END))
        return
    if spins < 1 or bet_peso < 1:
        print("%sSpins and bet must be > 0%s" % (C.R, C.END))
        return
    concurrent = max(1, min(16, len(phones), concurrent))
    _four_slots_play(
        phones, cfg, fill_pass=fill_pass, spins=spins, bet_peso=bet_peso, concurrent=concurrent,
    )


def _four_slots_play(phones, cfg, fill_pass="", extra_acc=None, spins=5, bet_peso=1, concurrent=None):
    """Same GE / Garuda / Wild Bounty / Royal Ace spins as menu [36]."""
    phones = list(dict.fromkeys(phone_key(p) for p in (phones or []) if p))
    if not phones:
        print("%sNo accounts for four slots%s" % (C.Y, C.END))
        return
    spins = max(1, int(spins or 5))
    bet_peso = max(1, int(bet_peso or 1))
    concurrent = max(1, min(16, len(phones), int(concurrent or min(8, len(phones)))))
    ge_bet = float(bet_peso)
    bet_cents = bet_peso * 100
    print(
        "%s%s accounts | %s spins x 4 slots | ₱%s all four | workers %s%s"
        % (C.G, len(phones), spins, bet_peso, concurrent, C.END)
    )
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    extra = {}
    for row in extra_acc or []:
        k = phone_key((row or {}).get("phone") or "")
        if k:
            extra[k] = row
    proxies = load_proxies()
    used_ips = set()
    ip_lock = threading.Lock()
    results = []
    result_lock = threading.Lock()

    def one(phone):
        rec = extra.get(phone) or {}
        acc = all_acc.get(phone) or {}
        password = rec.get("password") or acc.get("password") or fill_pass
        device_id = rec.get("device_id") or acc.get("device_id") or generate_device_id()
        session = rec.get("session")
        token = rec.get("token") or ""
        suid = rec.get("suid") or ""
        use_proxy = rec.get("proxy")
        counts = {"GE": 0, "Garuda": 0, "Wild Bounty": 0, "Royal Ace": 0}
        try:
            if not session or not token:
                if not password:
                    _four_slot_out("  %s%s no password%s" % (C.R, phone, C.END))
                    with result_lock:
                        results.append((phone, "NO PASS"))
                    return
                session, use_proxy, ip = open_unique_session(
                    phone, next_proxy() if proxies else None, used_ips, ip_lock
                )
                _four_slot_out("  %s login IP=%s" % (phone, ip))
                token, suid, uid = login_with_security_check(session, phone, password, device_id, cfg)
                if not token:
                    _four_slot_out("  %s%s login failed%s" % (C.R, phone, C.END))
                    with result_lock:
                        results.append((phone, "LOGIN FAIL"))
                    return
            else:
                _four_slot_out("  %s reuse token IP=%s" % (phone, rec.get("ip") or ""))
            counts["GE"] = _four_slot_ge(phone, session, token, suid, device_id, ge_bet, spins)
            counts["Garuda"] = _four_slot_spark(
                phone, session, token, suid, device_id, use_proxy, 10108, "3.1.37", 10, bet_cents, spins, "Garuda"
            )
            counts["Wild Bounty"] = _four_slot_spark(
                phone, session, token, suid, device_id, use_proxy, 10112, "1.0.5", 9, bet_cents, spins, "Wild Bounty"
            )
            counts["Royal Ace"] = _four_slot_spark(
                phone, session, token, suid, device_id, use_proxy, 10109, "3.1.37", 10, bet_cents, spins, "Royal Ace"
            )
            line = "GE %s/%s | Garuda %s/%s | Wild %s/%s | Ace %s/%s" % (
                counts["GE"],
                spins,
                counts["Garuda"],
                spins,
                counts["Wild Bounty"],
                spins,
                counts["Royal Ace"],
                spins,
            )
            _four_slot_out("  %s%s %s%s" % (C.G, phone, line, C.END))
            with result_lock:
                results.append((phone, line))
        except Exception as e:
            _four_slot_out("  %s%s four-slot error: %s%s" % (C.R, phone, e, C.END))
            with result_lock:
                results.append((phone, "FAIL"))

    with ThreadPoolExecutor(max_workers=concurrent) as ex:
        list(ex.map(one, phones))
    print("\n%sFOUR SLOTS DONE%s" % (C.M, C.END))
    for phone, status in results:
        print("  %s %s" % (phone, status))


def generate_x_content_security():
    """Placeholder x-content-security. Key constant from HAR.
    secret and signature are random. For full success, reverse the real generation.
    """
    import base64
    key = "UrgHp*co13a8"
    secret = base64.b64encode(os.urandom(32)).decode().rstrip("=")
    signature = base64.b64encode(os.urandom(32)).decode().rstrip("=")
    return f"key={key};secret={secret};signature={signature}"


def generate_journey_key(cope: str, timestamp: int = None) -> str:
    """Generate the v1. journey key from cope using the site's AES-GCM logic.
    From main JS: SHA-256('registration-journey:req:v1:' + cope) as AES key,
    encrypt {v:1, ts, cope} with AES-GCM, output v1. + base64url(iv + ciphertext).
    """
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import base64
    import json as _json

    if timestamp is None:
        timestamp = int(time.time() * 1000)

    prefix = "registration-journey:req:v1"
    key_material = hashlib.sha256(f"{prefix}:{cope}".encode()).digest()
    aesgcm = AESGCM(key_material)

    nonce = os.urandom(12)
    plaintext = _json.dumps({"v": 1, "ts": timestamp, "cope": cope}, separators=(",", ":")).encode()
    aad = prefix.encode()

    ciphertext = aesgcm.encrypt(nonce, plaintext, aad)
    combined = nonce + ciphertext
    b64 = base64.b64encode(combined).decode().rstrip("=").replace("+", "-").replace("/", "_")
    return f"v1.{b64}"


def run_kinglaro_register(cfg):
    import base64
    print(f"""
{C.M}KINGLARO REGISTER (CypherLink + HAR){C.END}
  [1] Manual phone + OTP
  [2] CypherLink auto (phones from DB, OTP auto-read)
""")
    mode = input(f"{C.Y}Mode [1/2] (2): {C.END}").strip() or "2"

    ua_b64 = base64.b64encode(b"Mozilla/5.0 (Windows").decode().rstrip("=")
    device_id = ua_b64 + str(int(time.time() * 1000))[-10:]

    session = make_session()
    session.headers.update({
        "Origin": "https://www.kinglaro.ph",
        "Referer": "https://www.kinglaro.ph/sw.js",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36",
    })

    def common_headers():
        return {
            "accept-platformid": "4",
            "accept-channelid": "1",
            "accept-subchannelid": "0",
            "accept-version": "1.0.2",
            "accept-deviceid": device_id,
            "accept-eventsourceurl": "https://www.kinglaro.ph/#/",
            "accept-fbp": "fb.1.1793696105475.3319637647",
            "accept-language": "en",
            "authorization": "",
            "accept": "application/json, text/plain, */*",
            "content-type": "application/json",
            "x-content-security": generate_x_content_security(),
            "Origin": "https://www.kinglaro.ph",
            "Referer": "https://www.kinglaro.ph/sw.js",
        }

    def do_register(phone, password):
        # Preload
        print(f"  {C.Y}Getting preload / cope...{C.END}")
        r_preload = session.get("https://www.kinglaro.ph/lobby/api/preload", headers=common_headers(), timeout=20)
        try:
            cope = r_preload.json().get("data", {}).get("server_cfg", {}).get("cope")
        except Exception:
            cope = None
        if not cope:
            print(f"  {C.R}No cope{C.END}")
            return False
        print(f"  {C.G}Got cope{C.END}")

        # Journey key
        journey_key = generate_journey_key(cope)
        journey_url = f"https://www.kinglaro.ph/lobby/api/journey/{device_id}"
        r_journey = session.post(journey_url, json={"key": journey_key}, headers=common_headers(), timeout=20)
        try:
            ticket = r_journey.json().get("data", {}).get("ticket")
        except Exception:
            ticket = None
        if not ticket:
            print(f"  {C.R}No ticket{C.END}")
            return False
        print(f"  {C.G}Got ticket{C.END}")

        # sendCode
        mobile = "+63" + phone.lstrip("0")
        body_send = {"mobile_or_email": mobile, "token": "", "type": 1}
        print(f"  Sending code to {mobile}...")
        r = session.post("https://www.kinglaro.ph/lobby/api/user/sendCode",
                         json=body_send, headers=common_headers(), timeout=20)
        print(f"  sendCode: {r.status_code} {r.text[:150]}")
        if r.status_code != 200 or (r.text and r.json().get("code") != 0):
            mobile = "+630" + phone.lstrip("0")
            body_send["mobile_or_email"] = mobile
            r = session.post("https://www.kinglaro.ph/lobby/api/user/sendCode",
                             json=body_send, headers=common_headers(), timeout=20)
            print(f"  sendCode (fallback): {r.status_code} {r.text[:150]}")

        # OTP
        if mode == "2":
            send_time = int(time.time() * 1000)
            otp = get_latest_otp(phone, after_timestamp=send_time - 2000, max_age_seconds=45, wait_seconds=50)
        else:
            otp = input(f"{C.Y}Enter OTP for {phone}: {C.END}").strip()
        if not otp:
            print(f"  {C.R}No OTP{C.END}")
            return False
        print(f"  {C.G}OTP: {otp}{C.END}")

        # register
        pw_enc = base64.b64encode((password + "d41d8cd98f00b204e9800998ecf8427e").encode()).decode()
        body_reg = {
            "mobile": mobile,
            "email": "",
            "username": phone,
            "password": pw_enc,
            "verify_code": otp,
            "client_type": 1,
            "invitation_code": "",
            "channel_id": 1,
            "device_model": "Web",
            "os_version": "Chrome",
            "game_version": 21,
            "app_version": "1.0.2",
            "client_id": device_id,
            "device_id": device_id,
            "HxU": 3, "OBZ": 1, "xAt": 2, "BDg": 8, "Zho": 2,
            "Kof": "j", "WBq": 5, "Mun": "ipy",
            "Bim": "fwpnqzefmdvdpcsyaiqr",
            "regist_finger": "431fae2550d042ac3bd7bf4131c9109a",
            "login_finger": "431fae2550d042ac3bd7bf4131c9109a",
            "device_detail": "web",
            "ticket": ticket,
        }
        print(f"  Registering...")
        r2 = session.post("https://www.kinglaro.ph/lobby/api/user/register",
                          json=body_reg, headers=common_headers(), timeout=20)
        print(f"  register: {r2.status_code} {r2.text[:250]}")
        try:
            data = r2.json()
            if data.get("code") == 0:
                token = data["data"]["accessToken"]
                uid = data["data"]["userInfo"]["uid"]
                print(f"  {C.G}Registered. uid={uid}{C.END}")
                save_account(phone, password, token, str(uid), device_id)
                if mode == "2":
                    mark_cypherlink_status(phone, "Success")
                return True
            else:
                print(f"  {C.R}Failed: {data.get('msg')}{C.END}")
                if mode == "2":
                    mark_cypherlink_status(phone, "Failed")
                return False
        except Exception as e:
            print(f"  {C.R}Error: {e}{C.END}")
            if mode == "2":
                mark_cypherlink_status(phone, "Failed")
            return False

    if mode == "2":
        phones = get_cypherlink_phones()
        if not phones:
            print(f"  {C.R}No phones in CypherLink DB{C.END}")
            return
        print(f"  {C.G}{len(phones)} phones from CypherLink{C.END}")
        password = input(f"{C.C}Password for all: {C.END}").strip() or "123123qwe"
        for phone in phones:
            print(f"\n{C.C}=== {phone} ==={C.END}")
            do_register(phone, password)
            time.sleep(random.uniform(2, 5))
    else:
        phone = input(f"{C.C}Phone (09...): {C.END}").strip()
        if not phone:
            return
        password = input(f"{C.C}Password: {C.END}").strip() or "123123qwe"
        do_register(phone, password)


import socket as _ct_socket
import ssl as _ct_ssl
import base64 as _ct_b64
import threading as _ct_th
from datetime import timezone as _ct_tz
from requests.adapters import HTTPAdapter as _CTHTTPAdapter

CT_API = "https://qm7.playmidas552.net"
CT_BET_WINDOW = 16.0
CT_KEEP_BAL = 10.0
# 4-coins. Alive if 50+. Drop below 10 after login. All-in picks the table that packs the most chips.

def _ct_mount(session):
    try:
        ad = _CTHTTPAdapter(pool_connections=8, pool_maxsize=8, max_retries=0)
        session.mount("https://", ad)
        session.mount("http://", ad)
    except Exception:
        pass

def _ct_fresh_direct():
    """Kingmaker HTTPS. Proxy WRONG_VERSION — send this host direct."""
    s = requests.Session()
    s.trust_env = False
    s.verify = False
    s.proxies = {}
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Origin": "https://cdn.playmidas552.net",
        "Referer": "https://cdn.playmidas552.net/",
    })
    _ct_mount(s)
    return s

def _ct_chip_value(c):
    if isinstance(c, dict):
        c = c.get("value") or c.get("amount") or c.get("chip") or 0
    try:
        v = float(c)
    except Exception:
        return 0.0
    return v if v > 0 else 0.0

def ct_table_for(bal):
    bal = float(bal or 0)
    if bal >= 300:
        return 4
    if bal >= 150:
        return 3
    if bal >= 50:
        return 2
    return 0

def ct_stakes(balance, chips, max_bet, exact=None):
    """Chip combo <= balance and max_bet. Max 40 chips.
    exact: only return a combo that totals that amount, else []."""
    cap = float(max_bet or 0) or float(balance)
    if exact is not None:
        want = round(float(exact), 2)
        if want <= 0 or want > min(float(balance), cap) + 0.001:
            return []
        amount = want
    else:
        amount = round(min(float(balance), cap), 2)
    raw = sorted({v for v in (_ct_chip_value(c) for c in (chips or [])) if v > 0}, reverse=True)
    if not raw:
        raw = [1.0]
    cents = int(round(amount * 100))
    chip_c = sorted({int(round(c * 100)) for c in raw if int(round(c * 100)) > 0}, reverse=True)
    if not chip_c or cents < chip_c[-1]:
        return []
    max_n = 40
    target = cents
    if target > 250000:
        stakes = []
        left = amount
        min_chip = raw[-1]
        for _ in range(max_n):
            if left < min_chip - 0.001:
                break
            chip = next((c for c in raw if c <= left + 0.001), None)
            if chip is None:
                break
            stakes.append(int(chip) if float(chip).is_integer() else round(chip, 2))
            left = round(left - chip, 2)
        return stakes
    can = [False] * (target + 1)
    prev = [-1] * (target + 1)
    used = [0] * (target + 1)
    nchip = [0] * (target + 1)
    can[0] = True
    for v in range(target + 1):
        if not can[v] or nchip[v] >= max_n:
            continue
        for c in chip_c:
            nv = v + c
            if nv > target:
                continue
            if not can[nv] or nchip[v] + 1 < nchip[nv]:
                can[nv] = True
                prev[nv] = v
                used[nv] = c
                nchip[nv] = nchip[v] + 1
    best = 0
    for v in range(target, 0, -1):
        if can[v]:
            best = v
            break
    if exact is not None and best != cents:
        return []
    if best <= 0:
        return []
    out_c = []
    v = best
    while v > 0:
        c = used[v]
        if c <= 0:
            break
        out_c.append(c)
        v = prev[v]
    out_c.sort(reverse=True)
    out = []
    for c in out_c:
        val = c / 100.0
        out.append(int(val) if val.is_integer() else round(val, 2))
    return out

def ct_best_allin(lobbies, players):
    """Pick table 2/3/4 that all-ins every account. Never lobby 1."""
    ranked = []
    for n, lobby in (lobbies or {}).items():
        try:
            n = int(n)
        except Exception:
            continue
        if n not in (2, 3, 4):
            continue
        cap = min(float(lobby.get("max_even") or 0) or 1e9, float(lobby.get("max_odd") or 0) or 1e9)
        chips = lobby.get("chips") or []
        per = []
        ok = True
        dust = 0.0
        total = 0.0
        for acc in players:
            bal = float(acc.get("balance") or 0)
            st = ct_stakes(bal, chips, cap)
            amt = round(sum(st), 2) if st else 0.0
            if amt <= 0:
                ok = False
                break
            per.append((st, amt))
            total += amt
            dust += max(0.0, round(bal - amt, 2))
        if not ok:
            continue
        ranked.append((dust, -total, n, lobby, per))
    ranked.sort()
    if not ranked:
        return None, None, []
    dust, _neg, table, lobby, per = ranked[0]
    return table, lobby, per

def ct_stake_tries(balance, chips, max_bet):
    """Packed chips first (lands in the window). Dust only if it is a real chip."""
    packed = ct_stakes(balance, chips, max_bet)
    cap = float(max_bet or 0) or float(balance)
    bal = round(float(balance), 2)
    chip_vals = {
        round(_ct_chip_value(c), 2)
        for c in (chips or [])
        if _ct_chip_value(c) > 0
    }
    tries = []
    if packed:
        tries.append(packed)
        dust = round(bal - sum(packed), 2)
        extra = int(dust) if float(dust).is_integer() else round(dust, 2)
        if dust >= 0.009 and sum(packed) + dust <= cap + 0.001 and round(float(extra), 2) in chip_vals:
            tries.append(packed + [extra])
    elif 0.009 <= bal <= cap + 0.001 and round(bal, 2) in chip_vals:
        whole = int(bal) if float(bal).is_integer() else bal
        tries.append([whole])
    out = []
    seen = set()
    for t in tries:
        key = tuple(t)
        if key in seen:
            continue
        seen.add(key)
        out.append(t)
    return out

def ct_span_clusters(accs, max_diff):
    """Even fight groups whose balance span is <= max_diff. Odd leftover sits."""
    ordered = sorted(
        accs,
        key=lambda a: (float(a.get("balance") or 0), str(a.get("phone") or "")),
    )
    clusters = []
    span = float(max_diff or 0)
    for acc in ordered:
        bal = float(acc.get("balance") or 0)
        if clusters:
            lo = float(clusters[-1][0].get("balance") or 0)
            if bal - lo <= span + 0.001:
                clusters[-1].append(acc)
                continue
        clusters.append([acc])
    fight, sit = [], []
    for g in clusters:
        g = list(g)
        if len(g) % 2 == 1:
            mid_bal = float(g[len(g) // 2].get("balance") or 0)
            odd_i = max(
                range(len(g)),
                key=lambda i: (
                    abs(float(g[i].get("balance") or 0) - mid_bal),
                    float(g[i].get("balance") or 0),
                ),
            )
            sit.append(g.pop(odd_i))
        if len(g) >= 2:
            fight.append(g)
        else:
            sit.extend(g)
    return fight, sit

def ct_endgame_pairs(accs):
    """No max-diff pair left: fight the two closest wallets on the same table."""
    by_t = {}
    sit = []
    for a in accs or []:
        t = ct_table_for(a.get("balance"))
        if not t:
            sit.append(a)
            continue
        by_t.setdefault(t, []).append(a)
    fight = []
    for t in sorted(by_t):
        group = sorted(by_t[t], key=lambda a: float(a.get("balance") or 0))
        if len(group) < 2:
            sit.extend(group)
            continue
        best_i, best_d = 0, 1e18
        for i in range(len(group) - 1):
            d = float(group[i + 1].get("balance") or 0) - float(group[i].get("balance") or 0)
            if d < best_d:
                best_d = d
                best_i = i
        fight.append([group[best_i], group[best_i + 1]])
        for j, a in enumerate(group):
            if j not in (best_i, best_i + 1):
                sit.append(a)
    return fight, sit

def ct_chips_for(amount, chips, max_bet, extra_ok=True):
    """Chip list totaling amount. Packed + leftover dust when extra_ok."""
    want = round(float(amount), 2)
    if want <= 0:
        return []
    cap = float(max_bet or 0) or want
    if want > cap + 0.001:
        return []
    exact = ct_stakes(want, chips, cap, exact=want)
    if exact and abs(round(sum(exact), 2) - want) <= 0.01:
        return exact
    packed = ct_stakes(want, chips, cap)
    if not packed:
        return []
    got = round(sum(packed), 2)
    if abs(got - want) <= 0.01:
        return packed
    dust = round(want - got, 2)
    if extra_ok and dust >= 0.009 and got + dust <= cap + 0.001:
        extra = int(dust) if float(dust).is_integer() else round(dust, 2)
        out = packed + [extra]
        if abs(round(sum(out), 2) - want) <= 0.01:
            return out
    return []

def ct_force_allin(stakes, balance, max_bet):
    """Empty the wallet: listed pack + leftover dust as last chip."""
    cap = float(max_bet or 0) or float(balance or 0)
    bal = round(min(float(balance or 0), cap), 2)
    st = [x for x in (stakes or []) if float(x or 0) > 0]
    got = round(sum(float(x) for x in st), 2) if st else 0.0
    dust = round(bal - got, 2)
    if dust >= 0.009:
        extra = int(dust) if float(dust).is_integer() else round(dust, 2)
        st.append(extra)
    if not st and bal >= 0.009:
        st = [int(bal) if float(bal).is_integer() else bal]
    amt = round(sum(float(x) for x in st), 2) if st else 0.0
    return st, amt

def _ct_merge_chips(*chip_lists):
    seen = set()
    out = []
    for chips in chip_lists:
        for c in chips or []:
            v = round(_ct_chip_value(c), 2)
            if v <= 0 or v in seen:
                continue
            seen.add(v)
            out.append(v)
    return out

def ct_pack_allin(lobbies, players):
    """Band table first. 250 stays on table 3. Never lobby 1. Never drop to a cheaper lobby if the band table can all-in."""
    if not players or not lobbies:
        return None, None, []
    bals = [float(a.get("balance") or 0) for a in players]
    need = max(bals) if bals else 0.0
    want = ct_table_for(min(bals) if bals else 0)
    pool = _ct_merge_chips(*[(lobbies.get(n) or {}).get("chips") for n in (2, 3, 4)])

    def pack_on(n, listed_only=False, use_pool=False):
        lobby = lobbies.get(n)
        if not lobby:
            return None
        cap = min(float(lobby.get("max_even") or 0) or 1e9, float(lobby.get("max_odd") or 0) or 1e9)
        if cap < 1e8 and cap + 0.001 < need:
            return None
        chips = lobby.get("chips") or []
        pack_chips = _ct_merge_chips(chips, pool) if use_pool else chips
        out = []
        for acc in players:
            bal = round(float(acc.get("balance") or 0), 2)
            limit = bal if cap >= 1e8 else min(cap, bal)
            st = ct_stakes(bal, pack_chips, limit)
            st2, amt2 = ct_force_allin(st, bal, limit)
            if amt2 + 0.001 < bal:
                return None
            if listed_only and not _ct_chips_listed(st2, pack_chips):
                return None
            out.append((st2, amt2))
        if len(out) != len(players):
            return None
        return n, lobby, out

    if want:
        got = pack_on(want, listed_only=False, use_pool=True)
        if got:
            return got
    for n in (4, 3, 2):
        if not n or n == want or n not in lobbies:
            continue
        if want and n < want:
            continue
        got = pack_on(n, listed_only=True, use_pool=False)
        if got:
            return got
    for n in (3, 2):
        if not n or n == want or n not in lobbies:
            continue
        if want and n >= want:
            continue
        got = pack_on(n, listed_only=True, use_pool=True)
        if got:
            return got
    return None, None, []

def _ct_chips_listed(stakes, chips):
    vals = {round(_ct_chip_value(c), 2) for c in (chips or []) if _ct_chip_value(c) > 0}
    if not stakes:
        return False
    return all(round(float(x), 2) in vals for x in stakes)

def ct_pack_equal(lobbies, players):
    """One table, same listed-chip stake for every account = min packed wallet."""
    if not players:
        return None, None, []
    ranked = []
    for n, lobby in (lobbies or {}).items():
        cap = min(float(lobby.get("max_even") or 0) or 1e9, float(lobby.get("max_odd") or 0) or 1e9)
        chips = lobby.get("chips") or []
        packed_amts = []
        ok_pack = True
        for acc in players:
            bal = round(float(acc.get("balance") or 0), 2)
            st = ct_stakes(bal, chips, min(cap, bal))
            amt = round(sum(st), 2) if st else 0.0
            if amt <= 0 or not _ct_chips_listed(st, chips):
                ok_pack = False
                break
            packed_amts.append(amt)
        if not ok_pack:
            continue
        target = min(packed_amts)
        per = []
        ok = True
        for acc in players:
            bal = round(float(acc.get("balance") or 0), 2)
            if bal + 0.001 < target:
                ok = False
                break
            st = ct_chips_for(target, chips, min(cap, bal), extra_ok=False)
            if not st or abs(round(sum(st), 2) - target) > 0.01 or not _ct_chips_listed(st, chips):
                ok = False
                break
            per.append((st, target))
        if not ok or len(per) != len(players):
            continue
        ranked.append((-target, n, lobby, per))
    if not ranked:
        return None, None, []
    ranked.sort()
    _neg, table, lobby, per = ranked[0]
    return table, lobby, per

def _ct_http(sess, method, url, headers, body, timeout):
    if method == "GET":
        return sess.get(url, headers=headers, timeout=timeout)
    if method == "DELETE":
        return sess.delete(url, headers=headers, timeout=timeout)
    return sess.post(
        url,
        data=json.dumps(body if body is not None else {}, separators=(",", ":")),
        headers=headers,
        timeout=timeout,
    )

def ct_api(session, method, path, token, body=None, timeout=20, tries=3):
    headers = {
        "Game-Identifier": "coin-toss",
        "X-Authentication-Token": token or "undefined",
        "Content-Type": "application/json;charset=UTF-8",
        "Accept": "application/json",
        "Origin": "https://cdn.playmidas552.net",
        "Referer": "https://cdn.playmidas552.net/",
    }
    url = CT_API + "/table/api" + path
    last = None
    tries = max(1, int(tries or 1))
    for attempt in range(tries):
        sess = _ct_fresh_direct() if getattr(session, "_ct_direct", False) else session
        try:
            r = _ct_http(sess, method, url, headers, body, timeout)
            if r.status_code in (401, 403):
                return r
            if r.status_code in (429, 502, 503, 504):
                session._ct_direct = True
                try:
                    r2 = _ct_http(_ct_fresh_direct(), method, url, headers, body, min(timeout, 6))
                    if r2 is not None and r2.status_code not in (429, 502, 503, 504):
                        return r2
                except Exception:
                    pass
                if attempt + 1 < tries:
                    time.sleep(0.15)
                    continue
                return r
            return r
        except Exception as e:
            last = e
            if _ct_ssl_err(e):
                session._ct_direct = True
                try:
                    r = _ct_http(_ct_fresh_direct(), method, url, headers, body, min(timeout, 6))
                    return r
                except Exception as e2:
                    last = e2
            if attempt + 1 < tries:
                time.sleep(0.15)
                continue
            raise last

def _ct_auth_fail(err):
    """Real auth miss only. Do not match the JSON key 'token' or 'login no response'."""
    if isinstance(err, dict):
        s = str(err.get("message") or err.get("msg") or err.get("errors") or "")
    else:
        s = str(err or "")
    low = s.lower()
    if not low:
        return False
    if "unauthorized" in low or "unauthorised" in low:
        return True
    if "token expired" in low or "expired token" in low or "invalid token" in low:
        return True
    if "abnormal" in low and "token" in low:
        return True
    if "sign-in" in low or "please login" in low:
        return True
    return False

def _ct_ssl_err(err):
    s = str(err or "").lower()
    return any(k in s for k in (
        "ssl", "wrong_version", "wrong version", "eof occurred",
        "broken pipe", "connection reset", "max retries",
        "timed out", "timeout", "read timeout",
    ))

def _ct_retryable_bet(err):
    s = str(err or "").lower()
    if any(k in s for k in (
        "closed", "close bet", "insufficient", "balance", "limit", "already",
        "invalid stake", "min bet", "is_not_allowed_to_bet", "not_allowed_to_bet",
    )):
        return False
    if _ct_auth_fail(s):
        return False
    return True

def _ct_parse_join(r):
    if r is not None and getattr(r, "status_code", 0) in (401, 403):
        return None, "Unauthorized"
    try:
        data = r.json()
    except Exception:
        return None, "join HTTP " + str(getattr(r, "status_code", "?"))
    member = data.get("roomMember") or {}
    room = member.get("room") or {}
    if not room.get("id"):
        err = data.get("message") or data.get("errors") or data
        return None, str(err)[:180]
    return {
        "room_id": str(room["id"]),
        "room_name": room.get("name") or "",
        "member_id": str(member.get("id") or ""),
    }, ""

def ct_open_table(session, pt_token, suid, device_id):
    last_err = "open fail"
    for attempt in range(3):
        extra = {
            "dudd": device_id,
            "suid": suid or "",
            "CaType": "KM",
            "token": pt_token,
            "client-version": "2.10.5",
        }
        r = post_signed(session, "/api/v2/jili/login", {
            "token": pt_token,
            "third_game_id": "Coin_Toss",
            "company_id": "20",
        }, extra)
        if not r:
            last_err = "login no response"
            time.sleep(0.15)
            continue
        try:
            data = r.json()
        except Exception:
            last_err = "login not json"
            time.sleep(0.15)
            continue
        game_url = data.get("game_url") or ""
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(game_url).query)
        player = (qs.get("token") or [""])[0]
        if not player:
            last_err = "no launch token " + str(data.get("msg") or data.get("code") or "")
            time.sleep(0.15)
            continue
        blob = game_url
        try:
            launch = session.get(
                "https://support.qm7.playmidas552.net/api/kingmakerqm/launchGame",
                params={"playerToken": player, "gameId": "coin-toss"},
                headers={"Referer": "https://www.ptgaming.ph/"},
                allow_redirects=False,
                timeout=12,
            )
            loc = launch.headers.get("Location") or launch.headers.get("location") or ""
            if loc.startswith("/"):
                loc = urllib.parse.urljoin("https://support.qm7.playmidas552.net", loc)
            blob = loc + "\n" + (launch.text or "") + "\n" + game_url
            if "params=" not in blob:
                launch2 = session.get(
                    "https://support.qm7.playmidas552.net/api/kingmakerqm/launchGame",
                    params={"playerToken": player, "gameId": "coin-toss"},
                    headers={"Referer": "https://www.ptgaming.ph/"},
                    allow_redirects=True,
                    timeout=12,
                )
                blob += "\n" + (launch2.url or "") + "\n" + (launch2.text or "")
        except Exception as e:
            last_err = "launch " + str(e)
            time.sleep(0.15)
            continue
        m = re.search(r"params=([^&\s\"']+)", blob)
        if not m:
            last_err = "no params HTTP " + str(getattr(launch, "status_code", "?"))
            time.sleep(0.15)
            continue
        params = urllib.parse.unquote(m.group(1))
        try:
            sess = ct_api(session, "POST", "/sessions", None, {"params": params})
            body = sess.json()
        except Exception as e:
            last_err = "session " + str(e)
            time.sleep(0.15)
            continue
        if getattr(sess, "status_code", 0) in (401, 403):
            last_err = "Unauthorized"
            time.sleep(0.15)
            continue
        msg = ""
        if isinstance(body, dict):
            msg = str(body.get("message") or body.get("msg") or "")
        if msg and _ct_auth_fail(msg):
            last_err = msg
            time.sleep(0.15)
            continue
        block = (body or {}).get("session") or {}
        token = block.get("token") or ""
        if not token:
            last_err = "session no token " + str(body)[:160]
            time.sleep(0.15)
            continue
        bal = float((block.get("player") or {}).get("balance") or 0)
        return {"ct_token": token, "balance": bal}, ""
    return None, last_err

def ct_lobbies(session, token):
    r = ct_api(session, "GET", "/lobbies", token, timeout=20)
    found = {}
    for lobby in (r.json().get("lobbies") or []):
        if lobby.get("tag") != "4-coins":
            continue
        name = (lobby.get("name") or "").upper().strip()
        for num in (1, 2, 3, 4):
            if name == "LOBBY " + str(num):
                limits = lobby.get("betOptionLimits") or {}
                chips = lobby.get("availableChipOptions") or lobby.get("chipOptions") or []
                chip_vals = [v for v in (_ct_chip_value(c) for c in chips) if v > 0]
                min_bet = float(lobby.get("minBet") or 0) or (min(chip_vals) if chip_vals else 0)
                found[num] = {
                    "id": lobby["id"],
                    "chips": chips,
                    "min_bet": min_bet,
                    "max_even": float(limits.get("ct-even") or lobby.get("maxBet") or 0),
                    "max_odd": float(limits.get("ct-odd") or lobby.get("maxBet") or 0),
                }
    return found

def ct_join(session, token, lobby_id, room_id=None):
    """Join one room. If room_id is set, never open a second lobby room."""
    last_err = "join fail"
    attempts = []
    if room_id:
        attempts.append(("POST", "/rooms/" + str(room_id) + "/room_members", {}))
        attempts.append(("POST", "/lobbies/" + str(lobby_id) + "/room_members", {"roomId": room_id}))
    else:
        attempts.append(("POST", "/lobbies/" + str(lobby_id) + "/room_members", {}))
    for method, path, body in attempts:
        for _try in range(3):
            try:
                r = ct_api(session, method, path, token, body, timeout=10)
                joined, err = _ct_parse_join(r)
                if joined:
                    got = str(joined.get("room_id") or "")
                    if room_id and got and got != str(room_id):
                        last_err = "wrong room " + got
                        break
                    return joined, ""
                last_err = err
                low = str(err).lower()
                if "already" in low or "member" in low:
                    if room_id:
                        return {"room_id": str(room_id), "room_name": "", "member_id": ""}, ""
                    break
                if r.status_code in (401, 403) or _ct_auth_fail(err):
                    return None, last_err
                if r.status_code in (400, 404, 422):
                    break
            except Exception as e:
                last_err = str(e)
            time.sleep(0.12)
    return None, last_err

def ct_leave(session, token, acc):
    mid = acc.get("member_id") or ""
    rid = acc.get("room_id") or ""
    paths = []
    if mid:
        paths.append("/room_members/" + str(mid))
        if rid:
            paths.append("/rooms/" + str(rid) + "/room_members/" + str(mid))
    if rid:
        paths.append("/rooms/" + str(rid) + "/room_members")
    for path in paths:
        try:
            ct_api(session, "DELETE", path, token, timeout=8)
            break
        except Exception:
            continue
    acc["room_id"] = ""
    acc["member_id"] = ""
    acc["lobby_id"] = ""

def ct_player_bal(session, token):
    for path in ("/player", "/sessions/current"):
        try:
            r = ct_api(session, "GET", path, token, timeout=12)
            data = r.json() if r is not None else {}
            block = data.get("player") or (data.get("session") or {}).get("player") or data
            if isinstance(block, dict) and block.get("balance") is not None:
                return float(block.get("balance") or 0)
        except Exception:
            continue
    return None

def _ct_play_wallet(play):
    """Settled wallet only. A completed play with no payout and no loss is not paid yet."""
    if str(play.get("state") or "") != "completed":
        return None
    if not (play.get("outcomeValues") or []):
        return None
    try:
        bal = float((play.get("player") or {}).get("balance") or 0)
    except Exception:
        bal = 0.0
    try:
        payout = float(play.get("payout") or 0)
    except Exception:
        payout = 0.0
    if payout <= 0:
        table = play.get("payoutTable") or {}
        if isinstance(table, dict):
            for row in table.values():
                if isinstance(row, dict):
                    try:
                        payout += float(row.get("win") or 0)
                    except Exception:
                        pass
    try:
        profit = float(play.get("profitAmount") or 0)
    except Exception:
        profit = 0.0
    if payout > 0:
        return payout if bal < 1 else bal
    if profit < 0:
        return bal
    return None

def ct_balance(session, token, previous, after_ts=None):
    """Latest settled play, then live player wallet. Always returns a number when the API answers."""
    path = "/plays?q=%7B%22s%22:[%22created_at+DESC%22]%7D&page=1&per_page=5"
    tries = 20 if after_ts else 1
    for i in range(tries):
        try:
            r = ct_api(session, "GET", path, token, timeout=12, tries=1)
            plays = r.json().get("plays") or []
            for play in plays:
                created = _ct_epoch(play.get("createdAt") or play.get("created_at"))
                fresh = after_ts is None or (created and created + 8 >= after_ts)
                if fresh:
                    got = _ct_play_wallet(play)
                    if got is not None:
                        return got
        except Exception:
            pass
        if i + 1 < tries:
            time.sleep(0.8)
    live = ct_player_bal(session, token)
    if live is not None:
        return live
    return previous if after_ts is None else None

def ct_bet(session, token, side, stakes, attempts=1, timeout=4):
    """Kingmaker bets go direct. Proxy timeout/SSL ate the 18s window."""
    last = "bet fail"
    attempts = max(1, int(attempts or 1))
    timeout = max(2, int(timeout or 4))
    session._ct_direct = True
    for attempt in range(attempts):
        try:
            r = ct_api(session, "POST", "/bets/batch_create", token, {
                "bets": [{"betOption": side, "stakes": stakes}],
            }, timeout=timeout, tries=1)
        except Exception as e:
            last = str(e)
            session._ct_direct = True
            if attempt + 1 < attempts or _ct_ssl_err(e):
                try:
                    r = ct_api(session, "POST", "/bets/batch_create", token, {
                        "bets": [{"betOption": side, "stakes": stakes}],
                    }, timeout=timeout, tries=1)
                except Exception as e2:
                    last = str(e2)
                    if attempt + 1 < attempts:
                        continue
                    return False, last
            else:
                return False, last
        if r.status_code in (401, 403):
            return False, "Unauthorized"
        try:
            data = r.json()
        except Exception:
            last = "HTTP " + str(getattr(r, "status_code", "?"))
            if attempt == 0:
                time.sleep(0.15)
                continue
            return False, last
        if r.status_code in (200, 201) and (data.get("bet") or data.get("betBatch") or data.get("bets")):
            return True, "ok"
        last = str(data.get("message") or data.get("errors") or data)[:180]
        if r.status_code in (401, 403) or _ct_auth_fail(last) or not _ct_retryable_bet(last):
            return False, last
        time.sleep(0.15)
    return False, last

def _ct_tcp(host, port, proxy_url, timeout):
    if not proxy_url:
        return _ct_socket.create_connection((host, port), timeout)
    pu = urllib.parse.urlparse(proxy_url)
    sock = _ct_socket.create_connection((pu.hostname, pu.port), timeout)
    auth = ""
    if pu.username:
        raw = urllib.parse.unquote(pu.username) + ":" + urllib.parse.unquote(pu.password or "")
        auth = "Proxy-Authorization: Basic " + _ct_b64.b64encode(raw.encode()).decode() + "\r\n"
    sock.sendall(("CONNECT %s:%s HTTP/1.1\r\nHost: %s:%s\r\n%s\r\n" % (host, port, host, port, auth)).encode())
    buf = b""
    sock.settimeout(timeout)
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            break
        buf += chunk
    if b" 200 " not in buf.split(b"\r\n", 1)[0]:
        sock.close()
        raise RuntimeError("proxy CONNECT failed")
    return sock

class _CTSock:
    def __init__(self, sock, extra=b""):
        self.sock = sock
        self.buf = extra
        self.sock.settimeout(1.0)

    def send(self, text):
        data = text.encode()
        n = len(data)
        mask = os.urandom(4)
        if n < 126:
            hdr = bytes([0x81, 0x80 | n])
        elif n < 65536:
            hdr = bytes([0x81, 0x80 | 126]) + struct.pack("!H", n)
        else:
            hdr = bytes([0x81, 0x80 | 127]) + struct.pack("!Q", n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(hdr + mask + masked)

    def _read(self, n):
        while len(self.buf) < n:
            try:
                chunk = self.sock.recv(65536)
            except _ct_socket.timeout:
                if not self.buf:
                    raise
                continue
            if not chunk:
                raise RuntimeError("socket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv(self):
        try:
            head = self._read(2)
        except _ct_socket.timeout:
            return ""
        ln = head[1] & 127
        if ln == 126:
            ext = self._read(2)
            ln = struct.unpack("!H", ext)[0]
        elif ln == 127:
            ext = self._read(8)
            ln = struct.unpack("!Q", ext)[0]
        if head[1] & 128:
            mask = self._read(4)
            raw = self._read(ln)
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(raw))
        else:
            data = self._read(ln)
        opcode = head[0] & 15
        if opcode == 8:
            raise RuntimeError("socket closed")
        if opcode == 9:
            try:
                self.sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))
            except Exception:
                pass
            return ""
        if opcode not in (1, 0):
            return ""
        return data.decode("utf-8", "replace")

def _ct_ws_open(proxy_url=None):
    host = "qm7.playmidas552.net"
    path = "/socket.io/?EIO=3&transport=websocket"
    raw = _ct_tcp(host, 443, proxy_url, 15)
    ctx = _ct_ssl.create_default_context()
    sock = ctx.wrap_socket(raw, server_hostname=host)
    key = _ct_b64.b64encode(os.urandom(16)).decode()
    req = (
        "GET " + path + " HTTP/1.1\r\n"
        "Host: " + host + "\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        "Sec-WebSocket-Key: " + key + "\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "Origin: https://cdn.playmidas552.net\r\n\r\n"
    )
    sock.sendall(req.encode())
    buf = b""
    sock.settimeout(15)
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            break
        buf += chunk
    if b" 101 " not in buf.split(b"\r\n", 1)[0]:
        sock.close()
        raise RuntimeError("websocket upgrade failed")
    extra = buf.split(b"\r\n\r\n", 1)[1]
    return _CTSock(sock, extra)

def _ct_epoch(value):
    if not value:
        return 0.0
    try:
        if isinstance(value, (int, float)):
            v = float(value)
            if v > 1e12:
                return v / 1000.0
            if v > 1e9:
                return v
            return 0.0
        s = str(value).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=_ct_tz.utc)
        return dt.timestamp()
    except Exception:
        return 0.0

def _ct_round_clock(data):
    rnd = data.get("round") if isinstance(data, dict) and isinstance(data.get("round"), dict) else data
    if not isinstance(rnd, dict):
        return 0.0, 0.0, 0.0
    close_at = 0.0
    for key in ("closeBetAt", "close_bet_at", "betCloseAt", "bettingEndAt", "endAt"):
        close_at = _ct_epoch(rnd.get(key))
        if close_at:
            break
    server_now = 0.0
    for key in ("currentTime", "current_time", "serverTime", "now"):
        server_now = _ct_epoch(rnd.get(key))
        if server_now:
            break
    duration = 0.0
    for key in ("duration", "bettingDuration", "betTime", "bettingTime"):
        try:
            duration = float(rnd.get(key) or 0)
        except Exception:
            duration = 0.0
        if duration > 0:
            break
    return close_at, server_now, duration

def _ct_round_id(data):
    if isinstance(data, dict):
        for key in ("id", "roundId", "round_id"):
            if data.get(key):
                return str(data[key])
        for key in ("round", "data"):
            inner = data.get(key)
            if isinstance(inner, dict):
                rid = _ct_round_id(inner)
                if rid:
                    return rid
    return ""

_CT_POOL_LOCK = _ct_th.Lock()
_CT_POOL = None


def _ct_shared_pool():
    global _CT_POOL
    with _CT_POOL_LOCK:
        if _CT_POOL is None:
            _CT_POOL = ThreadPoolExecutor(max_workers=32)
            atexit.register(_CT_POOL.shutdown, wait=False, cancel_futures=True)
        return _CT_POOL


def _ct_pool_run(fn, items, workers):
    if not items:
        return
    workers = max(1, min(int(workers or 1), len(items)))
    gate = _ct_th.BoundedSemaphore(workers)

    def run_limited(item):
        with gate:
            return fn(item)

    ex = _ct_shared_pool()
    futs = [ex.submit(run_limited, item) for item in items]
    for f in as_completed(futs):
        try:
            f.result()
        except Exception as e:
            print("  " + C.R + str(e) + C.END, flush=True)

class CTRoomWatch:
    """One socket per room. The bet fires when roundStartBet arrives."""

    def __init__(self, room_id, proxy_url=None):
        self.room_id = room_id
        self.proxy_url = proxy_url
        self.stop = _ct_th.Event()
        self.cond = _ct_th.Condition()
        self.round_id = ""
        self.phase = ""
        self.last_bet = ""
        self.close_at = 0.0
        self.skew = 0.0
        self.opened_at = 0.0
        self.subscribed = False
        self.last_msg_at = 0.0
        self.drops = 0
        self.prefer_direct = True
        self.thread = _ct_th.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _connect(self):
        err = None
        order = []
        if self.prefer_direct:
            order.append(None)
            if self.proxy_url:
                order.append(self.proxy_url)
        else:
            if self.proxy_url:
                order.append(self.proxy_url)
            order.append(None)
        for proxy in order:
            try:
                return _ct_ws_open(proxy)
            except Exception as e:
                err = e
        raise RuntimeError(err or "no socket")

    def _notify(self):
        with self.cond:
            self.cond.notify_all()

    def _listen(self, ws):
        self.subscribed = False
        try:
            while not self.stop.is_set():
                try:
                    msg = ws.recv()
                except _ct_socket.timeout:
                    continue
                except Exception as e:
                    print("  " + C.Y + "room socket: " + str(e) + ", reconnect" + C.END, flush=True)
                    return
                if not msg:
                    continue
                self.last_msg_at = time.time()
                if msg.startswith("0{") and not self.subscribed:
                    ws.send("40/room,")
                    continue
                if msg == "2":
                    ws.send("3")
                    continue
                if msg.startswith("40/room") and not self.subscribed:
                    ws.send("42/room," + json.dumps(["subscribe", {"roomId": self.room_id}], separators=(",", ":")))
                    self.subscribed = True
                    self.last_msg_at = time.time()
                    print("  room " + self.room_id[-6:] + " listening", flush=True)
                    continue
                if "roundStartBet" in msg:
                    event, data = "", None
                    i = msg.find("[")
                    if i >= 0:
                        try:
                            arr = json.loads(msg[i:])
                            event = arr[0] if arr else ""
                            data = arr[1] if len(arr) > 1 else None
                        except Exception:
                            event = "roundStartBet"
                    if event and event != "roundStartBet":
                        continue
                    rid = _ct_round_id(data) or str(int(time.time() * 1000))
                    close_at, server_now, duration = _ct_round_clock(data)
                    now = time.time()
                    with self.cond:
                        if rid == self.round_id and self.phase == "open":
                            continue
                        self.round_id = rid
                        self.phase = "open"
                        self.opened_at = now
                        self.skew = (server_now - now) if server_now else 0.0
                        if close_at:
                            self.close_at = close_at
                        elif duration > 0:
                            self.close_at = now + duration
                        else:
                            self.close_at = now + CT_BET_WINDOW
                        self.cond.notify_all()
                    continue
                if any(k in msg for k in ("roundCloseBet", "roundClosed", "roundEnd", "betStopped")):
                    with self.cond:
                        self.phase = "closed"
                        self.cond.notify_all()
        finally:
            self.subscribed = False

    def _run(self):
        while not self.stop.is_set():
            ws = None
            try:
                ws = self._connect()
                self._listen(ws)
                self.drops += 1
                if self.drops >= 2:
                    self.prefer_direct = True
            except Exception as e:
                self.drops += 1
                if self.drops >= 2:
                    self.prefer_direct = True
                if not self.stop.is_set():
                    print("  " + C.Y + "room reconnect: " + str(e) + C.END, flush=True)
            finally:
                try:
                    if ws:
                        ws.sock.close()
                except Exception:
                    pass
            if not self.stop.is_set():
                time.sleep(0.3)

    def wait_open(self, already_bet, timeout=35):
        end = time.time() + timeout
        with self.cond:
            while time.time() < end and not self.stop.is_set():
                if self.round_id and self.round_id != already_bet and self.phase == "open":
                    return self.round_id
                remaining = end - time.time()
                if remaining <= 0:
                    break
                self.cond.wait(min(0.2, remaining))
        return ""

    def wait_done(self, rid, timeout=32):
        if not rid:
            return True
        end = time.time() + timeout
        with self.cond:
            while time.time() < end and not self.stop.is_set():
                if self.round_id != rid or self.phase != "open":
                    return True
                remaining = end - time.time()
                if remaining <= 0:
                    break
                self.cond.wait(min(0.2, remaining))
        return False

    def seconds_left(self):
        with self.cond:
            close_at = self.close_at
            skew = self.skew
            phase = self.phase
            opened_at = self.opened_at
        if phase != "open":
            return 0.0
        now = time.time()
        if close_at:
            return close_at - (now + skew)
        if opened_at:
            return CT_BET_WINDOW - (now - opened_at)
        return CT_BET_WINDOW

    def is_live(self, max_idle=40):
        if self.stop.is_set():
            return False
        if not self.subscribed:
            return False
        return (time.time() - (self.last_msg_at or 0)) < max_idle

    def wait_live(self, timeout=10):
        end = time.time() + timeout
        while time.time() < end and not self.stop.is_set():
            if self.is_live():
                return True
            time.sleep(0.1)
        return self.is_live()

    def close(self):
        self.stop.set()
        self._notify()

def run_coin_toss(cfg, phones=None, workers=None, max_diff=None, fill_pass="", used_ips=None, ip_lock=None, extra_acc=None):
    if phones is None:
        print("""
%sCOIN TOSS PYRAMID  (4 coins)%s
  Accounts must be 2, 4, 8, 16, or 32.
  After login, bal < 10 is dropped. Only funded accounts run.
  Same-balance bands fight. Half EVEN, half ODD. All-in every wallet.
  Max pair difference stops 3600 from fighting 950.
  One shot when the table opens. Losers under 50 are out.
""" % (C.M, C.END))
        print(C.C + "Paste phones. Empty line to finish:" + C.END)
        phones = []
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
        phones = list(dict.fromkeys(phones))
        if len(phones) not in (2, 4, 8, 16, 32):
            print(C.R + "Need 2, 4, 8, 16, or 32 accounts. Got %s." % len(phones) + C.END)
            return
        all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
        missing = [p for p in phones if p not in all_acc or not all_acc[p].get("password")]
        fill_pass = fill_pass or ""
        if missing:
            print("  " + C.Y + "%s not in accounts.txt" % len(missing) + C.END)
            fill_pass = prompt_login_passwords(missing_pw=len(missing), default=DEFAULT_LOGIN_PW)
        else:
            fill_pass = prompt_login_passwords(missing_pw=0, default=DEFAULT_LOGIN_PW)
        default_workers = min(16, len(phones))
        try:
            workers = int(input(C.C + "Concurrent (1-32) [%s]: " % default_workers + C.END).strip() or str(default_workers))
            workers = max(1, min(32, workers, len(phones)))
        except Exception:
            workers = default_workers
        try:
            max_diff = float(input(C.C + "Max pair difference [500]: " + C.END).strip() or "500")
            max_diff = max(0.0, max_diff)
        except Exception:
            max_diff = 500.0
    else:
        phones = list(dict.fromkeys(phone_key(p) for p in phones if p))
        if len(phones) < 2:
            print(C.R + "need 2+ accounts for pyramid. got %s." % len(phones) + C.END)
            return
        all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
        workers = max(1, min(32, int(workers or min(16, len(phones))), len(phones)))
        max_diff = 500.0 if max_diff is None else max(0.0, float(max_diff))
        fill_pass = fill_pass or ""
    if extra_acc:
        for row in extra_acc:
            k = phone_key((row or {}).get("phone") or "")
            if not k:
                continue
            cur = dict(all_acc.get(k) or {})
            if row.get("password"):
                cur["password"] = row["password"]
            if row.get("token"):
                cur["token"] = row["token"]
            if row.get("device_id"):
                cur["device_id"] = row["device_id"]
            cur["phone"] = row.get("phone") or cur.get("phone") or k
            all_acc[k] = cur
            set_login_count(k, max(2, account_logins(k)))
    print(
        "  " + C.G + "%s accounts | concurrent %s | max diff %.0f (all-in, fire together)"
        % (len(phones), workers, max_diff) + C.END
    )
    proxies = load_proxies()
    if used_ips is None:
        used_ips = set()
    if ip_lock is None:
        ip_lock = _ct_th.Lock()
    login_gate = _ct_th.Semaphore(max(4, min(int(workers or 16), 16)))
    accounts = []
    lock = _ct_th.Lock()
    table_rooms = {}
    watchers = {}
    proxy_url = None
    try:
        one = load_proxy() or {}
        proxy_url = one.get("http") or one.get("https")
    except Exception:
        proxy_url = None

    def saved_login(phone, acc):
        sess = None
        for cand in (phone, normalize_phone(phone), ("0" + phone) if not str(phone).startswith("0") else phone[1:]):
            sess = load_session(cand)
            if sess:
                break
        js = {}
        try:
            blob = load_accounts_json()
            js = blob.get(phone) or blob.get(normalize_phone(phone)) or {}
        except Exception:
            js = {}
        device_id = (
            acc.get("device_id")
            or (sess.get("device_id") if sess else "")
            or js.get("did")
            or generate_device_id()
        )
        token = (acc.get("token") or (sess.get("token") if sess else "") or js.get("token") or "").strip()
        suid = ((sess.get("suid") if sess else "") or js.get("suid") or "").strip()
        return token, suid, device_id

    def relogin(session, phone, password, device_id):
        with login_gate:
            token, suid, _uid = login_with_security_check(
                session, phone, password, device_id, cfg,
                cf_page=WITHDRAW_PAGE,
                quiet=True,
                cf_first=True,
            )
        if token:
            set_login_count(phone, max(2, account_logins(phone)))
        return token, suid or ""

    def prepare(phone):
        acc = all_acc.get(phone) or {}
        password = acc.get("password") or fill_pass
        saved_token, saved_suid, device_id = saved_login(phone, acc)
        if not password and not saved_token:
            print("  " + C.R + phone + " no password" + C.END, flush=True)
            return
        last_err = ""
        for attempt in range(3):
            try:
                session, _proxy, ip = open_unique_session(
                    phone, next_proxy() if proxies else None, used_ips, ip_lock,
                    quiet=True, probe_site=False, ip_timeout=4,
                )
            except Exception as e:
                last_err = "proxy " + str(e)
                print("  " + C.R + phone + " " + last_err + C.END, flush=True)
                time.sleep(0.15)
                continue
            _ct_mount(session)
            token = saved_token
            suid = saved_suid
            if not token and password:
                token, suid = relogin(session, phone, password, device_id)
                if not token:
                    last_err = "relogin failed"
                    print("  " + C.R + phone + " " + last_err + C.END, flush=True)
                    continue
            elif not token:
                print("  " + C.R + phone + " no password for the one relogin" + C.END, flush=True)
                return
            opened, err = ct_open_table(session, token, suid, device_id)
            if not opened and password:
                print("  " + C.Y + phone + " token dead, one relogin" + C.END, flush=True)
                token, suid = relogin(session, phone, password, device_id)
                if token:
                    opened, err = ct_open_table(session, token, suid, device_id)
            if not opened:
                last_err = err
                print("  " + C.Y + phone + " table open fail: " + err + " retry" + C.END, flush=True)
                time.sleep(0.15)
                continue
            row = {
                "phone": phone,
                "session": session,
                "ct_token": opened["ct_token"],
                "balance": opened["balance"],
                "room_id": "",
                "member_id": "",
                "lobby_id": "",
                "table": ct_table_for(opened["balance"]),
                "await_result": False,
            }
            with lock:
                accounts.append(row)
            print("  " + C.G + "%s ready bal=%.2f" % (phone, opened["balance"]) + C.END, flush=True)
            return
        print("  " + C.R + phone + " gave up: " + last_err + C.END, flush=True)

    _ct_pool_run(prepare, phones, workers)
    opened_phones = {a["phone"] for a in accounts}
    missed = [p for p in phones if p not in opened_phones]
    if missed:
        print(
            "  " + C.Y + "%s failed to open, skip: %s" % (len(missed), ", ".join(missed)) + C.END,
            flush=True,
        )
    dropped = [a for a in accounts if float(a.get("balance") or 0) + 0.001 < CT_KEEP_BAL]
    accounts = [a for a in accounts if float(a.get("balance") or 0) + 0.001 >= CT_KEEP_BAL]
    for a in dropped:
        print(
            "  " + C.Y + "%s bal=%.2f drop (< %.0f)" % (a["phone"], float(a.get("balance") or 0), CT_KEEP_BAL) + C.END,
            flush=True,
        )
    broke = [a for a in accounts if not ct_table_for(a["balance"])]
    for a in broke:
        print(
            "  " + C.R + "%s bal=%.2f NO TABLE (<50)" % (a["phone"], float(a.get("balance") or 0)) + C.END,
            flush=True,
        )
    accounts = [a for a in accounts if ct_table_for(a["balance"])]
    print(
        "  " + C.G + "run %s funded (dropped %s below %.0f, %s no table, %s open-fail)"
        % (len(accounts), len(dropped), CT_KEEP_BAL, len(broke), len(missed)) + C.END,
        flush=True,
    )
    if len(accounts) < 2:
        print(C.R + "need 2+ with bal 50+. got %s." % len(accounts) + C.END)
        return
    lobbies = {}
    for acc in accounts:
        try:
            found = ct_lobbies(acc["session"], acc["ct_token"])
            if all(n in found for n in (2, 3, 4)):
                lobbies = found
                break
            if found:
                lobbies = found
        except Exception as e:
            print("  " + C.Y + acc["phone"] + " lobby list: " + str(e) + C.END, flush=True)
    if not all(n in lobbies for n in (2, 3, 4)):
        print(C.R + "4-coin tables missing: " + str(sorted(lobbies)) + C.END)
        return
    print("  " + C.G + "tables ready  2/3/4  (all-in, max diff %.0f)" % max_diff + C.END)

    def start_watch(room_id):
        if not room_id:
            return
        with lock:
            if room_id not in watchers:
                watchers[room_id] = CTRoomWatch(room_id, proxy_url)

    def refresh_one(acc):
        acc["skip_round"] = False
        try:
            live = ct_player_bal(acc["session"], acc["ct_token"])
            if live is not None:
                acc["balance"] = live
            else:
                acc["balance"] = ct_balance(acc["session"], acc["ct_token"], acc["balance"])
            table = ct_table_for(acc["balance"])
            acc["table"] = table
            if not table:
                if acc.get("room_id") or acc.get("member_id"):
                    ct_leave(acc["session"], acc["ct_token"], acc)
                acc["stakes"] = []
                acc["stake"] = 0
                print("  " + C.R + "%s bal=%.2f NO BALANCE" % (acc["phone"], acc["balance"]) + C.END, flush=True)
                return
            print("  " + C.G + "%s bal=%.2f" % (acc["phone"], acc["balance"]) + C.END, flush=True)
        except Exception as e:
            acc["skip_round"] = True
            print("  " + C.R + acc["phone"] + " refresh error: " + str(e) + C.END, flush=True)

    def settle_one(acc):
        if not acc.get("await_result"):
            return
        try:
            before = acc["balance"]
            bal = ct_balance(acc["session"], acc["ct_token"], acc["balance"], acc.get("bet_at"))
            if bal is None:
                live = ct_player_bal(acc["session"], acc["ct_token"])
                if live is None:
                    print("  " + C.Y + "%s payout not in yet, still in" % acc["phone"] + C.END, flush=True)
                    return
                bal = live
            acc["await_result"] = False
            acc["missed_fire"] = False
            acc["balance"] = bal
            nxt = ct_table_for(bal)
            acc["table"] = nxt
            if bal > before + 0.5:
                state = "WIN table " + str(nxt)
            elif nxt:
                state = "table " + str(nxt)
            else:
                state = "OUT"
            print("  %s bal=%.2f %s" % (acc["phone"], acc["balance"], state), flush=True)
        except Exception as e:
            print("  " + C.Y + acc["phone"] + " settle " + str(e) + C.END, flush=True)

    def join_one(acc):
        table = acc.get("want_table") or ct_table_for(acc["balance"])
        acc["table"] = table
        if not table:
            return
        try:
            lobby = lobbies[table]
            with lock:
                wanted = table_rooms.get(table)
            if acc.get("room_id") and wanted and acc.get("room_id") != wanted:
                ct_leave(acc["session"], acc["ct_token"], acc)
            already_ok = (
                acc.get("lobby_id") == lobby["id"]
                and acc.get("room_id")
                and (not wanted or acc.get("room_id") == wanted)
            )
            if already_ok:
                with lock:
                    table_rooms.setdefault(table, acc["room_id"])
                start_watch(acc["room_id"])
                return
            if acc.get("room_id") or acc.get("member_id"):
                ct_leave(acc["session"], acc["ct_token"], acc)
            joined, err = ct_join(acc["session"], acc["ct_token"], lobby["id"], wanted)
            if not joined:
                print("  " + C.R + acc["phone"] + " join table %s fail: %s" % (table, err) + C.END, flush=True)
                acc["room_id"] = ""
                return
            with lock:
                canonical = table_rooms.setdefault(table, joined["room_id"])
            if wanted:
                canonical = wanted
            if canonical and str(joined.get("room_id") or "") != str(canonical):
                ct_leave(acc["session"], acc["ct_token"], acc)
                moved, merr = ct_join(acc["session"], acc["ct_token"], lobby["id"], canonical)
                if not moved or str(moved.get("room_id") or "") != str(canonical):
                    print(
                        "  " + C.Y + acc["phone"] + " split room, rejoin fail: " + str(merr or err) + C.END,
                        flush=True,
                    )
                    acc["room_id"] = ""
                    acc["member_id"] = ""
                    acc["lobby_id"] = ""
                    return
                joined = moved
            acc["lobby_id"] = lobby["id"]
            acc["room_id"] = joined["room_id"]
            acc["member_id"] = joined.get("member_id") or ""
            start_watch(acc["room_id"])
            print("  %s table %s %s" % (acc["phone"], table, joined.get("room_name") or acc["room_id"][-6:]), flush=True)
        except Exception as e:
            print("  " + C.R + acc["phone"] + " join error: " + str(e) + C.END, flush=True)
            acc["room_id"] = ""

    def herd_one_room(group, table):
        """Force every account into the room that already has the most players."""
        lobby = lobbies.get(table)
        if not lobby:
            return
        present = [a for a in group if a.get("room_id")]
        if len(present) < 2:
            return
        counts = {}
        for a in present:
            rid = a.get("room_id")
            counts[rid] = counts.get(rid, 0) + 1
        if len(counts) <= 1:
            return
        canonical = max(counts, key=counts.get)
        print(
            "  " + C.Y + "split rooms %s, herding into %s"
            % (len(counts), canonical[-6:]) + C.END,
            flush=True,
        )
        with lock:
            table_rooms[table] = canonical
        for acc in group:
            if acc.get("room_id") == canonical:
                continue
            try:
                if acc.get("room_id") or acc.get("member_id"):
                    ct_leave(acc["session"], acc["ct_token"], acc)
            except Exception:
                pass
            joined, err = ct_join(acc["session"], acc["ct_token"], lobby["id"], canonical)
            if joined and str(joined.get("room_id") or "") == str(canonical):
                acc["lobby_id"] = lobby["id"]
                acc["room_id"] = canonical
                acc["member_id"] = joined.get("member_id") or ""
                start_watch(canonical)
                print("  %s herded %s" % (acc["phone"], canonical[-6:]), flush=True)
            else:
                acc["room_id"] = ""
                acc["member_id"] = ""
                acc["lobby_id"] = ""
                print("  " + C.Y + acc["phone"] + " herd fail " + str(err) + C.END, flush=True)

    def join_group(group, table):
        if not group or table not in lobbies:
            return
        lobby = lobbies[table]
        with lock:
            wanted = table_rooms.get(table)
        seed = None
        for acc in group:
            same = (
                acc.get("lobby_id") == lobby["id"]
                and acc.get("room_id")
                and (not wanted or acc.get("room_id") == wanted)
            )
            if same:
                seed = acc
                wanted = acc["room_id"]
                break
        if seed is None:
            acc = group[0]
            join_one(acc)
            wanted = acc.get("room_id") or ""
            seed = acc
        if not wanted:
            return
        with lock:
            table_rooms[table] = wanted
        start_watch(wanted)
        rest = [a for a in group if a is not seed]
        if rest:
            _ct_pool_run(join_one, rest, min(32, max(workers, len(rest))))
        herd_one_room(group, table)
        missing = [a for a in group if not a.get("room_id")]
        if missing:
            _ct_pool_run(join_one, missing, min(16, max(1, len(missing))))
            herd_one_room(group, table)

    try:
        round_no = 0
        join_miss = 0
        queued_bands = None
        while True:
            alive = [a for a in accounts if ct_table_for(a["balance"])]
            if len(alive) <= 1:
                break
            round_no += 1
            if round_no > 24:
                print(C.Y + "stopped after 24 rounds" + C.END)
                break
            print("\n" + C.M + "ROUND %s  alive=%s" % (round_no, len(alive)) + C.END)
            pending = [a for a in accounts if a.get("await_result")]
            if pending:
                _ct_pool_run(settle_one, pending, min(32, max(1, len(pending))))
            still_pending = [a for a in accounts if a.get("await_result")]
            if still_pending:
                print(
                    "  " + C.Y + "waiting payout: %s" % ", ".join(a["phone"] for a in still_pending) + C.END,
                    flush=True,
                )
            alive = [a for a in accounts if ct_table_for(a["balance"]) and not a.get("await_result")]
            if still_pending and len(alive) < 2:
                round_no -= 1
                time.sleep(0.6)
                continue
            if len(alive) < 2:
                break
            _ct_pool_run(refresh_one, alive, min(32, max(workers, len(alive))))
            broke = [a["phone"] for a in alive if not ct_table_for(a["balance"])]
            if broke:
                print("  " + C.R + "no balance, no bet: %s" % ", ".join(broke) + C.END, flush=True)
                round_no -= 1
                continue
            alive = [
                a for a in alive
                if ct_table_for(a["balance"]) and not a.get("skip_round") and not a.get("await_result")
            ]
            miss = [a for a in alive if a.get("missed_fire")]
            for acc in miss:
                print(
                    "  " + C.Y + "%s sit bal=%.2f (missed last bet)"
                    % (acc["phone"], float(acc.get("balance") or 0)) + C.END,
                    flush=True,
                )
                acc["missed_fire"] = False
            alive = [a for a in alive if a not in miss]
            if len(alive) < 2:
                break
            if queued_bands:
                bands = queued_bands
                sit_band = []
                queued_bands = None
                print("  " + C.C + "waiting band, table free, fire now" + C.END, flush=True)
            else:
                bands, sit_band = ct_span_clusters(alive, max_diff)
                if not bands:
                    bands, extra_sit = ct_endgame_pairs(alive)
                    sit_band.extend(extra_sit)
                    if bands:
                        print(
                            "  " + C.C + "endgame: closest pair on same table"
                            + C.END,
                            flush=True,
                        )
            for acc in sit_band:
                print(
                    "  " + C.Y + "%s sit bal=%.2f (odd / max diff %.0f)"
                    % (acc["phone"], float(acc.get("balance") or 0), max_diff) + C.END,
                    flush=True,
                )
            if not bands:
                print(C.Y + "no pair within max diff %.0f" % max_diff + C.END)
                break
            planned = []
            used_tables = set()
            wait_band = []
            for group in sorted(
                bands,
                key=lambda g: (-len(g), -min(float(a.get("balance") or 0) for a in g)),
            ):
                table, lobby, per = ct_pack_allin(lobbies, group)
                if not table or len(per) != len(group):
                    for acc in group:
                        print(
                            "  " + C.Y + acc["phone"] + " sit (no all-in pack)" + C.END,
                            flush=True,
                        )
                    continue
                if table in used_tables:
                    wait_band.append(group)
                    bals = [float(a.get("balance") or 0) for a in group]
                    print(
                        "  " + C.Y + "band %.2f-%.2f n=%s wait (table %s busy)"
                        % (min(bals), max(bals), len(group), table) + C.END,
                        flush=True,
                    )
                    continue
                used_tables.add(table)
                planned.append((group, table, lobby, per))
            if not planned:
                print(C.Y + "no fight group this round" + C.END)
                break
            with lock:
                for n in list(table_rooms):
                    if n not in used_tables:
                        table_rooms.pop(n, None)
                live_rooms = set(table_rooms.values())
            for rid in list(watchers):
                if rid not in live_rooms:
                    try:
                        watchers[rid].close()
                    except Exception:
                        pass
                    watchers.pop(rid, None)
            fighting = []
            for group, table, lobby, per in planned:
                bals = [float(a.get("balance") or 0) for a in group]
                amts = [round(float(p[1]), 2) for p in per]
                if len(set(amts)) == 1:
                    stake_txt = "all-in %.2f" % amts[0]
                else:
                    stake_txt = "all-in"
                print(
                    "  " + C.G + "band %.2f-%.2f n=%s %s table %s"
                    % (min(bals), max(bals), len(group), stake_txt, table) + C.END,
                    flush=True,
                )
                for acc, (stakes, amt) in zip(group, per):
                    acc["want_table"] = table
                    acc["table"] = table
                    acc["stake_tries"] = [stakes]
                    acc["stakes"] = stakes
                    acc["stake"] = round(float(amt), 2)
                    dust = round(float(acc.get("balance") or 0) - acc["stake"], 2)
                    print(
                        "  %s stake %.2f chips=%s leftover=%.2f"
                        % (acc["phone"], acc["stake"], stakes, dust),
                        flush=True,
                    )
                join_group(group, table)
                fighting.extend(group)
            split = False
            for group, table, _lobby, _per in planned:
                rooms = {a.get("room_id") for a in group if a.get("room_id")}
                if len(rooms) > 1:
                    split = True
                    herd_one_room(group, table)
            waiting = [a for a in fighting if not a.get("room_id")]
            still_split = False
            for group, table, _lobby, _per in planned:
                rooms = {a.get("room_id") for a in group if a.get("room_id")}
                if len(rooms) != 1 or len([a for a in group if a.get("room_id")]) != len(group):
                    still_split = True
            if waiting or split or still_split:
                join_miss += 1
                names = ", ".join(a["phone"] for a in waiting) if waiting else "split rooms"
                print("  " + C.Y + "not one room (%s). retry join: %s" % (join_miss, names) + C.END, flush=True)
                if join_miss < 6:
                    round_no -= 1
                    time.sleep(0.4)
                    continue
                print("  " + C.Y + "incomplete group sits this round: %s" % names + C.END, flush=True)
                join_miss = 0
            else:
                join_miss = 0
            print("  " + C.G + "%s connected" % sum(1 for a in fighting if a.get("room_id")) + C.END, flush=True)
            jobs = []
            for group, table, _lobby, _per in planned:
                connected = [a for a in group if a.get("room_id")]
                rooms = {a.get("room_id") for a in connected}
                if len(connected) != len(group) or len(rooms) != 1:
                    for acc in group:
                        print(
                            "  " + C.Y + acc["phone"] + " sit (group not fully in one room)" + C.END,
                            flush=True,
                        )
                    continue
                room_id = connected[0]["room_id"]
                ordered = sorted(connected, key=lambda a: a["phone"])
                if len(ordered) % 2:
                    print("  " + C.Y + "odd group, skip bet" + C.END, flush=True)
                    continue
                half = len(ordered) // 2
                paired = [("ct-even", a) for a in ordered[:half]] + [("ct-odd", a) for a in ordered[half:]]
                start_watch(room_id)
                ready = []
                for side, acc in paired:
                    stakes = acc.get("stakes") or []
                    amt = round(sum(stakes), 2) if stakes else 0.0
                    if stakes and amt > 0:
                        ready.append((acc, side, stakes))
                    else:
                        print("  " + C.Y + acc["phone"] + " no valid chips for stake" + C.END, flush=True)
                if len(ready) != len(paired) or len(ready) < 2:
                    print("  " + C.Y + "room not complete, skip bet" + C.END, flush=True)
                    continue
                jobs.append((room_id, watchers[room_id].last_bet, ready))
            if not jobs:
                print(C.Y + "no paired bets this round, retry" + C.END)
                time.sleep(0.4)
                continue

            def fire(job):
                room_id, already, ready = job
                w = watchers[room_id]
                if not w.wait_live(10):
                    print("  " + C.Y + "socket not live, skip this window" + C.END, flush=True)
                    return False
                rid = w.wait_open(already, 40)
                if not rid:
                    print("  " + C.Y + "window missed, listening for the next open" + C.END, flush=True)
                    return False
                left = w.seconds_left()
                need = 7.0 if len(ready) >= 8 else 4.0
                if left < need:
                    w.last_bet = rid
                    print("  " + C.Y + "only %.0fs left, skip all. Next round together." % left + C.END, flush=True)
                    return False
                w.last_bet = rid
                print("  OPEN %.0fs left, betting %s now" % (left, len(ready)), flush=True)
                n = len(ready)
                evens = sum(1 for _a, side, _s in ready if side == "ct-even")
                odds = n - evens
                if n < 2 or n % 2 or evens != odds:
                    print(
                        "  " + C.Y + "skip fire (n=%s even=%s odd=%s)"
                        % (n, evens, odds) + C.END,
                        flush=True,
                    )
                    return False
                barrier = _ct_th.Barrier(n)
                results = [None] * n
                sent = [False] * n

                def one(i):
                    acc, side, stakes = ready[i]
                    try:
                        if w.round_id != rid or w.phase != "open" or w.seconds_left() < 2:
                            try:
                                barrier.abort()
                            except Exception:
                                pass
                            results[i] = (False, "round not ready", stakes)
                            return
                        barrier.wait(timeout=2.5)
                    except Exception as e:
                        results[i] = (False, "not READY " + str(e)[:80], stakes)
                        try:
                            barrier.abort()
                        except Exception:
                            pass
                        return
                    sent[i] = True
                    try:
                        ok, msg = ct_bet(
                            acc["session"], acc["ct_token"], side, stakes,
                            attempts=1, timeout=4,
                        )
                        results[i] = (ok, msg, stakes)
                        if ok:
                            acc["missed_fire"] = False
                            acc["bet_at"] = time.time()
                            acc["await_result"] = True
                            acc["stakes"] = stakes
                            acc["stake"] = round(sum(stakes), 2)
                        else:
                            acc["missed_fire"] = True
                    except Exception as e:
                        acc["missed_fire"] = True
                        results[i] = (False, str(e)[:120], stakes)

                with ThreadPoolExecutor(max_workers=max(2, n)) as ex:
                    list(ex.map(one, range(n)))
                landed = 0
                for i, (acc, side, stakes) in enumerate(ready):
                    ok, msg, used = results[i] or (False, "no result", stakes)
                    total = round(sum(used or stakes or []), 2)
                    dust = round(float(acc.get("balance") or 0) - total, 2)
                    if ok:
                        landed += 1
                        print(
                            "  %s %s %s leftover=%.2f %sok%s"
                            % (acc["phone"], side, total, dust, C.G, C.END),
                            flush=True,
                        )
                        continue
                    live = None
                    try:
                        acc["session"]._ct_direct = True
                        live = ct_player_bal(acc["session"], acc["ct_token"])
                    except Exception:
                        live = None
                    old = float(acc.get("balance") or 0)
                    landed_ok = live is not None and (
                        abs((old - float(live)) - total) <= 1.0
                        or abs(float(live) - old) >= max(20.0, total * 0.5)
                    )
                    if landed_ok:
                        acc["missed_fire"] = False
                        acc["bet_at"] = acc.get("bet_at") or time.time()
                        acc["await_result"] = True
                        acc["stakes"] = used or stakes
                        acc["stake"] = total
                        landed += 1
                        print(
                            "  %s %s %s leftover=%.2f %ssilent-accept%s"
                            % (acc["phone"], side, total, dust, C.Y, C.END),
                            flush=True,
                        )
                    else:
                        acc["missed_fire"] = True
                        print(
                            "  %s %s %s leftover=%.2f %sfail %s%s"
                            % (acc["phone"], side, total, dust, C.R, msg, C.END),
                            flush=True,
                        )
                if landed and landed < n:
                    print(
                        "  " + C.Y + "ONE-SIDE %s/%s landed — next round pairs by max diff"
                        % (landed, n) + C.END,
                        flush=True,
                    )
                return any(sent) or landed > 0

            fired_rooms = []
            with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
                futs = {ex.submit(fire, job): job[0] for job in jobs}
                for f in as_completed(futs):
                    room_id = futs[f]
                    try:
                        ok = bool(f.result())
                    except Exception as e:
                        print("  " + C.R + "fire error " + str(e) + C.END, flush=True)
                        ok = False
                    if ok:
                        fired_rooms.append(room_id)
            if not fired_rooms:
                continue
            print("  waiting for the round to finish...", flush=True)
            for room_id in fired_rooms:
                watchers[room_id].wait_done(watchers[room_id].last_bet, 32)
            time.sleep(1.2)
            need = [a for a in accounts if a.get("await_result") or a.get("missed_fire")]
            if need:
                for a in need:
                    a["await_result"] = True
                _ct_pool_run(settle_one, need, min(32, max(1, len(need))))
                for a in accounts:
                    if a.get("missed_fire") and not a.get("await_result"):
                        a["missed_fire"] = False
            if wait_band:
                queued_bands = wait_band
                round_no -= 1
                continue
    finally:
        for w in watchers.values():
            w.close()
    left = [a for a in accounts if ct_table_for(a["balance"])]
    print("\n" + C.M + "COIN TOSS DONE" + C.END)
    if len(left) == 1:
        w = left[0]
        print("  " + C.G + "WINNER %s  bal=%.2f  table=%s" % (w["phone"], w["balance"], ct_table_for(w["balance"])) + C.END)
    elif not left:
        print("  " + C.Y + "no account left with 50+" + C.END)
    else:
        print("  " + C.Y + "%s still alive" % len(left) + C.END)
        for a in sorted(left, key=lambda x: -x["balance"]):
            print("  %s  bal=%.2f  table=%s" % (a["phone"], a["balance"], ct_table_for(a["balance"])))

def run_claim_next_day(cfg):
    print("""
%sCLAIM 50 NEXT DAY%s
  First Deposit Extra only. The 1-peso cashback is not touched.
  Ready the next day from 10am, and only if yesterday's bet reached 250.
  Saved token only. No new login.
""" % (C.M, C.END))
    print(C.C + "Paste phones. Empty line to finish:" + C.END)
    phones = []
    while True:
        line = input().strip()
        if not line:
            break
        phones.append(phone_key(line.split("|")[0].split(",")[0].split(":")[0]))
    phones = list(dict.fromkeys(phones))
    if not phones:
        print(C.R + "No numbers" + C.END)
        return
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    try:
        concurrent = int(input(C.Y + "Concurrent (1-32): " + C.END).strip() or "10")
        concurrent = max(1, min(32, concurrent))
    except Exception:
        concurrent = 10
    proxies = load_proxies()
    used_ips = set()
    ip_lock = _ct_th.Lock()
    counts = {"ok": 0, "wait": 0, "fail": 0}
    count_lock = _ct_th.Lock()
    json_acc = load_accounts_json()

    def one(phone):
        acc = all_acc.get(phone) or {}
        sess = None
        for cand in (phone, normalize_phone(phone), ("0" + phone) if not str(phone).startswith("0") else phone):
            sess = load_session(cand)
            if sess:
                break
        js = {}
        try:
            js = json_acc.get(phone) or json_acc.get(normalize_phone(phone)) or {}
        except Exception:
            js = {}
        device_id = (
            acc.get("device_id")
            or (sess.get("device_id") if sess else "")
            or js.get("did")
            or generate_device_id()
        )
        saved_token = (acc.get("token") or (sess.get("token") if sess else "") or js.get("token") or "").strip()
        saved_suid = ((sess.get("suid") if sess else "") or js.get("suid") or "").strip()
        if not saved_token:
            print("  " + C.R + phone + " no saved token, skipped (no login)" + C.END, flush=True)
            with count_lock:
                counts["fail"] += 1
            return
        try:
            session, _proxy, ip = open_unique_session(phone, next_proxy() if proxies else None, used_ips, ip_lock)
        except Exception as e:
            print("  " + C.R + phone + " proxy " + str(e) + C.END, flush=True)
            with count_lock:
                counts["fail"] += 1
            return
        print("  " + phone + " saved token IP=" + str(ip), flush=True)
        amt, why = claim_bet250_bonus(session, saved_token, saved_suid, device_id)
        if why == "wait":
            print("  " + C.Y + phone + " 50 not ready (before 10am, or yesterday bet under 250)" + C.END, flush=True)
            with count_lock:
                counts["wait"] += 1
            return
        if not amt:
            print("  " + C.R + phone + " saved token rejected, no relogin" + C.END, flush=True)
            with count_lock:
                counts["fail"] += 1
            return
        print("  " + C.G + phone + " CLAIMED " + str(amt) + C.END, flush=True)
        with count_lock:
            counts["ok"] += 1

    print("  " + C.G + "%s accounts" % len(phones) + C.END)
    with ThreadPoolExecutor(max_workers=min(concurrent, len(phones))) as ex:
        list(ex.map(one, phones))
    print("\n" + C.M + "CLAIM 50 DONE" + C.END)
    print("  claimed=%s  not ready=%s  failed=%s" % (counts["ok"], counts["wait"], counts["fail"]))

def ap_print(msg):
    with _ap_print_lock:
        print(msg, flush=True)

def ap_save_log(text):
    line = text if str(text).endswith("\n") else str(text) + "\n"
    with _ap_log_lock:
        with open(MERGE_LOG, "a", encoding="utf-8") as f:
            f.write(line)

def last_saved_password():
    accs = load_accounts()
    for a in reversed(accs):
        pw = (a.get("password") or "").strip()
        if pw:
            return pw
    try:
        blob = load_accounts_json()
    except Exception:
        blob = {}
    if isinstance(blob, dict):
        for row in blob.values():
            if isinstance(row, dict):
                pw = str(row.get("password") or "").strip()
                if pw:
                    return pw
    return ""

def ap_proxy_url(acc):
    p = acc.get("proxy")
    if isinstance(p, dict):
        return p.get("http") or p.get("https")
    sess = acc.get("session")
    if sess and getattr(sess, "proxies", None):
        return sess.proxies.get("http") or sess.proxies.get("https")
    return None

def ap_close_watch(acc):
    w = acc.get("watch")
    if not w:
        return
    try:
        w.close()
    except Exception:
        pass
    acc["watch"] = None

def ap_ct_relogin(acc, cfg):
    """Password login on the current session. Same CF page as option 16."""
    pw = acc.get("password") or _acc_password(acc)
    if not pw:
        return False
    token, suid, _uid = login_with_security_check(
        acc["session"], acc["phone"], pw, acc["device_id"], cfg,
        skip_otp=True, quiet=True, cf_first=True, cf_page=WITHDRAW_PAGE,
    )
    if not token:
        return False
    acc["token"] = token
    acc["suid"] = suid or acc.get("suid") or ""
    acc["password"] = pw
    set_login_count(acc["phone"], max(2, account_logins(acc["phone"])))
    ap_print("  %s%s relogin after Unauthorized%s" % (C.Y, acc["phone"], C.END))
    return True

def ap_open_ct(acc, cfg, used_ips=None, ip_lock=None):
    """Open coin toss like option 16: fresh IP each try, relogin on auth miss, 3 attempts."""
    pw = acc.get("password") or _acc_password(acc)
    last_err = ""
    for attempt in range(3):
        old = acc.get("ip")
        _release_ip(old, used_ips)
        session, proxy, ip = open_unique_session(
            acc["phone"], load_proxy(), used_ips, ip_lock, quiet=True,
        )
        if not session:
            last_err = "no IP"
            ap_print("  %s no IP try %s/3" % (acc["phone"], attempt + 1))
            time.sleep(0.4)
            continue
        acc["session"] = session
        acc["proxy"] = proxy
        acc["ip"] = ip
        _ct_mount(session)
        token = (acc.get("token") or "").strip()
        suid = acc.get("suid") or ""
        opened, err = None, ""
        if token:
            opened, err = ct_open_table(session, token, suid, acc["device_id"])
        if not opened and pw and (not err or _ct_auth_fail(err) or not token):
            last_err = err or last_err or "open fail"
            token, suid, _uid = login_with_security_check(
                session, acc["phone"], pw, acc["device_id"], cfg,
                skip_otp=True, quiet=True, cf_first=True, cf_page=WITHDRAW_PAGE,
            )
            if not token:
                last_err = "relogin failed"
                ap_print("  %s %s try %s/3" % (acc["phone"], last_err, attempt + 1))
                time.sleep(0.5)
                continue
            acc["token"] = token
            acc["suid"] = suid or acc.get("suid") or ""
            acc["password"] = pw
            set_login_count(acc["phone"], max(2, account_logins(acc["phone"])))
            opened, err = ct_open_table(session, token, acc["suid"], acc["device_id"])
        if opened:
            acc["ct_token"] = opened["ct_token"]
            acc["balance"] = float(opened["balance"] or 0)
            return ""
        last_err = err or last_err or "open fail"
        ap_print("  %s table open fail: %s retry" % (acc["phone"], last_err))
        time.sleep(0.5)
    return last_err or "open fail"

def ap_group_join(players, table, lobbies):
    lobby = lobbies.get(table)
    if not lobby:
        return None, "no lobby %s" % table
    wanted = None
    for acc in players:
        same = (
            acc.get("lobby_id") == lobby["id"]
            and acc.get("room_id")
            and (not wanted or acc.get("room_id") == wanted)
        )
        if same:
            wanted = acc["room_id"]
            acc["table"] = table
            continue
        if acc.get("room_id") or acc.get("member_id"):
            try:
                ct_leave(acc["session"], acc["ct_token"], acc)
            except Exception:
                pass
        joined, err = ct_join(acc["session"], acc["ct_token"], lobby["id"], wanted)
        if not joined:
            return None, "%s join %s" % (acc["phone"], err)
        if wanted and joined["room_id"] != wanted:
            got_id = joined["room_id"]
            ct_leave(acc["session"], acc["ct_token"], acc)
            moved, merr = ct_join(acc["session"], acc["ct_token"], lobby["id"], wanted)
            if moved:
                joined = moved
            else:
                again, _aerr = ct_join(acc["session"], acc["ct_token"], lobby["id"], got_id)
                if not again:
                    return None, "%s move %s" % (acc["phone"], merr)
                return None, "%s split room" % acc["phone"]
        acc["lobby_id"] = lobby["id"]
        acc["room_id"] = joined["room_id"]
        acc["member_id"] = joined.get("member_id") or ""
        acc["table"] = table
        if not wanted:
            wanted = acc["room_id"]
    rooms = {a.get("room_id") or "" for a in players}
    if len(rooms) != 1 or "" in rooms:
        return None, "split rooms %s" % rooms
    return lobby, ""

def ap_ensure_watchers(players):
    for acc in players:
        w = acc.get("watch")
        rid = acc.get("room_id") or ""
        if w and w.room_id == rid and w.is_live():
            continue
        ap_close_watch(acc)
        if not rid:
            return "%s no room" % acc["phone"]
        acc["watch"] = CTRoomWatch(rid, ap_proxy_url(acc))
    bad = []
    for acc in players:
        w = acc.get("watch")
        if not w or not w.wait_live(12):
            bad.append(acc["phone"])
    if bad:
        return "socket not live: " + ", ".join(bad)
    return ""

def ap_wait_same_round(players, timeout=45, min_left=4.0):
    end = time.time() + timeout
    while time.time() < end:
        rids = []
        ok = True
        for acc in players:
            w = acc.get("watch")
            if not w or not w.is_live():
                ok = False
                break
            with w.cond:
                rid = w.round_id
                phase = w.phase
                already = w.last_bet
            if phase != "open" or not rid or rid == already:
                ok = False
                break
            if w.seconds_left() < min_left:
                ok = False
                break
            rids.append(rid)
        if ok and rids and all(x == rids[0] for x in rids):
            return rids[0]
        time.sleep(0.05)
    return ""

def ap_fire_round(players, sides, rid):
    n = len(players)
    barrier = _ct_th.Barrier(n)
    results = [None] * n
    sent = [False] * n

    def worker(i):
        acc = players[i]
        stakes = acc.get("stakes") or []
        try:
            w = acc.get("watch")
            if not w or not w.is_live():
                barrier.abort()
                results[i] = (False, "socket dead")
                return
            if w.round_id != rid or w.phase != "open" or w.seconds_left() < 3:
                barrier.abort()
                results[i] = (False, "round not ready")
                return
            barrier.wait(timeout=10)
        except Exception as e:
            results[i] = (False, "not READY " + str(e)[:80])
            try:
                barrier.abort()
            except Exception:
                pass
            return
        sent[i] = True
        try:
            ok, msg = ct_bet(acc["session"], acc["ct_token"], sides[i], stakes, attempts=1)
        except Exception as e:
            ok, msg = False, str(e)[:120]
        results[i] = (ok, msg)
        if ok:
            acc["bet_at"] = time.time()
            acc["await_result"] = True

    with ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(worker, range(n)))

    if any(sent):
        for acc in players:
            w = acc.get("watch")
            if w:
                w.last_bet = rid
        http_ok = sum(1 for i in range(n) if (results[i] or (False, ""))[0])
        if http_ok < n:
            time.sleep(0.8)

    ack_n = 0
    failed = []
    unread = []
    for i, acc in enumerate(players):
        ok, msg = results[i] or (False, "no result")
        stake_amt = round(float(acc.get("stake") or 0), 2)
        acc["ack"] = bool(ok)
        acc["ack_msg"] = msg
        acc["side"] = sides[i]
        if ok:
            ack_n += 1
            ap_print("  %s %s %s %sok%s" % (acc["phone"], sides[i], stake_amt, C.G, C.END))
            continue
        failed.append(acc["phone"])
        live = None
        try:
            live = ct_player_bal(acc["session"], acc["ct_token"])
        except Exception:
            live = None
        if live is None:
            unread.append(acc["phone"])
            ap_print("  %s %s %s %sfail %s%s" % (acc["phone"], sides[i], stake_amt, C.R, msg, C.END))
            continue
        if abs((float(acc.get("balance") or 0) - float(live)) - stake_amt) <= 1.0:
            acc["ack"] = True
            acc["ack_msg"] = "silent-accept"
            acc["bet_at"] = acc.get("bet_at") or time.time()
            acc["await_result"] = True
            ack_n += 1
            if acc["phone"] in failed:
                failed.remove(acc["phone"])
            ap_print("  %s %s %s %ssilent-accept%s" % (acc["phone"], sides[i], stake_amt, C.Y, C.END))
        else:
            ap_print("  %s %s %s %sfail %s%s" % (acc["phone"], sides[i], stake_amt, C.R, msg, C.END))
    return {
        "full": ack_n == n,
        "ack_n": ack_n,
        "n": n,
        "sent": sum(1 for x in sent if x),
        "failed": failed,
        "unread": unread,
        "rid": rid,
        "stake": round(sum(float(a.get("stake") or 0) for a in players) / max(n, 1), 2),
    }

def ap_read_ct_bal(acc, after=False):
    if after and acc.get("bet_at"):
        try:
            got = ct_balance(acc["session"], acc["ct_token"], acc.get("balance"), acc.get("bet_at"))
            if got is not None:
                return float(got)
        except Exception:
            pass
    try:
        live = ct_player_bal(acc["session"], acc["ct_token"])
        if live is not None:
            return float(live)
    except Exception:
        pass
    return None

def ap_outcome(old, new, stake, tol=1.0):
    if new is None:
        return "unknown"
    win_at = float(old) + float(stake) * 0.95
    lose_at = float(old) - float(stake)
    if abs(float(new) - win_at) <= tol:
        return "win"
    if abs(float(new) - lose_at) <= tol:
        return "lose"
    return "bad"

def ap_fix_group(players, cfg, used_ips, ip_lock, reason):
    ap_print("  reconnect before bet (%s)" % reason)
    for acc in players:
        ap_close_watch(acc)
        try:
            if acc.get("ct_token") and (acc.get("room_id") or acc.get("member_id")):
                ct_leave(acc["session"], acc["ct_token"], acc)
        except Exception:
            pass
        acc["room_id"] = ""
        acc["member_id"] = ""
        acc["lobby_id"] = ""
        acc["await_result"] = False
        err = ap_open_ct(acc, cfg, used_ips, ip_lock)
        if err:
            return "%s %s" % (acc["phone"], err)
    return ""

def ap_allin_table(lobbies, players):
    """Later-round all-in: listed pack + leftover dust (same as option 16)."""
    return ct_pack_allin(lobbies, players)

def ap_exact_table(lobbies, players, target):
    """Lowest table where every account can stake exactly `target` (round-1 hedge)."""
    want = round(float(target), 2)
    for n in sorted(lobbies or {}):
        lobby = lobbies[n]
        cap = min(float(lobby.get("max_even") or 0) or 1e9, float(lobby.get("max_odd") or 0) or 1e9)
        chips = lobby.get("chips") or []
        per = []
        ok = True
        for acc in players:
            st = ct_stakes(float(acc.get("balance") or 0), chips, cap, exact=want)
            amt = round(sum(st), 2) if st else 0.0
            if abs(amt - want) > 0.01:
                ok = False
                break
            per.append((st, amt))
        if ok and per:
            return n, lobby, per
    return None, None, []

def ap_pack_groups(accounts):
    leftover = sorted(
        list(accounts),
        key=lambda a: float(a.get("pt_balance") or a.get("balance") or 0),
        reverse=True,
    )
    groups = []
    for size in (8, 4, 2):
        while len(leftover) >= size:
            groups.append(leftover[:size])
            leftover = leftover[size:]
    return groups, leftover


def ap_merge_group(gid, accounts, cfg, used_ips, ip_lock):
    label = "G%s" % gid
    phones = [a["phone"] for a in accounts]
    ap_print("\n%s=== MERGE %s %s ===%s" % (C.M, label, ", ".join(phones), C.END))
    ap_save_log("\n=== GROUP %s %s ===" % (gid, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    ap_save_log("accounts: " + ", ".join(phones))
    ap_save_log("deposit 110 +20 +50 +50 invite = 230 merge stake. later rounds all-in.")
    try:
        for acc in accounts:
            err = ap_open_ct(acc, cfg, used_ips, ip_lock)
            if err:
                raise RuntimeError("%s open %s" % (acc["phone"], err))
            ap_print("  %s ct bal=%.2f IP=%s" % (acc["phone"], acc["balance"], acc.get("ip")))
        lobbies = {}
        for acc in accounts:
            try:
                found = ct_lobbies(acc["session"], acc["ct_token"])
                if all(n in found for n in (2, 3, 4)):
                    lobbies = found
                    break
                if found:
                    lobbies = found
            except Exception as e:
                ap_print("  %s lobby %s" % (acc["phone"], e))
        if 2 not in lobbies or 3 not in lobbies or 4 not in lobbies:
            raise RuntimeError("4-coin tables missing " + str(sorted(lobbies)))
        active = list(accounts)
        n0 = len(active)
        if n0 not in (2, 4, 8):
            raise RuntimeError("merge needs 2, 4 or 8 accounts, have %s" % n0)
        rounds = []
        need_n = n0
        rno = 1
        while need_n >= 2:
            rounds.append((rno, need_n))
            need_n //= 2
            rno += 1
        for round_no, need in rounds:
            if len(active) != need:
                raise RuntimeError("round %s need %s, have %s" % (round_no, need, len(active)))
            bals = [float(a.get("balance") or 0) for a in active]
            min_bal = min(bals)
            span = max(bals) - min_bal
            table = ct_table_for(min_bal)
            ap_print("\n  %s ROUND %s  n=%s min_bal=%.2f span=%.2f table~%s" % (
                label, round_no, need, min_bal, span, table or "?",
            ))
            fire = None
            for attempt in range(4):
                if any(a.get("await_result") for a in active):
                    raise RuntimeError("round %s bet already in, no reconnect chase" % round_no)
                for acc in active:
                    try:
                        live = ct_player_bal(acc["session"], acc["ct_token"])
                        if live is not None:
                            acc["balance"] = live
                    except Exception:
                        pass
                min_bal = min(float(a.get("balance") or 0) for a in active)
                short = [a["phone"] for a in active if float(a.get("balance") or 0) + 0.001 < 50]
                if short:
                    raise RuntimeError("low balance: " + ", ".join(short))
                exact = AP_MERGE_STAKE if round_no == 1 else None
                table, lobby_plan, per = None, None, []
                if exact:
                    table, lobby_plan, per = ap_exact_table(lobbies, active, exact)
                    if table:
                        ap_print("  %s hedge exact %s table %s" % (label, exact, table))
                    else:
                        ap_print("  %s cannot exact %s, all-in" % (label, exact))
                if not table or not per:
                    table, lobby_plan, per = ap_allin_table(lobbies, active)
                if not table or not per:
                    raise RuntimeError("no table can all-in (min_bal=%.2f)" % min_bal)
                for acc, (stakes, amt) in zip(active, per):
                    acc["stakes"] = stakes
                    acc["stake"] = amt
                    dust = round(float(acc.get("balance") or 0) - amt, 2)
                    ap_print("  %s stake %.2f chips=%s leftover=%.2f" % (acc["phone"], amt, stakes, dust))
                lobby = None
                join_err = ""
                for _j in range(3):
                    lobby, join_err = ap_group_join(active, table, lobbies)
                    if lobby:
                        break
                    time.sleep(0.3)
                if not lobby:
                    ap_print("  %s table %s join fail: %s" % (label, table, join_err))
                    fix = ap_fix_group(active, cfg, used_ips, ip_lock, "join " + join_err)
                    if fix:
                        raise RuntimeError(fix)
                    try:
                        lobbies = ct_lobbies(active[0]["session"], active[0]["ct_token"]) or lobbies
                    except Exception:
                        pass
                    continue
                rooms = {a.get("room_id") or "" for a in active}
                if len(rooms) != 1 or "" in rooms:
                    ap_print("  %s split rooms %s, rejoin" % (label, rooms))
                    continue
                ap_print("  %s table %s room %s" % (label, table, next(iter(rooms))[-6:]))
                sock_err = ap_ensure_watchers(active)
                if sock_err:
                    ap_print("  %s preflight %s" % (label, sock_err))
                    fix = ap_fix_group(active, cfg, used_ips, ip_lock, sock_err)
                    if fix:
                        raise RuntimeError(fix)
                    continue
                half = need // 2
                sides = ["ct-even"] * half + ["ct-odd"] * half
                rid = ap_wait_same_round(active, 45, 4.0)
                if not rid:
                    ap_print("  %s no open window, retry preflight" % label)
                    continue
                left = min(a["watch"].seconds_left() for a in active)
                ap_print("  %s OPEN rid=%s %.0fs left, barrier %s/%s" % (label, rid[-6:], left, need, need))
                fire = ap_fire_round(active, sides, rid)
                ap_print("  %s ack %s/%s sent=%s" % (label, fire["ack_n"], fire["n"], fire["sent"]))
                if fire["full"]:
                    break
                if fire["sent"] == 0:
                    ap_print("  %s no READY, nobody bet" % label)
                    continue
                if fire["ack_n"] == 0 and not fire["unread"]:
                    ap_print("  %s 0 acks, reconnect then retry round" % label)
                    for acc in active:
                        acc["await_result"] = False
                    fix = ap_fix_group(active, cfg, used_ips, ip_lock, "0 acks")
                    if fix:
                        raise RuntimeError(fix)
                    continue
                auth_hit = any(_ct_auth_fail(a.get("ack_msg")) for a in active)
                if fire["ack_n"] == 0 and auth_hit:
                    ap_print("  %s Unauthorized, relogin then retry round" % label)
                    for acc in active:
                        acc["await_result"] = False
                    fix = ap_fix_group(active, cfg, used_ips, ip_lock, "Unauthorized")
                    if fix:
                        raise RuntimeError(fix)
                    continue
                who = ", ".join(fire["failed"] or fire["unread"] or ["?"])
                for acc in active:
                    ap_save_log("  %s %s ack=%s %s" % (acc["phone"], acc.get("side"), acc.get("ack"), acc.get("ack_msg")))
                raise RuntimeError("partial ack %s/%s failed: %s" % (fire["ack_n"], fire["n"], who))
            else:
                raise RuntimeError("round %s no complete %s/%s" % (round_no, need, need))
            if not fire or not fire["full"]:
                raise RuntimeError("round %s acks incomplete" % round_no)
            ap_print("  waiting result...")
            w0 = active[0].get("watch")
            if w0:
                w0.wait_done(fire["rid"], 40)
            for acc in active[1:]:
                w = acc.get("watch")
                if w:
                    try:
                        w.wait_done(fire["rid"], 12)
                    except Exception:
                        pass
            winners = []
            losers = []
            lines = []
            poll = 0
            extra_lose = 0
            while poll < 14:
                time.sleep(1.5 if poll else 1.2)
                winners = []
                losers = []
                lines = []
                unknown = []
                for acc in active:
                    old = float(acc.get("balance") or 0)
                    new = ap_read_ct_bal(acc, after=True)
                    if new is None:
                        try:
                            txt = get_balance(
                                acc["session"], acc["token"], acc.get("suid") or "", acc["device_id"],
                                phone=acc["phone"], max_retry=1,
                            )
                            if txt:
                                new = parse_balance_pesos(txt)
                        except Exception:
                            new = None
                    kind = ap_outcome(old, new, acc.get("stake") or fire.get("stake"))
                    acc["result_kind"] = kind
                    acc["result_bal"] = float(new) if new is not None else old
                    line = "%s %s stake=%s ack=%s old=%.2f new=%s %s" % (
                        acc["phone"], acc.get("side"), fire["stake"], acc.get("ack_msg"),
                        old, ("%.2f" % acc["result_bal"]) if new is not None else "?", kind,
                    )
                    lines.append(line)
                    if kind == "win":
                        winners.append(acc)
                    elif kind == "lose":
                        losers.append(acc)
                    else:
                        unknown.append(acc)
                ap_print("  poll %s  win=%s lose=%s other=%s" % (
                    poll + 1, len(winners), len(losers), len(unknown),
                ))
                if len(winners) == need // 2 and len(losers) == need // 2:
                    break
                if len(losers) == need and len(winners) == 0 and extra_lose < 6:
                    extra_lose += 1
                    ap_print("  all look like lose, waiting winner payout")
                poll += 1
            for acc in active:
                acc["await_result"] = False
                acc["balance"] = float(acc.get("result_bal") or acc.get("balance") or 0)
            for line in lines:
                ap_print("  " + line)
            ap_save_log("round %s stake=%s acks=%s/%s" % (round_no, fire["stake"], fire["ack_n"], fire["n"]))
            for line in lines:
                ap_save_log("  " + line)
            if len(winners) != need // 2 or len(losers) != need // 2:
                raise RuntimeError(
                    "round %s result %s win / %s lose (need %s/%s). far from stake x 1.95"
                    % (round_no, len(winners), len(losers), need // 2, need // 2)
                )
            for acc in losers:
                ap_close_watch(acc)
                try:
                    if acc.get("ct_token") and (acc.get("room_id") or acc.get("member_id")):
                        ct_leave(acc["session"], acc["ct_token"], acc)
                except Exception:
                    pass
            active = winners
            ap_print("  %s round %s winners=%s" % (label, round_no, ", ".join(a["phone"] for a in active)))
        winner = active[0]
        ap_print("  %s%s WINNER %s bal=%.2f%s" % (C.G, label, winner["phone"], winner["balance"], C.END))
        ap_save_log("WINNER %s final=%.2f" % (winner["phone"], winner["balance"]))
        return True
    except Exception as e:
        ap_print("  %s%s FAILED %s%s" % (C.R, label, e, C.END))
        ap_save_log("FAILED: %s" % e)
        return False
    finally:
        for acc in accounts:
            ap_close_watch(acc)
            try:
                if acc.get("ct_token") and (acc.get("room_id") or acc.get("member_id")):
                    ct_leave(acc["session"], acc["ct_token"], acc)
            except Exception:
                pass

def _parse_account_lines(lines, fill_pass=""):
    """phone or phone|pw / phone:pw / phone,pw. Deduped."""
    out = []
    seen = set()
    for line in lines or []:
        line = (line or "").strip()
        if not line or line.startswith("#"):
            continue
        phone_raw, pw = line, ""
        for sep in ("|", ",", ":"):
            if sep in line:
                phone_raw, pw = line.split(sep, 1)
                break
        phone_raw = phone_raw.strip()
        pw = (pw or "").strip()
        if not looks_like_phone(phone_raw):
            continue
        phone = normalize_phone(phone_raw)
        k = phone_key(phone)
        if k in seen:
            continue
        seen.add(k)
        out.append((phone, pw or (fill_pass or "")))
    return out

def _ap_paste_accounts(pyramid="coin_toss"):
    """Same input as option 3: [2] paste or [3] depo.txt, then two passwords."""
    if pyramid == "baccarat":
        title = "AUTO PILOT BACCARAT"
        game_line = "  8) Baccarat pyramid (same as option 10) — all together, all-in, max diff 500\n  9) Leftover 1 winner → tarya 100 (4 random deposits, 10–40)"
    elif pyramid == "roulette":
        title = "AUTO PILOT ROULETTE"
        game_line = "  8) Roulette dozen pyramid — 3 accounts 1st/2nd/3rd 12, all-in, max diff 300"
    else:
        title = "AUTO PILOT"
        game_line = "  8) Coin toss pyramid (same as option 16) — all 16 together, all-in, max diff 500"
    print(f"""
{C.M}{title}{C.END}
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt

  Flow:
  1) LDPlayer Chrome login (open clones 1-8 first)
  2) API login (password only — no OTP, no register)
  3) Claim register 20 (already claimed or bal 20+ → OK)
  4) Deposit QR (PayMongo / manual)
  5) Wait until deposit credits
  6) Claim bonus 50
  7) Mutual invite — 1 help and 1 invite per account
{game_line}
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    lines = []
    if choice == "2":
        print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
        if first_line:
            lines.append(first_line)
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
    else:
        if not os.path.exists(DEPOT_FILE):
            print(f"{C.R}depo.txt missing{C.END}")
            return []
        with open(DEPOT_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
    parsed = _parse_account_lines(lines)
    if not parsed:
        print(f"{C.R}No accounts{C.END}")
        return []
    missing_pw = sum(1 for _, pw in parsed if not pw)
    fill_pass = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    parsed = [(p, pw if pw else fill_pass) for p, pw in parsed]
    print(f"{C.G}{len(parsed)} accounts ready{C.END}")
    return parsed

def ap_register_one_row(phone, password, used_ips, ip_lock, proxy, manual_otp=False):
    session, use_proxy, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
    device_id = generate_device_id()
    ok = register_one(session, phone, password, device_id, manual_otp=manual_otp)
    if not ok:
        return None
    phone_n = normalize_phone(phone)
    sessf = load_session(phone_n) or load_session(phone)
    token = (sessf or {}).get("token") or ""
    suid = (sessf or {}).get("suid") or ""
    did = (sessf or {}).get("device_id") or device_id
    if not token:
        return None
    return {
        "phone": phone_n,
        "password": password,
        "session": session,
        "proxy": use_proxy,
        "ip": ip,
        "token": token,
        "suid": suid,
        "device_id": did,
    }

def ap_register_accounts(target, concurrent, password, used_ips, ip_lock, phones=None, manual_otp=False):
    proxy = load_proxy()
    done = []
    if phones:
        ap_print("%sRegister 1-by-1. Type OTP when SMS lands.%s" % (C.Y, C.END))
        for i, phone in enumerate(phones, 1):
            if len(done) >= target:
                break
            row = None
            for attempt in (1, 2):
                ap_print("%s[%s/%s] %s register try %s%s" % (C.C, i, len(phones), phone, attempt, C.END))
                try:
                    row = ap_register_one_row(phone, password, used_ips, ip_lock, proxy, manual_otp=manual_otp)
                except Exception as e:
                    ap_print("  %sregister %s: %s%s" % (C.R, phone, e, C.END))
                    row = None
                if row:
                    break
                ap_print("  %s%s register miss, retry%s" % (C.Y, phone, C.END))
            if row:
                done.append(row)
                ap_print("  %s%s registered IP=%s%s" % (C.G, row["phone"], row.get("ip"), C.END))
            else:
                ap_print("  %s%s register failed%s" % (C.R, phone, C.END))
        return done[:target]

    attempted = set()
    while len(done) < target:
        found = []
        for p in get_cypherlink_phones():
            if not p:
                continue
            np = normalize_phone(p)
            if np in attempted or p in attempted:
                continue
            found.append(p)
        if not found:
            ap_print("%sWaiting for new SIMs... Done: %s/%s%s" % (C.Y, len(done), target, C.END))
            time.sleep(5)
            continue
        batch = found[: min(concurrent, target - len(done))]
        for p in batch:
            attempted.add(p)
            attempted.add(normalize_phone(p))
        ap_print("%sRegister batch %s | Done %s/%s%s" % (C.C, len(batch), len(done), target, C.END))

        def worker(phone):
            return ap_register_one_row(phone, password, used_ips, ip_lock, proxy, manual_otp=False)

        with ThreadPoolExecutor(max_workers=max(1, min(concurrent, len(batch)))) as ex:
            futs = [ex.submit(worker, p) for p in batch]
            for fut in as_completed(futs):
                try:
                    row = fut.result()
                except Exception as e:
                    ap_print("  %sregister worker: %s%s" % (C.R, e, C.END))
                    row = None
                if row:
                    done.append(row)
                    ap_print("  %s%s registered IP=%s%s" % (C.G, row["phone"], row.get("ip"), C.END))
                if len(done) >= target:
                    break
        if len(done) < target:
            time.sleep(2)
    return done[:target]

def ap_login_accounts(pairs, concurrent, used_ips, ip_lock, cfg):
    """Password login only. Native okhttp. Rotate IP on miss. Never send OTP."""
    proxy = load_proxy()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()

    def one(item):
        phone, password = item
        acc, saved_token, saved_suid, saved_pw, device_id = resolve_saved_auth(
            phone, all_acc, json_acc,
        )
        password = (password or saved_pw or (acc or {}).get("password") or "").strip()
        saved_token = (saved_token or "").strip()
        row_json = json_acc.get(phone_key(phone)) or {}
        profile = sticky_android_profile(phone, row_json)
        device_id = profile["did"]
        session, use_proxy, ip = None, None, ""
        tok, sid = "", ""
        for attempt in range(1, 4):
            if session is not None:
                _release_ip(ip, used_ips)
            session, use_proxy, ip = open_unique_session(
                phone, proxy, used_ips, ip_lock, native=True,
                android_ver=profile.get("version"),
                probe_site=False, ip_timeout=4,
                sticky_salt=attempt - 1,
                quiet=True,
            )
            if not session:
                ap_print("  %s%s no IP try %s/3%s" % (C.Y, phone, attempt, C.END))
                continue
            apply_native_headers(session)
            if not password and not saved_token:
                ap_print("  %s%s no password/token%s" % (C.R, phone, C.END))
                break
            token_net_fail = False
            if saved_token:
                extra = {
                    "dudd": device_id,
                    "suid": saved_suid or "",
                    "client-version": NATIVE_CLIENT_VERSION,
                    "User-Agent": NATIVE_UA,
                }
                r = post_signed(session, "/api/v2/jili/backhall", {"token": saved_token}, extra, max_retry=3)
                try:
                    code = (r.json() if r is not None else {}).get("code")
                except Exception:
                    code = None
                if code in (200, "200", 0, "0"):
                    tok, sid = saved_token, saved_suid or ""
                    _flow_ok(phone, "login")
                    break
                if r is None:
                    token_net_fail = True
                    why = str(getattr(session, "_last_net_error", "") or "no response")[:80]
                    ap_print("  %s%s token backhall miss IP=%s %s%s" % (C.Y, phone, ip, why, C.END))
            if not token_net_fail:
                tok, sid, uid, last_msg = login_native_android(
                    session, phone, password, profile, quiet=True,
                )
                if tok:
                    password = used_login_password(session, password)
                    persist_native_login(phone, password, uid, tok, sid, profile)
                    _flow_ok(phone, "login")
                    break
                ap_print("  %s%s login miss try %s/3 IP=%s (%s), new IP%s" % (
                    C.Y, phone, attempt, ip, last_msg or "fail", C.END,
                ))
                if last_msg == "no CF token":
                    break
            else:
                ap_print("  %s%s login miss try %s/3 dead sticky IP=%s, new IP%s" % (
                    C.Y, phone, attempt, ip, C.END,
                ))
            tok, sid = "", ""
        row = {
            "phone": normalize_phone(phone),
            "password": password,
            "session": session,
            "proxy": use_proxy,
            "ip": ip,
            "token": tok or "",
            "suid": sid or "",
            "device_id": device_id,
            "dep_ok": bool(tok),
        }
        if not tok:
            ap_print("  %s%s login miss, deposit will relogin%s" % (C.Y, phone, C.END))
        return row

    ready = []
    with ThreadPoolExecutor(max_workers=max(1, min(concurrent, len(pairs) or 1))) as ex:
        for row in ex.map(one, pairs):
            if row:
                ready.append(row)
    return ready

def _tarya_chunks(total=100, n=4, step=10, min_amt=10, max_amt=40):
    """n random Maya amounts, multiples of step, sum to total. Order shuffled."""
    extra = int(total) - int(n) * int(min_amt)
    extra_units = max(0, extra // int(step))
    cap_units = max(0, (int(max_amt) - int(min_amt)) // int(step))
    parts_u = [0] * n
    left = extra_units
    while left:
        slots = [i for i in range(n) if parts_u[i] < cap_units]
        if not slots:
            break
        parts_u[random.choice(slots)] += 1
        left -= 1
    parts = [int(min_amt) + u * int(step) for u in parts_u]
    random.shuffle(parts)
    if sum(parts) != int(total):
        parts = [30, 10, 20, 40]
        random.shuffle(parts)
    return parts


def _tarya_reset_flags(acc):
    acc["deposit_seen"] = False
    acc["dep_ok"] = False
    acc["fresh_deposit"] = False
    acc["_hold_qr"] = False
    acc["paymongo_tid"] = None
    acc["paymongo_at"] = 0
    acc["quota_skip"] = False
    acc["_pending_waits"] = 0
    acc["_recharge_pending"] = 0
    acc["_recharge_pending_amt"] = 0
    acc["fail"] = 0


def _tarya_wait_credit(acc, amount, timeout=45):
    """Wait for this chunk only. Ignores the earlier Option 3 SUCCESS history."""
    deadline = time.time() + timeout
    pm_ok = False
    while time.time() < deadline:
        if _wallet_gained_deposit(acc, amount):
            return True
        tid = acc.get("paymongo_tid")
        if tid:
            st = paymongo_transfer_status(tid)
            if st in ("succeeded", "paid", "success"):
                if not pm_ok:
                    pm_ok = True
                    deadline = max(deadline, time.time() + 45)
                    print(
                        f"  {C.Y}{acc.get('phone')} PayMongo {tid} succeeded, waiting wallet +{amount}{C.END}"
                    )
            elif st in ("failed", "cancelled", "canceled"):
                acc["paymongo_tid"] = None
                acc["fresh_deposit"] = False
                acc["dep_ok"] = False
                print(f"  {C.Y}{acc.get('phone')} PayMongo {tid} FAILED, new QR{C.END}")
                return False
        time.sleep(3)
    return bool(acc.get("deposit_seen"))


def ap_tarya_deposit_winner(acc, auto_pay, used_ips, ip_lock, cfg, label="Tarya"):
    """4 random PayMongo chunks totaling 100. force=True so the earlier Option 3 deposit does not skip."""
    chunks = _tarya_chunks()
    phone = acc.get("phone") or ""
    shown = " + ".join(str(x) for x in chunks)
    ap_print("%s=== %s %s  %s = %s ===%s" % (C.M, label, phone, shown, sum(chunks), C.END))
    ap_save_log("TARYA %s %s" % (phone, shown))
    if acc.get("session"):
        try:
            apply_native_headers(acc["session"])
        except Exception:
            pass
    landed = []
    for i, amount in enumerate(chunks, 1):
        ap_print("  %starya %s/4  +%s%s" % (C.C, i, amount, C.END))
        _tarya_reset_flags(acc)
        if not acc.get("session") or not acc.get("token"):
            if not _relogin_deposit_acc(acc, cfg, used_ips, ip_lock):
                ap_print("  %s%s tarya %s/%s relogin miss%s" % (C.R, phone, i, len(chunks), C.END))
                break
        pesos = _read_acc_bal(acc)
        if pesos is None:
            if not _relogin_deposit_acc(acc, cfg, used_ips, ip_lock):
                ap_print("  %s%s tarya %s/%s balance unread%s" % (C.R, phone, i, len(chunks), C.END))
                break
            pesos = _read_acc_bal(acc)
        acc["start_bal"] = float(pesos or 0)
        acc["pt_balance"] = acc["start_bal"]
        ap_print("  %s start %.2f wait +%s" % (phone, acc["start_bal"], amount))
        ok = False
        for rnd in range(1, 9):
            if _wallet_gained_deposit(acc, amount):
                ok = True
                break
            if not acc.get("paymongo_tid"):
                dep = deposit_qr_rotate(
                    acc, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock,
                    cfg=cfg, force=True,
                )
                if acc.get("quota_skip"):
                    ap_print("  %s%s tarya quota skip%s" % (C.Y, phone, C.END))
                    break
                if not dep:
                    ap_print("  %s%s tarya QR miss round %s/8%s" % (C.Y, phone, rnd, C.END))
                    if not _relogin_deposit_acc(acc, cfg, used_ips, ip_lock):
                        continue
                    continue
            if _tarya_wait_credit(acc, amount, timeout=45):
                ok = True
                break
            tid = acc.get("paymongo_tid")
            if tid:
                st = paymongo_transfer_status(tid)
                if st in ("succeeded", "paid", "success"):
                    ap_print("  %s%s PayMongo ok, wallet still waiting +%s%s" % (C.Y, phone, amount, C.END))
                    if _tarya_wait_credit(acc, amount, timeout=40):
                        ok = True
                        break
                    break
                acc["paymongo_tid"] = None
                acc["fresh_deposit"] = False
                acc["dep_ok"] = False
        if not ok:
            ap_print("  %s%s tarya stop at %s/%s (+%s unpaid)%s" % (
                C.R, phone, i, len(chunks), amount, C.END,
            ))
            ap_save_log("TARYA FAIL %s landed=%s miss=+%s" % (
                phone, "+".join(str(x) for x in landed) or "0", amount,
            ))
            break
        landed.append(amount)
        ap_print("  %s%s tarya %s/4 IN +%s bal=%.2f%s" % (
            C.G, phone, i, amount, float(acc.get("pt_balance") or 0), C.END,
        ))
        time.sleep(1.2)
    ap_print("%sTarya landed %s/%s  +%s%s" % (
        C.G if len(landed) == len(chunks) else C.Y,
        len(landed), len(chunks), sum(landed), C.END,
    ))
    ap_save_log("TARYA DONE %s landed=%s/%s +%s" % (
        phone, len(landed), len(chunks), sum(landed),
    ))
    return landed


def _tarya_phones_from_file(path):
    out = []
    seen = set()
    if not os.path.exists(path):
        return out
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = (line or "").strip()
                if not line or line.startswith("#"):
                    continue
                raw = line.split("|")[0].split(":")[0].split(",")[0].strip()
                if not looks_like_phone(raw):
                    continue
                p = phone_key(raw)
                if not p or p in seen:
                    continue
                seen.add(p)
                out.append(p)
    except Exception:
        return out
    return out


def _tarya_prepare_acc(phone, password, cfg, used_ips, ip_lock, all_acc, json_acc):
    acc, token, suid, pw, device_id = resolve_saved_auth(phone, all_acc, json_acc)
    rec = {
        "phone": phone,
        "password": (password or pw or "").strip(),
        "token": token or "",
        "suid": suid or "",
        "device_id": device_id or generate_device_id(),
        "session": None,
        "proxy": None,
        "ip": "",
    }
    session, proxy, ip = open_unique_session(
        phone, load_proxy(), used_ips, ip_lock, native=True,
        probe_site=False, ip_timeout=4,
    )
    if session:
        apply_native_headers(session)
        rec["session"] = session
        rec["proxy"] = proxy
        rec["ip"] = ip
    pesos = _read_acc_bal(rec) if rec.get("token") and rec.get("session") else None
    if pesos is None:
        if not _relogin_deposit_acc(rec, cfg, used_ips, ip_lock):
            return None
    return rec


def run_tarya_mode(cfg):
    """Menu [32]: tarya 100 on pasted leftover / merge_left / winner. No pyramid."""
    print(f"""
{C.M}TARYA 100{C.END}
  4 random deposits (10-40 each, total 100). Wait credit before next.
  Same PayMongo as option 11 leftover tarya. No bonus 50.
  {C.G}[2]{C.END} Paste phones (phone or phone|pw)
  {C.G}[3]{C.END} accounts.txt (tokened)
  {C.G}[4]{C.END} merge_left.txt
  {C.G}[5]{C.END} winner.txt
""")
    choice = input(f"{C.Y}Account source [2/3/4/5] (2): {C.END}").strip() or "2"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    pairs = []
    if choice == "2":
        print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
        lines = []
        if first_line:
            lines.append(first_line)
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
        pairs = _parse_account_lines(lines)
    elif choice == "3":
        all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
        skipped = 0
        for a in load_accounts():
            p = phone_key(a["phone"])
            if _account_has_token(p, all_acc.get(p)):
                pairs.append((p, a.get("password") or ""))
            else:
                skipped += 1
        if skipped:
            print(f"  skip {skipped} with no saved token")
    elif choice == "4":
        phones = _tarya_phones_from_file(MERGE_LEFT_FILE)
        if not phones:
            print(f"{C.R}{MERGE_LEFT_FILE} empty / missing{C.END}")
            return
        pairs = [(p, "") for p in phones]
    elif choice == "5":
        phones = _tarya_phones_from_file(WINNER_FILE)
        if not phones:
            print(f"{C.R}{WINNER_FILE} empty / missing{C.END}")
            return
        pairs = [(p, "") for p in phones]
    else:
        print(f"{C.R}Invalid source{C.END}")
        return
    if not pairs:
        print(f"{C.R}No accounts{C.END}")
        return
    missing_pw = sum(1 for _, pw in pairs if not (pw or "").strip())
    fill = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    pairs = [(p, pw or fill) for p, pw in pairs]
    auto_ans = input(f"{C.C}Auto pay via PayMongo? [y/N]: {C.END}").strip().lower()
    auto_pay = auto_ans in ("y", "yes")
    print(f"{C.G}{len(pairs)} accounts | tarya 100 x4 random | auto_pay={auto_pay}{C.END}")
    used_ips = set()
    ip_lock = threading.Lock()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    json_acc = load_accounts_json()
    cfg = cfg or load_config()
    ok_n = 0
    fail_n = 0
    for i, (phone, pw) in enumerate(pairs, 1):
        ap_print("\n%s--- tarya %s/%s  %s ---%s" % (C.M, i, len(pairs), phone, C.END))
        rec = _tarya_prepare_acc(phone, pw, cfg, used_ips, ip_lock, all_acc, json_acc)
        if not rec:
            ap_print("  %s%s login miss, skip tarya%s" % (C.R, phone, C.END))
            fail_n += 1
            continue
        landed = ap_tarya_deposit_winner(rec, auto_pay, used_ips, ip_lock, cfg, label="Tarya")
        if landed and sum(landed) >= 100:
            ok_n += 1
        else:
            fail_n += 1
        _release_ip(rec.get("ip"), used_ips)
    ap_print("%sTARYA MENU DONE ok=%s fail=%s%s" % (C.M, ok_n, fail_n, C.END))
    ap_save_log("TARYA MENU ok=%s fail=%s n=%s" % (ok_n, fail_n, len(pairs)))


def ap_deposit_accounts(accounts, concurrent, used_ips, ip_lock, auto_pay=True):
    """Hold invite until every account is credited. Relogin + new QR on unpaid only."""
    amount = int(AP_DEPOSIT_AMOUNT)
    cfg = load_config()
    if not accounts:
        return []

    def one(acc):
        phone = acc["phone"]
        acc["deposit_seen"] = False
        acc["dep_ok"] = False
        acc["claimed"] = False
        session = acc.get("session")
        token = acc.get("token")
        suid = acc.get("suid") or ""
        device_id = acc.get("device_id") or generate_device_id()
        acc["device_id"] = device_id
        if not session or not token:
            ap_print("  %s%s no session, will relogin/retry%s" % (C.Y, phone, C.END))
            return acc
        bal_txt = get_balance(session, token, suid, device_id, phone=phone, max_retry=4)
        if not bal_txt:
            old_ip = acc.get("ip")
            _release_ip(old_ip, used_ips)
            session, proxy, ip = open_unique_session(
                phone, load_proxy(), used_ips, ip_lock, native=True,
            )
            if session:
                apply_native_headers(session)
            if not session:
                ap_print("  %s%s no session for deposit, will relogin/retry%s" % (C.Y, phone, C.END))
                return acc
            acc["session"] = session
            acc["proxy"] = proxy
            acc["ip"] = ip
            bal_txt = get_balance(session, token, suid, device_id, phone=phone, max_retry=4)
        start_bal = parse_balance_pesos(bal_txt) if bal_txt else None
        acc["start_bal"] = start_bal
        if start_bal is None:
            ap_print("  %s start balance unread IP=%s" % (phone, acc.get("ip")))
        else:
            pass
        if _deposit_already_in(acc, amount):
            return acc
        if acc.get("_hold_qr"):
            return acc
        if start_bal is None:
            paid, _hist = fetch_recharge_paid(acc, min_pesos=max(100.0, float(amount) - 30.0))
            if paid is None:
                ap_print("  %s%s live recharge unread, retry later%s" % (C.Y, phone, C.END))
                return acc
            if paid is True:
                _mark_funded(acc, start_bal, amount, "live SUCCESS %.0f" % _hist)
                return acc
        dep = deposit_qr_rotate(acc, amount, auto_pay=auto_pay, used_ips=used_ips, ip_lock=ip_lock, cfg=cfg)
        acc["dep_ok"] = bool(dep)
        if not dep:
            ap_print("  %s%s QR/PayMongo miss, will relogin/retry%s" % (C.Y, phone, C.END))
        return acc

    with ThreadPoolExecutor(max_workers=max(1, min(concurrent, len(accounts) or 1))) as ex:
        list(ex.map(one, accounts))

    skipped = [a for a in accounts if a.get("deposit_seen")]
    need = [a for a in accounts if not a.get("deposit_seen")]
    if skipped:
        ap_print("%sSkip PayMongo %s already deposited today%s" % (C.G, len(skipped), C.END))
    if need:
        ap_print("%sPayMongo is paying. Unpaid accounts relogin + retry. Invite waits for all.%s" % (C.Y, C.END))
        credited = ensure_all_deposits(
            accounts, amount, 3, concurrent, used_ips, ip_lock, cfg,
            auto_pay=auto_pay, tag="apdepo", wait_timeout=15,
        )
    else:
        credited = skipped
    unpaid = [a for a in accounts if not a.get("deposit_seen") and not a.get("quota_skip")]
    skipped_q = [a for a in accounts if a.get("quota_skip")]
    tracker_skipped = [a for a in skipped_q if a.get("tracker_skip")]
    limit_skipped = [a for a in skipped_q if a.get("limit_skip") and not a.get("tracker_skip")]
    if tracker_skipped:
        ap_print("%sTracker unreachable skip %s (owner tracker offline/unreachable)%s" % (C.R, len(tracker_skipped), C.END))
    if limit_skipped:
        ap_print("%sPayMongo limit skip %s (PayMongo QRPh limit reached)%s" % (C.R, len(limit_skipped), C.END))
    other_skipped = len(skipped_q) - len(tracker_skipped) - len(limit_skipped)
    if other_skipped:
        ap_print("%sQuota skip %s (owner daily deposit cap)%s" % (C.Y, other_skipped, C.END))
    credited = [a for a in accounts if a.get("deposit_seen")]
    if unpaid:
        names = ", ".join(a["phone"] for a in unpaid)
        ap_print("  %sUnpaid still: %s%s" % (C.R, names, C.END))
        ap_save_log("DEPOSIT HOLD INVITE unpaid=%s" % names)
        if not credited:
            return []
        ap_print("  %sContinue with %s credited%s" % (C.Y, len(credited), C.END))

    claim_bonus50_all(credited, 8, concurrent)
    return credited

def _invite_pair_waves(pairs, act_id, used_ips, ip_lock, cfg, err_tag="invite"):
    """Up to 8 pairs/wave = 16 help CF under _CAP_SEM(16). Returns pairs that did not both claim."""
    failed = []
    if not pairs:
        return failed
    wave_n = min(8, len(pairs))
    for i in range(0, len(pairs), wave_n):
        chunk = pairs[i:i + wave_n]
        workers = max(1, min(len(chunk), wave_n))
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {
                ex.submit(do_mutual_invite_pair, a, b, act_id, used_ips, ip_lock, cfg): (a, b)
                for a, b in chunk
            }
            for fut in as_completed(futs):
                a, b = futs[fut]
                try:
                    ok = fut.result()
                    if ok is not True and ok != "limited":
                        failed.append((a, b))
                except Exception as e:
                    print(f"  {C.R}{err_tag} {a['phone']}/{b['phone']}: {e}{C.END}", flush=True)
                    failed.append((a, b))
        if i + wave_n < len(pairs):
            time.sleep(0.2)
    return failed


def _invite_split_groups(accounts):
    """Even n = all pairs. Odd n>=3 = pairs then last 3 triangle. n>=2 everyone grouped."""
    acc = list(accounts)
    n = len(acc)
    pairs = []
    triangles = []
    sit = []
    if n < 2:
        return pairs, triangles, acc
    if n % 2 == 1 and n >= 3:
        for i in range(0, n - 3, 2):
            pairs.append((acc[i], acc[i + 1]))
        triangles.append(tuple(acc[-3:]))
    else:
        for i in range(0, n - 1, 2):
            pairs.append((acc[i], acc[i + 1]))
        if n % 2 == 1:
            sit.append(acc[-1])
    return pairs, triangles, sit


def ap_invite_accounts(accounts, concurrent, cfg, used_ips, ip_lock):
    if len(accounts) < 2:
        ap_print("%sNeed 2 accounts for mutual invite%s" % (C.Y, C.END))
        return
    act_id = cfg.get("activity_id", LIVE_ACTIVITY_ID)
    if accounts:
        a0 = accounts[0]
        act_id = refresh_activity_id(
            a0["session"], a0["token"], a0.get("suid") or "", a0["device_id"], cfg,
        ) or act_id
        ap_print("  invite activity_id=%s" % act_id)
    for acc in accounts:
        try:
            b = _bonus_wallet(acc)
            if b is None:
                b = acc.get("pt_balance")
            if b is not None:
                acc["_pre_invite_bal"] = float(b)
                acc["pt_balance"] = float(b)
        except Exception:
            pass
    pairs, triangles, sit = _invite_split_groups(accounts)
    for a in sit:
        ap_print("  %s%s sit this invite (odd)%s" % (C.Y, a["phone"], C.END))
    if pairs:
        ap_print("  %s%s pair(s)%s" % (C.Y, len(pairs), C.END))
    if triangles:
        ap_print("  %s%s triangle(s)%s" % (C.Y, len(triangles), C.END))
    if not pairs and not triangles:
        return
    failed = []
    failed_tri = []
    if pairs:
        failed = _invite_pair_waves(pairs, act_id, used_ips, ip_lock, cfg)
    if triangles:
        tw = max(1, min(len(triangles), concurrent))
        with ThreadPoolExecutor(max_workers=tw) as ex:
            futs = {
                ex.submit(do_invite_triangle, a, b, c, act_id, used_ips, ip_lock, cfg): (a, b, c)
                for a, b, c in triangles
            }
            for fut in as_completed(futs):
                a, b, c = futs[fut]
                try:
                    ok = fut.result()
                    if ok is not True:
                        failed_tri.append((a, b, c))
                except Exception as e:
                    ap_print("  %striangle %s/%s/%s: %s%s" % (C.R, a["phone"], b["phone"], c["phone"], e, C.END))
                    failed_tri.append((a, b, c))
    if failed:
        ap_print("  %sRetry %s pair(s)%s" % (C.Y, len(failed), C.END))
        time.sleep(1)
        for a, b in failed:
            ap_print("  retry-claim %s <-> %s" % (a["phone"], b["phone"]))
            ap_save_log("INVITE FAIL %s <-> %s" % (a["phone"], b["phone"]))
            for s in (a, b):
                if s.get("claimed_chest"):
                    continue
                if s.get("got_help") and _invite_claim_safe(s, act_id, 8):
                    _iv_ok(s)
            if a.get("claimed_chest") and b.get("claimed_chest"):
                drop_invite_left(a["phone"], b["phone"])
    if failed_tri:
        ap_print("  %sRetry %s triangle(s)%s" % (C.Y, len(failed_tri), C.END))
        time.sleep(1)
        for a, b, c in failed_tri:
            if all(s.get("claimed_chest") for s in (a, b, c)):
                continue
            ap_print("  retry-claim %s/%s/%s" % (a["phone"], b["phone"], c["phone"]))
            for s in (a, b, c):
                if not s.get("claimed_chest"):
                    _invite_claim_safe(s, act_id, 8)
            if all(s.get("claimed_chest") for s in (a, b, c)):
                for s in (a, b, c):
                    _iv_ok(s)
                continue
            try:
                do_invite_triangle(a, b, c, act_id, used_ips, ip_lock, cfg)
            except Exception as e:
                ap_print("  %striangle retry %s/%s/%s: %s%s" % (
                    C.R, a["phone"], b["phone"], c["phone"], e, C.END,
                ))
    _invite_close_gaps(accounts, act_id, used_ips, ip_lock, cfg, sit)

def _load_apk_mod():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ldplayer_warmup", "apk_init.py")
    if not os.path.exists(path):
        print(f"{C.R}APK init missing: {path}{C.END}")
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("apk_init", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception as e:
        print(f"{C.R}APK init import fail: {e}{C.END}")
        return None


def download_app_claimed_keys():
    out = set()
    data = load_accounts_json()
    if not isinstance(data, dict):
        return out
    for k, row in data.items():
        if isinstance(row, dict) and row.get("download_app_claimed"):
            out.add(phone_key(k))
    return out


def claim_download_after_apk(phone, password):
    json_acc = load_accounts_json()
    all_acc = {phone_key(a["phone"]): a for a in load_accounts()}
    acc, token, suid, pw, did = resolve_saved_auth(phone, all_acc, json_acc)
    password = (password or pw or "").strip()
    session, _, _ip = open_unique_session(
        phone, load_proxy(), set(), threading.Lock(), quiet=True,
    )
    apply_native_headers(session)
    row = json_acc.get(phone_key(phone)) or {}
    if not token and password:
        profile = sticky_android_profile(phone, row)
        token, suid, uid, _msg = login_native_android(
            session, phone, password, profile, quiet=True,
        )
        if token:
            persist_native_login(phone, password, uid, token, suid, profile)
            did = profile["did"]
    if not token:
        print(f"  {C.R}{phone_key(phone)} no token for +10 claim{C.END}")
        return "fail"
    got = claim_download_app_10(
        session, token, suid or "", did,
        log_fn=lambda m, _pk=phone_key(phone): print("  %s %s" % (_pk, m.strip()), flush=True),
    )
    if got == "ok":
        update_account_json(phone, extra={
            "download_app_claimed": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    return got


def _load_ld_mod():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ldplayer_warmup", "ldplayer_login.py")
    if not os.path.exists(path):
        print(f"{C.R}LDPlayer warmup missing: {path}{C.END}")
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("ldplayer_login", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception as e:
        print(f"{C.R}LDPlayer import fail: {e}{C.END}")
        return None


def _ld_parse_indexes(raw, default=1):
    text = (raw or "").strip()
    if not text:
        return [int(default)]
    out = []
    for part in text.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            try:
                lo, hi = int(a), int(b)
            except Exception:
                continue
            if lo > hi:
                lo, hi = hi, lo
            out.extend(range(lo, hi + 1))
        else:
            try:
                out.append(int(part))
            except Exception:
                continue
    seen = set()
    uniq = []
    for n in out:
        if n in seen:
            continue
        seen.add(n)
        uniq.append(n)
    return uniq


def _ld_pick_instance(mod):
    """Returns a list of clone indexes. Type 1 or 1,2,3,4 or 1-4."""
    ld_cfg = mod.load_cfg()
    rows = []
    try:
        rows = mod.parse_list2(mod.ldconsole(ld_cfg, "list2"))
    except Exception as e:
        print(f"  {C.Y}ldconsole list2: {e}{C.END}")
    if rows:
        print(f"{C.M}LDPlayer clones{C.END}")
        for r in rows:
            flag = f"{C.G}RUN{C.END}" if r.get("running") else "off"
            print("  [%s] %s  %s  %sx%s" % (
                r.get("index"), r.get("name") or "", flag, r.get("width") or 0, r.get("height") or 0,
            ))
    else:
        print(f"  {C.Y}No LDPlayer list. Type the clone number anyway.{C.END}")
    running = []
    for r in rows:
        try:
            idx = int(r.get("index"))
        except Exception:
            continue
        if r.get("running"):
            running.append(idx)
    if running:
        shown = ",".join(str(i) for i in running)
        raw = input(
            f"{C.C}LDPlayer clones [{shown}] (Enter = lahat ng RUN): {C.END}"
        ).strip()
        idxs = running if not raw else _ld_parse_indexes(raw, running[0])
    else:
        raw = input(
            f"{C.C}LDPlayer clones [1-8] (ex: 1-8 or 1,2,3): {C.END}"
        ).strip()
        idxs = list(range(1, 9)) if not raw else _ld_parse_indexes(raw, 1)
    if not idxs:
        print(f"{C.R}Invalid number{C.END}")
        return None
    print(f"{C.G}clones {','.join(str(i) for i in idxs)} — open them first, script waits{C.END}")
    return idxs


def ap_ldplayer_warmup(pairs, concurrent=8):
    """LDPlayer Chrome login on clones 1-8 before deposit."""
    mod = _load_ld_mod()
    if not mod:
        return False
    idxs = _ld_pick_instance(mod)
    if not idxs:
        return False
    skip_ans = input(f"{C.C}Skip already LD-logged? [y/N]: {C.END}").strip().lower()
    skip_ok = skip_ans in ("y", "yes")
    ap_print("\n%s=== 0) LDPlayer Chrome login (clones %s) ===%s" % (
        C.M, ",".join(str(i) for i in idxs), C.END,
    ))
    try:
        ok, fail = mod.warmup_pairs_many(
            pairs, idxs, skip_ok=skip_ok, log_fn=lambda m: ap_print(m),
            cf_token_fn=lambda: get_cf_token_login(quiet=True),
        )
    except Exception as e:
        ap_print("%sLDPlayer warmup error: %s%s" % (C.R, e, C.END))
        return False
    ap_print("%sLD login ok=%s fail=%s%s" % (C.G, len(ok or []), len(fail or []), C.END))
    if fail:
        ap_print("  %sfail: %s%s" % (C.Y, ", ".join(fail), C.END))
    return True


def _ld_paste_accounts(native=False):
    """Shared account picker for LDPlayer and pure Android API login."""
    if native:
        print(f"""
{C.M}ANDROID API AUTO LOGIN{C.END}
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt

  Pure API. No LDPlayer. Persistent Android profile + proxy + CapSolver.
""")
    else:
        print(f"""
{C.M}LDPLAYER AUTO LOGIN{C.END}
  {C.G}[2]{C.END} Paste accounts (phone or phone|pw)
  {C.G}[3]{C.END} Load from depo.txt

  Flow:
  1) Open 8 LDPlayer clones (1-8)
  2) Chrome on ptgaming.ph (Android)
  3) Psalm VPN off/on + clear Chrome per account
  4) loginHallServer + CF
""")
    choice = input(f"{C.Y}Account source [2/3] (2): {C.END}").strip() or "2"
    first_line = None
    src = (choice.split("|")[0].split(":")[0].split(",")[0]).strip()
    if looks_like_phone(src):
        first_line = choice
        choice = "2"
    lines = []
    if choice == "2":
        print(f"{C.C}Paste phones (or phone|pw). Empty line to finish:{C.END}")
        if first_line:
            lines.append(first_line)
            print(f"  {C.G}{first_line}{C.END}")
        while True:
            line = input().strip()
            if not line:
                break
            lines.append(line)
    else:
        if not os.path.exists(DEPOT_FILE):
            print(f"{C.R}depo.txt missing{C.END}")
            return []
        with open(DEPOT_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
    parsed = _parse_account_lines(lines)
    if not parsed:
        print(f"{C.R}No accounts{C.END}")
        return []
    missing_pw = sum(1 for _, pw in parsed if not pw)
    fill = prompt_login_passwords(missing_pw=missing_pw, default=DEFAULT_LOGIN_PW)
    pairs = [(p, pw or fill) for p, pw in parsed]
    print(f"{C.G}{len(pairs)} accounts ready{C.END}")
    return pairs


def run_ldplayer_register(cfg):
    """Menu [37]: LDPlayer Chrome device + existing register_one (OTP/sign-in/set password), then loginHallServer."""
    print(
        """
%sLDPLAYER REGISTER%s
  Same register_one as [1]/[2] (SMS OTP, /player/sign-in, set password).
  DeviceId is kDeviceId from LD Chrome. Then loginHallServer(1, phone, password).
  %s[2]%s Paste phones
  %s[3]%s CypherLink auto
"""
        % (C.M, C.END, C.G, C.END, C.G, C.END)
    )
    choice = input("%sAccount source [2/3] (3): %s" % (C.Y, C.END)).strip() or "3"
    password = prompt_login_passwords(missing_pw=1, default=DEFAULT_LOGIN_PW)
    phones = []
    if choice == "2":
        print("%sPaste phones. Empty line to finish:%s" % (C.C, C.END))
        while True:
            line = input().strip()
            if not line:
                break
            phones.append(normalize_phone(line.split("|")[0].split(",")[0].split(":")[0]))
    else:
        try:
            target = int(input("%sHow many from CypherLink: %s" % (C.C, C.END)).strip() or "0")
        except Exception:
            print("%sBad number%s" % (C.R, C.END))
            return
        if target <= 0:
            print("%sTarget must be > 0%s" % (C.R, C.END))
            return
        raw = get_cypherlink_phones()
        for p in raw:
            n = normalize_phone(p)
            if n and n not in phones:
                phones.append(n)
            if len(phones) >= target:
                break
        if len(phones) < target:
            print("%sCypherLink only has %s ready SIMs%s" % (C.Y, len(phones), C.END))
    phones = list(dict.fromkeys(p for p in phones if looks_like_phone(p)))
    if not phones:
        print("%sNo phones%s" % (C.R, C.END))
        return
    pairs = [(p, password) for p in phones]
    mod = _load_ld_mod()
    if not mod:
        return
    idxs = _ld_pick_instance(mod)
    if not idxs:
        return
    print("%s%s register | LD clones %s | pw set%s" % (
        C.G, len(pairs), ",".join(str(i) for i in idxs), C.END,
    ))
    used_ips = set()
    ip_lock = threading.Lock()
    proxy = load_proxy()

    def register_fn(phone, pw, device_id):
        did = (device_id or "").strip() or generate_device_id()
        session, _, ip = open_unique_session(phone, proxy, used_ips, ip_lock)
        print("  %s register IP=%s did=%s" % (phone, ip, did), flush=True)
        return bool(register_one(session, phone, pw, did))

    try:
        ok, fail = mod.register_pairs_many(
            pairs, idxs, register_fn,
            log_fn=lambda m: print(m, flush=True),
            cf_token_fn=lambda: get_cf_token_login(quiet=False),
        )
    except Exception as e:
        print("%sLDPlayer register error: %s%s" % (C.R, e, C.END))
        return
    print("%sLD register ok=%s fail=%s%s" % (C.G, len(ok or []), len(fail or []), C.END))
    if fail:
        print("  %sfail: %s%s" % (C.Y, ", ".join(fail), C.END))


def run_ldplayer_login(cfg):
    """Menu [26]: LDPlayer Chrome login. Open clones yourself. No deposit."""
    pairs = _ld_paste_accounts()
    if not pairs:
        return
    mod = _load_ld_mod()
    if not mod:
        return
    idxs = _ld_pick_instance(mod)
    if not idxs:
        return
    skip_ans = input(f"{C.C}Skip already LD-logged? [y/N]: {C.END}").strip().lower()
    skip_ok = skip_ans in ("y", "yes")
    print(f"{C.G}{len(pairs)} accounts | LD clones {','.join(str(i) for i in idxs)}{C.END}")
    src = cf_source_name()
    if src == "solverify":
        print(f"{C.C}Captcha Solverify{C.END}")
    elif src == "capsolver":
        print(f"{C.C}Captcha CapSolver{C.END}")
    else:
        print(f"{C.C}Captcha farm {farm_base_url()}{C.END}")
    try:
        ok, fail = mod.warmup_pairs_many(
            pairs, idxs, skip_ok=skip_ok, log_fn=lambda m: print(m, flush=True),
            cf_token_fn=lambda: get_cf_token_login(quiet=False),
        )
    except Exception as e:
        print(f"{C.R}LDPlayer login error: {e}{C.END}")
        return
    print(f"{C.G}LD login ok={len(ok or [])} fail={len(fail or [])}{C.END}")
    if fail:
        print(f"  {C.Y}fail: {', '.join(fail)}{C.END}")


def run_native_login(cfg):
    """Menu [40]: pure Android API login with persistent device profiles."""
    pairs = _ld_paste_accounts(native=True)
    if not pairs:
        return
    skip_ans = input(f"{C.C}Skip already native/LD-logged? [y/N]: {C.END}").strip().lower()
    skip_ok = skip_ans in ("y", "yes")
    try:
        workers = int(input(f"{C.C}Concurrent (1-16) [8]: {C.END}").strip() or "8")
        workers = max(1, min(16, len(pairs), workers))
    except Exception:
        workers = min(8, len(pairs))
    print(f"{C.G}{len(pairs)} accounts | pure Android API | workers {workers}{C.END}")
    print(f"  Proxy: {_proxy_status_line()[1]}")
    print(f"  Captcha: {cf_source_name()}")
    ok, fail = native_warmup_pairs(
        pairs, skip_ok=skip_ok, workers=workers,
        log_fn=lambda message: print(message, flush=True),
    )
    print(f"{C.G}Android API login ok={len(ok or [])} fail={len(fail or [])}{C.END}")
    if fail:
        print(f"  {C.Y}fail: {', '.join(fail)}{C.END}")


def run_auto_pilot(cfg, pyramid="coin_toss"):
    pairs = _ap_paste_accounts(pyramid=pyramid)
    if not pairs:
        return
    try:
        concurrent = int(input(f"{C.C}Concurrent (1-32): {C.END}").strip() or "16")
        concurrent = max(1, min(32, len(pairs), concurrent))
    except Exception:
        concurrent = min(16, len(pairs))
    auto_ans = input(f"{C.C}Auto pay via PayMongo? [y/N]: {C.END}").strip().lower()
    auto_pay = auto_ans in ("y", "yes")
    n = len(pairs)
    if pyramid == "roulette":
        rem = n % 3
        if rem:
            print("  %s%s leftover will sit (need groups of 3)%s" % (C.Y, rem, C.END))
    elif n % 2:
        print("  %s1 leftover will not merge (odd account)%s" % (C.Y, C.END))
    used_ips = set()
    ip_lock = _ct_th.Lock()
    import builtins
    orig_print = builtins.print

    def locked_print(*a, **k):
        k.setdefault("flush", True)
        with _ap_print_lock:
            orig_print(*a, **k)

    builtins.print = locked_print
    try:
        ap_print("%sAccounts %s | concurrent %s | deposit %s%s" % (C.G, n, concurrent, AP_DEPOSIT_AMOUNT, C.END))
        src = cf_source_name()
        if src == "solverify":
            ap_print("%sCaptcha Solverify%s" % (C.C, C.END))
        elif src == "capsolver":
            ap_print("%sCaptcha CapSolver%s" % (C.C, C.END))
        else:
            ap_print("%sCaptcha farm %s%s" % (C.C, farm_base_url(), C.END))
            wait_farm_ready(20)
        ap_save_log("\n#### AUTO PILOT %s n=%s concurrent=%s deposit=%s ####" % (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), n, concurrent, AP_DEPOSIT_AMOUNT,
        ))
        ld_ans = input(f"{C.C}LDPlayer Chrome login first (open clones 1-8)? [Y/n]: {C.END}").strip().lower()
        if ld_ans not in ("n", "no"):
            ap_ldplayer_warmup(pairs, concurrent=concurrent)
        else:
            ap_print("%sSkip LDPlayer login%s" % (C.Y, C.END))
        ap_print("\n%s=== 1) Login (password, no OTP) ===%s" % (C.M, C.END))
        accounts = ap_login_accounts(pairs, concurrent, used_ips, ip_lock, cfg)
        ap_print("%sReady %s/%s%s" % (C.G, len(accounts), n, C.END))
        if not accounts:
            return
        ap_print("\n%s=== 2) Claim register 20 ===%s" % (C.M, C.END))
        claim_register20_all(accounts, concurrent)
        ap_print("\n%s=== 3) Deposit %s ===%s" % (C.M, AP_DEPOSIT_AMOUNT, C.END))
        if not auto_pay:
            ap_print("%sManual QR. Pay then wait credit.%s" % (C.Y, C.END))
        funded = ap_deposit_accounts(accounts, concurrent, used_ips, ip_lock, auto_pay=auto_pay)
        ap_print("%sDeposited %s/%s%s" % (C.G, len(funded), len(accounts), C.END))
        if not funded:
            return
        ap_print("\n%s=== 4) Mutual invite ===%s" % (C.M, C.END))
        try:
            ap_invite_accounts(funded, concurrent, cfg, used_ips, ip_lock)
        except Exception as e:
            ap_print("%sInvite error (continue pyramid): %s%s" % (C.R, e, C.END))
            ap_save_log("INVITE CRASH %s" % e)
        def refresh_pt(acc):
            pesos = float(acc.get("pt_balance") or 0)
            try:
                bal_txt = get_balance(
                    acc["session"], acc["token"], acc.get("suid") or "", acc["device_id"],
                    phone=acc["phone"], max_retry=3,
                )
                if bal_txt:
                    pesos = parse_balance_pesos(bal_txt)
                    acc["pt_balance"] = pesos
            except Exception:
                if pesos < 1:
                    pesos = float(acc.get("start_bal") or 0)
                    acc["pt_balance"] = pesos
            return acc

        with ThreadPoolExecutor(max_workers=max(1, min(concurrent, len(funded) or 1))) as ex:
            list(ex.map(refresh_pt, funded))
        merge_ready = []
        for acc in funded:
            pesos = float(acc.get("pt_balance") or 0)
            if pesos + 0.001 < 50:
                ap_print("  %s%s skip pyramid bal=%.2f%s" % (C.Y, acc["phone"], pesos, C.END))
                continue
            merge_ready.append(acc)
        need_n = 3 if pyramid == "roulette" else 2
        if len(merge_ready) < need_n:
            ap_print("%sNeed %s+ with bal 50+ for pyramid%s" % (C.Y, need_n, C.END))
            return
        for acc in merge_ready:
            _release_ip(acc.get("ip"), used_ips)
        fill = ""
        for a in merge_ready:
            if (a.get("password") or "").strip():
                fill = a["password"].strip()
                break
        fill = fill or last_saved_password()
        if pyramid == "baccarat":
            ap_print("\n%s=== 5) Baccarat pyramid  n=%s concurrent=%s max diff 500 ===%s" % (
                C.M, len(merge_ready), concurrent, C.END,
            ))
            ap_save_log("BACCARAT PYRAMID n=%s concurrent=%s max_diff=500" % (len(merge_ready), concurrent))
            left = run_baccarat_merge(
                cfg,
                phones=[a["phone"] for a in merge_ready],
                workers=concurrent,
                max_diff=500.0,
                extra_acc=merge_ready,
            )
            leftover = [a for a in (left or []) if float(a.get("balance") or 0) >= 10]
            if len(leftover) == 1:
                w = leftover[0]
                wk = phone_key(w.get("phone") or "")
                for a in merge_ready:
                    if phone_key(a.get("phone") or "") == wk:
                        if not w.get("password"):
                            w["password"] = a.get("password") or ""
                        if not w.get("device_id"):
                            w["device_id"] = a.get("device_id") or ""
                        break
                ap_tarya_deposit_winner(
                    w, auto_pay, used_ips, ip_lock, load_config(), label="6) Winner tarya",
                )
            elif leftover:
                ap_print("%sLeftover %s, skip tarya (need 1 winner)%s" % (C.Y, len(leftover), C.END))
            else:
                ap_print("%sNo leftover winner, skip tarya%s" % (C.Y, C.END))
        elif pyramid == "roulette":
            ap_print("\n%s=== 5) Roulette dozen pyramid  n=%s concurrent=%s max diff 300 all-in ===%s" % (
                C.M, len(merge_ready), concurrent, C.END,
            ))
            ap_save_log("ROULETTE PYRAMID n=%s concurrent=%s max_diff=300" % (len(merge_ready), concurrent))
            run_roulette_merge(
                cfg,
                phones=[a["phone"] for a in merge_ready],
                workers=concurrent,
                max_diff=RL_MAX_DIFF,
                extra_acc=merge_ready,
            )
        else:
            ap_print("\n%s=== 5) Coin toss pyramid  n=%s concurrent=%s max diff 500 ===%s" % (
                C.M, len(merge_ready), concurrent, C.END,
            ))
            ap_save_log("PYRAMID n=%s concurrent=%s max_diff=500" % (len(merge_ready), concurrent))
            run_coin_toss(
                cfg,
                phones=[a["phone"] for a in merge_ready],
                workers=concurrent,
                max_diff=500.0,
                fill_pass=fill,
                used_ips=used_ips,
                ip_lock=ip_lock,
                extra_acc=merge_ready,
            )
        ap_print("\n%sAUTO PILOT DONE%s" % (C.M, C.END))
    finally:
        builtins.print = orig_print

def run_set_proxy_captcha(cfg):
    """Menu [28]: pick own proxy or built-in ThorData, plus Solverify / CapSolver / Farm."""
    global _pt_proxy_announced
    cfg = cfg or load_config()
    px_mode, px_shown = _proxy_status_line()
    print(f"\n{C.M}=== Set Proxy / Captcha ==={C.END}")
    print(f"  {C.C}Proxy{C.END}    {px_mode}  {px_shown}")
    print(f"  {C.C}Captcha{C.END}  {_cf_label()}")
    print(f"  {C.G}[1]{C.END} Built-in ThorData")
    print(f"  {C.G}[2]{C.END} Own proxy (paste URL)")
    print(f"  {C.Y}Enter{C.END} keep proxy")
    choice = input(f"{C.C}Proxy: {C.END}").strip().lower()
    changed = False
    if choice in ("1", "b", "builtin", "built-in", "built"):
        cfg["use_own_proxy"] = False
        changed = True
        print(f"  {C.G}Proxy -> built-in ThorData{C.END}")
    elif choice in ("2", "o", "own", "custom"):
        print("  ThorData       http://td-customer-USER-country-PH:PASS@HOST:9999")
        print("  PacketStream   http://USER:PASS_country-PH@proxy.packetstream.io:31112")
        print("  Generator      HOST:PORT:USER:PASS")
        pasted = input(f"{C.C}Paste proxy (Enter = keep current): {C.END}").strip()
        if pasted:
            url = _parse_pasted_proxy(pasted)
            host = ""
            try:
                host = urllib.parse.urlparse(url).hostname or ""
            except Exception:
                host = ""
            if not url or not host:
                print(f"  {C.R}Bad proxy URL{C.END}")
            else:
                cfg["proxy"] = url
                cfg["use_own_proxy"] = True
                changed = True
                print(f"  {C.G}Proxy -> own {_mask_proxy_url(url)}{C.END}")
                if _thordata_missing_ph(url):
                    print(f"  {C.Y}Walang -country-PH sa username. Playtime wants PH.{C.END}")
        else:
            cur = _norm_proxy_url(cfg.get("proxy") or "")
            if not cur:
                print(f"  {C.R}No saved proxy. Paste a URL.{C.END}")
            else:
                cfg["use_own_proxy"] = True
                changed = True
                print(f"  {C.G}Proxy -> own {_mask_proxy_url(cur)}{C.END}")
    print(f"  {C.G}[1]{C.END} Solverify")
    print(f"  {C.G}[2]{C.END} CapSolver")
    print(f"  {C.G}[3]{C.END} Farm")
    print(f"  {C.Y}Enter{C.END} keep captcha")
    cap_c = input(f"{C.C}Captcha: {C.END}").strip().lower()
    if cap_c in ("1", "solverify", "sv", "s"):
        cfg["cf_source"] = "solverify"
        changed = True
        print(f"  {C.G}Captcha -> Solverify{C.END}")
    elif cap_c in ("2", "capsolver", "cap", "c"):
        cfg["cf_source"] = "capsolver"
        key = input(f"{C.C}CapSolver key (Enter = builtin): {C.END}").strip()
        if key:
            cfg["capsolver_key"] = key
        changed = True
        print(f"  {C.G}Captcha -> CapSolver{C.END}")
    elif cap_c in ("3", "farm", "farmer", "solver", "local", "f"):
        cfg["cf_source"] = "farm"
        farm = input(f"{C.C}Farm URL [{cfg.get('farm_url') or 'http://127.0.0.1:7714'}]: {C.END}").strip()
        if farm:
            cfg["farm_url"] = farm.rstrip("/")
            with _farm_lock:
                _farm_base_cache[0] = ""
                _farm_ok[0] = None
        changed = True
        print(f"  {C.G}Captcha -> Farm{C.END}")
    if changed:
        save_config(cfg)
        _pt_proxy_announced = False
        _announce_pt_proxy()
        print(f"  {C.C}Captcha: {_cf_label()}{C.END}")
    else:
        print("  no change")
    return cfg


def run_pt_baccarat_paste(cfg=None):
    """[33] PTGaming baccarat merge — paste phones, same pyramid as [10] / FBM flow."""
    print(f"""
{C.M}PTGAMING BACCARAT MERGE{C.END}
  ptgaming.ph  same laro / same flow as [10]
  Paste numbers. Empty line to start.
  Same-amount table first. Half Player / Banker. All-in sabay.
  Hit max → winner.txt
""")
    print(f"{C.C}Paste phones. Empty line to finish:{C.END}")
    phones = []
    seen = set()
    while True:
        line = input().strip()
        if not line:
            break
        raw = line.split("|")[0].split(",")[0].strip()
        if not looks_like_phone(raw):
            print(f"  {C.Y}skip {raw}{C.END}")
            continue
        k = phone_key(raw)
        if k in seen:
            continue
        seen.add(k)
        phones.append(k)
    if len(phones) < 2:
        print(f"{C.R}Need at least 2 PT accounts{C.END}")
        return
    print(f"{C.G}{len(phones)} PT accounts{C.END}")
    try:
        default_workers = min(16, max(2, len(phones)))
        workers = int(input(f"{C.C}Concurrent (1-32) [{default_workers}]: {C.END}").strip() or str(default_workers))
        workers = max(1, min(32, workers))
        max_diff = float(input(f"{C.C}Max pair difference [500]: {C.END}").strip() or "500")
        max_diff = max(0.0, max_diff)
        max_bal = float(input(f"{C.C}Max balance winner.txt [5000]: {C.END}").strip() or "5000")
        max_bal = max(10.0, max_bal)
    except Exception:
        print(f"{C.R}Invalid input{C.END}")
        return
    return run_baccarat_merge(
        cfg, phones=phones, workers=workers, max_diff=max_diff, max_bal=max_bal,
    )


def print_menu():
    px_mode, px_shown = _proxy_status_line()
    print(f"""
{C.M}========================================================
  {C.BOLD}{C.W}JUSTINE POGI{C.END}{C.M}
  {C.C}PTGaming Auto Tools{C.M}
========================================================{C.END}
  {C.C}Proxy{C.END}    {px_mode}  {px_shown}
  {C.C}Captcha{C.END}  {_cf_label()}
  {C.C}Tracker{C.END}  {DEFAULT_TRACKER_URL}

  {C.G}[0]{C.END} KingLaro Register (HAR-based)
  {C.G}[1]{C.END} Register (manual)
  {C.G}[2]{C.END} CypherLink Auto Register
  {C.G}[3]{C.END} Deposit 110 → credit → bonus 50 → invite (1 help / 1 invite)
  {C.G}[39]{C.END} Re-Deposit + auto claim bonus (no invite)
  {C.G}[38]{C.END} Deposit 10 → claim bonus (register 20 + first-deposit, no invite)
  {C.G}[4]{C.END} Check + Claim all
  {C.G}[5]{C.END} Mutual Invite (1 help / 1 invite each)
  {C.G}[6]{C.END} Re-login (retoken.txt)
  {C.G}[7]{C.END} Edit config
  {C.G}[28]{C.END} Set Proxy / Captcha
  {C.G}[8]{C.END} Exit
  {C.G}[9]{C.END} Baccarat Cross-Bet (2 accounts)
  {C.G}[10]{C.END} PP Speed Baccarat 1 Pyramid (game 402, all-in)
  {C.G}[33]{C.END} PTGaming Baccarat merge (paste → same flow as [10])
  {C.G}[11]{C.END} Auto Pilot Baccarat (paste → deposit 110 +50 → invite +50 → baccarat → tarya 100)
  {C.G}[29]{C.END} Auto Pilot Roulette (paste → deposit 110 +50 → invite +50 → 1st/2nd/3rd 12)
  {C.G}[30]{C.END} Roulette Pyramid (all-in 1st/2nd/3rd 12, max diff 300)
  {C.G}[26]{C.END} LDPlayer Auto Login (paste → clones 1-8 → Android Chrome)
  {C.G}[40]{C.END} Android API Auto Login (pure API, no LDPlayer)
  {C.G}[16]{C.END} Coin Toss Pyramid (4 coins, 2/4/8/16/32)
  {C.G}[17]{C.END} Claim 50 next day (bet 250 yesterday, from 10am)
  {C.G}[18]{C.END} Auto Pilot (paste → deposit 110 +50 → invite +50 → coin toss)

""")

def get_hwid():
    return _machine_hwid()

ALLOWLIST_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/allowhwid"

def check_hwid():
    hwid = get_hwid()
    print(f"{C.C}HWID: {hwid}{C.END}")
    try:
        r = _BOOT_HTTP.pop("allow", None)
        if isinstance(r, Exception):
            print(f"{C.R}Activation check failed: {r}{C.END}")
            return False
        if r is None:
            url = ALLOWLIST_URL + "?t=" + str(int(time.time()))
            r = requests.get(url, timeout=10, headers={"Cache-Control": "no-cache"})
        if r.status_code != 200:
            print(f"{C.R}Allowlist unreachable (HTTP {r.status_code}). Make sure the repo is public and the file exists.{C.END}")
            return False
        allowed = set()
        for line in r.text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            token = line.split("|")[0].split()[0].strip().lower()
            if token:
                allowed.add(token)
        print(f"  Allowlist count: {len(allowed)}")
        if hwid.lower() in allowed:
            print(f"{C.G}Activated.{C.END}")
            return True
        print(f"{C.R}Not activated. Send this HWID to the owner: {hwid}{C.END}")
        print(f"  Received IDs: {sorted(allowed)}")
        return False
    except Exception as e:
        print(f"{C.R}Activation check failed: {e}{C.END}")
        return False

VERSION = "1.0.130"
VERSION_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/version.txt"
UPDATE_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/justine_pogi.py"
EVO_MODULE_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/evo_baccarat.py"
EVO_REQUIRED_MODULE_VERSION = "1.0.23"
FANTAN_MODULE_URL = "https://raw.githubusercontent.com/tektekthird-svg/ptallow/main/kingmidas_fantan.py"
FANTAN_REQUIRED_MODULE_VERSION = "1.0.32"


def ensure_kingmidas_fantan_module():
    module_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kingmidas_fantan.py")
    marker = ('FANTAN_MODULE_VERSION = "%s"' % FANTAN_REQUIRED_MODULE_VERSION).encode()
    if os.path.isfile(module_path):
        try:
            with open(module_path, "rb") as handle:
                if marker in handle.read():
                    return module_path
        except OSError:
            pass
    response = requests.get(FANTAN_MODULE_URL, timeout=60, headers={"Cache-Control": "no-cache"})
    if response.status_code != 200:
        raise RuntimeError("Fan Tan module download failed (HTTP %s)." % response.status_code)
    data = response.content
    if len(data) < 5000 or marker not in data or not data.lstrip().startswith(b"import"):
        raise RuntimeError("Fan Tan module download was invalid or had the wrong version.")
    temporary = module_path + ".new"
    with open(temporary, "wb") as handle:
        handle.write(data)
    os.replace(temporary, module_path)
    print(f"  {C.G}Updated kingmidas_fantan.py to {FANTAN_REQUIRED_MODULE_VERSION}{C.END}")
    return module_path


def ensure_evo_baccarat_module():
    module_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evo_baccarat.py")
    marker = ('EVO_MODULE_VERSION = "%s"' % EVO_REQUIRED_MODULE_VERSION).encode()
    if os.path.isfile(module_path):
        try:
            with open(module_path, "rb") as handle:
                if marker in handle.read():
                    return module_path
        except OSError:
            pass
    response = requests.get(EVO_MODULE_URL, timeout=60, headers={"Cache-Control": "no-cache"})
    if response.status_code != 200:
        raise RuntimeError("EVO module download failed (HTTP %s)." % response.status_code)
    data = response.content
    if len(data) < 5000 or marker not in data or not data.lstrip().startswith((b"import", b"#", b'"""')):
        raise RuntimeError("EVO module download was invalid or had the wrong version.")
    temporary = module_path + ".new"
    with open(temporary, "wb") as handle:
        handle.write(data)
    os.replace(temporary, module_path)
    print(f"  {C.G}Updated evo_baccarat.py to {EVO_REQUIRED_MODULE_VERSION}{C.END}")
    return module_path

def _ver_tuple(s):
    nums = [int(x) for x in re.findall(r"\d+", str(s or ""))][:3]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def check_update():
    print(f"  Checking update... local={VERSION}")
    try:
        r = _BOOT_HTTP.pop("ver", None)
        if isinstance(r, Exception):
            print(f"  Update prefetch failed: {r}; retrying live")
            r = None
        if r is None:
            r = requests.get(
                VERSION_URL + "?t=" + str(int(time.time())), timeout=20,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            )
        if r.status_code != 200:
            print(f"  Version check failed HTTP {r.status_code}")
            return
        remote = r.text.strip()
        print(f"  Remote version: {remote}")
        if not remote or _ver_tuple(remote) <= _ver_tuple(VERSION):
            print(f"  Up to date.")
            return
        print(f"{C.Y}Update available: {VERSION} -> {remote}{C.END}")
        ans = input(f"{C.C}Update now? (y/n): {C.END}").strip().lower()
        if ans not in ("y", "yes"):
            return
        print(f"  Downloading...")
        headers = {
            "User-Agent": "Mozilla/5.0", "Accept": "application/octet-stream",
            "Cache-Control": "no-cache", "Pragma": "no-cache",
        }
        ur = requests.get(UPDATE_URL + "?t=" + str(int(time.time())), timeout=120, headers=headers, allow_redirects=True)
        if ur.status_code != 200:
            print(f"{C.R}Download failed ({ur.status_code}){C.END}")
            return
        data = ur.content
        is_exe = getattr(sys, "frozen", False)
        if is_exe:
            if len(data) < 100000 or not data.startswith(b"MZ"):
                print(f"{C.R}Downloaded file is not a valid EXE ({len(data)} bytes). Check UPDATE_URL.{C.END}")
                return
            old = sys.executable
            new = old + ".new"
            with open(new, "wb") as f:
                f.write(data)
            bat = old + ".update.bat"
            with open(bat, "w") as f:
                f.write('@echo off\n')
                f.write('timeout /t 2 /nobreak >nul\n')
                f.write(f'del /f /q "{old}"\n')
                f.write(f'ren "{new}" "{os.path.basename(old)}"\n')
                f.write(f'start "" "{old}"\n')
                f.write('del "%~f0"\n')
            print(f"{C.G}Update ready. Restarting...{C.END}")
            os.startfile(bat)
            raise SystemExit
        head = data.lstrip()[:40]
        if data.startswith(b"MZ") or len(data) < 20000 or not (head.startswith(b"import") or head.startswith(b"#") or head.startswith(b"\"\"\"") or head.startswith(b"'''")):
            print(f"{C.R}Downloaded file is not a Python script ({len(data)} bytes).{C.END}")
            return
        target = os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0].endswith(".py") else "testscript.py")
        new = target + ".new"
        with open(new, "wb") as f:
            f.write(data)
        bak = target + ".bak"
        try:
            if os.path.exists(bak):
                os.remove(bak)
            os.replace(target, bak)
            os.replace(new, target)
        except Exception:
            print(f"{C.G}Downloaded {new}. Replace your script and restart.{C.END}")
            input("Press Enter to exit...")
            raise SystemExit
        print(f"{C.G}Updated {os.path.basename(target)}. Restart the script.{C.END}")
        input("Press Enter to exit...")
        raise SystemExit
    except SystemExit:
        raise
    except Exception as e:
        print(f"  Update check skipped: {e}")

def ensure_files():
    files = [
        ACCOUNTS_FILE,
        DEPOT_FILE,
        TOKENS_FILE,
        RETOKEN_FILE,
        INVITE_FILE,
        INVITE_LEFT_FILE,
        MERGE_LOG,
        MERGE_LEFT_FILE,
        HAS_BALANCE_FILE,
        PROXIES_FILE,
        WINNER_FILE,
        LOG_FILE,
        REFRESH_LOGOUT_FILE,
        REFRESH_FAIL_FILE,
        AMPAO_LOGOUT_FILE,
        WORKER_LOG_FILE,
    ]
    for f in files:
        if not os.path.exists(f):
            open(f, "a", encoding="utf-8").close()
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
    os.makedirs(QR_FOLDER, exist_ok=True)
    os.makedirs(SESSIONS_DIR, exist_ok=True)

def enable_ansi():
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass

def set_console_title(title="JUSTINE POGI"):
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW(title)
        except Exception:
            pass

def _start_boot_prefetch():
    def grab_ver():
        try:
            _BOOT_HTTP["ver"] = requests.get(
                VERSION_URL + "?t=" + str(int(time.time())), timeout=12,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            )
        except Exception as e:
            _BOOT_HTTP["ver"] = e

    def grab_allow():
        try:
            url = ALLOWLIST_URL + "?t=" + str(int(time.time()))
            _BOOT_HTTP["allow"] = requests.get(url, timeout=5, headers={"Cache-Control": "no-cache"})
        except Exception as e:
            _BOOT_HTTP["allow"] = e

    def grab_workers():
        try:
            fetch_workers_cfg()
        except Exception:
            pass

    def grab_farm():
        try:
            farm_available()
        except Exception:
            pass

    threads = []
    for fn in (grab_ver, grab_allow, grab_workers, grab_farm):
        t = threading.Thread(target=fn, daemon=True, name=fn.__name__)
        t.start()
        threads.append(t)
    return threads

def main():
    enable_ansi()
    set_console_title("JUSTINE POGI")
    ensure_files()
    boot_threads = _start_boot_prefetch()
    try:
        get_hwid()
    except Exception:
        pass
    boot_deadline = time.monotonic() + 6
    for t in boot_threads:
        if t.name in ("grab_ver", "grab_allow"):
            t.join(max(0, boot_deadline - time.monotonic()))
    check_update()
    if not check_hwid():
        input("Press Enter to exit...")
        return
    threading.Thread(
        target=auto_detect_cypherlink_agent, daemon=True, name="cypherlink-autodetect"
    ).start()
    auto_start_emmz_vps_agent()
    def show_worker_boot():
        try:
            worker_boot_banner()
        except Exception:
            pass
    threading.Thread(target=show_worker_boot, daemon=True, name="worker-boot").start()
    cfg = load_config()
    _announce_pt_proxy()
    if farm_available():
        print("  Captcha: VPS farm %s + CapSolver fallback" % (farm_stack_line() or "stacking"))
    else:
        print("  Captcha: farm down %s; CapSolver fallback" % farm_base_url())
    while True:
        try:
            print_menu()
            c = input(f"{C.Y}Select: {C.END}").strip()
            if c.lower() in ("perf", "profile"):
                print_perf_stats()
                continue
            if c.lower() in ("ld", "ldplayer"):
                c = "26"
            if c.lower() in ("native", "apilogin", "androidapi"):
                c = "40"
            if c.lower() in ("proxy", "px", "captcha", "cf", "solver"):
                c = "28"
            if c.lower() in ("dep10", "d10", "deposit10"):
                c = "38"
            if c.lower() in ("redepo", "redeposit", "redposit"):
                c = "39"
            if c == "0":
                run_kinglaro_register(cfg)
            elif c == "1":
                run_register_mode(cfg)
            elif c == "2":
                run_cypherlink_register(cfg)
            elif c == "3":
                run_deposit_mode(cfg)
            elif c == "4":
                check_and_claim_all(cfg)
            elif c == "5":
                mutual_invite(cfg)
            elif c == "6":
                run_relogin(cfg)
            elif c == "7":
                print(cfg)
                amt = input(f"{C.C}Deposit amount [{cfg['deposit_amount']}]: {C.END}").strip()
                if amt:
                    cfg["deposit_amount"] = int(amt)
                farm = input(f"{C.C}Farm URL [{cfg.get('farm_url', 'http://127.0.0.1:7714')}]: {C.END}").strip()
                if farm:
                    cfg["farm_url"] = farm.rstrip("/")
                    with _farm_lock:
                        _farm_base_cache[0] = ""
                        _farm_ok[0] = None
                src = input(f"{C.C}CF source solverify/capsolver/farm [{cfg.get('cf_source', 'solverify')}]: {C.END}").strip().lower()
                if src in ("solverify", "sv", "playtime", "pt"):
                    cfg["cf_source"] = "solverify"
                elif src in ("farm", "farmer", "solver", "local"):
                    cfg["cf_source"] = "farm"
                elif src in ("capsolver", "cap"):
                    cfg["cf_source"] = "capsolver"
                save_config(cfg)
            elif c == "8":
                print(f"{C.G}Bye.{C.END}")
                break
            elif c == "9":
                run_baccarat_crossbet(cfg)
            elif c == "10":
                run_baccarat_merge(cfg, game_engine="pp_speed")
            elif c == "33":
                run_pt_baccarat_paste(cfg)
            elif c == "11":
                run_auto_pilot(cfg, pyramid="baccarat")
            elif c == "29":
                run_auto_pilot(cfg, pyramid="roulette")
            elif c == "30":
                run_roulette_merge(cfg)
            elif c == "16":
                run_coin_toss(cfg)
            elif c == "17":
                run_claim_next_day(cfg)
            elif c == "18":
                run_auto_pilot(cfg)
            elif c == "26":
                run_ldplayer_login(cfg)
            elif c == "40":
                run_native_login(cfg)
            elif c == "28":
                cfg = run_set_proxy_captcha(cfg)
            elif c == "38":
                run_deposit10_mode(cfg)
            elif c == "39":
                run_redeposit_mode(cfg)
            else:
                print(f"{C.R}Invalid{C.END}")
        except KeyboardInterrupt:
            print(f"\n{C.Y}Returning to menu...{C.END}")
            continue
    if _PERF_ENABLED:
        print_perf_stats()

if __name__ == "__main__":
    main()
