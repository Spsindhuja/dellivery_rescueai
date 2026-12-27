# Architecture

```mermaid
flowchart LR
  TMS[(Dellivery TMS)] -->|read NDR| O[Agent orchestrator]
  C[Customer web chat] <--> O
  O -->|write, then read back| TMS
  O --> DB[(SQLite)]
  DB --> U[Ops console]
```

## Data model
- `NDREventModel`: one row per AWB with reason, state, outcome, write-back status and timestamps.
- `ConversationModel`: messages (JSON), language, current step, takeover and opt-out flags.

## Trade-offs
- Rule-based agent, no LLM: predictable and free per message, weaker on unseen phrasing.
- A change needs the customer's "yes" and is reported done only after reading it back.
- NDRs are read on demand; no polling or webhook yet.
- SQLite and in-memory TMS keys: run one process only; a restart may lose keys and, on ephemeral hosts, data.
- One shared operator login, also covering the demo customer chat.
