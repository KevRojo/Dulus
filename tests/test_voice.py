"""Tests for the voice/ package (no hardware required).

All tests run without a microphone or STT library installed.
They cover the pure-Python helpers: WAV wrapping, keyterm extraction,
availability checks, and the REPL integration sentinel.
"""
from __future__ import annotations

import base64
import json
import struct
import sys
import threading
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ── Helpers ───────────────────────────────────────────────────────────────

def _make_pcm(n_samples: int = 1600) -> bytes:
    """Return silent int16 PCM (all zeros)."""
    return b"\x00\x00" * n_samples


# ── voice.keyterms ────────────────────────────────────────────────────────

class TestSplitIdentifier:
    def test_camel_case(self):
        from voice.keyterms import split_identifier
        assert split_identifier("dulusCode") == ["dulus", "Code"]

    def test_kebab_case(self):
        from voice.keyterms import split_identifier
        result = split_identifier("my-webhook-handler")
        assert "webhook" in result
        assert "handler" in result

    def test_snake_case(self):
        from voice.keyterms import split_identifier
        result = split_identifier("my_project_root")
        assert "project" in result
        assert "root" in result

    def test_short_fragments_dropped(self):
        from voice.keyterms import split_identifier
        result = split_identifier("a-bb-ccc")
        # "a" and "bb" are ≤2 chars and should be dropped
        assert "a" not in result
        assert "bb" not in result
        assert "ccc" in result

    def test_path_like(self):
        from voice.keyterms import split_identifier
        result = split_identifier("src/services/voice.ts")
        assert "services" in result
        assert "voice" in result


class TestGetVoiceKeyterms:
    def test_returns_list(self):
        from voice.keyterms import get_voice_keyterms
        terms = get_voice_keyterms()
        assert isinstance(terms, list)

    def test_global_terms_present(self):
        from voice.keyterms import get_voice_keyterms, GLOBAL_KEYTERMS
        terms = get_voice_keyterms()
        # At least half of global terms should appear
        overlap = sum(1 for t in GLOBAL_KEYTERMS if t in terms)
        assert overlap >= len(GLOBAL_KEYTERMS) // 2

    def test_max_length(self):
        from voice.keyterms import get_voice_keyterms, MAX_KEYTERMS
        terms = get_voice_keyterms()
        assert len(terms) <= MAX_KEYTERMS

    def test_deduplication(self):
        from voice.keyterms import get_voice_keyterms
        terms = get_voice_keyterms()
        assert len(terms) == len(set(terms)), "Duplicate keyterms found"

    def test_recent_files_passed(self):
        from voice.keyterms import get_voice_keyterms
        terms = get_voice_keyterms(recent_files=["src/authentication_handler.py"])
        assert "authentication" in terms or "handler" in terms


# ── voice.stt ─────────────────────────────────────────────────────────────

class TestPcmToWav:
    def test_riff_header(self):
        from voice.stt import _pcm_to_wav
        wav = _pcm_to_wav(_make_pcm(1600))
        assert wav[:4] == b"RIFF"
        assert wav[8:12] == b"WAVE"
        assert wav[12:16] == b"fmt "

    def test_data_chunk(self):
        from voice.stt import _pcm_to_wav
        pcm = _make_pcm(1600)
        wav = _pcm_to_wav(pcm)
        # data chunk starts at byte 36
        assert wav[36:40] == b"data"
        data_size = struct.unpack_from("<I", wav, 40)[0]
        assert data_size == len(pcm)

    def test_roundtrip_length(self):
        from voice.stt import _pcm_to_wav
        pcm = _make_pcm(800)
        wav = _pcm_to_wav(pcm)
        # WAV = 44-byte header + pcm data
        assert len(wav) == 44 + len(pcm)


class TestKeytermsToPrompt:
    def test_empty(self):
        from voice.stt import _keyterms_to_prompt
        assert _keyterms_to_prompt([]) == ""

    def test_contains_terms(self):
        from voice.stt import _keyterms_to_prompt
        p = _keyterms_to_prompt(["grep", "TypeScript", "MCP"])
        assert "grep" in p
        assert "TypeScript" in p
        assert "MCP" in p

    def test_truncates_at_40(self):
        from voice.stt import _keyterms_to_prompt
        terms = [f"term{i}" for i in range(100)]
        prompt = _keyterms_to_prompt(terms)
        # should not contain term40 or beyond
        assert "term40" not in prompt
        assert "term39" in prompt


class TestSttAvailability:
    def test_returns_tuple(self):
        from voice.stt import check_stt_availability
        result = check_stt_availability()
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_backend_name_string(self):
        from voice.stt import get_stt_backend_name
        name = get_stt_backend_name()
        assert isinstance(name, str)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "sk-test"})
    def test_openai_api_available_when_key_set(self):
        # With faster-whisper/openai-whisper absent but key present → available
        with patch.dict(sys.modules, {"faster_whisper": None, "whisper": None}):
            from voice.stt import check_stt_availability
            ok, _ = check_stt_availability()
            assert ok is True

    @patch.dict("os.environ", {}, clear=True)
    def test_unavailable_without_backends(self):
        with patch.dict(sys.modules, {"faster_whisper": None, "whisper": None}):
            from voice.stt import check_stt_availability
            # If no key either
            import os
            os.environ.pop("OPENAI_API_KEY", None)
            ok, reason = check_stt_availability()
            if not ok:
                assert reason is not None


# ── voice.recorder ────────────────────────────────────────────────────────

class TestRecorderAvailability:
    def test_returns_tuple(self):
        from voice.recorder import check_recording_availability
        result = check_recording_availability()
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_sounddevice_makes_available(self):
        sd_mock = MagicMock()
        with patch.dict(sys.modules, {"sounddevice": sd_mock}):
            from voice.recorder import check_recording_availability
            ok, reason = check_recording_availability()
            assert ok is True
            assert reason is None


# ── voice.__init__ ────────────────────────────────────────────────────────

class TestVoiceInit:
    def test_check_voice_deps_returns_tuple(self):
        from voice import check_voice_deps
        result = check_voice_deps()
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_exports(self):
        import voice
        assert hasattr(voice, "check_voice_deps")
        assert hasattr(voice, "voice_input")
        assert hasattr(voice, "transcribe")
        assert hasattr(voice, "get_voice_keyterms")


# ── REPL integration ──────────────────────────────────────────────────────

class TestReplVoiceIntegration:
    def test_voice_in_commands(self):
        import dulus
        assert "voice" in dulus.COMMANDS

    def test_voice_command_callable(self):
        import dulus
        assert callable(dulus.COMMANDS["voice"])

    def test_handle_slash_voice_sentinel(self, dulus_session):
        """handle_slash('/voice ...') propagates __voice__ sentinel from cmd_voice."""
        import dulus

        # Patch cmd_voice to return a sentinel directly
        sentinel = ("__voice__", "hello world")
        with patch.object(dulus, "cmd_voice", return_value=sentinel):
            # Re-bind in COMMANDS so the patch is seen
            dulus.COMMANDS["voice"] = dulus.cmd_voice
            result = dulus.handle_slash("/voice", object(), {})
            assert result == sentinel

    def test_voice_status_no_crash(self, capsys):
        """'/voice status' should not raise even without audio hardware."""
        import dulus
        # Should not raise
        try:
            dulus.cmd_voice("status", object(), {})
        except SystemExit:
            pass
        # Output captured — just ensure no uncaught exception

    def test_voice_lang_set(self, capsys):
        import dulus
        dulus.cmd_voice("lang zh", object(), {})
        assert dulus._voice_language == "zh"
        # Reset
        dulus.cmd_voice("lang auto", object(), {})
        assert dulus._voice_language == "auto"

    def test_wake_in_commands(self):
        import dulus
        assert "wake" in dulus.COMMANDS

    def test_wake_command_callable(self):
        import dulus
        assert callable(dulus.COMMANDS["wake"])

    def test_wake_status_no_crash(self, capsys):
        import dulus
        try:
            dulus.cmd_wake("status", object(), {})
        except SystemExit:
            pass

    def test_wake_phrases_no_crash(self, capsys):
        import dulus
        try:
            dulus.cmd_wake("phrases", object(), {})
        except SystemExit:
            pass


# ── Wake-word unit tests (no hardware required) ───────────────────────────

class TestWakeWord:
    def test_contains_wake_exact(self):
        from voice.wake_word import _contains_wake
        assert _contains_wake("hey dulus busca el clima") == "hey dulus"

    def test_contains_wake_case_insensitive(self):
        from voice.wake_word import _contains_wake
        assert _contains_wake("HEY DULUS") == "hey dulus"

    def test_contains_wake_no_match(self):
        from voice.wake_word import _contains_wake
        assert _contains_wake("hola cómo estás") is None

    def test_wake_phrases_list(self):
        from voice.wake_word import WAKE_PHRASES
        assert isinstance(WAKE_PHRASES, list)
        assert len(WAKE_PHRASES) > 0
        assert "dulus" in WAKE_PHRASES

    def test_listener_init(self):
        from voice.wake_word import WakeWordListener
        wl = WakeWordListener()
        assert wl.is_running() is False
        assert "dulus" in wl.wake_phrases

    def test_voice_package_exports_wake(self):
        import voice
        assert hasattr(voice, "WakeWordListener")
        assert hasattr(voice, "listen_once")
        assert hasattr(voice, "WAKE_PHRASES")


# ── voice.tts: Deepgram transient-failure retry ───────────────────────────

class TestDeepgramFetchRetry:
    """A transient Deepgram blip must NOT drop the reply to another backend.

    Without a retry, one network hiccup made the whole answer fall through to
    a different TTS engine (re-spoken in another voice), and a blip on a later
    pipeline chunk silently truncated the speech.
    """

    def _patch_fetch(self, monkeypatch, fail_first: int):
        """Install a fake fetch that fails ``fail_first`` times, then succeeds."""
        from voice import tts
        calls = {"n": 0}

        def fake_fetch(text, model, key, timeout=30):
            calls["n"] += 1
            if calls["n"] <= fail_first:
                raise RuntimeError(f"blip #{calls['n']}")
            return b"AUDIO:" + text.encode()

        monkeypatch.setattr(tts, "_deepgram_fetch", fake_fetch)
        monkeypatch.setattr(tts.time, "sleep", lambda _s: None)  # no real backoff
        tts._stop_event.clear()
        return calls

    def test_retries_then_succeeds(self, monkeypatch):
        from voice import tts
        calls = self._patch_fetch(monkeypatch, fail_first=2)
        assert tts._deepgram_fetch_retry("hola", "m", "k") == b"AUDIO:hola"
        assert calls["n"] == 3  # 1 try + 2 retries

    def test_reraises_after_attempts_exhausted(self, monkeypatch):
        from voice import tts
        calls = self._patch_fetch(monkeypatch, fail_first=99)
        with pytest.raises(RuntimeError):
            tts._deepgram_fetch_retry("hola", "m", "k")
        assert calls["n"] == 3  # bounded — does not retry forever

    def test_no_retry_when_first_call_succeeds(self, monkeypatch):
        from voice import tts
        calls = self._patch_fetch(monkeypatch, fail_first=0)
        assert tts._deepgram_fetch_retry("hola", "m", "k") == b"AUDIO:hola"
        assert calls["n"] == 1  # happy path stays a single request

    def test_stop_event_short_circuits(self, monkeypatch):
        from voice import tts
        calls = self._patch_fetch(monkeypatch, fail_first=0)
        tts._stop_event.set()
        try:
            assert tts._deepgram_fetch_retry("hola", "m", "k") == b""
            assert calls["n"] == 0  # interrupted speech makes no new requests
        finally:
            tts._stop_event.clear()

    def test_single_shot_path_survives_transient_blip(self, monkeypatch):
        """The <2-chunk path (most replies) must retry, not fall through."""
        from voice import tts
        calls = self._patch_fetch(monkeypatch, fail_first=1)
        monkeypatch.setenv("DEEPGRAM_API_KEY", "fake-key")
        # The key/availability gate is named differently across builds — open
        # whichever one this build uses so the test asserts the retry, not the gate.
        for gate, value in (("_deepgram_tts_available", True),
                            ("_deepgram_tts_key", "fake-key")):
            if hasattr(tts, gate):
                monkeypatch.setattr(tts, gate, lambda _v=value: _v)
        played = []
        monkeypatch.setattr(tts, "_play_audio_file", lambda p, *a, **k: played.append(p))
        monkeypatch.setattr(tts, "_split_for_deepgram", lambda _t: ["one chunk"])

        assert tts._say_deepgram("Hola papa.", lang="es") is True
        assert calls["n"] == 2  # blip + successful retry
        assert len(played) == 1


class TestTtsCancel:
    """A cancel must actually stop the sound — including Ctrl+C mid-clip and a
    burst of queued utterances (one 'c' silences the whole burst, not just the
    clip that happened to be playing)."""

    def _capture_speech(self, monkeypatch):
        """Route say() to a single sentinel backend regardless of backend order.

        say()'s backend priority differs across builds (public = pyttsx3 first,
        private = deepgram first). To test the cancel GUARD (not the ordering) we
        make every backend report it spoke into one shared list, so 'did say()
        reach any backend?' is what the assertion checks."""
        from voice import tts
        spoken = []
        def _spoke(*_a, **_k):
            spoken.append("x")
            return True
        for name in ("_say_pyttsx3", "_say_edge_tts", "_say_deepgram",
                     "_say_elevenlabs", "_say_gtts", "_say_openai",
                     "_say_azure", "_say_nvidia_riva"):
            if hasattr(tts, name):
                monkeypatch.setattr(tts, name, _spoke)
        return spoken

    def test_cancel_guard_swallows_queued_utterance(self, monkeypatch):
        """After a cancel, a say() that fires within the guard window is dropped
        instead of speaking through the cancel."""
        from voice import tts
        spoken = self._capture_speech(monkeypatch)
        tts._stop_event.clear()
        tts._last_cancel_ts = tts.time.time()  # pretend we JUST cancelled
        try:
            tts.say("linea encolada tras el cancel")
            assert spoken == []  # swallowed by the guard window
        finally:
            tts._last_cancel_ts = 0.0

    def test_utterance_speaks_after_guard_window(self, monkeypatch):
        """Once the guard window elapses, speech resumes normally."""
        from voice import tts
        spoken = self._capture_speech(monkeypatch)
        tts._stop_event.clear()
        tts._last_cancel_ts = tts.time.time() - (tts._CANCEL_GUARD_S + 0.5)
        try:
            tts.say("hola despues del cancel")
            assert spoken == ["x"]  # guard expired -> spoke via one backend
        finally:
            tts._last_cancel_ts = 0.0

    def test_run_player_kills_child_on_keyboardinterrupt(self, monkeypatch):
        """Ctrl+C while a player subprocess is running must terminate it and set
        the stop flag — never leave a zombie player sounding."""
        from voice import tts

        class FakeProc:
            def __init__(self):
                self._alive = True
                self.terminated = False
                self.killed = False
            def poll(self):
                return None if self._alive else 0
            def terminate(self):
                self.terminated = True
                self._alive = False
            def kill(self):
                self.killed = True
                self._alive = False
            def wait(self, timeout=None):
                return 0

        proc = FakeProc()
        monkeypatch.setattr(tts.subprocess, "Popen", lambda *a, **k: proc)
        # First poll returns None (running); the sleep then raises Ctrl+C.
        def boom(_s):
            raise KeyboardInterrupt()
        monkeypatch.setattr(tts.time, "sleep", boom)
        tts._stop_event.clear()
        # _play_audio_file resolves players via shutil.which — make only ffplay
        # "exist" so it takes the subprocess path we're exercising.
        import shutil as _sh
        monkeypatch.setattr(_sh, "which", lambda n: "ffplay" if n == "ffplay" else None)
        try:
            with pytest.raises(KeyboardInterrupt):
                tts._play_audio_file("dummy.mp3")
            assert proc.terminated or proc.killed  # child was torn down
            assert tts._stop_event.is_set()        # stop flag propagated
        finally:
            tts._stop_event.clear()


# ── voice.tts: OpenAI backend (Realtime API) ──────────────────────────────

class _FakeRealtimeServer:
    """Loopback stand-in for the Realtime API WebSocket.

    Records the handshake and the client's three events (session.update,
    conversation.item.create, response.create), replays ``events``, then holds
    the socket open until the client hangs up, so the client decides when the
    session ends, as with the real API.
    """

    def __init__(self, events: list[dict]):
        from websockets.sync.server import serve

        self.events = events
        self.path = ""
        self.auth = ""
        self.received: list[dict] = []
        self._server = serve(self._handle, "127.0.0.1", 0)
        self.port = self._server.socket.getsockname()[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def _handle(self, ws) -> None:
        self.path = ws.request.path
        self.auth = ws.request.headers.get("Authorization", "")
        try:
            for _ in range(3):
                self.received.append(json.loads(ws.recv(timeout=5)))
            for event in self.events:
                ws.send(json.dumps(event))
            ws.recv(timeout=10)  # returns or raises once the client closes
        except Exception:
            pass

    def close(self) -> None:
        self._server.shutdown()


def _audio_delta(pcm: bytes) -> dict:
    return {"type": "response.output_audio.delta", "response_id": "resp_1",
            "item_id": "item_1", "output_index": 0, "content_index": 0,
            "delta": base64.b64encode(pcm).decode()}


def _response_done(status: str = "completed", **details) -> dict:
    return {"type": "response.done",
            "response": {"id": "resp_1", "status": status, "status_details": details or None}}


class TestOpenAITts:
    """OpenAI shuts tts-1 down on 2027-01-06. Its replacement,
    gpt-realtime-2.1-mini, only runs on the Realtime API, so the OpenAI backend
    speaks over a WebSocket session instead of /v1/audio/speech."""

    @pytest.fixture
    def realtime(self, monkeypatch):
        """Point the backend at a fake Realtime server and capture playback."""
        pytest.importorskip("websockets.sync.server")
        import config
        from voice import tts

        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        for var in ("OPENAI_TTS_MODEL", "OPENAI_TTS_VOICE", "OPENAI_ORG_ID",
                    "OPENAI_PROJECT_ID", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                    "http_proxy", "https_proxy", "all_proxy"):
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")  # never proxy loopback
        monkeypatch.setattr(config, "load_config", lambda: {})
        monkeypatch.setattr(tts, "_OPENAI_REALTIME_IDLE_TIMEOUT_S", 3.0)
        played: list[tuple[str, bytes]] = []
        monkeypatch.setattr(tts, "_play_audio_file",
                            lambda p: played.append((Path(p).suffix, Path(p).read_bytes())))
        tts._stop_event.clear()
        servers: list[_FakeRealtimeServer] = []

        def start(events: list[dict]) -> _FakeRealtimeServer:
            server = _FakeRealtimeServer(events)
            servers.append(server)
            monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.port}/v1")
            return server

        yield types.SimpleNamespace(start=start, played=played)
        tts._stop_event.clear()
        for server in servers:
            server.close()

    def test_default_model_is_the_realtime_replacement(self):
        from voice import tts
        assert tts._OPENAI_TTS_DEFAULT_MODEL == "gpt-realtime-2.1-mini"
        assert not tts._is_openai_speech_model(tts._OPENAI_TTS_DEFAULT_MODEL)

    @pytest.mark.parametrize("model, speech", [
        ("tts-1", True),
        ("tts-1-hd", True),
        ("gpt-4o-mini-tts", True),
        ("gpt-4o-mini-tts-2025-12-15", True),
        ("gpt-realtime-2.1-mini", False),
        ("gpt-realtime-2.1", False),
    ])
    def test_speech_endpoint_models_are_recognised(self, model, speech):
        from voice import tts
        assert tts._is_openai_speech_model(model) is speech

    def test_realtime_url_defaults_to_openai(self, monkeypatch):
        from voice import tts
        monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
        assert (tts._openai_realtime_url("gpt-realtime-2.1-mini")
                == "wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini")

    def test_realtime_url_follows_openai_base_url(self, monkeypatch):
        from voice import tts
        monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:8080/v1/?api-version=2026")
        assert (tts._openai_realtime_url("m")
                == "ws://127.0.0.1:8080/v1/realtime?api-version=2026&model=m")

    def test_speaks_text_over_a_realtime_session(self, realtime):
        from voice import tts
        server = realtime.start([
            {"type": "session.created", "session": {"type": "realtime"}},
            _audio_delta(b"\x01\x00" * 4),
            _audio_delta(b"\x02\x00" * 4),
            {"type": "response.output_audio.done", "response_id": "resp_1"},
            _response_done(),
        ])

        assert tts._say_openai("Hola, mundo.") is True

        assert server.path == "/v1/realtime?model=gpt-realtime-2.1-mini"
        assert server.auth == "Bearer sk-test"
        update, item, create = server.received
        assert update["type"] == "session.update"
        assert update["session"]["type"] == "realtime"
        assert update["session"]["output_modalities"] == ["audio"]
        assert update["session"]["audio"]["output"] == {
            "format": {"type": "audio/pcm", "rate": 24000}, "voice": "alloy", "speed": 1.0,
        }
        assert item["type"] == "conversation.item.create"
        assert item["item"]["role"] == "user"
        assert item["item"]["content"] == [{"type": "input_text", "text": "Hola, mundo."}]
        assert create == {"type": "response.create"}
        # Both deltas, in order, wrapped as a 24 kHz WAV.
        pcm = b"\x01\x00" * 4 + b"\x02\x00" * 4
        assert realtime.played == [(".wav", tts._pcm_to_wav(pcm, sample_rate=24000))]

    def test_voice_comes_from_config_when_env_is_unset(self, realtime, monkeypatch):
        import config
        from voice import tts
        monkeypatch.setattr(config, "load_config", lambda: {"openai_tts_voice": "cedar"})
        server = realtime.start([_audio_delta(b"\x00\x00"), _response_done()])
        assert tts._say_openai("hola") is True
        assert server.received[0]["session"]["audio"]["output"]["voice"] == "cedar"

    def test_env_voice_overrides_config(self, realtime, monkeypatch):
        import config
        from voice import tts
        monkeypatch.setattr(config, "load_config", lambda: {"openai_tts_voice": "cedar"})
        monkeypatch.setenv("OPENAI_TTS_VOICE", "marin")
        server = realtime.start([_audio_delta(b"\x00\x00"), _response_done()])
        assert tts._say_openai("hola") is True
        assert server.received[0]["session"]["audio"]["output"]["voice"] == "marin"

    def test_speech_only_voice_falls_back_to_default(self, realtime, monkeypatch, capsys):
        """fable, nova and onyx exist on /v1/audio/speech but not on Realtime."""
        from voice import tts
        monkeypatch.setattr(tts, "_openai_voice_warned", set())
        server = realtime.start([_audio_delta(b"\x00\x00"), _response_done()])
        assert tts._say_openai("hola", voice="nova") is True
        assert server.received[0]["session"]["audio"]["output"]["voice"] == "alloy"
        assert "'nova' is not available" in capsys.readouterr().out

    @pytest.mark.parametrize("asked, sent", [(3.0, 1.5), (0.1, 0.25), (1.25, 1.25)])
    def test_speed_is_clamped_to_realtime_range(self, realtime, asked, sent):
        from voice import tts
        server = realtime.start([_audio_delta(b"\x00\x00"), _response_done()])
        assert tts._say_openai("hola", speed=asked) is True
        assert server.received[0]["session"]["audio"]["output"]["speed"] == sent

    def test_server_error_falls_through(self, realtime, capsys):
        from voice import tts
        realtime.start([{"type": "error", "error": {"type": "invalid_request_error",
                                                   "message": "Invalid model"}}])
        assert tts._say_openai("hola") is False
        assert realtime.played == []
        assert "Invalid model" in capsys.readouterr().out

    def test_failed_response_falls_through(self, realtime, capsys):
        from voice import tts
        realtime.start([_response_done("failed", error={"type": "server_error",
                                                        "message": "boom"})])
        assert tts._say_openai("hola") is False
        assert realtime.played == []
        assert "boom" in capsys.readouterr().out

    def test_incomplete_response_plays_what_arrived(self, realtime):
        from voice import tts
        realtime.start([_audio_delta(b"\x03\x00"),
                        _response_done("incomplete", reason="content_filter")])
        assert tts._say_openai("hola") is True
        assert realtime.played == [(".wav", tts._pcm_to_wav(b"\x03\x00", sample_rate=24000))]

    def test_response_without_audio_falls_through(self, realtime):
        from voice import tts
        realtime.start([_response_done()])
        assert tts._say_openai("hola") is False
        assert realtime.played == []

    def test_stalled_session_times_out(self, realtime, monkeypatch, capsys):
        from voice import tts
        monkeypatch.setattr(tts, "_OPENAI_REALTIME_IDLE_TIMEOUT_S", 0.5)
        realtime.start([])  # takes the request, then never answers
        assert tts._say_openai("hola") is False
        assert "no Realtime event for 0.5s" in capsys.readouterr().out

    def test_cancel_stops_synthesis_without_playing(self, realtime):
        from voice import tts
        realtime.start([_audio_delta(b"\x01\x00")])  # never sends response.done
        timer = threading.Timer(0.3, tts._stop_event.set)
        timer.start()
        try:
            assert tts._say_openai("hola") is True  # handled: the user stopped it
        finally:
            timer.cancel()
        assert realtime.played == []

    def test_no_api_key_skips_the_backend(self, monkeypatch):
        from voice import tts
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.setattr(tts, "_openai_realtime_pcm",
                            lambda *a, **k: pytest.fail("connected without an API key"))
        assert tts._say_openai("hola") is False

    def test_speech_endpoint_models_still_use_audio_speech(self, monkeypatch):
        """tts-1 & co. keep working on OpenAI-compatible servers that still serve them."""
        import config
        from voice import tts
        calls: list[dict] = []

        class _Speech:
            def create(self, **kwargs):
                calls.append(kwargs)
                return types.SimpleNamespace(
                    write_to_file=lambda p: Path(p).write_bytes(b"ID3-mp3"))

        class _Client:
            def __init__(self, **_kwargs):
                self.audio = types.SimpleNamespace(speech=_Speech())

        monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=_Client))
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        monkeypatch.setenv("OPENAI_TTS_MODEL", "tts-1")
        monkeypatch.delenv("OPENAI_TTS_VOICE", raising=False)
        monkeypatch.setattr(config, "load_config", lambda: {})
        monkeypatch.setattr(tts, "_openai_realtime_pcm",
                            lambda *a, **k: pytest.fail("tts-1 must not use Realtime"))
        played: list[tuple[str, bytes]] = []
        monkeypatch.setattr(tts, "_play_audio_file",
                            lambda p: played.append((Path(p).suffix, Path(p).read_bytes())))

        assert tts._say_openai("hola", voice="nova", speed=2.0) is True
        assert calls == [{"model": "tts-1", "voice": "nova", "input": "hola", "speed": 2.0}]
        assert played == [(".mp3", b"ID3-mp3")]

    def test_say_leaves_the_voice_choice_to_the_backend(self, monkeypatch):
        """say() must not pin 'alloy': that would override the configured voice."""
        from voice import tts
        seen: dict = {}

        def fake_openai(text, voice=None, speed=1.0):
            seen.update(voice=voice, speed=speed)
            return True

        monkeypatch.setattr(tts, "_say_openai", fake_openai)
        tts._stop_event.clear()
        tts._last_cancel_ts = 0.0
        try:
            tts.say("hola", provider="openai")
        finally:
            tts._stop_event.clear()
        assert seen == {"voice": None, "speed": 1.0}
