# Status

- **Upstream:** not reported yet.
- **In the project:** the `get` override of the `SessionBackend` subclass
  in `backend/src/gilda/core/sessions.py`, which renews a session in one
  statement.
- **Backlog:** Sessions: drop the `SessionBackend` subclass.
- **Done when:** Advanced Alchemy renews a session without the
  read-then-update race. The override and this folder can then go.
