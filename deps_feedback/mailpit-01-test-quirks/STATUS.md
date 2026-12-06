# Status

- **Upstream:** not reported yet.
- **In the project:**
  - `MP_MAX_MESSAGES: "0"` in `compose.yaml`, and Mailpit emptied at the
    start of each backend run (`backend/tests/conftest.py`);
  - the latest email chosen by `Created` in `e2e/tests/helpers.ts`,
    and in `mailpit_email` of `backend/tests/core/conftest.py`, used
    only by the few backend tests that send through SMTP (`real_smtp`);
    the other backend tests read the emails from an in-memory recorder,
    in sending order.
- **Backlog:** Tooling: pin the Mailpit image.
- **Done when:** this stays as long as the tests use Mailpit. The image
  is not pinned, so check this folder when a Mailpit change breaks an
  email helper.
