# SecondThought Architecture

SecondThought is designed around a simple idea:

> Shopping preferences are mutable state, not permanent conversation history.

The system therefore separates the shopping conversation into distinct stages: preference tracking, intent-change handling, retrieval, ranking, and clarification.

---

## 1. End-to-End Flow

```text
User Message
    ↓
Conversation State Update
    ↓
Intent / Override Detection
    ↓
Controlled Forgetting
    ↓
Preference Ledger
    ↓
Adaptive Candidate Retrieval
    ↓
Rarity-Aware Constraint Reranking
    ↓
Top-K Recommendations
    ↓
Clarification Question Selection
```

Each stage has a specific responsibility. This keeps the system interpretable and makes it easier to improve individual components without changing the entire pipeline.

---

## 2. Preference Ledger

The Preference Ledger is the internal representation of what the shopper currently wants.

For each conversation, SecondThought tracks:

- active search terms,
- explicit product constraints,
- revoked preferences,
- attributes already asked about,
- attributes for which the shopper has no preference, and
- recent conversation history.

This is implemented in:

`src/conversation_state.py`

Instead of repeatedly searching using the full conversation transcript, the agent builds a compact representation of the current intent.

For example:

```text
Turn 1:
"I want a black formal dress."

Active preferences:
black
formal
dress
```

Later:

```text
Turn 3:
"Actually, forget formal. I want something casual."
```

The state becomes approximately:

```text
Active:
black
dress
casual

Revoked:
formal
```

This prevents outdated preferences from continuing to influence retrieval.

---

## 3. Controlled Forgetting

A major challenge in conversational shopping is handling preference changes.

SecondThought detects common override expressions such as:

```text
actually
instead
forget
ignore
changed my mind
rather
more important
```

When an intent change is detected, the agent removes preferences that are no longer relevant.

If the user explicitly states what should be removed, SecondThought removes those terms directly.

If the user clearly changes direction but does not specify exactly what should be forgotten, the system applies a small amount of decay to older preferences.

The goal is to avoid a common failure mode in conversational recommendation systems:

```text
Old preference + new conflicting preference
```

becoming:

```text
Old preference + new preference + more old preferences + more new preferences
```

SecondThought instead keeps the state aligned with the shopper's latest intent.

---

## 4. High-Information Clarification

The agent does not immediately ask a long sequence of narrow attribute questions.

Early in the conversation, it asks for the one or two requirements that matter most.

Example:

```text
"What are the one or two requirements that matter most to you?"
```

This lets the shopper reveal multiple useful constraints in a single turn.

After the broad clarification stage, SecondThought can ask more targeted questions using attributes such as:

```text
use_case
material
style
feature
color
size
budget
brand
```

During development, two broad clarification questions produced the strongest overall performance among the tested variants.

---

## 5. Adaptive Candidate Retrieval

First-stage retrieval is implemented in:

`src/catalog_index.py`

SecondThought uses SQLite FTS5 with BM25 ranking.

The indexed fields include:

- title,
- categories,
- features,
- product details,
- store, and
- description.

Different fields receive different BM25 weights so that high-value identifying information such as product titles and categories has greater influence.

The candidate depth is adaptive:

```text
Fewer explicit constraints
    → retrieve 100 candidates

Two or more explicit constraints
    → retrieve 200 candidates
```

The reasoning is straightforward:

- early queries are vague, so a smaller pool reduces noise;
- later queries contain more evidence, so a larger pool improves recall.

This change improved ranking quality without sacrificing the recall gains from deeper retrieval.

---

## 6. Rarity-Aware Constraint Reranking

The BM25 stage produces a set of relevant candidates.

SecondThought then performs a second ranking stage using explicit constraints revealed during the conversation.

This logic is implemented in:

`src/ranking.py`

A product receives additional score when it matches an explicit requirement.

However, not every requirement is equally informative.

For example:

```text
"Imported"
```

may appear in a very large proportion of products.

A requirement such as:

```text
"water-resistant parka"
```

may appear in very few.

The rarer constraint provides stronger evidence about the intended product.

SecondThought therefore assigns each constraint an IDF-like rarity weight:

\[
w(c) = 1 + \log\left(\frac{N + 1}{df(c) + 1}\right)
\]

where:

- \(N\) is the number of retrieved candidates,
- \(df(c)\) is the number of candidates meaningfully matching constraint \(c\).

The final product ranking combines:

\[
\text{Score}(p)
=
\frac{1}{\text{BM25 Rank}(p)}
+
\lambda
\sum_c
\text{Match}(p,c)\cdot w(c)
\]

where:

- the first term preserves the original retrieval signal,
- `Match(p,c)` measures how strongly product \(p\) matches constraint \(c\),
- \(w(c)\) increases the importance of discriminative constraints,
- \(\lambda\) controls the influence of explicit requirements.

The final system uses:

```text
λ = 7.5
```

---

## 7. Why the Final System Is Lightweight

Several more complex approaches were tested during development.

In particular, dense semantic retrieval was evaluated as a possible retrieval route.

However, it reduced performance because semantically similar products were sometimes promoted even when they did not satisfy the exact product constraints.

For this dataset, precise lexical attributes such as:

- material,
- feature,
- brand,
- style, and
- specific product wording

were highly valuable.

The final architecture therefore prioritises:

```text
structured state
+ lexical retrieval
+ explicit constraint matching
+ adaptive ranking
```

rather than adding model complexity for its own sake.

This also means the final system requires:

- no paid API,
- no GPU,
- no external vector database,
- no downloaded embedding model at runtime.

---

## 8. Main Components

| Component | File | Responsibility |
| --- | --- | --- |
| Evaluator-facing agent | `starter/agent.py` | Coordinates the full recommendation pipeline |
| Conversation state | `src/conversation_state.py` | Tracks active, revoked and explicit preferences |
| Catalog retrieval | `src/catalog_index.py` | Performs BM25 candidate retrieval |
| Constraint reranker | `src/ranking.py` | Applies rarity-aware second-stage ranking |
| Configuration | `src/config.py` | Stores tuned parameters and question order |
| Text utilities | `src/text_utils.py` | Normalises and tokenises text |

---

## 9. Final Public Evaluation Performance

| Metric | Result |
| --- | ---: |
| Hit Rate @ 10 | **0.965** |
| MRR | **0.6655** |
| MTTC | **2.73** |
| Efficiency | **0.8270** |
| Recommended Technical Score | **0.8476** |

The final architecture was selected through iterative ablation testing. A summary of the major experiments is available in:

`results/experiment_summary.csv`
