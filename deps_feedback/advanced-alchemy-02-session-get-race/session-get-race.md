Title: SQLAlchemyAsyncSessionBackend.get fails with StaleDataError when the session is deleted concurrently

Version: advanced-alchemy 1.12.0, Litestar 2.25, SQLAlchemy 2.1.6, PostgreSQL, Python 3.13.

`SQLAlchemyAsyncSessionBackend.get` renews a session's expiry by reading it and then updating it through the ORM:

```python
session_obj = await self._get_session_obj(db_session=db_session, session_id=session_id)
if session_obj:
    if not session_obj.is_expired:
        data = session_obj.data
        self._update_session_expiry(session_obj)
        await db_session.commit()   # UPDATE ... WHERE session_id = ...
        return data
```

If another request deletes the row between the SELECT and the commit's UPDATE (a sign-out in another tab, or a request that deletes the user's sessions), the flush matches no row and raises:

```
sqlalchemy.orm.exc.StaleDataError: UPDATE statement on table 'user_session' expected to update 1 row(s); 0 were matched.
```

The exception is raised while the session middleware loads the session, so the request fails with a 500 instead of being treated as having no session. The sync backend (`_get_sync`) has the same pattern.

Reproduction: with a stored session, make `_get_session_obj` delete the row on another connection after it returns, then send a request with that session cookie:

```python
original = SQLAlchemyAsyncSessionBackend._get_session_obj

async def deleted_meanwhile(self, *, db_session, session_id):
    found = await original(self, db_session=db_session, session_id=session_id)
    async with self.alchemy.get_session() as other:
        await other.execute(delete(self._model).where(self._model.session_id == session_id))
        await other.commit()
    return found
```

The request answers 500 with the `StaleDataError` above. Under load it happens without patching: two concurrent requests of one session, one of them deleting it.

Suggested fix: renew in one statement, `UPDATE ... SET expires_at = ... WHERE session_id = :id AND expires_at >= now RETURNING data`; when it returns no row, delete the row only if it has expired and return `None`.

## How Gilda avoids it

Not for upstream: how this project lives with the bug.

- `SessionBackend` in `backend/src/gilda/core/sessions.py` overrides
  `get` with the single statement above.
- Found by the backend test
  `test_a_session_signed_out_while_an_action_of_it_runs_stays_deleted[delete account]`,
  which failed with a 500 on `/sign-out` in some full runs.
