Submission Note for Tredence - AI Engineer Intern Assignment

Implemented a minimal workflow/agent engine using FastAPI. Key features:
- Nodes are Python callables that read and update a shared state dict.
- Branching via `next_node` and looping supported.
- Tool registry and Code Review Mini-Agent sample implemented.
- Endpoints:
  - POST /graph/create
  - POST /graph/run  (sync)
  - POST /graph/run_async  (returns run_id immediately; background execution)
  - GET /graph/state/{run_id}

Improvements made: added background run support so the client does not block while long workflows execute.
