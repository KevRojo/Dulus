"""Require a Dulus account before starting the public client."""

from __future__ import annotations

import os
import re
import sys
from typing import Callable, NoReturn, TextIO

from common import clr


def _attached_to_msys_pty(stream: TextIO) -> bool:
    """Is this stream a mintty terminal (Git Bash, MSYS2, Cygwin)?

    mintty hands Windows programs a named pipe instead of a console, so
    isatty() says nobody is there even with a person typing. The pipe's name
    gives the terminal away, and ordinary pipes (`| tail`, a subprocess
    capture) never carry it. MSYSTEM can't be trusted for this: every child
    of such a shell inherits it, scripts and scheduled jobs included.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        import msvcrt
        from ctypes import wintypes

        class _FileNameInfo(ctypes.Structure):
            _fields_ = [("FileNameLength", wintypes.DWORD), ("FileName", wintypes.WCHAR * 260)]

        info = _FileNameInfo()
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(stream.fileno()))
        file_name_info = 2  # FILE_INFO_BY_HANDLE_CLASS.FileNameInfo
        if not ctypes.windll.kernel32.GetFileInformationByHandleEx(
                handle, file_name_info, ctypes.byref(info), ctypes.sizeof(info)):
            return False
        name = info.FileName[: info.FileNameLength // 2]
    except Exception:
        return False
    return re.match(r"\\(cygwin|msys)-[0-9a-fA-F]+-pty\d+-(from|to)-master", name) is not None


def _login_gate_stream() -> TextIO | None:
    """The terminal a person is watching, where a sign-in link has to go — or None.

    stdout when that's the terminal, else stderr: `dulus -p … > out.txt` still
    has someone looking at stderr. CI never counts.
    """
    if os.environ.get("CI"):
        return None
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        try:
            if stream.isatty() or _attached_to_msys_pty(stream):
                return stream
        except Exception:
            pass
    return None


def require_login(*, allow_prompt: bool = True, renew: bool = True,
                  report_error: Callable[[str], None] | None = None) -> None:
    """Continue with a current Dulus session, an account key, or a completed sign-in.

    Only interactive launches renew a session. Workers and scripts share the
    token store and must avoid rotating the same refresh token concurrently.
    Protocol callers supply their own error reporter to keep stdout machine-readable.
    """
    def stop(message: str) -> NoReturn:
        if report_error is not None:
            report_error(message)
        else:
            print(f"[dulus] {message}", file=sys.stderr)
        raise SystemExit(2)

    screen = _login_gate_stream() if allow_prompt else None
    try:
        import dulus_account
        status = dulus_account.session_status(renew=screen is not None and renew)
    except Exception as exc:
        stop(f"Couldn't check your Dulus sign-in ({type(exc).__name__}). "
             'Run `dulus -c "login dulus"` in a terminal and try again.')

    if status == "active":
        return
    if status == "offline":
        stop("Couldn't reach Dulus to renew your sign-in. Check your connection or HTTPS_PROXY "
             "and try again, or set DULUS_API_KEY to a Dulus account key.")
    if status == "invalid_key":
        stop("DULUS_API_KEY is set but isn't a Dulus key (those start with dulus_sk_). "
             "Replace it with one minted by `/login dulus key`, or unset it to sign in.")
    if screen is None:
        stop('Dulus needs a free Dulus account. Sign in with `dulus -c "login dulus"` in a '
             "terminal. For CI, scripts and servers, set DULUS_API_KEY to a dulus_sk_* key "
             "minted with `/login dulus key`.")

    # Flush the link and QR to the terminal being watched, including under
    # Git Bash and when stdout is redirected to a file.
    def say(message: str, color: str = "cyan") -> None:
        print(clr(message, color), file=screen, flush=True)

    say("\n  Sign in or create a free Dulus account to continue.\n")
    try:
        outcome, token = dulus_account.sign_in(notify=say, out=screen)
    except KeyboardInterrupt:
        outcome, token = "refused", None
    except Exception as exc:
        say(f"[dulus] Sign-in failed ({type(exc).__name__}: {exc}).", "yellow")
        outcome, token = "refused", None
    if outcome != "ok" or not token:
        say("[dulus] Sign-in didn't finish. Run `dulus` again to retry.", "yellow")
        raise SystemExit(1)
    say("Signed in — welcome aboard. 🦅", "green")
