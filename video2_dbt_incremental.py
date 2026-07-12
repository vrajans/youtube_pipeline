"""
video2_dbt_incremental.py — Video #2: dbt Incremental Models

Topic: "dbt Incremental Models: Stop Running Full Refreshes Every Night"

WHY THIS TOPIC IS VIRAL:
- dbt is in 60%+ of data engineering job postings in 2026
- "incremental models" is the #1 most-asked dbt interview question
- It directly solves a pain every data engineer has hit (slow nightly runs)
- Natural follow-up to SQL window functions (SQL → dbt pipeline)
- Specific, actionable, beginner-friendly but career-impacting

Run:
    cd C:\\Projects\\youtube_pipeline
    python video2_dbt_incremental.py

Output: output/dbt_incremental/video/dbt_incremental.mp4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pipeline.script_generator import ScriptResult
from pipeline.video_generator import generate_video

TOPIC  = "dbt Incremental Models Every Data Engineer Must Know"
LENGTH = 13

SCRIPT_TEXT = """
TITLES:
1. dbt Incremental Models: Stop Rebuilding 50 Million Rows Every Night
2. Why Your dbt Job Runs for 3 Hours (And How to Fix It in 20 Minutes)
3. dbt Incremental Models in 13 Minutes — append, merge, delete+insert
4. The One dbt Trick That Cut Our Warehouse Bill by 70%
5. dbt Incremental Models: What No Tutorial Ever Explains About unique_key

## HOOK

Your dbt job runs every night. It takes three hours. Your boss is asking why
the dashboard is stale at 9am. You're rebuilding 50 million rows of data
from scratch — every single night — for a table where maybe 50,000 rows
actually changed.

I've been there. I'm Varath, and today I'm going to show you exactly how
incremental models work in dbt — not just the syntax, but the mental model
behind it — so you can cut your pipeline run time by 60 to 90 percent.

## CONCEPT

In dbt, a model is a SELECT statement. By default, dbt runs it as a table
materialization — it drops the old table and rebuilds it completely from scratch.
For a million-row table? Fine. For 50 million rows with joins across three other
tables? That's your 3-hour job.

An incremental model changes the question. Instead of "rebuild everything,"
it asks: what data is NEW since the last run? It filters to just those rows
and either appends them or merges them into the existing table.

The result? A job that processes 50,000 rows instead of 50 million. Same output.
One-tenth the cost.

## PROCESS

Step 1: Add the materialization config
Set materialized='incremental' in your model's config block.

Step 2: Add the is_incremental() filter
Wrap your WHERE clause with if is_incremental() — this is the filter that tells dbt
to only grab new rows on incremental runs. On the first run, dbt ignores it and
builds the full table.

Step 3: Choose your unique_key
Set unique_key to the column that identifies a row — like order_id or event_id.
dbt uses this to merge updated rows instead of duplicating them.

Step 4: Pick your incremental strategy
append just adds new rows. merge upserts — insert new, update existing.
delete+insert is safer for out-of-order data. Your choice depends on your data.

## TOOLS/DEMO

Strategy 1: append
No unique_key. Just adds new rows each run.
Best for: immutable event logs where rows never change.
Risk: duplicates if you re-run — use this only when you're sure rows won't repeat.

Strategy 2: merge (most common)
Requires unique_key. Inserts new rows, updates existing ones.
Best for: orders, customers, transactions where records can be updated.
The dbt default on Snowflake, BigQuery, and Databricks.

Strategy 3: delete+insert
Deletes all rows matching unique_key, then re-inserts.
Best for: partitioned tables and late-arriving data.
Safer than merge when dealing with date partitions.

Strategy 4: insert_overwrite
Overwrites entire partitions of data.
Best for: date-partitioned tables where each day is rebuilt.
Fastest option on BigQuery — one atomic operation per partition.

## PITFALLS

Pitfall 1: Not setting unique_key — you'll get silent duplicates on re-runs.
The merge strategy does nothing useful without unique_key. Every tutorial
skips this warning. Don't skip it in production.

Pitfall 2: Forgetting late-arriving data — if an event arrives 3 days late
and your filter is updated_at > last_run, you miss it forever.
Fix: use a lookback window: updated_at >= dateadd(day, -3, last_run_date).

Pitfall 3: Using is_incremental() in CTEs — the filter must be in the final
SELECT or in a subquery that feeds directly into it. Put it in a CTE and
dbt may not apply it correctly. Always test with dbt run --full-refresh first.

## REAL WORLD EXAMPLE

At a retail company I worked with, the nightly orders table rebuild took 4.5 hours
on Snowflake — processing 200 million historical rows every night.

We added incremental materialization with merge strategy and a unique_key on
order_id, filtering by updated_at > this_model's max updated_at.

First incremental run: 14 minutes. Warehouse credits dropped 68% overnight.
The 9am dashboard started showing data by 6am instead.

Same model. Same output. We just stopped rebuilding what didn't change.

## TAKEAWAYS

1. Incremental models only process new or changed rows — this is the entire secret.
2. unique_key turns append into merge — always set it when rows can be updated.
3. The is_incremental() macro is your filter guard — it's ignored on first run.
4. Late-arriving data needs a lookback window — add 2-3 days to your filter.
5. Test with --full-refresh first, then switch to incremental in production.

## NEXT TOPIC

dbt tests and data quality — how to catch broken data before your dashboard does.
"""

TITLE_OPTIONS = [
    "dbt Incremental Models: Stop Rebuilding 50 Million Rows Every Night",
    "Why Your dbt Job Runs for 3 Hours (And How to Fix It in 20 Minutes)",
    "dbt Incremental Models in 13 Minutes — append, merge, delete+insert",
    "The One dbt Trick That Cut Our Warehouse Bill by 70%",
    "dbt Incremental Models: What No Tutorial Explains About unique_key",
]

script = ScriptResult(topic=TOPIC, video_length=LENGTH)
script.full_script   = SCRIPT_TEXT
script.title_options = TITLE_OPTIONS
script.hook          = "Your dbt job rebuilds 50 million rows every night. It takes 3 hours. Today I'll show you how to fix that in 20 minutes."
script.estimated_word_count = len(SCRIPT_TEXT.split())

SLIDE_CONTENT = {
    "title_option": TITLE_OPTIONS[0],
    "hook_stat": "dbt is now required in 60% of data engineering job listings — and incremental models are the most-asked interview question about it",
    "agenda": [
        "Why full-refresh models destroy your warehouse budget every night",
        "The incremental mental model — what actually changes between runs",
        "All 4 strategies: append, merge, delete+insert, insert_overwrite",
        "The unique_key trap that causes silent duplicates in production",
        "Late-arriving data: the lookback window pattern every team needs",
    ],
    "concept_title": "How Incremental Models Work",
    "concept_bullets": [
        "Default dbt models drop + rebuild the entire table from scratch every run",
        "Incremental models ask: what rows are NEW since the last run?",
        "is_incremental() macro filters to only those rows — first run builds full table",
        "Result: process 50K rows instead of 50M — same output, fraction of the cost",
        "The warehouse never touches rows that haven't changed since yesterday",
    ],
    "concept_note": "On the very first run, dbt ignores the is_incremental() filter and builds the full table. Every subsequent run only touches new or updated rows.",
    "process_steps": [
        "Config: Set materialized='incremental' in your model config block",
        "Filter: Add is_incremental() WHERE clause to select only new rows",
        "Key: Set unique_key so dbt knows how to merge updated rows",
        "Strategy: Choose append / merge / delete+insert based on your data pattern",
    ],
    "before_label": "Full refresh (default)",
    "before_code": [
        "-- Default: rebuilds ALL 50M rows every night",
        "{{ config(materialized='table') }}",
        "",
        "SELECT",
        "  order_id,",
        "  customer_id,",
        "  order_total,",
        "  updated_at",
        "FROM {{ source('raw', 'orders') }}",
        "-- Processes 50M rows. Costs $400/night.",
    ],
    "after_label": "Incremental model",
    "after_code": [
        "{{ config(",
        "  materialized='incremental',",
        "  unique_key='order_id'",
        ") }}",
        "",
        "SELECT order_id, customer_id, order_total, updated_at",
        "FROM {{ source('raw', 'orders') }}",
        "{% if is_incremental() %}",
        "  WHERE updated_at > (SELECT max(updated_at) FROM {{ this }})",
        "{% endif %}",
        "-- Processes 50K rows. Costs $6/night.",
    ],
    "code_title": "Merge Strategy + Late-Arriving Data Lookback",
    "code_lines": [
        "{{ config(",
        "  materialized='incremental',",
        "  unique_key='order_id',",
        "  incremental_strategy='merge'",
        ") }}",
        "",
        "SELECT order_id, customer_id, order_total, status, updated_at",
        "FROM {{ source('raw', 'orders') }}",
        "",
        "{% if is_incremental() %}",
        "  -- 3-day lookback catches late-arriving data",
        "  WHERE updated_at >= (",
        "    SELECT dateadd(day, -3, max(updated_at))",
        "    FROM {{ this }}",
        "  )",
        "{% endif %}",
    ],
    "code_caption": "The lookback window is non-negotiable in production — late data arrives 2-3 days later in real pipelines",
    "pitfalls": [
        "No unique_key with merge — silent duplicates on every re-run; rows multiply until your BI tool shows wrong totals",
        "Missing lookback window — late-arriving events (delayed webhooks, retried API calls) are permanently excluded from history",
        "is_incremental() in a CTE — dbt may not apply the filter correctly; always put it in the final SELECT subquery",
    ],
    "impact_stats": [
        ("68%", "warehouse credit reduction — retail company switching 200M-row orders table to incremental merge"),
        ("4.5h → 14m", "nightly pipeline runtime after switching from full-refresh to incremental on Snowflake"),
        ("60%+", "of data engineering job postings in 2026 require dbt — incremental is the top interview topic"),
    ],
    "key_takeaways": [
        "Incremental models only process new or changed rows — this is the entire secret to fast pipelines",
        "Always set unique_key when rows can be updated — without it, merge silently duplicates data",
        "is_incremental() is ignored on first run — dbt automatically builds full table initially",
        "Late-arriving data needs a lookback window — add dateadd(day, -3, max(updated_at)) to your filter",
        "Test with dbt run --full-refresh first, then let subsequent runs go incremental in production",
    ],
    "next_topic": "dbt tests and data quality — catch broken data before your dashboard does",
}

# ── Pre-written narrations — guarantees 11+ min runtime, no LLM needed ──────────
# Slide order: 1=Title, 2=Agenda, 3=Before/After, 4=Concept, 5=Process,
#              6=Code, 7=Pitfalls, 8=Impact, 9=Takeaways, 10=CTA
NARRATIONS = [
    # Slide 1 — Title (~60 words)
    """Your dbt job runs every night. It takes three hours. Your boss is asking why the dashboard
is still stale at 9am. Here's what's actually happening: you're rebuilding fifty million rows
of historical data from scratch, every single night, when maybe fifty thousand rows actually
changed. I'm Varath, and in the next thirteen minutes I'll show you exactly how to fix that —
cut your pipeline runtime by 60 to 90 percent. Let's go.""",

    # Slide 2 — Agenda (~65 words)
    """Here's what we're covering. We'll start with why the default dbt full-refresh is silently
destroying your warehouse budget every night. Then the incremental mental model — what
actually changes between runs and how dbt only touches those rows. We'll walk through all
four incremental strategies: append, merge, delete plus insert, and insert overwrite. Then
the unique_key trap that causes silent duplicates in production. And the lookback window
pattern that every team eventually needs.""",

    # Slide 3 — Before/After (~185 words)
    """Here's the before and after, in real dbt code. On the left: the default table materialization.
It works. It runs. And every night it processes all fifty million rows in your orders table,
whether they changed or not. That one line — materialized equals table — is costing you
four hundred dollars a night in warehouse credits.

On the right: add three things. Change materialized to incremental. Add a unique_key of
order_id. Wrap your WHERE clause in an is_incremental check. That's it. Now instead of
rebuilding fifty million rows, dbt asks: what orders have an updated_at timestamp newer
than the last run? Processes those fifty thousand rows. Same output table. Same data.
Six dollars a night instead of four hundred.

That's not an edge case or an optimization trick. That's just not rebuilding what didn't
change. The savings come directly from the WHERE clause you added — dbt runs your SELECT
against the database, filters to new rows, then either appends or merges them into the
existing table. The rest of the data stays exactly where it is.""",

    # Slide 4 — Concept (~215 words)
    """Let's make sure the mental model is clear, because this is where most dbt tutorials
skip a step.

A default dbt model is a SELECT statement that runs as a table materialization. When dbt
runs it, it executes the SQL, drops the existing table, and recreates it from scratch.
Every row. Every join. Every aggregation. From zero. Every run.

An incremental model is the same SELECT statement, but with a guard clause. The guard is
the is_incremental() macro. When dbt detects that the target table already exists, it
evaluates the is_incremental block as true and applies your filter. Your SELECT now returns
only the new rows since the last run.

On the very first run, dbt ignores is_incremental entirely — there's no existing table to
compare against, so it builds the full table from scratch. That's the right behavior.
Every subsequent run, the filter kicks in.

The unique_key setting tells dbt what to do with the filtered rows once it has them.
Without unique_key, dbt just appends them — fast, but you get duplicates on re-runs.
With unique_key set to order_id, dbt merges them — new rows insert, updated rows overwrite
the existing record. That's the behavior you almost always want in production.

The warehouse only reads and writes the rows that changed. Everything else is untouched.""",

    # Slide 5 — Process Steps (~155 words)
    """Four steps to convert any full-refresh model to incremental.

Step one: change the config. In your model's config block, set materialized to incremental.
That single change tells dbt to use the incremental code path on all future runs.

Step two: add the filter. Wrap a WHERE clause around your new-row logic inside an
if is_incremental block. The most common pattern is: WHERE updated_at is greater than
SELECT max updated_at FROM this. The word "this" is a dbt macro that resolves to the
current model's table name.

Step three: set unique_key. In the config block, add unique_key equal to whatever column
uniquely identifies a row. For orders tables, that's order_id. For events, it might be
a composite of user_id and event_timestamp.

Step four: pick your strategy. The default is merge on most warehouses. Choose append only
if rows truly never change. Use delete plus insert for partitioned tables where you want
to replace entire date partitions cleanly.""",

    # Slide 6 — Code walkthrough (~235 words)
    """Let's walk through the production-ready version with two additions most tutorials skip.

The config block has three settings: materialized incremental, unique_key of order_id,
and incremental_strategy of merge. The strategy is explicit here — don't leave it to
the warehouse default, because the default differs between Snowflake, BigQuery, and
Databricks.

The SELECT is standard: pull order_id, customer_id, order_total, status, and updated_at
from the raw orders source.

Then the is_incremental block. The filter uses dateadd day minus 3 against the max
updated_at in the existing table. That minus three is the lookback window. Without it,
you'd filter to strictly after the last run timestamp. That sounds right. The problem is
late-arriving data — events from upstream systems that are delayed by retries, API
failures, or timezone offsets. A webhook event that fired three days ago might hit your
raw table tonight. Without the lookback window, it looks like it arrived before the last
run and gets excluded forever.

The lookback window means on each run, you reprocess the last three days of data.
On a merge strategy with unique_key, that just updates the existing rows — no duplicates.
The cost is minimal: three days times fifty thousand rows per day is still one-tenth of
fifty million.

This is the pattern I put in every incremental model now. It's two extra words in the
WHERE clause and it's saved my teams from silent data loss more times than I can count.""",

    # Slide 7 — Pitfalls (~190 words)
    """Three mistakes that will burn you in production.

First: no unique_key with merge strategy. This is the most common. If you set
incremental_strategy to merge but forget unique_key, dbt falls back to append. Every
re-run inserts duplicate rows. Your counts are wrong. Your BI tool shows wrong totals.
And it happens silently — no error, no warning, just multiplying rows. Always set
unique_key when rows can be updated.

Second: missing the lookback window. Late-arriving data is a real problem in production.
Webhooks retry. APIs backfill. Event logs have delayed delivery. If your filter is strictly
greater than last run timestamp, those late events get excluded permanently. They existed
in raw, they just arrived after your window closed. The fix is one line: subtract two or
three days from your max updated_at before comparing. Small cost, permanent protection.

Third: putting is_incremental inside a CTE. The filter must be in the final SELECT or in
a subquery that feeds directly into it. If you nest it inside a CTE, dbt may compile
the SQL in a way that applies the filter at the wrong level. Always put is_incremental
in the innermost WHERE clause that touches your source table, and test with
dbt run dash dash full-refresh before promoting to production.""",

    # Slide 8 — Business Impact (~160 words)
    """Three numbers that will make this concrete.

Sixty-eight percent. That's the warehouse credit reduction at a retail company I worked
with. They had a 200-million-row orders table rebuilding every night on Snowflake. Full
refresh, all 200 million rows, every run. We added incremental materialization with merge
strategy and a unique_key on order_id. First incremental run: 14 minutes instead of
4.5 hours. Credits dropped 68 percent within the first week. Same data quality, no changes
to downstream queries, no changes to the BI layer.

4.5 hours to 14 minutes. That's the pipeline runtime change. The dashboard that used to be
stale until 9am was showing fresh data by 6am.

60 percent plus. That's how many data engineering job postings in 2026 require dbt.
Not prefer — require. And incremental models are consistently the most-asked interview
topic. You'll be asked to explain is_incremental, unique_key, and the merge strategy.
Now you can.""",

    # Slide 9 — Takeaways (~140 words)
    """Five things to remember.

One: incremental models only process new or changed rows. That's the entire secret to fast
pipelines. Not clever SQL. Not caching. Just not rebuilding what didn't change.

Two: always set unique_key when rows can be updated. Without it, merge silently becomes
append, and you get duplicates that multiply with every re-run.

Three: is_incremental is ignored on the first run. dbt automatically builds the full table
initially. You don't need to handle first-run logic yourself — the macro handles it.

Four: late-arriving data needs a lookback window. Add dateadd day minus 2 or 3 to your
max updated_at filter. It's a tiny cost that prevents permanent data loss.

Five: test with dbt run dash dash full-refresh before switching to incremental in production.
That verifies your SELECT is correct end-to-end before the incremental logic takes over.""",

    # Slide 10 — CTA (~60 words)
    """If this saved you hours of pipeline debugging, hit subscribe. I post every week —
one production skill, real code, no fluff. Next week we're covering dbt tests and data
quality checks — how to catch broken data before your dashboard does, and the three test
types that catch 90 percent of production data issues. See you there.""",
]


if __name__ == "__main__":
    from pipeline.config import cfg
    from pipeline.utils import ffmpeg_available

    if not ffmpeg_available():
        print("ERROR: ffmpeg not found. Run: winget install Gyan.FFmpeg")
        import sys; sys.exit(1)

    out_dir = Path("output") / "dbt_incremental"
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "script.txt").write_text(script.to_text(), encoding="utf-8")
    print(f"Script saved: {out_dir}/script.txt")
    print(f"Word count: {script.estimated_word_count}")
    print()
    print("Generating video — this takes 3-5 minutes...")

    result = generate_video(
        script=script,
        output_path=out_dir / "video" / "dbt_incremental.mp4",
        voice="male_indian",
        next_topic=SLIDE_CONTENT["next_topic"],
        _slide_content_override=SLIDE_CONTENT,   # bypass LLM slide extraction
        _narration_override=NARRATIONS,           # bypass LLM narration — guaranteed 11+ min
    )

    if result.success:
        print(f"\nVIDEO READY: {result.output_path}")
        print("Open in VLC or your browser to review.")
    else:
        print(f"\nFailed: {result.error}")
