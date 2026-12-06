# Status

- **Upstream:** not reported yet.
- **In the project:** `release_on_cut_response` in
  `backend/src/gilda/db.py`, a middleware that closes the request's
  database session left open by a cut response, and sends a response's
  start shielded from cancellation.
- **Backlog:** none.
- **Done when:** Litestar's compression no longer leaves a cut
  streamed response without its start, or Advanced Alchemy closes the
  request's session however the request ends. The middleware can then
  go, and this folder.
