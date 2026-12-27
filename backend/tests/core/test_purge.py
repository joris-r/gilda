from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from gilda.core.services import AccountService
from gilda.db import create_database_config
from tests.conftest import clock
from tests.core.conftest import (
    latest_code,
    leaves,
    run_sql_rows,
    send_code,
    sign_in,
    sign_in_by_code,
    sign_up,
    signed_in_as,
    unique_email,
)
from tests.core.test_session_in_flight import stored

# A purge deletes the rows of every email: run long before the time of any other test, it finds
# only those of this one. For the same reason, one test runs it once.
PURGE_AT = datetime(2000, 1, 3, 12, tzinfo=UTC)
SECOND = timedelta(seconds=1)
WRONG_PASSWORD = "not the password"


def at(before: timedelta) -> None:
    """Moves the application's clock to `before` the purge."""
    clock.move_to(PURGE_AT - before)


def purge(server: Any) -> None:
    async def run() -> None:
        config = create_database_config()
        async with AsyncSession(config.get_engine()) as db_session:
            await AccountService(db_session, clock).purge()
            await db_session.commit()
        await config.get_engine().dispose()

    server.blocking_portal.call(run)


def rows_of(table: str, emails: list[str]) -> list[str]:
    """The email of each row of `table` that is of one of `emails`, sorted, read from the
    database: no screen shows these rows."""
    query = {
        "sign_in_code": "SELECT email FROM sign_in_code",
        "sign_in_code_send": "SELECT email FROM sign_in_code_send",
        "password_failure": (
            "SELECT email FROM password_failure JOIN user_account ON user_account.id = user_id"
        ),
    }[table]
    return sorted(str(row[0]) for row in run_sql_rows(query) if row[0] in emails)


# /core/operations/purge/purged
# /core/operations/purge/codes
# /core/operations/purge/code-sends
# /core/operations/purge/password-failures
# /core/operations/purge/sessions
def test_deletes_what_no_longer_counts_and_nothing_else(
    server: Any, new_client: Callable[[], Any]
) -> None:
    codes = [unique_email(name) for name in ("Expired", "JustExpired", "Live", "Spent")]
    long_expired, just_expired, live, spent = codes
    sends = [unique_email(name) for name in ("Older", "HourOld", "Recent")]
    older_send, hour_old_send, recent_send = sends
    failures = [unique_email(name) for name in ("Ada", "Bea", "Cleo")]
    older_failure, quarter_old_failure, recent_failure = failures
    browser = new_client()
    signed_in = new_client()
    not_shared, shared_6_hours, shared_less = new_client(), new_client(), new_client()

    at(timedelta(hours=7))
    dora = unique_email("Dora")
    sign_up(not_shared, "Dora", dora)
    at(timedelta(hours=6))
    assert leaves(sign_in(shared_6_hours, dora, shared=True))
    at(timedelta(hours=6) - SECOND)
    assert leaves(sign_in(shared_less, dora, shared=True))
    at(timedelta(hours=2))
    sign_up(signed_in, "Ada", older_failure)
    sign_up(new_client(), "Bea", quarter_old_failure)
    sign_up(new_client(), "Cleo", recent_failure)
    at(timedelta(minutes=90))
    send_code(browser, older_send)
    at(timedelta(hours=1))
    send_code(browser, hour_old_send)
    at(timedelta(hours=1) - SECOND)
    send_code(browser, recent_send)
    at(timedelta(minutes=50))
    send_code(browser, long_expired)
    at(timedelta(minutes=30) + SECOND)
    send_code(browser, just_expired)
    at(timedelta(minutes=30))
    send_code(browser, hour_old_send)
    at(timedelta(minutes=30) - SECOND)
    visitor = new_client()
    send_code(visitor, live)
    live_code = latest_code(live)
    at(timedelta(minutes=20))
    sign_in(browser, older_failure, WRONG_PASSWORD)
    at(timedelta(minutes=15))
    sign_in(browser, quarter_old_failure, WRONG_PASSWORD)
    at(timedelta(minutes=15) - SECOND)
    sign_in(browser, recent_failure, WRONG_PASSWORD)
    at(timedelta(minutes=10))
    send_code(browser, spent)
    wrong_code = "000000" if latest_code(spent) != "000000" else "111111"
    for _ in range(5):
        sign_in_by_code(browser, spent, wrong_code, "Spent")
    at(timedelta(minutes=5))
    sign_in(browser, quarter_old_failure, WRONG_PASSWORD)
    at(timedelta())
    assert rows_of("sign_in_code", codes) == sorted(codes)
    assert rows_of("sign_in_code_send", sends) == sorted([*sends, hour_old_send])
    assert rows_of("password_failure", failures) == sorted([*failures, quarter_old_failure])

    purge(server)

    # A code with 5 wrong tries is not expired.
    assert rows_of("sign_in_code", codes) == sorted([live, spent])
    assert rows_of("sign_in_code_send", sends) == sorted([hour_old_send, recent_send])
    assert rows_of("password_failure", failures) == sorted([quarter_old_failure, recent_failure])
    sessions = [b.cookies["session"] for b in (not_shared, shared_6_hours, shared_less)]
    assert [stored(session_id) for session_id in sessions] == [True, False, True]
    assert signed_in_as(signed_in) == "Ada"
    assert leaves(sign_in(new_client(), older_failure))
    assert leaves(sign_in_by_code(visitor, live, live_code, "Live"))
