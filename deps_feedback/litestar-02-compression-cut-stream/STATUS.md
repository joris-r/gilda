# Status

- **Upstream:** not reported yet.
- **In the project:** `DatastarResponse` of
  `backend/src/gilda/web/answers.py` sends an action's answer whole, in
  place of `datastar-py`'s streamed one. Gzip stays. A route that
  streamed would meet the issue again.
- **Backlog:** none.
- **Done when:** Litestar's compression no longer leaves a cut
  streamed response without its start, or Advanced Alchemy closes the
  request's session however the request ends. `datastar-py`'s response
  can then come back, and this folder go.
