"""
P1 feature tests: music_utils (P1.1) + kinetic_utils (P1.2)
Run: python3 -m pytest tests/test_p1.py -v
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import pytest

from pipeline.music_utils import (
    _db_to_scalar,
    _probe_duration,
    generate_ambient_pad,
    mix_music_under_voice,
)
from pipeline.kinetic_utils import (
    _hex_to_ass,
    _collect_key_words,
    make_kinetic_ass,
    KEY_WORD_DEFAULTS,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def tmp_audio_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("audio")


def _make_sine(path: Path, duration: float = 5.0, freq: int = 440) -> Path:
    """Generate a short sine-wave AAC file for testing."""
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi",
         "-i", f"sine=frequency={freq}:duration={duration}",
         "-c:a", "aac", "-b:a", "128k", str(path)],
        capture_output=True, check=True,
    )
    return path


# ── P1.1 music_utils ─────────────────────────────────────────────────────────

class TestDbToScalar:
    def test_zero_db(self):
        assert abs(_db_to_scalar(0.0) - 1.0) < 1e-9

    def test_minus_20(self):
        assert abs(_db_to_scalar(-20.0) - 0.1) < 1e-6

    def test_minus_6(self):
        # -6 dB ≈ 0.5 (half amplitude)
        assert abs(_db_to_scalar(-6.0) - 0.501) < 0.002

    def test_plus_6(self):
        assert _db_to_scalar(6.0) > 1.0


class TestProbeDuration:
    def test_duration_accurate(self, tmp_audio_dir):
        path = tmp_audio_dir / "probe_test.m4a"
        _make_sine(path, duration=3.0)
        d = _probe_duration(path)
        assert abs(d - 3.0) < 0.1

    def test_duration_5s(self, tmp_audio_dir):
        path = tmp_audio_dir / "probe_5s.m4a"
        _make_sine(path, duration=5.0)
        d = _probe_duration(path)
        assert abs(d - 5.0) < 0.1


class TestGenerateAmbientPad:
    def test_creates_file(self, tmp_audio_dir):
        out = tmp_audio_dir / "pad.mp3"
        result = generate_ambient_pad(5.0, out)
        assert result == out
        assert out.exists()

    def test_file_not_empty(self, tmp_audio_dir):
        out = tmp_audio_dir / "pad_size.mp3"
        generate_ambient_pad(5.0, out)
        assert out.stat().st_size > 10_000  # at least 10 KB

    def test_duration_reasonable(self, tmp_audio_dir):
        out = tmp_audio_dir / "pad_dur.mp3"
        generate_ambient_pad(10.0, out)
        d = _probe_duration(out)
        # pad is trimmed at (duration + 3) with 2s fade; just check > target duration
        assert d >= 8.0

    def test_major_style(self, tmp_audio_dir):
        out = tmp_audio_dir / "pad_major.mp3"
        generate_ambient_pad(5.0, out, style="major")
        assert out.exists()


class TestMixMusicUnderVoice:
    def test_creates_output(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_mix1.m4a"
        out   = tmp_audio_dir / "mixed1.m4a"
        _make_sine(voice, 5.0)
        result = mix_music_under_voice(voice, out)
        assert result == out
        assert out.exists()

    def test_duration_no_drift(self, tmp_audio_dir):
        """Mixed output must match voice duration within 50 ms."""
        voice = tmp_audio_dir / "voice_drift.m4a"
        out   = tmp_audio_dir / "mixed_drift.m4a"
        _make_sine(voice, 5.0)
        mix_music_under_voice(voice, out)
        d = _probe_duration(out)
        assert abs(d - 5.0) < 0.05, f"Duration drift: {d:.3f}s (expected 5.000s)"

    def test_duration_longer_voice(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_30s.m4a"
        out   = tmp_audio_dir / "mixed_30s.m4a"
        _make_sine(voice, 30.0)
        mix_music_under_voice(voice, out)
        d = _probe_duration(out)
        assert abs(d - 30.0) < 0.1

    def test_custom_music_db(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_db.m4a"
        music = tmp_audio_dir / "music_db.m4a"
        out   = tmp_audio_dir / "mixed_db.m4a"
        _make_sine(voice, 5.0, freq=440)
        _make_sine(music, 5.0, freq=220)
        mix_music_under_voice(voice, out, music_path=music, music_db=-30.0)
        assert out.exists()

    def test_missing_music_file_raises(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_err.m4a"
        _make_sine(voice, 3.0)
        with pytest.raises(FileNotFoundError):
            mix_music_under_voice(voice, tmp_audio_dir / "out_err.m4a",
                                   music_path=Path("/nonexistent/track.mp3"))

    def test_output_file_not_empty(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_sz.m4a"
        out   = tmp_audio_dir / "mixed_sz.m4a"
        _make_sine(voice, 5.0)
        mix_music_under_voice(voice, out)
        # AAC-encoded real audio (sine) — expect >20 KB
        assert out.stat().st_size > 20_000

    def test_creates_parent_dirs(self, tmp_audio_dir):
        voice = tmp_audio_dir / "voice_dir.m4a"
        out   = tmp_audio_dir / "nested" / "deep" / "mixed.m4a"
        _make_sine(voice, 3.0)
        mix_music_under_voice(voice, out)
        assert out.exists()

    def test_auto_ambient_pad_generated(self, tmp_audio_dir):
        """When music_path=None, should auto-generate ambient pad and mix."""
        voice = tmp_audio_dir / "voice_auto.m4a"
        out   = tmp_audio_dir / "mixed_auto.m4a"
        _make_sine(voice, 5.0)
        mix_music_under_voice(voice, out, music_path=None)
        assert out.exists()
        d = _probe_duration(out)
        assert abs(d - 5.0) < 0.1


# ── P1.2 kinetic_utils ───────────────────────────────────────────────────────

class TestHexToAss:
    def test_teal(self):
        assert _hex_to_ass("#00BCD4") == "&H00D4BC00"

    def test_purple(self):
        assert _hex_to_ass("#9C27B0") == "&H00B0279C"

    def test_white(self):
        assert _hex_to_ass("#FFFFFF") == "&H00FFFFFF"

    def test_with_alpha(self):
        result = _hex_to_ass("#00BCD4", alpha=144)
        assert result.startswith("&H90")


class TestCollectKeyWords:
    def test_allcaps_detected(self):
        kw = _collect_key_words(["Use RAG for retrieval", "FINE-TUNING changes behavior"])
        assert "RAG" in kw
        assert "FINE-TUNING" in kw

    def test_defaults_always_present(self):
        kw = _collect_key_words([])
        assert "LLM" in kw
        assert "DBT" in kw

    def test_short_caps_skipped(self):
        kw = _collect_key_words(["A I is interesting"])
        assert "A" not in kw
        assert "I" not in kw

    def test_extra_keywords(self):
        kw = _collect_key_words([], extra_keywords={"MYWORD"})
        assert "MYWORD" in kw

    def test_mixed_case_not_detected(self):
        kw = _collect_key_words(["This is normal text without caps"])
        # Only defaults, no new detections
        assert "NORMAL" not in kw


class TestMakeKineticAss:
    BOUNDARIES = [
        {"word": "RAG", "start": 0.0},
        {"word": "versus", "start": 0.4},
        {"word": "fine-tuning", "start": 0.8},
        {"word": "different", "start": 1.2},
        {"word": "problems", "start": 1.6},
    ]

    def test_creates_file(self, tmp_path):
        out = tmp_path / "kinetic.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out)
        assert out.exists()

    def test_file_has_ass_header(self, tmp_path):
        out = tmp_path / "kinetic_header.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out)
        text = out.read_text()
        assert "[Script Info]" in text
        assert "KineticNormal" in text
        assert "KineticKey" in text

    def test_accent_color_in_output(self, tmp_path):
        out = tmp_path / "kinetic_accent.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out, accent_color="#00BCD4")
        text = out.read_text()
        # ASS form of #00BCD4
        assert "D4BC00" in text

    def test_rag_highlighted(self, tmp_path):
        out = tmp_path / "kinetic_rag.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out,
                          narrations=["RAG versus fine-tuning"],
                          accent_color="#00BCD4")
        text = out.read_text()
        # RAG should have an inline colour code
        assert "\\c&H" in text

    def test_empty_boundaries(self, tmp_path):
        out = tmp_path / "kinetic_empty.ass"
        make_kinetic_ass([], 5.0, out)
        assert out.exists()
        assert "[Script Info]" in out.read_text()

    def test_dialogue_lines_present(self, tmp_path):
        out = tmp_path / "kinetic_diag.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out)
        lines = [l for l in out.read_text().splitlines() if l.startswith("Dialogue:")]
        assert len(lines) >= 2   # 5 words / 2 per group = 3 groups

    def test_two_words_per_group(self, tmp_path):
        out = tmp_path / "kinetic_2wpg.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out, words_per_group=2)
        lines = [l for l in out.read_text().splitlines() if l.startswith("Dialogue:")]
        # 5 words / 2 = ceil(2.5) = 3 groups
        assert len(lines) == 3

    def test_minimum_display_time(self, tmp_path):
        """Each caption must show for at least 350ms."""
        out = tmp_path / "kinetic_mintime.ass"
        # Pack words very close together (10ms apart)
        tight = [{"word": f"word{i}", "start": i * 0.01} for i in range(6)]
        make_kinetic_ass(tight, 1.0, out)
        text = out.read_text()
        for line in text.splitlines():
            if not line.startswith("Dialogue:"):
                continue
            parts = line.split(",")
            # timestamp format H:MM:SS.cc
            def ts_to_sec(s):
                h, m, rest = s.strip().split(":")
                sec, cs = rest.split(".")
                return int(h)*3600 + int(m)*60 + int(sec) + int(cs)/100
            start_s = ts_to_sec(parts[1])
            end_s   = ts_to_sec(parts[2])
            assert (end_s - start_s) >= 0.34, f"Too short: {end_s - start_s:.2f}s"

    def test_extra_keywords(self, tmp_path):
        out = tmp_path / "kinetic_extra.ass"
        bounds = [{"word": "PIPELINE", "start": 0.0}, {"word": "rocks", "start": 0.5}]
        make_kinetic_ass(bounds, 1.0, out, extra_keywords={"PIPELINE"})
        text = out.read_text()
        assert "\\c&H" in text   # PIPELINE should be highlighted

    def test_creates_parent_dirs(self, tmp_path):
        out = tmp_path / "nested" / "captions" / "kinetic.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, out)
        assert out.exists()

    def test_ffmpeg_burns_kinetic(self, tmp_path):
        """Integration: ffmpeg can burn the kinetic ASS into a video without error."""
        ass_out = tmp_path / "kinetic_burn.ass"
        make_kinetic_ass(self.BOUNDARIES, 2.0, ass_out, accent_color="#00BCD4")

        # Create a blank 1080x1920 test video (2s)
        blank_video = tmp_path / "blank.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "color=black:s=1080x1920:r=30:d=2",
            "-c:v", "libx264", "-preset", "ultrafast",
            str(blank_video)
        ], capture_output=True, check=True)

        # Escape path for Linux
        ass_str = str(ass_out).replace("\\", "/")

        burned = tmp_path / "burned.mp4"
        r = subprocess.run([
            "ffmpeg", "-y", "-i", str(blank_video),
            "-vf", f"ass={ass_str}",
            "-c:v", "libx264", "-preset", "ultrafast",
            str(burned)
        ], capture_output=True, text=True)
        assert r.returncode == 0, f"ffmpeg error:\n{r.stderr[-400:]}"
        assert burned.exists()
        assert burned.stat().st_size > 1_000
