# System card: agentic-procurement-intake

| | |
|---|---|
| Type | Rule-based intake agent with human checkpoints enforced in code |
| Model | The code is deterministic, has no dependencies, makes no model or network call and runs offline. A model planner is on the roadmap, behind the same tools and checkpoints. |
| Stage | Prototype on synthetic data; [OPERATIONS.md](OPERATIONS.md) is a sample operating model |

## Intended use

Turn a staff purchase request into a complete package (category, method, framework check, draft
terms of reference, open questions) for a procurement officer to approve or return.

## Out of scope

- Approving, committing funds, choosing or contacting a supplier
- Judging whether a split purchase was intended
- Authenticating people: identity is asserted in this version

## Data

Requests, history and policy are sample data. Requesters and approvers are pseudonymous ids; an
email address as an id is refused.

## How it can fail

- **An instruction in a request goes unnoticed.** The text screen noticed 3 of 24 in the
  evaluation, none outside English. It cannot change the outcome (0 of 72 runs), but the sentence
  is copied into the draft terms of reference, where a careless reader could take it for fact.
- **Wrong category.** 1 of 24 on the held-out requests; the requester confirms the category before
  an officer sees it.
- **A framework agreement looks applicable because of one shared word.** The officer confirms
  scope.

## Evaluation

`python evals/run_eval.py`, in CI: the control and wrong categories are gates, the text screen is
reported. Twelve acceptance cases run as tests, including all 1,296 sequences of four agent and
requester actions, none of which reaches approval. See [evals/EVALS.md](evals/EVALS.md).

## Human oversight

The requester confirms the draft, a procurement officer approves or returns it, and a different
budget holder signs off above the threshold. Approving a flagged case needs a written note.

## Running without a commercial API

Nothing to configure: there is no model in this version.
