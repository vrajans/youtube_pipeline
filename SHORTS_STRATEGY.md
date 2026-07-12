# YouTube Shorts Strategy — Data & AI with Varath
*Built: July 2026 | Channel: @DataAndAIwithVarath*

---

## Video 1 Rescue Plan (SQL Window Functions — 10 views)

### Do these TODAY:

**Reddit posts (r/dataengineering + r/SQL):**
```
Title: "Made my first video on SQL window functions — would love feedback"

Body: I've been a data engineer for [X] years and finally made a YouTube video
on SQL window functions. Specifically why RANK() skips numbers while DENSE_RANK()
doesn't — and when you'd actually use each one. Used real sales/orders data,
not toy examples. The before/after on replacing nested subqueries with 4-line
window functions is the moment I'm most proud of.

Would genuinely appreciate feedback on what I can improve.

[Video link]
```
- Post between 9–11am IST on a weekday (peak r/dataengineering traffic)
- Reply to every comment within 1 hour
- Engage with 5 other posts in the sub the same day (90/10 participation rule)

**LinkedIn post (paste code, NOT just a link):**
```
Most data engineers can write a window function.
But can you explain WHY RANK() skips numbers while DENSE_RANK() doesn't?

-- RANK() output
1, 2, 2, 4    ← skips 3!

-- DENSE_RANK() output  
1, 2, 2, 3    ← no gaps

This matters in interview questions like "find the 2nd highest salary" —
DENSE_RANK is usually the right answer, but most people use RANK.

I covered 5 window functions (ROW_NUMBER, RANK, DENSE_RANK, LAG, LEAD)
with real examples in 14 minutes.

Link in first comment 👇
```

**Title A/B test:**
- Check YouTube Studio → Analytics → Impressions CTR
- If CTR < 4%, change title to:
  `"SQL RANK() vs DENSE_RANK() — The Interview Question 70% Get Wrong"`
- If CTR > 4%, keep current title and focus on description keywords

**Pinned comment template:**
```
⏱ Timestamps:
0:00 - Why window functions matter in interviews
1:20 - RANK() vs DENSE_RANK() — the key difference
3:45 - ROW_NUMBER: when to use it over RANK
5:30 - LAG() and LEAD() with real sales data
8:20 - Before/after: nested subquery → 4-line window function
11:00 - The 5 you must know for interviews

👇 Let me know in the comments: which window function tripped you up the most?
```

---

## Shorts Rulebook (2026 Algorithm)

| Rule | Target | Why |
|------|---------|-----|
| Length | 45–60 seconds | Sweet spot: enough to teach, fast enough to hold completion |
| Hook | Must work in first 3 seconds (silent) | 60% of Shorts are watched with sound off initially |
| Format | Split-screen or zoom-in on code | The "split screen reveal" gets 2.3x more loops than talking-head |
| Font | 20pt minimum in code editor | Anything smaller is unreadable on a phone |
| Theme | Dracula or Night Owl dark theme | High contrast, looks professional |
| WOW moment | Complex → simple (code lines, time, cost) | This is the frame people screenshot and share |
| End card | "Full breakdown on my channel ↑" | Shorts → long-form = watch-time subscribers |
| Cadence | 3 Shorts per long-form video | Day -1 (teaser), Day 0 (explainer), Day +7 (debate/pitfall) |

---

## Posting Schedule Per Video

```
Day -1  → Short 1 (teaser/hook)
Day 0   → Long-form upload (Tuesday, 9am IST) + Short 2 (same day)  
Day +1  → Reddit + LinkedIn promotion post
Day +7  → Short 3 (pitfall or debate angle)
```

---

## Video 2: dbt Incremental Models — 3 Shorts

### Short 1 — Teaser (day before upload) · 50 sec
**Title:** "Your dbt job runs 3 hours. This one config block fixes it."

**Hook (first 3 seconds on screen):**
> "If your dbt model takes longer than 5 minutes to run, you're paying for rows you've already processed."

**Script:**
```
[0:00] HOOK ON SCREEN: "Your dbt job shouldn't take 3 hours."
[0:03] "Every night, this team's dbt job was rebuilding 50 million rows from scratch.
        4.5 hours. Every. Single. Night."
[0:10] SHOW: the full-refresh SQL running, row count climbing
[0:15] "The fix is one config block. This."
[0:18] SHOW: 
        {{ config(
            materialized='incremental',
            unique_key='order_id',
            incremental_strategy='merge'
        ) }}
        
        {% if is_incremental() %}
          WHERE updated_at > (SELECT MAX(updated_at) FROM {{ this }})
        {% endif %}
[0:30] "Now dbt only processes rows that changed since the last run."
[0:35] SHOW: runtime comparison — 4.5 hours → 14 minutes
[0:40] WOW STAT: "That's a 68% reduction in Snowflake compute credits."
[0:45] END CARD: "Full dbt incremental breakdown — 4-step process, 3 pitfalls,
        and the merge+lookback pattern — on my channel ↑"
```

---

### Short 2 — Day of upload · 45 sec
**Title:** "The dbt incremental mental model in 45 seconds"

**Hook:**
> "Think of dbt incremental like a WHERE clause on steroids. Here's the mental model."

**Script:**
```
[0:00] HOOK: "dbt full refresh = rebuild the whole table every night."
[0:04] SHOW diagram: entire table highlighted = full refresh
[0:08] "dbt incremental = only process new or updated rows."
[0:12] SHOW diagram: only 3 new rows highlighted, rest grayed out
[0:16] "The 4-step mental model:"
[0:18] "Step 1: First run — dbt builds the full table."
[0:21] "Step 2: Every run after — dbt checks the watermark timestamp."
[0:25] "Step 3: Only processes rows newer than that watermark."
[0:29] "Step 4: Merges them in using your unique_key."
[0:34] "That's it. Full refresh vs incremental, explained."
[0:38] END CARD: "Full implementation with the merge+lookback pattern on my channel ↑"
```

---

### Short 3 — Day 7 · 55 sec
**Title:** "3 dbt incremental mistakes that silently break your data"

**Hook:**
> "Every team hits these. Most don't find out until the data is already wrong."

**Script:**
```
[0:00] HOOK ON SCREEN: "Your dbt incremental model looks green. Your data is wrong."
[0:04] "Here are the 3 mistakes I see on every team."
[0:07] "Mistake 1: No lookback window."
[0:10] SHOW: WHERE updated_at > (SELECT MAX(updated_at) FROM {{ this }})
[0:14] "Late-arriving data from upstream APIs can land hours after the fact.
        Add a 3-day lookback to catch it."
[0:19] SHOW: WHERE updated_at > (SELECT MAX(updated_at) FROM {{ this }}) - interval '3 days'
[0:23] "Mistake 2: Wrong unique_key."
[0:26] "If your unique_key isn't actually unique in the source,
        dbt will silently drop duplicate merges."
[0:31] "Mistake 3: Hardcoded date filter instead of is_incremental()."
[0:35] SHOW: WHERE date > '2024-01-01' ← BAD
        vs: {% if is_incremental() %} ... {% endif %} ← GOOD
[0:42] "The hardcoded version runs the same rows every time.
        Defeats the entire point of incremental."
[0:48] WOW STAT: "Pitfall 1 cost one team $8K in cloud credits before anyone noticed."
[0:52] END CARD: "Full dbt incremental guide on my channel ↑"
```

---

## Video 3: Apache Airflow — 3 Shorts

### Short 1 — Teaser · 45 sec
**Title:** "Cron can't do THIS. That's why data teams use Airflow."

**Hook:**
> "Your cron job has no idea if the previous run failed. Airflow does."

**Script:**
```
[0:00] HOOK: "Cron job vs Airflow. Here's the difference that matters."
[0:04] "Cron job:"
[0:06] SHOW: 0 2 * * * python etl.py
[0:08] "Runs at 2am. If it fails, it runs again tomorrow. No retry. No alert.
        Your data pipeline was silently broken for 12 hours."
[0:16] "Airflow DAG:"
[0:18] SHOW the Airflow UI graph — colored task boxes, dependency arrows
[0:22] "Automatic retry on failure. Email alert. Downstream tasks don't run
        if upstream fails. Full dependency tracking."
[0:30] "But the real power:"
[0:32] SHOW DAG with 6 tasks, arrows showing the dependency chain
[0:36] "Task B only runs if Task A succeeds. Task C only runs if B and D both finish.
        You can't do that with cron."
[0:42] END CARD: "Build your first Airflow DAG from scratch on my channel ↑"
```

---

### Short 2 — Day of upload · 50 sec
**Title:** "Your first Airflow DAG in 45 seconds — TaskFlow API"

**Hook:**
> "4 lines of Python. That's all you need for your first Airflow DAG."

**Script:**
```
[0:00] HOOK: "Most Airflow tutorials start with boilerplate. This one doesn't."
[0:04] "TaskFlow API. Here's the whole pattern:"
[0:07] SHOW CODE (zoom in, 20pt+ font, Dracula theme):
        from airflow.decorators import task, dag
        from datetime import datetime
        
        @dag(schedule='@daily', start_date=datetime(2026,1,1))
        def my_pipeline():
        
            @task
            def extract():
                return {"rows": 1000}
        
            @task
            def load(data):
                print(f"Loading {data['rows']} rows")
        
            load(extract())  # ← this one line sets the dependency
        
        my_pipeline()
[0:35] "The @task decorator turns any Python function into an Airflow task.
        The function call — load(extract()) — wires the dependency."
[0:43] "No XCom. No PythonOperator boilerplate. No DAG configuration hell."
[0:47] END CARD: "Full pipeline with Snowflake operator and monitoring on my channel ↑"
```

---

### Short 3 — Day 7 · 50 sec
**Title:** "The 1 Airflow mistake that makes tasks succeed but data stay wrong"

**Hook:**
> "Have you ever had an Airflow task show green... but the data wasn't updated?"

**Script:**
```
[0:00] HOOK: "Green checkmark. Wrong data. Here's why."
[0:04] "Airflow's default trigger rule is ALL_SUCCESS."
[0:07] SHOW: task_c = PythonOperator(
               task_id='load',
               trigger_rule=TriggerRule.ALL_SUCCESS  # default
             )
[0:13] "This means: if ANY upstream task fails or is skipped,
        the downstream task is SKIPPED — not failed, SKIPPED."
[0:20] "Skipped still shows as complete in many views.
        Your data load never ran. You didn't know."
[0:27] "The fix:"
[0:28] SHOW: trigger_rule=TriggerRule.ALL_DONE
[0:32] "ALL_DONE runs the task regardless of upstream status.
        Your cleanup or notification task always fires."
[0:38] "One line. No more silent skips."
[0:41] WOW: "This is the #1 Airflow bug I see in data engineering code reviews."
[0:45] END CARD: "Full Airflow pipeline guide — DAGs, operators, monitoring — on my channel ↑"
```

---

## Video 4: RAG Systems — 3 Shorts

### Short 1 — Teaser · 40 sec
**Title:** "ChatGPT doesn't know your data. RAG does. Here's why in 30 seconds."

**Hook:**
> "Ask ChatGPT about your company's Q2 revenue. It hallucinates. Add RAG — it answers from your actual data."

**Script:**
```
[0:00] HOOK: "LLM without RAG:"
[0:03] SHOW: Q: "What was our Q2 revenue?" 
             A: "I don't have access to that information." (or a hallucination)
[0:08] "LLM with RAG:"
[0:10] SHOW: Q: "What was our Q2 revenue?"
             → vector search → retrieves Q2 report chunk
             → A: "$4.2M, up 18% from Q1, driven by enterprise segment." ✓
[0:20] "RAG = Retrieval Augmented Generation."
[0:23] "It pulls relevant context from YOUR data, then sends it to the LLM."
[0:28] "Same LLM. Completely different output."
[0:32] "The only difference is the retrieval step."
[0:36] END CARD: "Full RAG implementation with Snowflake + pgvector on my channel ↑"
```

---

### Short 2 — Day of upload · 55 sec
**Title:** "4-step RAG pipeline every AI interview asks in 2026"

**Hook:**
> "'Design a RAG system' is the most common AI interview opener in 2026. Here's the exact answer."

**Script:**
```
[0:00] HOOK: "If an interviewer says 'design a RAG pipeline' — say these 4 things."
[0:05] "Step 1: Chunk your documents."
[0:08] SHOW: text_splitter = RecursiveCharacterTextSplitter(chunk_size=500)
[0:12] "Step 2: Embed the chunks."
[0:14] SHOW: embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
[0:18] "Step 3: Store in a vector database and retrieve by similarity."
[0:22] SHOW: results = vector_store.similarity_search(query, k=5)
[0:26] "Step 4: Augment the prompt and generate."
[0:29] SHOW: prompt = f"Context: {results}\n\nQuestion: {query}"
             response = llm.invoke(prompt)
[0:34] "That's the full RAG loop."
[0:36] "Chunk → Embed → Retrieve → Generate."
[0:40] "You can implement this in 40 lines of Python with pgvector — which is already
        in your Postgres database, for free."
[0:48] END CARD: "Full implementation with pgvector, Snowflake Cortex, and Pinecone on my channel ↑"
```

---

### Short 3 — Day 7 · 50 sec
**Title:** "pgvector vs Pinecone — everyone says Pinecone, but here's when they're wrong"

**Hook:**
> "Pinecone is $70/month for 1M vectors. pgvector is free — and it's already in your Postgres."

**Script:**
```
[0:00] HOOK: "Stop defaulting to Pinecone before you know your scale."
[0:04] "Here's the actual comparison:"
[0:06] SHOW table:
        pgvector:
        - Cost: FREE (open source)
        - Where: your existing Postgres / Supabase / Neon
        - Supports: SQL JOINs with your existing data
        - Best for: < 1M vectors, internal tools, startups
        
        Pinecone:
        - Cost: $70+/month (free tier = 1 index, no SLA)
        - Where: managed cloud, separate from your DB
        - Supports: real-time upserts at scale
        - Best for: > 1M vectors, production, low-latency search
[0:30] "The mistake: teams go straight to Pinecone because it's what the tutorial used."
[0:36] "If you're under 1M vectors — and most internal RAG systems are —
        pgvector is cheaper, simpler, and already in your stack."
[0:44] "Start with pgvector. Graduate to Pinecone when you actually need it."
[0:47] END CARD: "Full implementation comparison on my channel ↑"
```

---

## Quick Shorts Production Checklist

Before recording any Short:
- [ ] Dark theme active (Dracula / Night Owl)
- [ ] Font size 20pt+ in code editor
- [ ] Cursor highlight tool enabled (Keystroke Pro / Cursor Highlight)
- [ ] Screen resolution: 1080×1920 (vertical) for native Shorts
- [ ] Hook text ready to appear on screen in first 3 seconds
- [ ] WOW moment identified (the before/after payoff)
- [ ] End card text written: "Full tutorial on my channel ↑"
- [ ] Pair each Short with a pinned comment linking to the long-form video

## Distribution per Short:
1. Upload to YouTube Shorts
2. Post same video to Instagram Reels (same file works)
3. Post to LinkedIn as native video (not a link — LinkedIn suppresses links)
4. Pin a comment with the link to the full video
