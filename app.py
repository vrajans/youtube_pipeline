"""app.py - Streamlit dashboard. Run: streamlit run app.py"""
import os, re, shutil, sys, zipfile
from datetime import date
from io import BytesIO
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from pipeline.config import cfg
from pipeline.content_calendar import calendar as cal, SKILL_PATHS, STATUSES
from pipeline.utils import ffmpeg_available, find_ffmpeg

st.set_page_config(page_title="Data & AI with Varath - YouTube Pipeline",
                   page_icon="🎬", layout="wide")

st.markdown("""<style>
.main-header{background:linear-gradient(135deg,#1E3A5F 0%,#2196F3 100%);
  padding:1.5rem 2rem;border-radius:12px;margin-bottom:1.5rem;color:white}
.main-header h1{color:white;margin:0;font-size:1.8rem}
.main-header p{color:#A8CDEF;margin:.3rem 0 0;font-size:.95rem}
.metric-box{background:#1E3A5F;border-left:4px solid #2196F3;
  border-radius:8px;padding:1rem 1.2rem;color:white}
.metric-box .val{font-size:2rem;font-weight:bold;color:#2196F3}
.metric-box .lbl{font-size:.8rem;color:#A8CDEF}
</style>""", unsafe_allow_html=True)

st.markdown("""<div class="main-header">
  <h1>🎬 Data &amp; AI with Varath — YouTube Content Pipeline</h1>
  <p>⚡ Micro-Skilling Series | @DataAndAIwithVarath | Automated content generation</p>
</div>""", unsafe_allow_html=True)

page = st.sidebar.selectbox("Navigation", [
    "🏠 Dashboard", "🎬 Generate Video", "📅 Content Calendar",
    "⚡ Weekly Batch", "✂️ Shorts Clipper", "⚙️ Settings"])


def slug(t): return re.sub(r"[^\w\s-]", "", t).strip().replace(" ", "_")[:60]
def zip_dir(folder):
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in folder.rglob("*"):
            if f.is_file() and "__pycache__" not in str(f):
                zf.write(f, f.relative_to(folder))
    return buf.getvalue()


# ── DASHBOARD ─────────────────────────────────────────────────────────────────
if page == "🏠 Dashboard":
    entries   = cal.list_all()
    published = [e for e in entries if e.status == "published"]
    this_week = cal.get_this_week()

    c1,c2,c3,c4 = st.columns(4)
    for col,val,lbl in [(c1,len(entries),"Total Tracked"),(c2,len(published),"Published"),
                        (c3,len(entries)-len(published),"In Progress"),(c4,len(this_week),"Due This Week")]:
        col.markdown(f'<div class="metric-box"><div class="val">{val}</div>'
                     f'<div class="lbl">{lbl}</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    col_a, col_b = st.columns([2,1])
    ICONS = {"planned":"⬜","scripted":"🔵","recorded":"🟡","edited":"🟣","scheduled":"🟠","published":"🟢"}
    with col_a:
        st.subheader("Content Pipeline")
        for status in STATUSES:
            group = [e for e in entries if e.status == status]
            if group:
                st.markdown(f"**{ICONS.get(status,'')} {status.upper()}** ({len(group)})")
                for e in group:
                    st.markdown(f"&nbsp;&nbsp;&nbsp;`{e.id}` {e.topic[:55]} — *{e.target_publish_date}*")
    with col_b:
        st.subheader("Due This Week")
        if this_week:
            for e in this_week:
                st.markdown(f"**{e.target_publish_date}**\n\n{e.topic[:45]}")
                st.caption(f"{e.skill_path} · {e.status}")
                st.markdown("---")
        else:
            st.info("No videos due this week.")
        if st.button("+ Add Topic"):
            st.session_state["quick_add"] = True

    if st.session_state.get("quick_add"):
        with st.form("quick_add_form"):
            q_topic = st.text_input("Topic")
            q_path  = st.selectbox("Skill Path", SKILL_PATHS)
            q_date  = st.date_input("Target Publish Date", value=date.today())
            if st.form_submit_button("Add"):
                cal.add(q_topic, skill_path=q_path, target_publish_date=str(q_date))
                st.success(f"Added: {q_topic}")
                st.session_state["quick_add"] = False
                st.rerun()


# ── GENERATE VIDEO ────────────────────────────────────────────────────────────
elif page == "🎬 Generate Video":
    st.header("🎬 Generate Video Content")
    st.caption("Enter a topic — the pipeline generates script, slides, thumbnail, metadata, and optionally an MP4 video.")

    with st.form("generate_form"):
        topic      = st.text_input("Video Topic *", placeholder="e.g. Vector Databases for AI Engineers")
        col1, col2 = st.columns(2)
        length     = col1.slider("Target Length (minutes)", 5, 30, cfg.DEFAULT_VIDEO_LENGTH)
        skill_path = col2.selectbox("Skill Path", SKILL_PATHS)

        col3, col4, col5 = st.columns(3)
        skip_research = col3.checkbox("Skip Research (faster)")
        no_slides     = col4.checkbox("Skip Slides (faster)")
        add_to_cal    = col5.checkbox("Add to Calendar", value=True)

        st.markdown("---")
        st.markdown("**🎬 Auto Video Generation** — creates MP4 from slides + AI voice (needs ffmpeg + edge-tts)")
        col6, col7 = st.columns(2)
        gen_video  = col6.checkbox("Generate MP4 video automatically")
        voice      = col7.selectbox("TTS Voice",
                        ["male_indian","female_indian","male_us","female_us","male_uk"],
                        help="male_indian = en-IN-PrabhatNeural (Indian English, recommended)")

        st.markdown("**🎥 Screen Recording (optional)** — replaces the code slide with your real demo")
        st.caption("Record your demo in OBS Studio (free), save as .mp4, then paste the path below.")
        screen_rec_path = st.text_input(
            "Screen recording file path",
            placeholder="C:/Recordings/fabric_demo.mp4",
            help="Leave blank to use the auto-generated code slide instead.",
        )

        submitted = st.form_submit_button("🚀 Generate", use_container_width=True)

    if submitted and topic:
        # Check whichever provider is configured — not necessarily Claude
        from pipeline import llm_client as _lc
        _status = _lc.provider_status()
        _provider = cfg.LLM_PROVIDER.lower()
        _ready = _status.get(_provider, False)
        if not _ready:
            st.error(
                f"LLM provider **{_provider}** is not configured or not reachable. "
                f"Check your `.env` file and make sure the API key is set for `LLM_PROVIDER={_provider}`."
            )
        else:
            out_dir = cfg.OUTPUT_DIR / slug(topic) / str(date.today())
            out_dir.mkdir(parents=True, exist_ok=True)
            progress    = st.progress(0)
            status_text = st.empty()
            try:
                from pipeline.research import research_topic
                from pipeline.script_generator import generate_script
                from pipeline.slides_generator import generate_slides
                from pipeline.thumbnail_generator import generate_thumbnail
                from pipeline.metadata_generator import generate_metadata

                research = None
                if not skip_research:
                    status_text.info("🔍 Researching topic...")
                    research = research_topic(topic, length)
                    (out_dir / f"{slug(topic)}_research.txt").write_text(research.summary(), encoding="utf-8")
                progress.progress(15)

                status_text.info("✍️ Generating script...")
                script = generate_script(topic, research=research, video_length=length)
                (out_dir / f"{slug(topic)}_script.txt").write_text(script.to_text(), encoding="utf-8")
                progress.progress(35)

                slides_path = out_dir / f"{slug(topic)}_slides.pptx"
                if not no_slides:
                    status_text.info("📊 Building slide deck...")
                    generate_slides(script, output_path=slides_path)
                progress.progress(55)

                status_text.info("🖼️ Creating thumbnail...")
                title_text = script.title_options[0] if script.title_options else topic
                generate_thumbnail(topic, main_text=title_text,
                                   output_path=out_dir / f"{slug(topic)}_thumbnail.png")
                progress.progress(70)

                status_text.info("🏷️ Generating metadata...")
                metadata = generate_metadata(topic, script=script, research=research)
                (out_dir / f"{slug(topic)}_metadata.txt").write_text(metadata.to_text(), encoding="utf-8")
                progress.progress(85)

                if add_to_cal:
                    entry = cal.add(topic, skill_path=skill_path, target_length_min=length)
                    cal.update_status(entry.id, "scripted", title=title_text,
                                      output_dir=str(out_dir), tags=metadata.tags)

                video_path = None
                if gen_video:
                    if not ffmpeg_available():
                        st.warning(
                            "ffmpeg not found — video skipped.\n\n"
                            "ffmpeg is installed but may not be on PATH in this terminal session. Fix:\n"
                            "1. Press Ctrl+C to stop the app\n"
                            "2. Close this terminal completely\n"
                            "3. Open a NEW terminal and run `streamlit run app.py` again\n\n"
                            "Or install: `winget install Gyan.FFmpeg`"
                        )
                    elif not slides_path.exists():
                        st.warning("Slides file missing — uncheck 'Skip Slides' and regenerate.")
                    else:
                        status_text.info("🎬 Generating video — this takes 2-5 minutes...")
                        os.environ["TTS_VOICE"] = voice
                        from pipeline.video_generator import generate_video as gen_vid
                        rec_path = Path(screen_rec_path.strip()) if screen_rec_path.strip() else None
                        video_result = gen_vid(
                            script=script,
                            pptx_path=slides_path,
                            output_path=out_dir / f"{slug(topic)}_video.mp4",
                            voice=voice,
                            screen_recording=rec_path,
                        )
                        if video_result is None:
                            st.warning("Video generation returned no result. Check the terminal for errors.")
                        elif video_result.success and video_result.output_path:
                            video_path = video_result.output_path
                            if add_to_cal:
                                cal.update_status(topic, "recorded")
                        else:
                            st.warning(f"Video generation error: {video_result.error}")

                progress.progress(100)
                status_text.success(
                    f"✅ Complete! Video: {video_path.name}" if video_path else "✅ Generation complete!")

                if video_path and video_path.exists():
                    st.markdown("### 🎬 Generated Video")
                    st.video(str(video_path))
                    with open(video_path, "rb") as vf:
                        st.download_button("⬇️ Download Video (.mp4)", data=vf,
                                           file_name=video_path.name, mime="video/mp4",
                                           use_container_width=True)
                    st.markdown("---")

                tab_script, tab_meta, tab_titles = st.tabs(["📄 Script Preview","🏷️ Metadata","🎯 Titles"])
                with tab_script:
                    st.text_area("Script (first 3000 chars)", script.full_script[:3000], height=400)
                with tab_meta:
                    st.text_area("Description", metadata.description, height=150)
                    st.write("**Tags:**", ", ".join(metadata.tags))
                    st.write("**Hashtags:**", " ".join(metadata.hashtags))
                    st.text_area("Community Poll", metadata.community_post_poll, height=120)
                    st.text_area("Quick Tip", metadata.community_post_tip, height=80)
                with tab_titles:
                    for i, t in enumerate(metadata.titles or script.title_options):
                        st.markdown(f"**{i+1}.** {t}")

                st.download_button("⬇️ Download All Files (.zip)",
                                   data=zip_dir(out_dir),
                                   file_name=f"{slug(topic)}_content_package.zip",
                                   mime="application/zip", use_container_width=True)
            except Exception as e:
                st.error(f"Pipeline error: {e}")
                progress.empty()
    elif submitted:
        st.warning("Please enter a video topic.")


# ── CONTENT CALENDAR ──────────────────────────────────────────────────────────
elif page == "📅 Content Calendar":
    st.header("📅 Content Calendar")
    ICONS = {"planned":"⬜","scripted":"🔵","recorded":"🟡","edited":"🟣","scheduled":"🟠","published":"🟢"}
    filter_status = st.selectbox("Filter by status", ["All"] + STATUSES)
    entries = cal.list_all(None if filter_status == "All" else filter_status)

    if entries:
        import pandas as pd
        rows = [{"ID":e.id,"Topic":e.topic,"Skill Path":e.skill_path,"Format":e.format,
                 "Status":f"{ICONS.get(e.status,'')} {e.status}","Publish Date":e.target_publish_date}
                for e in sorted(entries, key=lambda x: x.target_publish_date)]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No entries yet. Generate your first video above.")

    st.markdown("---")
    st.subheader("Update Status")
    with st.form("update_status_form"):
        entry_id   = st.text_input("Entry ID")
        new_status = st.selectbox("New Status", STATUSES)
        video_id   = st.text_input("YouTube Video ID (optional)")
        if st.form_submit_button("Update"):
            kwargs = {}
            if video_id:
                kwargs["video_id"]  = video_id
                kwargs["video_url"] = f"https://youtube.com/watch?v={video_id}"
            cal.update_status(entry_id, new_status, **kwargs)
            st.success(f"Updated {entry_id} to '{new_status}'")
            st.rerun()


# ── WEEKLY BATCH ──────────────────────────────────────────────────────────────
elif page == "⚡ Weekly Batch":
    st.header("⚡ Weekly Batch Run")
    st.caption("Run every Sunday — generates a full week of content at once.")

    from batch_run import DEFAULT_TOPICS
    existing = {e.topic.lower() for e in cal.list_all()}
    available = [(t,sp,fmt,ln) for t,sp,fmt,ln in DEFAULT_TOPICS if t.lower() not in existing]

    st.subheader("Available Topics from 90-Day Calendar")
    selected = []
    for i, (t,sp,fmt,ln) in enumerate(available[:10]):
        col_a, col_b = st.columns([0.5, 3.5])
        if col_a.checkbox("", key=f"t{i}", value=(i<5)):
            selected.append((t,sp,fmt,ln))
        col_b.markdown(f"**{t}**\n\n`{sp}` · {ln} min · {fmt}")

    if not available:
        st.success("All default topics already in calendar.")

    st.markdown("---")
    custom = st.text_area("Add custom topics (one per line)", height=80)
    if custom.strip():
        for line in custom.strip().split("\n"):
            if line.strip():
                selected.append((line.strip(), "AI & LLM Engineering", "concept", cfg.DEFAULT_VIDEO_LENGTH))

    col1,col2,col3 = st.columns(3)
    no_slides     = col1.checkbox("Skip Slides")
    skip_research = col2.checkbox("Skip Research")
    dry_run       = col3.checkbox("Dry Run")

    if st.button(f"🚀 Generate {len(selected)} Topics", disabled=not selected, use_container_width=True):
        if not cfg.ANTHROPIC_API_KEY and not dry_run:
            st.error("ANTHROPIC_API_KEY not set.")
        else:
            from batch_run import run_topic, _next_publish_slots
            slots = _next_publish_slots(len(selected))
            prog  = st.progress(0)
            for i, (t,sp,fmt,ln) in enumerate(selected):
                st.info(f"Processing {i+1}/{len(selected)}: {t[:50]}")
                run_topic(t, sp, fmt, ln, slots[i], no_slides, skip_research, dry_run)
                prog.progress((i+1)/len(selected))
            st.success(f"Batch complete — {len(selected)} topics generated!")


# ── SHORTS CLIPPER ────────────────────────────────────────────────────────────
elif page == "✂️ Shorts Clipper":
    st.header("✂️ Shorts Clipper")
    st.caption("Extract a 60-second vertical Short from your recorded long-form video.")
    st.info("Requires ffmpeg. Run: winget install Gyan.FFmpeg")

    with st.form("shorts_form"):
        video_path_str = st.text_input("Video file path", placeholder="C:/Videos/my_recording.mp4")
        topic_short    = st.text_input("Topic (for text overlay)", placeholder="Vector Databases Explained")
        col1, col2     = st.columns(2)
        start_sec      = col1.number_input("Start time (seconds)", min_value=0, value=60)
        duration_sec   = col2.number_input("Duration (seconds)", min_value=10, max_value=58, value=58)
        add_overlay    = st.checkbox("Add text overlay", value=True)

        if st.form_submit_button("✂️ Create Short"):
            vp = Path(video_path_str)
            if not vp.exists():
                st.error(f"File not found: {vp}")
            else:
                from pipeline.shorts_clipper import clip_short
                r = clip_short(source_video=vp, start_sec=int(start_sec),
                               duration_sec=int(duration_sec), topic=topic_short,
                               add_text_overlay=add_overlay)
                if r.success:
                    st.success(f"Short created: {r.output_path}")
                else:
                    st.error(f"Failed: {r.error}")


# ── SETTINGS ──────────────────────────────────────────────────────────────────
elif page == "⚙️ Settings":
    st.header("Settings")
    from pipeline.llm_client import (RECOMMENDED_MODELS, provider_status,
                                      list_ollama_models, get_provider, get_model)

    # ── LLM Provider ──────────────────────────────────────────────────────────
    st.subheader("LLM Provider")
    st.caption("Choose your AI model provider. Groq is free and recommended to start.")

    status = provider_status()
    PROVIDER_LABELS = {
        "groq":       "Groq (FREE — Llama 3.3 70B)",
        "ollama":     "Ollama (FREE — runs locally)",
        "openrouter": "OpenRouter (free credits)",
        "together":   "Together AI (cheap paid)",
        "claude":     "Anthropic Claude (paid, best quality)",
    }
    provider_icons = {k: ("✅" if v else "⚠️") for k,v in status.items()}
    provider_options = list(PROVIDER_LABELS.keys())
    current_provider = get_provider()
    try:
        provider_idx = provider_options.index(current_provider)
    except ValueError:
        provider_idx = 0

    provider_col, model_col = st.columns(2)
    selected_provider = provider_col.selectbox(
        "Provider",
        options=provider_options,
        format_func=lambda p: f"{provider_icons.get(p,'')} {PROVIDER_LABELS.get(p, p)}",
        index=provider_idx,
    )

    # Dynamic model list per provider
    available_models = list(RECOMMENDED_MODELS.get(selected_provider, {}).keys())
    if selected_provider == "ollama":
        ollama_local = list_ollama_models()
        if ollama_local:
            available_models = ollama_local + [m for m in available_models if m not in ollama_local]

    current_model = get_model()
    try:
        model_idx = available_models.index(current_model)
    except ValueError:
        model_idx = 0

    selected_model = model_col.selectbox(
        "Model",
        options=available_models if available_models else ["(no models — set provider API key first)"],
        index=model_idx,
        format_func=lambda m: f"{m}  —  {RECOMMENDED_MODELS.get(selected_provider,{}).get(m,'')}",
    )

    # Provider-specific API key field
    key_labels = {
        "groq":       ("GROQ_API_KEY", "Get free key at console.groq.com", False),
        "ollama":     (None, "No API key needed — just install Ollama and run: ollama pull llama3.2", False),
        "openrouter": ("OPENROUTER_API_KEY", "Get free credits at openrouter.ai", False),
        "together":   ("TOGETHER_API_KEY", "Sign up at api.together.ai", False),
        "claude":     ("ANTHROPIC_API_KEY", "Get key at console.anthropic.com", True),
    }
    key_env, key_hint, is_paid = key_labels.get(selected_provider, (None, "", False))

    if key_env:
        current_key_value = os.getenv(key_env, "")
        st.text_input(key_env, type="password",
                      value="set" if current_key_value else "",
                      placeholder=key_hint,
                      key=f"key_{selected_provider}")
        if not current_key_value:
            st.info(f"📋 {key_hint}")
    else:
        st.info(f"ℹ️ {key_hint}")

    st.markdown("---")
    # ── Other settings ────────────────────────────────────────────────────────
    st.subheader("Other Settings")
    with st.form("settings_form"):
        yt_api  = st.text_input("YOUTUBE_API_KEY (optional)", value=cfg.YOUTUBE_API_KEY)
        vid_len = st.slider("Default Video Length (min)", 5, 30, cfg.DEFAULT_VIDEO_LENGTH)
        tts_eng = st.selectbox("TTS Engine", ["edge_tts","gtts","pyttsx3","elevenlabs"])
        out_dir = st.text_input("Output Directory", value=str(cfg.OUTPUT_DIR))

        if st.form_submit_button("Save All Settings"):
            key_value = st.session_state.get(f"key_{selected_provider}", "")
            env_path = Path(".env")
            existing = {}
            if env_path.exists():
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    if "=" in line and not line.startswith("#"):
                        k,_,v = line.partition("=")
                        existing[k.strip()] = v.strip()

            updates = {
                "LLM_PROVIDER": selected_provider,
                "LLM_MODEL": selected_model if selected_model != available_models[0] else "",
                "YOUTUBE_API_KEY": yt_api,
                "DEFAULT_VIDEO_LENGTH": str(vid_len),
                "TTS_ENGINE": tts_eng,
                "OUTPUT_DIR": out_dir,
                "CHANNEL_NAME": cfg.CHANNEL_NAME,
                "CHANNEL_HANDLE": cfg.CHANNEL_HANDLE,
            }
            if key_env and key_value and key_value != "set":
                updates[key_env] = key_value

            existing.update(updates)
            lines = [f"{k}={v}" for k,v in existing.items()]
            env_path.write_text("\n".join(lines), encoding="utf-8")
            st.success("Settings saved! Restart the app to apply changes.")

    st.markdown("---")
    st.subheader("Free B-roll (Pexels)")
    st.caption("Pexels provides free stock video for your B-roll transitions. Get a free API key at pexels.com/api")
    pexels_key = os.getenv("PEXELS_API_KEY", "")
    col_px1, col_px2 = st.columns([2, 1])
    pexels_input = col_px1.text_input(
        "PEXELS_API_KEY",
        type="password",
        value="set" if pexels_key else "",
        placeholder="Paste your free Pexels API key",
    )
    col_px2.markdown("<br>", unsafe_allow_html=True)
    if col_px2.button("Save Pexels Key"):
        if pexels_input and pexels_input != "set":
            env_path = Path(".env")
            lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
            lines = [l for l in lines if not l.startswith("PEXELS_API_KEY")]
            lines.append(f"PEXELS_API_KEY={pexels_input}")
            env_path.write_text("\n".join(lines), encoding="utf-8")
            st.success("Pexels key saved — restart app to apply.")
    if not pexels_key:
        st.info("Without a Pexels key, B-roll is skipped and slides are used throughout. "
                "The key is completely free — no credit card needed.")

    st.markdown("---")
    st.subheader("System Status")

    ffmpeg_path = find_ffmpeg()
    lo_path     = (shutil.which("soffice") or
                   (r"C:\Program Files\LibreOffice\program\soffice.exe"
                    if Path(r"C:\Program Files\LibreOffice\program\soffice.exe").exists() else None))

    checks = {
        "Anthropic API key":    (bool(cfg.ANTHROPIC_API_KEY), ""),
        "YouTube API key":      (bool(cfg.YOUTUBE_API_KEY), "optional"),
        "ffmpeg":               (bool(ffmpeg_path), ffmpeg_path or "not found — run: winget install Gyan.FFmpeg"),
        "LibreOffice (slides)": (bool(lo_path), lo_path or "optional — run: winget install LibreOffice.LibreOffice"),
        "edge-tts":             (False, "run: pip install edge-tts"),
        "Output directory":     (cfg.OUTPUT_DIR.exists(), str(cfg.OUTPUT_DIR)),
    }
    try:
        import edge_tts  # noqa
        checks["edge-tts"] = (True, "installed")
    except ImportError:
        pass

    for name, (ok, detail) in checks.items():
        if ok:
            st.success(f"✓ {name}  —  {detail}" if detail else f"✓ {name}")
        else:
            st.error(f"✗ {name}  —  {detail}")

    if not ffmpeg_path:
        st.markdown("---")
        st.markdown("**ffmpeg fix:** If `winget install ffmpeg` succeeded but it's still not found, "
                    "close this terminal, open a new one, and restart the app.")
        st.code("winget install Gyan.FFmpeg")
