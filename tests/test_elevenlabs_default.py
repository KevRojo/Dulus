"""Offline regression checks for the ElevenLabs Infinity default."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
VOICE = "gOupLcAkjEnguROwi4oS"

class ElevenLabsDefaultTests(unittest.TestCase):
    def test_config_default(self):
        tree = ast.parse((ROOT / "config.py").read_text(encoding="utf-8"))
        matches = [ast.literal_eval(value) for node in ast.walk(tree)
                   if isinstance(node, ast.Dict)
                   for key, value in zip(node.keys, node.values)
                   if isinstance(key, ast.Constant) and key.value == "elevenlabs_voice_id"]
        self.assertEqual(matches, [VOICE])

    def test_runtime_default(self):
        tree = ast.parse((ROOT / "voice/tts.py").read_text(encoding="utf-8"))
        values = [ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "_ELEVENLABS_DEFAULT_VOICE"
                          for t in node.targets)]
        self.assertEqual(values, [VOICE])

if __name__ == "__main__":
    unittest.main()
