"""The TTS script: which lines get spoken, and where a voice model is found."""
from __future__ import annotations

from pathlib import Path

import tts

SCRIPT = """# Voiceover

Prose that must not be spoken.

```
First line.
Second line.
```

More prose.
"""


def test_fenced_block_is_the_utterances(tmp_path):
    script = tmp_path / "script.md"
    script.write_text(SCRIPT, encoding="utf-8")
    assert tts.speakable_lines(script) == ["First line.", "Second line."]


def test_plain_lines_are_the_utterances_without_a_fence(tmp_path):
    script = tmp_path / "script.md"
    script.write_text("# Heading\n\nFirst line.\nSecond line.\n", encoding="utf-8")
    assert tts.speakable_lines(script) == ["First line.", "Second line."]


def test_find_voice_resolves_a_name_in_a_directory(tmp_path, monkeypatch):
    (tmp_path / "en_US-test-medium.onnx").write_bytes(b"")
    monkeypatch.setattr(tts, "VOICE_DIRS", [tmp_path])
    assert tts.find_voice("en_US-test-medium") == tmp_path / "en_US-test-medium.onnx"
    assert tts.find_voice("en_US-missing-medium") is None


def test_find_voice_accepts_an_explicit_path(tmp_path):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"")
    assert tts.find_voice(str(model)) == model
