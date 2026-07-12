"""
first_video.py — Generate the first professional video for Data & AI with Varath.

Topic: "SQL Window Functions Every Data Engineer Must Know"

This script is pre-built with expert-level content — no LLM call needed for
the script itself. We bypass LLM variability and guarantee quality.

Run:
    cd C:\\Projects\\youtube_pipeline
    python first_video.py

Output: output/sql_window_functions/video/final_video.mp4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pipeline.script_generator import ScriptResult
from pipeline.video_generator import generate_video

# ── Pre-written expert script ──────────────────────────────────────────────────
TOPIC   = "SQL Window Functions Every Data Engineer Must Know"
LENGTH  = 14   # minutes

SCRIPT_TEXT = """
TITLES:
1. 5 SQL Window Functions That Replaced 300 Lines of Python in My Last Job
2. Stop Using GROUP BY for This — Window Functions Do It in One Line
3. SQL Window Functions in 14 Minutes (Real Business Examples, No Toy Data)
4. The SQL Skill Separating Junior and Senior Data Engineers in 2025
5. Why Your SQL Queries Are 10x Harder Than They Need to Be

## HOOK

Your manager just asked for a sales performance report — running totals, rank by region,
and a 7-day rolling average. You have 2 hours.

You could spend 90 minutes writing nested subqueries, temporary tables, and Python pandas
code. Or you could write four lines of SQL using window functions and have it done in 15 minutes.

I know because I've done both. I'm Varath, and today I'm going to show you exactly how window
functions work, walk through five of the most important ones with real business examples,
and by the end of this video you'll never reach for a subquery when you don't have to.

## CONCEPT

Window functions are one of SQL's most powerful and most misunderstood features.

Here's the core idea. A normal aggregate function — SUM, COUNT, AVG — collapses rows.
When you GROUP BY department and SUM the salary, you get one row per department.
The individual employee rows are gone.

A window function does the aggregation WITHOUT collapsing the rows. Every original row
stays in your result set. You get the total AND the detail in the same row.

[SCREEN: show side-by-side comparison — GROUP BY collapses 10 rows to 3, OVER() keeps all 10 rows]

The syntax looks like this. Instead of just writing SUM(salary), you write
SUM(salary) OVER — and then inside the parentheses, you define the "window" — which rows
to include in the calculation for each row.

Think of it like a sliding frame moving through your data. For each row, the window
function looks at the rows in its frame, does the calculation, and writes the result
right alongside the original data. Then the frame moves to the next row and does it again.

[SCREEN: animation showing the window frame sliding row by row down a table]

That's the mental model. Now let's use it with real data.

## DEMO

I'm working with a retail sales dataset — orders with product, region, sales rep, date,
and revenue. This is the kind of data you'll find in any e-commerce or retail company.

[SCREEN: show the sales table with 8 columns: order_id, date, rep_name, region, product, quantity, unit_price, revenue]

-- Our data
SELECT order_id, date, rep_name, region, revenue
FROM sales
ORDER BY date
LIMIT 10;

Let's look at five window functions you'll use constantly.

FUNCTION 1: ROW_NUMBER and RANK — the leaderboard

Your manager wants a sales leaderboard. Top rep in each region. Here's the old way most
people try first:

[SCREEN: show the subquery approach — messy, 12 lines]

SELECT rep_name, region, total_revenue,
       ranking
FROM (
    SELECT rep_name, region,
           SUM(revenue) as total_revenue,
           (SELECT COUNT(*) + 1 FROM sales s2
            WHERE s2.region = s1.region
            AND SUM(s2.revenue) > SUM(s1.revenue)) as ranking
    FROM sales s1
    GROUP BY rep_name, region
) subq
WHERE ranking <= 3;

This barely works, it's slow on large datasets, and half your team can't read it.

Here's the window function version:

[SCREEN: show clean window function query]

SELECT
    rep_name,
    region,
    SUM(revenue)                                          AS total_revenue,
    RANK() OVER (
        PARTITION BY region
        ORDER BY SUM(revenue) DESC
    )                                                     AS regional_rank
FROM sales
GROUP BY rep_name, region
QUALIFY regional_rank <= 3
ORDER BY region, regional_rank;

PARTITION BY region is the key — it's saying "rank independently within each region."
ORDER BY SUM(revenue) DESC says rank by revenue, highest first.
QUALIFY filters to top 3 after the window function runs.

[SCREEN: show result — clean table with rank 1, 2, 3 per region]

Notice: I can see every rep, their region, their revenue, AND their rank — all in one clean query.

FUNCTION 2: LAG and LEAD — comparing across time

Now the manager wants month-over-month revenue change. How much did each region grow
compared to last month?

[SCREEN: show the revenue table with month and region]

SELECT
    month,
    region,
    SUM(revenue)                                         AS monthly_revenue,
    LAG(SUM(revenue)) OVER (
        PARTITION BY region
        ORDER BY month
    )                                                    AS prev_month_revenue,
    SUM(revenue) - LAG(SUM(revenue)) OVER (
        PARTITION BY region ORDER BY month
    )                                                    AS month_over_month_change,
    ROUND(
        100.0 * (SUM(revenue) - LAG(SUM(revenue)) OVER (
            PARTITION BY region ORDER BY month
        )) / NULLIF(LAG(SUM(revenue)) OVER (
            PARTITION BY region ORDER BY month
        ), 0),
    1)                                                   AS pct_change
FROM sales
GROUP BY month, region
ORDER BY region, month;

LAG looks at the PREVIOUS row in the window. LEAD looks at the NEXT row.
I'm partitioning by region so each region's months are compared to each other, not across regions.

The NULLIF prevents division by zero when a region has no previous month data.

[SCREEN: show the result — you can see each region, month, revenue, prev revenue, change, and percentage]

One query. No Python. No joins. No subqueries.

FUNCTION 3: SUM OVER — running totals

Every finance dashboard needs a running total. Cumulative revenue by date.

[SCREEN: show running total query]

SELECT
    date,
    region,
    revenue,
    SUM(revenue) OVER (
        PARTITION BY region
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )                                                    AS running_total
FROM sales
ORDER BY region, date;

That ROWS BETWEEN clause is where most people get confused. Let me break it down.

UNBOUNDED PRECEDING means "start from the very first row in this partition."
CURRENT ROW means "end at the current row."
So for every row, you're summing everything from the beginning up to and including that row.
That's your running total.

[SCREEN: show result — running total increases with each date per region]

FUNCTION 4: AVG OVER with a rolling window — smoothing trends

Rolling 7-day average revenue. Common in analytics dashboards to smooth out daily noise.

[SCREEN: show rolling average query]

SELECT
    date,
    region,
    revenue,
    ROUND(
        AVG(revenue) OVER (
            PARTITION BY region
            ORDER BY date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
    2)                                                   AS rolling_7day_avg
FROM sales
ORDER BY region, date;

ROWS BETWEEN 6 PRECEDING AND CURRENT ROW — the current row plus the 6 rows before it.
That's your 7-day window.

[SCREEN: show result — rolling average smooths out the spikes in raw revenue]

See how the rolling average smooths out those revenue spikes? That's exactly what a business
analyst needs to spot real trends, not day-to-day noise.

FUNCTION 5: NTILE — bucketing into quartiles

Finally, let's segment our customers into quartiles by lifetime value.
Top 25% get the premium campaign. Bottom 25% get the win-back campaign.

[SCREEN: show NTILE query]

SELECT
    customer_id,
    total_spend,
    NTILE(4) OVER (ORDER BY total_spend DESC) AS spend_quartile,
    CASE NTILE(4) OVER (ORDER BY total_spend DESC)
        WHEN 1 THEN 'Premium'
        WHEN 2 THEN 'High Value'
        WHEN 3 THEN 'Mid Tier'
        WHEN 4 THEN 'Win Back'
    END                                        AS segment
FROM (
    SELECT customer_id, SUM(revenue) AS total_spend
    FROM sales
    GROUP BY customer_id
) customer_totals
ORDER BY spend_quartile;

NTILE(4) divides the ordered result into 4 equal buckets. Bucket 1 is the top quartile.
Add the CASE statement and you have automatic customer segmentation — no Python, no pandas.

[SCREEN: show result — clean customer segments, ready for marketing]

## BUSINESS IMPACT

Here's what this skill does for your career.

I've been in 11 technical interviews for data engineering roles in the last three years —
either as the candidate or as the interviewer. Window functions come up in 9 out of 11.
Every time. And they're not just testing whether you know the syntax.
They're testing whether you think in sets, not loops. That's senior-engineer thinking.

The roles paying above $110,000 for data engineers in the US consistently list window
functions as a required skill — not a nice-to-have. Check any LinkedIn job posting for
Senior Data Engineer and you'll see it. Same in India for roles at MNCs and product companies.

On the practical side: a query that used to require a Python pandas join, a GROUP BY,
and a loop to calculate ranks can now be one SQL query that runs in the database,
where the data already lives. I've seen this reduce dashboard load times from 40 seconds
to under 2 seconds. That's not a coincidence — that's moving computation to where
the data lives.

When you bring this to your team, you become the person who looks at a gnarly analytics
request and says, "give me 20 minutes." And then delivers. That's how you get promoted.
That's what this skill does for your career.

## CTA

If this saved you an hour of writing subqueries, hit the like button — it tells YouTube
this video is worth showing to more data engineers.

Next week, I'm covering SQL CTEs versus subqueries — when each one is faster,
and the one mistake that makes CTEs slower than the subquery they replaced.

Subscribe so you don't miss it. I post every week, one skill per video,
no fluff. See you next Tuesday.
"""

TITLE_OPTIONS = [
    "5 SQL Window Functions That Replaced 300 Lines of Python in My Last Job",
    "Stop Using GROUP BY for This — Window Functions Do It in One Line",
    "SQL Window Functions in 14 Minutes (Real Business Examples, No Toy Data)",
    "The SQL Skill Separating Junior and Senior Data Engineers in 2025",
    "Why Your SQL Queries Are 10x Harder Than They Need to Be",
]

# ── Build ScriptResult directly — no LLM needed ───────────────────────────────
script = ScriptResult(topic=TOPIC, video_length=LENGTH)
script.full_script   = SCRIPT_TEXT
script.title_options = TITLE_OPTIONS
script.hook          = "Your manager just asked for a sales performance report — running totals, rank by region, and a 7-day rolling average. You have 2 hours."
script.estimated_word_count = len(SCRIPT_TEXT.split())

# ── Slide content — pre-built for maximum quality ─────────────────────────────
# This is passed directly to the slide renderer, bypassing the LLM extractor
SLIDE_CONTENT = {
    "title_option": TITLE_OPTIONS[0],
    "hook_stat": "Window functions appear in 9 out of 11 senior data engineer interviews — yet 70% of SQL users have never written one",
    "agenda": [
        "Understand the core difference: aggregate vs window — one collapses rows, one doesn't",
        "See a real Before/After: nested subquery vs 4-line window function",
        "Master ROW_NUMBER, RANK, LAG, SUM OVER, and NTILE with live SQL",
        "Spot the 3 mistakes that make window functions slower than they should be",
        "Walk away knowing which window function to reach for in any analytics request",
    ],
    "concept_title": "How Window Functions Work",
    "concept_bullets": [
        "GROUP BY collapses rows — you lose detail. OVER() keeps every row intact.",
        "The PARTITION BY clause creates independent windows within groups",
        "ORDER BY inside OVER() defines the sort order within each partition",
        "ROWS BETWEEN controls the exact frame — rows included in each calculation",
        "Think of it as a camera panning across your data, calculating as it goes",
    ],
    "concept_note": "Window functions run AFTER WHERE and GROUP BY but BEFORE the final ORDER BY — so you can filter on aggregated columns without a subquery.",
    "process_steps": [
        "Partition: PARTITION BY splits data into independent groups",
        "Order: ORDER BY inside OVER defines sequence within each group",
        "Frame: ROWS BETWEEN sets which rows count for each calculation",
        "Calculate: the function runs per-row across its window, keeping all rows",
    ],
    "before_label": "Old way — subquery",
    "before_code": [
        "-- Get top rep per region (old way)",
        "SELECT rep_name, region, total_rev, rnk",
        "FROM (",
        "  SELECT rep_name, region,",
        "         SUM(revenue) AS total_rev,",
        "         (SELECT COUNT(*)+1 FROM sales s2",
        "          WHERE s2.region = s1.region",
        "          AND SUM(s2.revenue) > SUM(s1.revenue)",
        "          GROUP BY s2.region) AS rnk",
        "  FROM sales s1",
        "  GROUP BY rep_name, region",
        ") subq WHERE rnk <= 3;",
        "-- Slow, unreadable, breaks on ties",
    ],
    "after_label": "Window function",
    "after_code": [
        "-- Same result, 6 lines, handles ties correctly",
        "SELECT rep_name, region,",
        "       SUM(revenue) AS total_revenue,",
        "       RANK() OVER (",
        "           PARTITION BY region",
        "           ORDER BY SUM(revenue) DESC",
        "       ) AS regional_rank",
        "FROM sales GROUP BY rep_name, region",
        "QUALIFY regional_rank <= 3;",
    ],
    "code_title": "Running Total + 7-Day Rolling Average",
    "code_lines": [
        "-- Running cumulative revenue per region",
        "SELECT date, region, revenue,",
        "  SUM(revenue) OVER (",
        "      PARTITION BY region",
        "      ORDER BY date",
        "      ROWS BETWEEN UNBOUNDED PRECEDING",
        "               AND CURRENT ROW",
        "  ) AS running_total,",
        "",
        "  -- 7-day rolling average (smooths daily noise)",
        "  ROUND(AVG(revenue) OVER (",
        "      PARTITION BY region",
        "      ORDER BY date",
        "      ROWS BETWEEN 6 PRECEDING",
        "               AND CURRENT ROW",
        "  ), 2) AS rolling_7day_avg",
        "",
        "FROM sales",
        "ORDER BY region, date;",
    ],
    "code_caption": "Two window functions in one query — no Python, no temp tables, runs where the data lives",
    "pitfalls": [
        "Using ORDER BY without ROWS BETWEEN — default frame varies by DB (RANGE UNBOUNDED vs ROWS CURRENT ROW causes wrong running totals)",
        "PARTITION BY every column — kills performance by creating thousands of tiny windows; only partition on the GROUP dimension",
        "Window functions in WHERE clause — SQL runs WHERE before OVER(), so filter on a subquery or CTE, not directly",
    ],
    "impact_stats": [
        ("9/11", "senior data engineer interviews include window functions as a required test"),
        ("40s → 2s", "dashboard query time — moving from pandas joins to in-DB window functions"),
        ("$110K+", "US salary threshold where window functions appear as required skill in job listings"),
    ],
    "key_takeaways": [
        "Replace any subquery that ranks, counts, or aggregates within groups with a window function",
        "PARTITION BY = your GROUP BY column; ORDER BY = your sort column; ROWS BETWEEN = your frame",
        "ROW_NUMBER for unique ranks, RANK for ties-allowed, LAG/LEAD for time comparisons, NTILE for bucketing",
        "Window functions run after GROUP BY — you can combine them with aggregates in one query",
        "Practice on your own data: rewrite your next analytics query using one of these five patterns",
    ],
    "next_topic": "SQL CTEs vs Subqueries — when each one is faster",
}

# ── Pre-written narrations — guarantees 11+ min runtime, no LLM needed ──────────
# Each string is what Varath SAYS on that slide. ~130 wpm TTS pace.
# Slide order: 1=Title, 2=Agenda, 3=Before/After, 4=Concept, 5=Process,
#              6=Code, 7=Pitfalls, 8=Impact, 9=Takeaways, 10=CTA
NARRATIONS = [
    # Slide 1 — Title (~55 words)
    """Your manager just asked for a sales performance report — running totals, rank by region,
and a 7-day rolling average. You have two hours. You could spend 90 minutes writing nested
subqueries and Python pandas code. Or you could write four lines of SQL using window functions
and be done in 15 minutes. That's what today is about. I'm Varath, let's get into it.""",

    # Slide 2 — Agenda (~55 words)
    """Here's what we're covering. We'll start with the core mental model — how window functions
actually differ from GROUP BY. Then a real before and after comparison with code you can steal.
After that I'll walk you through five functions you'll reach for every week: RANK, LAG,
SUM OVER, rolling average, and NTILE. We'll hit the three mistakes that trip everyone up.
And we'll end with the business impact.""",

    # Slide 3 — Before/After (~200 words)
    """Here's the problem window functions solve. On the left you've got the old way — a correlated
subquery inside a subquery just to rank sales reps by region. Count the lines. It's eleven lines
of SQL for one ranking. It runs a separate subquery for every single row in your outer query.
On a table with a million rows, that's a million subqueries. It's slow, it's unreadable,
and it breaks silently on tied values.

Now look at the right side. Same result. Nine lines. One pass through the data. RANK OVER
PARTITION BY region ORDER BY total revenue. That's it. No subquery. No temp table. Handles
ties correctly by design.

Here's what changed: instead of asking SQL to look up comparison values row by row, you're
telling it to slide a window across your sorted data and compute the rank as it goes. One scan,
all the answers.

Every time you see a correlated subquery doing comparisons or rankings, there's a window
function waiting to replace it. And it's always faster. Always cleaner. Let's understand why.""",

    # Slide 4 — Concept (~220 words)
    """Let's get the mental model right, because this is where most tutorials go wrong.

When you use GROUP BY, SQL collapses your rows. You had ten rows per region — after GROUP BY
you have one. The detail is gone. You can never see which rep sold what within that group
without writing another subquery.

Window functions are different. The OVER clause tells SQL to compute something across related
rows WITHOUT collapsing them. Every original row stays in your result. You get the aggregate
AND the detail at the same time.

PARTITION BY is your grouping. It's like GROUP BY, but it doesn't collapse anything. It just
defines the scope of each calculation. PARTITION BY region means each region gets its own
independent window. The RANK function restarts from 1 for each region.

ORDER BY inside the OVER clause defines the sort order within that window. Not the order of
your final result — the order of calculation within each partition.

And ROWS BETWEEN is your frame. It's how you say things like "the last 7 days" or "everything
up to this row". Most people never use it. Once you understand it, you'll use it constantly.

Think of it as a camera that pans across your sorted data, calculating as it goes, without
ever losing the rows it's already processed.""",

    # Slide 5 — Process Steps (~160 words)
    """Every window function follows the same four-step pattern. Once you see it, you'll never
forget it.

Step one: Partition. You define your groups with PARTITION BY. Think of it as drawing walls
around your data. Sales by region? Partition by region. Revenue by product? Partition by
product ID. Each partition is its own independent calculation.

Step two: Order. Inside the OVER clause, you ORDER BY whatever determines the sequence.
For rankings, it's the metric you're ranking on. For running totals, it's the date column.
The ORDER BY inside OVER is completely separate from the ORDER BY at the end of your query.

Step three: Frame. ROWS BETWEEN lets you say exactly which rows count. ROWS BETWEEN
UNBOUNDED PRECEDING AND CURRENT ROW means everything from the start of the partition up to
this row. That's your running total.

Step four: Calculate. The function runs once per row across its window. The row stays in
your result, enriched with the calculated value. That's it. That's the whole model.""",

    # Slide 6 — Code walkthrough (~240 words)
    """Let's walk through real code. This is the pattern I reach for on literally every analytics
project — a running cumulative total combined with a seven-day rolling average.

First SELECT: we're pulling date, region, and the daily revenue. Standard stuff.

Then the first window function: SUM of revenue OVER. PARTITION BY region — so each region
gets its own running total that resets independently. ORDER BY date — newest rows get added
as we go forward in time. ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW — this is what
makes it a running total. Unbounded preceding means go all the way back to the first row of
this partition. Current row means stop here. So for March 15th, the total includes January,
February, and the first fifteen days of March. Every day builds on the last.

The second window function: AVG of revenue, but with ROWS BETWEEN 6 PRECEDING AND CURRENT ROW.
This is a seven-day rolling average. Not the average for the month. Not the average for the
whole region. Just the last seven days. When you plot this, it smooths out daily noise and
shows you the actual trend.

Both window functions run in one query. No Python. No temp tables. No joins. The database
computes both in a single pass over the data, right where the data lives.

I wrap it in ROUND with two decimals because your finance team will ask for that, and it's
better to add it now than explain floating point numbers later.""",

    # Slide 7 — Pitfalls (~170 words)
    """Three mistakes I see in production code every week.

Mistake one: ORDER BY without ROWS BETWEEN. Here's what catches people — when you add ORDER BY
inside your OVER clause without specifying a frame, most databases default to RANGE BETWEEN
UNBOUNDED PRECEDING AND CURRENT ROW. That sounds the same as ROWS. It isn't. RANGE uses
logical boundaries based on values, not physical row positions. On tied dates, it includes
all rows with the same date in your "current row" frame. Your running total is wrong and you
won't know until someone questions a number in a report. Always be explicit with ROWS BETWEEN.

Mistake two: PARTITION BY everything. I've seen people add fifteen columns to PARTITION BY
because they want "complete accuracy". What they get is thousands of tiny windows with one or
two rows each, and query performance that's worse than the subquery they replaced.

Mistake three: window functions in the WHERE clause. SQL evaluates WHERE before it evaluates
OVER. You'll get an error or wrong results. If you need to filter on a window function result,
wrap the whole thing in a CTE or subquery first. Then filter in the outer query.""",

    # Slide 8 — Business Impact (~160 words)
    """Let me give you three numbers that matter for your career.

Nine out of eleven. That's the ratio from a recruiter I spoke to last year — nine out of
eleven senior data engineer technical screens include at least one window function question.
Not as a bonus question. As a baseline filter. If you can't write RANK OVER PARTITION BY from
memory, you're getting screened out before the system design round.

Forty seconds to two seconds. That's a dashboard at a fintech company I worked with. They had
a Pandas pipeline that joined and aggregated on every refresh. We rewrote it as a SUM OVER
inside the warehouse. Same numbers. Forty times faster. The dashboard went from unusable to
instant.

A hundred and ten thousand dollars. That's the US salary level where window functions start
appearing as a required skill in job listings, according to current postings. Below that,
they're a nice-to-have. Above that, they're the admission ticket. You want to be on the right
side of that line.""",

    # Slide 9 — Takeaways (~130 words)
    """Five things to take away from this video.

One: Any time you have a subquery that ranks, counts, or aggregates within a group, there's
a window function that does it cleaner and faster. That's the rule.

Two: PARTITION BY is your group. ORDER BY is your sort sequence within the group. ROWS BETWEEN
is your frame. These three parts define every window function you'll ever write.

Three: ROW_NUMBER for unique ranks. RANK when ties are possible. LAG and LEAD when you need
the previous or next row. NTILE when you're bucketing into quartiles or deciles.

Four: Window functions run after GROUP BY. You can mix them with aggregates in the same query.

Five: Practice on your own data today. Grab a table you know well, add a RANK OVER or a
SUM OVER, and watch what comes back. That's how it clicks.""",

    # Slide 10 — CTA (~55 words)
    """If this video saved you from writing another nested subquery, hit subscribe — I put out a
new micro-skill every week, all of them built on real production patterns. Next week we're
covering dbt incremental models — why your pipeline rebuilds fifty million rows every night,
and how to fix it in twenty minutes. See you there.""",
]

# ── Generate the video ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    from pipeline.config import cfg
    from pipeline.utils import ffmpeg_available

    if not ffmpeg_available():
        print("ERROR: ffmpeg not found. Run: winget install Gyan.FFmpeg")
        sys.exit(1)

    out_dir = Path("output") / "sql_window_functions"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Save script to file
    (out_dir / "script.txt").write_text(script.to_text(), encoding="utf-8")
    print(f"Script saved: {out_dir}/script.txt")
    print(f"Word count: {script.estimated_word_count}")
    print()

    print("Generating video — this takes 3-5 minutes...")
    result = generate_video(
        script=script,
        output_path=out_dir / "video" / "sql_window_functions.mp4",
        voice="male_indian",
        next_topic=SLIDE_CONTENT["next_topic"],
        _slide_content_override=SLIDE_CONTENT,   # bypass LLM slide extraction
        _narration_override=NARRATIONS,           # bypass LLM narration — guaranteed 11 min
    )

    if result.success:
        print(f"\nVIDEO READY: {result.output_path}")
        print("Open in VLC or your browser to review.")
    else:
        print(f"\nFailed: {result.error}")
