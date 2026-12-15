"""Configuration management for Dulus (multi-provider)."""
import os
import sys
import tempfile
import time
from decimal import Decimal, InvalidOperation
from typing import Any
import json
from pathlib import Path


def _dir_is_writable(path: Path) -> bool:
    """True if `path` can be created and written to by the current process.

    Creates the directory (parents included) if missing, then verifies write
    access with a throwaway probe file. Any OSError — most importantly
    PermissionError / WinError 5 — means "not usable", never a crash.
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
        # A unique probe: with one fixed name, two Dulus processes starting
        # together deleted each other's probe, and the loser silently moved
        # to the fallback dir (empty config, no keys, the wizard again).
        fd, probe = tempfile.mkstemp(dir=path, prefix=".dulus_write_test.")
        os.close(fd)
        os.unlink(probe)
        return True
    except OSError:
        return False


# Windows refuses to replace a file someone else has open (WinError 5/32):
# antivirus scanning the fresh temp file, OneDrive or the search indexer
# syncing config.json, another Dulus reading it. Those holds pass; the old
# half-second budget didn't always outlast them. A PermissionError from
# rename() on POSIX is a real permission problem, so it fails at once there.
_REPLACE_RETRY_DELAYS: tuple[float, ...] = (
    (0.05, 0.1, 0.2, 0.4, 0.8, 1.0) if os.name == "nt" else ())


def atomic_write_text(path: Path, text: str) -> None:
    """Replace `path` with `text` in one step: a crash mid-write (Ctrl+C, full
    disk, killed process) can no longer leave a truncated file behind.

    The temp file is unique, so concurrent writers — the REPL, the webchat
    daemon, Telegram threads — don't race on a shared ``.tmp`` name.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        for delay in (*_REPLACE_RETRY_DELAYS, None):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if delay is None:
                    raise
                time.sleep(delay)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_session_history(path: Path) -> "dict | None":
    """Read history.json for an update. Never returns something that would
    overwrite sessions it failed to read.

    Returns the history dict, a fresh one when the file is missing or was
    unreadable and has been set aside for recovery, or None when it could not
    be read nor set aside (skip the update this time). Resetting it on any
    parse error used to throw away every saved session after one bad write.
    """
    fresh = {"total_turns": 0, "sessions": []}
    if not path.exists():
        return fresh
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        hist = json.loads(raw)
        if isinstance(hist, dict) and isinstance(hist.get("sessions"), list):
            return hist
    except ValueError:
        pass
    aside = path.with_name(f"{path.stem}.corrupt-{int(time.time())}{path.suffix}")
    try:
        path.replace(aside)
    except OSError:
        return None
    print(f"[dulus] WARNING: {path.name} was unreadable - kept it as {aside.name}",
          file=sys.stderr)
    return fresh


def _resolve_config_dir() -> Path:
    """Pick the first writable config directory, resolved once at import.

    On OEM / multi-user / service-account Windows boxes, Path.home() often
    points at a profile (e.g. C:\\Users\\Administrator) the running process has
    no write access to, so `~/.dulus` .mkdir() raised WinError 5 and crashed the
    app on startup. We now try a chain of candidates and use the first that is
    actually writable, so the app degrades gracefully instead of dying.

    Order:
      1. $DULUS_CONFIG_DIR    — explicit operator override, always wins
      2. ~/.dulus             — the normal, historical location
      3. %LOCALAPPDATA%\\dulus (Win) / $XDG_DATA_HOME|~/.local/share/dulus
      4. <tempdir>/dulus      — last resort so the app still runs this session
    """
    candidates: list[Path] = []

    override = os.environ.get("DULUS_CONFIG_DIR", "").strip()
    if override:
        candidates.append(Path(override).expanduser())

    try:
        candidates.append(Path.home() / ".dulus")
    except (RuntimeError, OSError):
        # Path.home() can itself raise if no home is resolvable.
        pass

    if sys.platform.startswith("win"):
        local = os.environ.get("LOCALAPPDATA", "").strip()
        if local:
            candidates.append(Path(local) / "dulus")
    else:
        xdg = os.environ.get("XDG_DATA_HOME", "").strip()
        candidates.append(Path(xdg) / "dulus" if xdg
                          else Path.home() / ".local" / "share" / "dulus")

    candidates.append(Path(tempfile.gettempdir()) / "dulus")

    for cand in candidates:
        if _dir_is_writable(cand):
            return cand

    # Nothing was writable (extremely unlikely). Return the historical default;
    # downstream mkdir(exist_ok=True) is now wrapped and will report cleanly.
    return Path(tempfile.gettempdir()) / "dulus"


CONFIG_DIR        = _resolve_config_dir()
CONFIG_FILE       = CONFIG_DIR  / "config.json"
HISTORY_FILE      = CONFIG_DIR  / "input_history.txt"
SESSIONS_DIR      = CONFIG_DIR  / "sessions"
DAILY_DIR         = SESSIONS_DIR / "daily"       # daily/YYYY-MM-DD/session_*.json
SESSION_HIST_FILE = SESSIONS_DIR / "history.json" # master: all sessions ever
OUTPUT_DIR        = CONFIG_DIR  / "output"         # WebFetch compressed cache

# kept for backward-compat (/resume still reads from here)
MR_SESSION_DIR = SESSIONS_DIR / "mr_sessions"

DEFAULTS = {
    "model":            "dulus/dulus-b-27b",
    # max_tokens is the max OUTPUT (completion) tokens per turn — NOT the context
    # window. Providers cap it down to their own output limit. To size the context
    # window (how much the model can READ), use context_limit below.
    "max_tokens":       1000000,
    # litellm_tokens caps the completion tokens sent to LiteLLM-based providers.
    # Use this to decouple the global max_tokens from the LiteLLM path.
    "litellm_tokens":   128000,
    # context_limit is the context window (num_ctx) for LOCAL models (Ollama /
    # LM Studio). Decoupled from max_tokens so output length and context size are
    # independent knobs. 0 = auto (use the provider/model default); set a number
    # to force it, e.g. 262144 for a long-context local model.
    "context_limit":    128000,
    "permission_mode":  "auto",   # auto | accept-all | manual
    "verbose":          True,
    "thinking":         3,
    "git_status":       True,
    # 0 = auto: scale budget with /thinking level (low=2048, med=6000,
    # high=16000, on=8192). A non-zero value here overrides ALL levels —
    # the old default of 50000 silently let every thinking turn burn up
    # to 50K output tokens regardless of level.
    "thinking_budget":  32000,
    # Anthropic prompt-cache TTL. "1h" = cache survives think-pauses between
    # turns (the default 5-min ephemeral cache dies if you pause >5 min,
    # forcing a full prefix re-write at 1.25x price every time). 1h costs 2x
    # once on write, then ~0.1x on every hit — massively cheaper for
    # interactive sessions.
    "cache_ttl":        "1h",
    # When True, Dulus boots inside the last-used workspace (~/.dulus/workspaces/...).
    # When False, it keeps the shell's original cwd as the working directory.
    "workspace_auto_enter": True,
    "custom_base_url":  "",       # for "custom" provider
    "max_tool_output":  2500,
    "max_agent_depth":  3,
    "max_concurrent_agents": 3,
    "session_limit_daily":   10,    # max sessions kept per day in daily/
    "session_limit_history": 200,  # max sessions kept in history.json
    "license_key":          "",    # Dulus license key (PRO/ENTERPRISE)
    # Shell configuration (Windows only)
    # Valid types: "auto" (detects gitbash/wsl), "gitbash", "wsl", "powershell", "cmd", "custom"
    # For "custom", you MUST provide the full path to the shell executable
    "shell": {
        "type": "auto",           # auto | gitbash | wsl | powershell | cmd | custom
        "path": ""                # e.g.: "C:\\Program Files\\Git\\bin\\bash.exe"
    },
    # DeepSeek-specific overrides (for models that struggle with tools)
    "deep_override": False,  # Use simplified system prompt for DeepSeek
    "deep_tools":    False,  # Enable auto JSON wrapping for DeepSeek tool calls
    # Bocha AI Search (博查) — optional native Chinese search backend (opt-in)
    "bocha_search_key": "",
    "bocha_search_enabled": False,
    # Brave Search API Key
    "brave_search_key": "",
    "brave_search_enabled": False,
    "tts_enabled":          False,
    "stt_provider":         "auto",   # auto | deepgram | faster-whisper | openai-whisper | riva | openai-api
    "stt_force_local":      True,     # auto mode: local STT first; skip cloud unless user picks one
    "tts_provider":         "auto",   # auto | azure | openai | gtts | pyttsx3 | riva | edge | elevenlabs
    "azure_speech_key":     "",
    "azure_speech_region":  "",
    "azure_tts_voice":      "",       # e.g. es-ES-AlvaroNeural, es-MX-JorgeNeural
    "elevenlabs_api_key":   "",
    "elevenlabs_voice_id":  "gOupLcAkjEnguROwi4oS",   # Infinity voice (Darian)
    "elevenlabs_model_id":  "eleven_multilingual_v2",
    # OpenAI TTS. Empty means the built-in default, so a future model swap in
    # voice/tts.py is not frozen into saved configs. Env OPENAI_TTS_MODEL /
    # OPENAI_TTS_VOICE take priority.
    "openai_tts_model":     "",       # "" = gpt-realtime-2.1-mini (Realtime API)
    "openai_tts_voice":     "",       # "" = alloy; also ash ballad coral echo sage shimmer verse marin cedar
    # WebFetch/WebSearch settings
    "webfetch_compress": False,   # Enable Ollama compression for WebFetch
    "webfetch_translate": False,  # Translate to Spanish when compressing
    "search_region":     "do-es", # Default search region (e.g. 'do-es', 'us-en', 'mx-es')
    # Per-provider API keys (optional; env vars take priority)
    # "anthropic_api_key": "sk-ant-..."
    # "openai_api_key":    "sk-..."
    # "gemini_api_key":    "..."
    # "kimi_api_key":      "..."
    # "qwen_api_key":      "..."
    # "zhipu_api_key":     "..."
    # "deepseek_api_key":  "..."
    # RTK (Rust Token Killer) — transparently rewrites covered shell commands
    # via the rtk binary for token-optimized output. Soft-fallback if rtk is
    # missing. Linux/Mac users: bash rtk/install.sh to fetch the binary.
    "rtk_enabled": True,
    # Workspace Isolate — when ON, Write/Edit/NotebookEdit/Bash cannot modify
    # files outside the locked workspace root (frozen into isolate_root on
    # toggle-ON). Expand with /add-dir. OFF by default.
    "isolate": False,
    "isolate_root": "",
}


# ── Simple secret encryption (XOR + base64) — no external deps ────────────
_SECRET_KEY = os.environ.get("DULUS_SECRET", "falcon-default-key")

def _encrypt(value: str) -> str:
    """Encrypt a string with XOR + base64."""
    if not value or value.startswith("enc:"):
        return value
    key = _SECRET_KEY.encode("utf-8")
    data = value.encode("utf-8")
    enc = bytes(data[i] ^ key[i % len(key)] for i in range(len(data)))
    return "enc:" + __import__("base64").b64encode(enc).decode("ascii")


def _decrypt(value: str) -> str:
    """Decrypt a string encrypted with _encrypt."""
    if not value or not value.startswith("enc:"):
        return value
    try:
        key = _SECRET_KEY.encode("utf-8")
        enc = __import__("base64").b64decode(value[4:])
        data = bytes(enc[i] ^ key[i % len(key)] for i in range(len(enc)))
        return data.decode("utf-8")
    except Exception:
        return value


# ── Public secret helpers ─────────────────────────────────────────────────
# Any code that reads ~/.dulus/config.json directly (plugins, one-off scripts,
# MCP servers) gets the raw "enc:..." ciphertext and fails when it tries to use
# it as a real key. These helpers let callers decrypt safely without touching
# the underscore-prefixed internals or even knowing that encryption exists.

def decrypt_value(value: str) -> str:
    """Return the plaintext of a possibly-encrypted config value.

    Safe on any string: if it isn't encrypted (no 'enc:' prefix) it's returned
    unchanged. Use this whenever you read a secret straight out of the raw
    config file instead of via load_config().

        raw = json.load(open(config_path))
        token = decrypt_value(raw["some_api_key"])
    """
    if not isinstance(value, str):
        return value
    return _decrypt(value)


def is_encrypted(value: str) -> bool:
    """True if the value is an encrypted secret produced by this module."""
    return isinstance(value, str) and value.startswith("enc:")


def get_secret(key: str, cfg: dict | None = None, default: str = "") -> Any:
    """Fetch a secret from config by (possibly dotted) key, decrypted.

    Looks the key up in `cfg` (or a fresh load_config() if omitted). Supports
    nested access with dots, e.g. get_secret("make_mcp.api_token").

        token  = get_secret("make_mcp.api_token")
        openai = get_secret("openai_api_key")
    """
    if cfg is None:
        cfg = load_config()
    node = cfg
    for part in key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return default
    if isinstance(node, str):
        return _decrypt(node) if node.startswith("enc:") else node
    return default if node is None else node


def _secure_keys(cfg: dict) -> dict:
    """Encrypt all *_api_key values before saving."""
    for k, v in list(cfg.items()):
        if k.endswith("_api_key") and v and isinstance(v, str):
            cfg[k] = _encrypt(v)
    return cfg


def _unsecure_keys(cfg: dict) -> dict:
    """Decrypt all *_api_key values after loading."""
    for k, v in list(cfg.items()):
        if k.endswith("_api_key") and v and isinstance(v, str):
            cfg[k] = _decrypt(v)
    return cfg


def _ensure_config_dirs() -> None:
    """Create the config dirs, never raising if the FS denies us.

    CONFIG_DIR was already probed for writability at import, so this normally
    just re-creates dirs that exist. Kept defensive (parents + swallow OSError)
    so a mid-run permission change or a read-only mount can't crash startup —
    the original WinError 5 came from exactly this call being unguarded.
    """
    for d in (CONFIG_DIR, SESSIONS_DIR, OUTPUT_DIR):
        try:
            d.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            print(f"[dulus] WARNING: could not create {d}: {e}", file=sys.stderr)


# Token counts are written the way people say them: 8k, 128k, 1.5m.
_NUMBER_SUFFIXES = {"k": 1_000, "m": 1_000_000}


def as_whole_number(value) -> int:
    """`value` as an int: "8000", 8000.0, "-1", or with a k/m suffix ("8k" is
    8000, "1.5m" is 1500000 — decimal, not 1024s). ValueError for anything else
    ("lots", "8kb", "1.2345k")."""
    if isinstance(value, bool):
        raise ValueError(f"{value!r} is not a number")
    if isinstance(value, int):
        return value
    text = str(value).strip().lower()
    scale = _NUMBER_SUFFIXES.get(text[-1:], 1)
    if scale != 1:
        text = text[:-1]
    # Decimal, not float: float("0.1") * 1000 is 100.00000000000001.
    try:
        num = Decimal(text) * scale
    except InvalidOperation:
        raise ValueError(f"{value!r} is not a number") from None
    if not num.is_finite() or num != num.to_integral_value():
        raise ValueError(f"{value!r} is not a whole number")
    return int(num)


def _coerce_numeric_settings(cfg: dict) -> None:
    """Numeric settings feed arithmetic in every provider call, so a stored
    "max_tokens": "8k" failed every single message, on every launch. Fix the
    shape here, or fall back to the default with a warning."""
    for key, default in DEFAULTS.items():
        if not isinstance(default, int) or isinstance(default, bool):
            continue
        val = cfg.get(key)
        if val is None or isinstance(val, (bool, int)):
            continue
        try:
            cfg[key] = as_whole_number(val)
        except (TypeError, ValueError):
            print(f"[dulus] WARNING: config {key}={val!r} is not a whole number - using {default}")
            cfg[key] = default


def load_config() -> dict:
    _ensure_config_dirs()
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception:
            # Config is corrupt (truncated write, crash mid-save, etc).
            # NEVER silently reset the user's config: try the .bak backup
            # first, and if that also fails, preserve the corrupt file for
            # manual recovery instead of letting the next save_config()
            # clobber it with bare defaults.
            recovered = False
            backup = CONFIG_FILE.with_suffix(".json.bak")
            backup_text = ""
            if backup.exists():
                try:
                    backup_text = backup.read_text(encoding="utf-8")
                    cfg.update(json.loads(backup_text))
                    recovered = True
                    print(f"[dulus] WARNING: config.json was corrupt - recovered from {backup.name}")
                except Exception:
                    pass
            try:
                quarantine = CONFIG_FILE.with_name(
                    f"config.corrupt-{int(time.time())}.json")
                CONFIG_FILE.replace(quarantine)
                print(f"[dulus] Corrupt config preserved at: {quarantine}")
            except Exception:
                pass
            if recovered:
                # Put the recovered config back on disk. Leaving config.json
                # missing made the next launch a "first run": the wizard saved
                # bare defaults, and the next save copied those over .bak too.
                try:
                    atomic_write_text(CONFIG_FILE, backup_text)
                except OSError:
                    pass
            if not recovered:
                print("[dulus] WARNING: config.json was corrupt and no backup was found - "
                      "starting with defaults. Your old config was preserved (see above).")
    _coerce_numeric_settings(cfg)
    # Decrypt secured keys
    cfg = _unsecure_keys(cfg)
    # Backward-compat: legacy single api_key → anthropic_api_key
    if cfg.get("api_key") and not cfg.get("anthropic_api_key"):
        cfg["anthropic_api_key"] = cfg.pop("api_key")
    # Also accept ANTHROPIC_API_KEY env for backward-compat
    if not cfg.get("anthropic_api_key"):
        cfg["anthropic_api_key"] = os.environ.get("ANTHROPIC_API_KEY", "")
    # Bridge config-stored provider keys → env vars so submodules that read
    # from os.environ (e.g. voice/stt.py for NVIDIA Riva) work without
    # duplicating the key. Only sets vars that aren't already in env.
    _ENV_BRIDGE = {
        "nvidia-web_api_key": "NVIDIA_API_KEY",
        "openai_api_key":     "OPENAI_API_KEY",
        "deepseek_api_key":   "DEEPSEEK_API_KEY",
        "kimi_api_key":       "MOONSHOT_API_KEY",
        "kimi_code_api_key":  "KIMI_CODE_API_KEY",
        "azure_speech_key":   "AZURE_SPEECH_KEY",
        "composio_api_key":   "COMPOSIO_API_KEY",
    }
    for cfg_key, env_var in _ENV_BRIDGE.items():
        val = cfg.get(cfg_key)
        if val and not os.environ.get(env_var):
            # Sanitize: embedded null bytes break os.environ on Windows.
            clean_val = str(val).replace("\x00", "")
            if clean_val:
                os.environ[env_var] = clean_val
    return cfg


def save_config(cfg: dict):
    _ensure_config_dirs()
    # Build a complete config from defaults + whatever is already on disk, THEN
    # apply the runtime changes on top. This prevents catastrophic resets: if a
    # caller passes a thin `cfg` (e.g. only {"lang", "user_name"} at early
    # startup or from a command that rebuilt a minimal dict), we must NOT drop
    # every other key the user had. Previously we wrote `cfg` verbatim, so a
    # thin dict wiped the entire config down to those few keys — exactly the
    # "config shrank to lang+user_name" bug. Mirror the private repo's logic.
    data = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            existing = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                data.update(existing)
        except Exception:
            # Corrupt on-disk config: fall back to the last-known-good backup so
            # we still don't lose the user's keys on this save.
            try:
                backup = CONFIG_FILE.with_suffix(".json.bak")
                if backup.exists():
                    bdata = json.loads(backup.read_text(encoding="utf-8"))
                    if isinstance(bdata, dict):
                        data.update(bdata)
            except Exception:
                pass
    # Strip internal runtime keys (e.g. _run_query_callback), then apply the
    # caller's runtime changes on top of the merged base.
    runtime = {k: v for k, v in cfg.items() if not k.startswith("_")}
    data.update(runtime)
    # Encrypt API keys before saving
    data = _secure_keys(dict(data))
    payload = json.dumps(data, indent=2)
    # Keep a rolling backup of the last-known-good config so load_config()
    # can auto-recover if the main file ever goes bad.
    if CONFIG_FILE.exists():
        try:
            current = CONFIG_FILE.read_text(encoding="utf-8")
            # Only back up if current file is valid JSON (don't overwrite a
            # good backup with a corrupt file).
            json.loads(current)
            atomic_write_text(CONFIG_FILE.with_suffix(".json.bak"), current)
        except Exception:
            pass
    # Atomic write: a crash mid-write can no longer truncate config.json, and
    # the unique temp name keeps concurrent saves (REPL + Telegram/webchat
    # threads, a daemon process) from failing on each other's rename.
    try:
        atomic_write_text(CONFIG_FILE, payload)
    except OSError as e:
        # Still held open after the retries (antivirus, OneDrive, an editor),
        # read-only, or a full disk. Raising took down whichever command was
        # saving — /config, the wizard, a toggle — over a file the user never
        # sees; the setting still applies in memory, so say so and carry on.
        print(f"[dulus] WARNING: could not save {CONFIG_FILE} ({e.strerror or e}) - "
              "the change lasts until Dulus exits. If another program has the file "
              "open, close it and set it again.", file=sys.stderr)


def current_provider(cfg: dict) -> str:
    from providers import detect_provider
    return detect_provider(cfg.get("model", "claude-opus-4-6"))


def has_api_key(cfg: dict) -> bool:
    """Check whether the active provider has an API key configured."""
    from providers import get_api_key
    pname = current_provider(cfg)
    key = get_api_key(pname, cfg)
    return bool(key)


def calc_cost(model: str, in_tokens: int, out_tokens: int) -> float:
    from providers import calc_cost as _cc
    return _cc(model, in_tokens, out_tokens)
