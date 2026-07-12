# Shorts Series Plan — Data & AI with Varath
*Skilling-first. Interview-ready. Real-work useful.*
*Research-backed. July 2026.*

---

## The Principle Behind Every Short

**One short = one mental model shift.**

Not a definition. Not a tutorial. A shift in how the viewer thinks about something they already do.

The test for every script:
- Can a viewer use this in an interview tomorrow? YES/NO
- Will this save them from a real mistake? YES/NO
- Does it teach something most tutorials skip? YES/NO
- Would YOU share this with a colleague? YES/NO

If fewer than 3 are YES — rewrite it.

---

## The 3 Formats That Actually Work

### Format A: "The Trap" (Most Viral)
> "Everyone does X. It's wrong. Here's why."
Hook: calls out a common mistake. Triggers self-doubt, then relief.
Best for: SQL traps, chunking mistakes, architecture confusion.

### Format B: "The Interview Question" (Most Shareable)
> "Every AI/DE interview asks this. Here's the answer that gets you hired."
Hook: career stakes. People forward this to their friends interviewing.
Best for: RAG vs fine-tuning, window functions, system design.

### Format C: "The Mental Model" (Most Educational)
> "You've been thinking about X wrong. Here's the correct model."
Hook: reframe without shame. People screenshot and save.
Best for: data contracts, data mesh, context engineering.

---

## 10 Shorts — Ranked by Priority

| # | Title | Format | Interview | Real Work | Viral |
|---|-------|---------|-----------|-----------|-------|
| 1 | Why your RAG hallucinates (not the LLM's fault) | A: Trap | HIGH | HIGH | HIGH |
| 2 | RAG vs Fine-tuning — the answer that gets you hired | B: Interview | HIGH | HIGH | HIGH |
| 3 | RANK() vs DENSE_RANK() — the SQL trap in every interview | A: Trap | HIGH | MED | HIGH |
| 4 | Data Contract in 60 seconds — what it is + why it matters | C: Mental Model | MED | HIGH | MED |
| 5 | Chunking strategy — why 512 tokens is the wrong answer | A: Trap | MED | HIGH | MED |
| 6 | Data Mesh vs Lakehouse vs Data Fabric — actual difference | C: Mental Model | HIGH | MED | MED |
| 7 | Context Engineering — what replaced prompt engineering | C: Mental Model | MED | HIGH | HIGH |
| 8 | The Agentic AI pattern every DE must know | B: Interview | HIGH | MED | MED |
| 9 | Why Junior DE jobs are disappearing (honest answer) | A: Trap | MED | HIGH | HIGH |
| 10 | The SQL NULL trap that breaks NOT IN queries | A: Trap | HIGH | HIGH | MED |

---

## FULL SCRIPTS — TOP 3

---

### Short 1: "Why Your RAG App Hallucinates (It's Not the LLM)"
**Title:** "Your AI chatbot is confidently wrong. You're blaming the wrong thing."
**Duration:** ~58 seconds

**NARRATIONS (7 slides):**
```
Slide 1 — Hook:
"Your RAG chatbot is confidently giving wrong answers.
You blame the language model. That is the wrong diagnosis."

Slide 2 — The real cause:
"In most production RAG failures, the LLM never received the right
information in the first place.
It's not hallucinating. It's answering with what you gave it."

Slide 3 — The chunking problem:
"The most common root cause: bad chunking.
If a financial report says 'all amounts in thousands' on page one,
and you chunk page by page,
every other chunk loses that context forever."

Slide 4 — Fixed-size chunking fails:
"Fixed-size chunking — five hundred tokens, clean split —
cuts sentences in half, separates headers from their content,
and guarantees the retriever finds fragments, not answers."

Slide 5 — What actually works:
"What works: semantic chunking.
Split at natural boundaries — headers, paragraph breaks, list ends.
Keep the context that makes each chunk self-contained."

Slide 6 — The interview answer:
"In interviews, when they ask how to reduce hallucinations —
do not say 'use a better model'.
Say: fix your chunking, improve retrieval quality,
then measure with faithfulness scoring."

Slide 7 — CTA:
"Full RAG pipeline breakdown — chunking, retrieval, evaluation —
on my channel. Link above."
```

**Slide designs:**
- S1: Red warning. "CONFIDENTLY WRONG" in big text. "Wrong diagnosis." below.
- S2: Diagram — LLM receives bad context → outputs wrong answer
- S3: Code showing page-by-page chunking with the "all amounts in thousands" problem highlighted
- S4: Visual showing chunk cut mid-sentence
- S5: Code showing semantic chunking with RecursiveCharacterTextSplitter + sentence boundaries
- S6: Interview Q&A format — Q: "How do you reduce hallucinations?" A: three-step process
- S7: CTA with subscribe bar

---

### Short 2: "RAG vs Fine-tuning — The Answer That Gets You Hired"
**Title:** "Every AI interview asks RAG vs Fine-tuning. Most people answer wrong."
**Duration:** ~55 seconds

**NARRATIONS (7 slides):**
```
Slide 1 — Hook:
"RAG vs fine-tuning. Every AI interview asks it.
The wrong answer is: they compete with each other.
They don't."

Slide 2 — What RAG does:
"RAG — retrieval augmented generation —
gives the model access to information it was never trained on.
Private data. Recent data. Data that changes."

Slide 3 — What fine-tuning does:
"Fine-tuning teaches the model style, format, and tone.
How to respond like your company's support team.
How to format output in your specific schema.
Not facts. Behaviour."

Slide 4 — The common mistake:
"The mistake teams make: using fine-tuning to inject knowledge.
Training the model on your product documentation
hoping it will remember facts.
It won't. LLMs forget specific facts during fine-tuning.
This is called catastrophic forgetting."

Slide 5 — When to use each:
"Use RAG when: the information is private, changes frequently,
or needs to be traceable to a source.
Use fine-tuning when: you want to change HOW the model responds,
not WHAT it knows."

Slide 6 — The interview answer:
"The answer interviewers want:
RAG for knowledge. Fine-tuning for behaviour.
For production: combine both —
a fine-tuned model that also retrieves from your vector store."

Slide 7 — CTA:
"Full breakdown — RAG pipeline, fine-tuning approach, evaluation —
on my channel. Link above."
```

---

### Short 3: "RANK() vs DENSE_RANK() — The SQL Trap in Every Interview"
**Title:** "RANK() vs DENSE_RANK() — 70% of candidates get this wrong in interviews"
**Duration:** ~52 seconds

**NARRATIONS (7 slides):**
```
Slide 1 — Hook:
"RANK and DENSE_RANK look identical in most queries.
The difference costs people data interviews.
Here is the one-minute version."

Slide 2 — The setup:
"Imagine a sales table: Alice sold one hundred, Bob sold eighty,
Carol sold eighty, David sold sixty.
You need to rank them."

Slide 3 — RANK() behavior:
"RANK gives: Alice gets one, Bob gets two, Carol gets two —
then David gets FOUR. Not three. Four.
RANK skips the number three because two people tied at position two."

Slide 4 — DENSE_RANK() behavior:
"DENSE_RANK gives: Alice one, Bob two, Carol two, David THREE.
No skip. Dense means no gaps.
The ranks are dense — consecutive — even through ties."

Slide 5 — The interview trap:
"The interview question: find the employee with the second highest salary.
Wrong approach: ORDER BY salary DESC LIMIT 1 OFFSET 1.
Fails if two people share the highest salary.
Right approach: DENSE_RANK, filter WHERE rank equals two."

Slide 6 — ROW_NUMBER is different from both:
"And ROW_NUMBER is completely different from both.
It assigns a unique number to every row — no ties, no skips,
regardless of the actual values.
It is just a counter."

Slide 7 — CTA:
"SQL window functions — the full guide — on my channel.
RANK, DENSE_RANK, ROW_NUMBER, LAG, LEAD.
Link above."
```

---

## Posting Order & Cadence

```
Week 1:  Short 3 — SQL RANK trap       (broad audience, classic topic)
Week 2:  Short 1 — RAG hallucinates    (AI angle, production problem)
Week 3:  Short 2 — RAG vs Fine-tuning  (interview must-know)
Week 4:  Short 4 — Data Contracts      (forward-looking, senior DE)
Week 5:  Short 7 — Context Engineering (new 2026 concept)
```

Start with SQL (biggest audience). Build toward AI topics as your subscriber
base grows and trusts you for technical accuracy.

---

## What Makes Each Short Shareable

| Short | Why someone shares it |
|-------|-----------------------|
| RAG hallucinates | "My team literally just blamed the LLM for this yesterday" |
| RAG vs Fine-tuning | "Forwarding to my colleague who is about to interview" |
| RANK vs DENSE_RANK | "This is exactly what tripped me up last week" |
| Data Contract | "This is what we've been arguing about for 6 months" |
| Context Engineering | "I didn't know this had a name — I've been doing it wrong" |

---

## Files to Build

- `short_rag_hallucination.py`  — Short 1
- `short_rag_vs_finetune.py`    — Short 2
- `short_rank_dense_rank.py`    — Short 3

All use `pipeline/tts_utils.generate_tts()` for audio.
Same slide architecture as short1_dbt.py.
