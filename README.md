# Second Thought

**An adaptive shopping copilot built for people who change their minds.**

Second Thought is a conversational product recommendation agent developed for TikTok TechJam 2026. It is designed to handle a common weakness in shopping assistants: user preferences are not always fixed.

A shopper may begin by asking for one type of product, reveal more requirements over several turns, and later change their mind entirely. Instead of treating every earlier preference as permanently valid, Second Thought maintains a compact preference state that can add, retain, and deliberately forget information as the conversation evolves.

On the public evaluation set, the final system achieved:

| Metric | Result |
| --- | ---: |
| Hit Rate @ 10 | **96.5%** |
| Mean Reciprocal Rank (MRR) | **0.6655** |
| Mean Turns to Conversion (MTTC) | **2.73** |
| Recommended Technical Score | **0.8476** |

The official starter baseline achieved a Hit Rate @ 10 of 12.5% and a recommended technical score of 0.1067.

---

## The Problem

Shopping conversations are rarely static.

A user might say:

> “I want something formal and black.”

and later decide:

> “Actually, forget formal. I want something casual.”

A simple conversational recommender may continue carrying both preferences forward, which can produce increasingly inconsistent recommendations.

Second Thought treats preferences as **mutable conversation state** rather than an ever-growing history of text.

The system therefore needs to do more than retrieve relevant products. It must decide:

- what the shopper currently wants,
- what information is still useful,
- what should be forgotten,
- what question would reveal the most useful information next, and
- how strongly each revealed requirement should affect ranking.

---

## Core Ideas

### 1. Preference Ledger

Each shopping session maintains a compact internal state containing:

- active search terms,
- explicit product requirements,
- preferences that have been revoked,
- attributes already asked about, and
- attributes for which the shopper has no preference.

This gives the agent a structured representation of the shopper's current intent instead of relying only on raw conversation history.

### 2. Controlled Forgetting

Second Thought detects language that suggests an intent change, such as:

- “actually”
- “instead”
- “forget”
- “ignore”
- “changed my mind”

When this happens, outdated preferences can be removed from the active state rather than remaining permanently attached to the query.

This is especially useful in intent-override scenarios, where continuing to accumulate every previous preference can hurt recommendation quality.

### 3. High-Information Clarification

The agent does not immediately ask a long sequence of narrow questions.

Early in the conversation, it first asks the shopper for the one or two requirements that matter most.

This lets the shopper reveal multiple important constraints in a single turn and reduces unnecessary back-and-forth.

After that, the agent can fall back to more specific attributes such as material, style, size, budget, or brand.

### 4. Adaptive Candidate Retrieval

Second Thought uses SQLite FTS5 with BM25 ranking for first-stage product retrieval.

The candidate pool changes with the amount of information available:

- early or vague searches retrieve a smaller candidate set for precision,
- more constrained searches retrieve a larger candidate set for better recall.

This helps avoid introducing unnecessary noise before the shopper has revealed enough information.

### 5. Rarity-Aware Constraint Ranking

The second-stage ranker rewards products that match explicit shopper requirements.

However, not every requirement is equally informative.

For example, if almost every candidate contains the word “imported”, matching that requirement provides little evidence. A rare requirement such as a specific material or feature may be much more useful for identifying the intended product.

Second Thought therefore gives greater weight to constraints that match fewer products within the current candidate set.

---

## System Overview

The final recommendation pipeline is:

```text
User Message
    ↓
Conversation State Update
    ↓
Intent / Override Detection
    ↓
Controlled Forgetting
    ↓
High-Information Clarification
    ↓
Adaptive BM25 Retrieval
    ↓
Rarity-Aware Constraint Reranking
    ↓
Top-K Product Recommendations
```
---

## Results

The final system substantially improved over the official starter baseline.

| System | Hit@10 | MRR | MTTC | Technical Score |
| --- | ---: | ---: | ---: | ---: |
| Official starter baseline | 0.125 | 0.0680 | 9.81 | 0.1067 |
| Final SecondThought agent | **0.965** | **0.6655** | **2.73** | **0.8476** |

Performance by scenario:

| Scenario | Hit@10 | MRR | MTTC |
| --- | ---: | ---: | ---: |
| Boundary | **1.000** | 0.5936 | 4.30 |
| Browsing | **0.975** | **0.7071** | 2.45 |
| Buying | **0.975** | 0.6187 | **2.15** |
| Intent Override | **0.900** | 0.7036 | 4.50 |

Development was guided by repeated ablation testing rather than assuming
that more complex models would always perform better.

For example, a dense semantic retrieval experiment substantially reduced
performance, while high-information clarification and explicit
constraint-aware reranking produced much larger gains.

A summary of the major experiments is available in:

`results/experiment_summary.csv`

---

## Key Files

### `starter/agent.py`

The main entry point used by the competition evaluator.

It coordinates the full SecondThought pipeline by:

- updating the shopper's conversation state,
- deciding how many product candidates to retrieve,
- retrieving products from the catalog,
- reranking them using explicit user constraints, and
- selecting the next clarification question.

The evaluator interacts with the agent through the required `reset()` and `respond()` methods defined in this file.

### `src/conversation_state.py`

Manages the evolving preferences of each shopper.

It tracks:

- active search terms,
- explicit product requirements,
- revoked preferences,
- previously asked attributes, and
- attributes for which the shopper has no preference.

It also contains SecondThought's **controlled-forgetting** logic, which removes outdated preferences when the shopper changes their mind.

### `src/catalog_index.py`

Handles first-stage product retrieval.

It loads the product catalog into an in-memory SQLite FTS5 index and uses BM25 to retrieve products that are lexically relevant to the shopper's current preferences.

The number of retrieved candidates is adjusted based on how much information the shopper has already provided.

### `src/ranking.py`

Contains the second-stage ranking logic.

After BM25 retrieves a candidate set, this module scores products according to how well they match the shopper's explicit requirements.

It also applies **rarity-aware weighting**, giving more importance to requirements that are uncommon among the current candidates because these tend to be more informative.

### `src/config.py`

Stores the main configuration values used by SecondThought.

This includes:

- the clarification-question order,
- phrases used to detect intent changes,
- text stopwords,
- the constraint-ranking weight, and
- the candidate limits used by adaptive retrieval.

Keeping these settings in one place makes the system easier to inspect and modify.

### `src/text_utils.py`

Contains shared text-processing utilities.

It normalises different catalog fields into searchable text and converts conversation text into cleaned search terms used by retrieval and ranking.

### `results/final_results.json`

Stores the final public-evaluator results for the submitted SecondThought agent.

### `results/experiment_summary.csv`

Summarises the main experiments and ablations carried out during development.

It records how different approaches affected Hit@10, MRR, MTTC and the recommended technical score, including approaches that were tested but ultimately rejected.

### `data/README.md`

Explains where the competition product catalog should be placed before running the evaluator.

The catalog itself is not committed to the repository.

### `requirements.txt`

Documents the runtime requirements for the final system.

The submitted SecondThought agent uses only Python standard-library modules and does not require a paid API, GPU, external vector database or downloaded machine-learning model.

## Setup and Reproduction

Second Thought was developed and evaluated using Python 3.12. The final agent uses only Python standard-library modules and does not require a paid API, GPU, external vector database, or downloaded machine-learning model.

### 1. Clone the repository

```bash
git clone https://github.com/<YOUR-USERNAME>/Second Thought-shopping-copilot.git
cd Second Thought-shopping-copilot
```

Replace `<YOUR-USERNAME>` with your GitHub username.

### 2. Create a virtual environment

On Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

On macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install the project requirements

```bash
pip install -r requirements.txt
```

The final agent itself uses only Python standard-library modules, so no additional machine-learning packages are required.

### 4. Add the competition catalog

Place the product catalog supplied for the TikTok TechJam shopping-agent challenge at:

```text
data/catalog.jsonl
```

The catalog is not included in this repository. See `data/README.md` for details.

### 5. Run the public evaluator

From the repository root:

```bash
python -m evaluator.local_evaluator
```

The submitted agent is implemented in `starter/agent.py`.

Using the 200-session public evaluation set, the final system produced approximately:

| Metric | Result |
| --- | ---: |
| Hit Rate @ 10 | 0.965 |
| MRR | 0.6655 |
| MTTC | 2.73 |
| Efficiency | 0.8270 |
| Recommended Technical Score | 0.8476 |

The complete recorded output is available in `results/final_results.json`.

---

## Limitations

Second Thought performs strongly on the public evaluation set, but the current implementation still has several limitations.

### Lexical rather than deep semantic understanding

The final retrieval system relies primarily on BM25 and explicit text matching. This works particularly well for product catalogs where attributes such as material, style, brand, and features appear directly in the metadata.

However, the system may be less effective when the shopper describes a need using language that is semantically related to, but lexically very different from, the catalog description.

Dense semantic retrieval was tested during development, but the initial implementation reduced public-evaluation performance by introducing semantically similar products that did not satisfy the exact target constraints. It was therefore not used in the final pipeline.

### Intent-change detection is rule-based

Controlled forgetting currently recognises a set of common intent-change expressions such as `"actually"`, `"instead"`, and `"changed my mind"`.

This makes the behaviour transparent and efficient, but more subtle or indirect changes of intent may not always be detected correctly.

### Constraint extraction follows known conversational patterns

Explicit requirements are extracted from the structured responses produced during the challenge conversations.

A production shopping assistant would need more general natural-language extraction capable of identifying constraints from a wider range of user phrasing.

### Public-set optimisation

The architecture was selected using the 200-session public evaluator. Repeated experiments on the same public set can introduce a risk of overfitting, even when individual design choices are logically motivated.

For this reason, development was stopped once improvements became small and the final architecture had stabilised.

---

## What I Would Improve With More Time

Given more development time, I would focus on extending Second Thought without losing the precision of the current lightweight pipeline.

### Gated semantic retrieval

Rather than replacing BM25 with dense retrieval, I would explore a gated hybrid approach in which semantic candidates are introduced only when lexical retrieval appears uncertain.

This could improve recall for paraphrased or conceptual requests while preserving the strong exact-constraint performance of the current system.

### More general preference extraction

The current Preference Ledger could be extended with a lightweight natural-language parser that identifies structured attributes such as:

- product type,
- material,
- colour,
- size,
- style,
- price range,
- intended use, and
- positive or negative preferences.

This would make the controlled-forgetting mechanism applicable to less structured real-world conversations.

### Confidence-aware questioning

Second Thought currently uses an empirically effective clarification strategy: two high-information questions followed by more specific attribute questions.

A future version could estimate uncertainty across the current candidate set and dynamically ask whichever question is expected to reduce that uncertainty the most.

### Richer preference history

The current system distinguishes active and revoked preferences. A more advanced Preference Ledger could also track confidence, recency, preference strength, and whether a requirement is mandatory or merely desirable.

### Evaluation on unseen and real-user conversations

The most important next step would be testing the system on unseen private sessions and natural conversations with real shoppers to determine how well the approach generalises beyond the public evaluator.

---

## Contribution

Second Thought was developed as a solo submission for TikTok TechJam 2026.

I designed and implemented the conversational state management, controlled-forgetting mechanism, clarification strategy, product retrieval pipeline, rarity-aware constraint ranking, adaptive candidate retrieval, evaluation experiments, and final repository documentation.

The competition's provided starter code, evaluator, and product dataset were used as the foundation for development.
