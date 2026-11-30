"""The events of an action's answer that lead the page elsewhere. The page leaves once that answer
has ended: leaving earlier cuts it, which Datastar reports as a failure of the action."""

from datastar_py.sse import DatastarEvent, ServerSentEventGenerator

# Leaves once Datastar reports an action ended; past 3 s, leaves anyway.
_ONCE_ENDED = (
    "{{let left = false; const leave = () => {{ if (left) return; left = true; {script} }};"
    " document.addEventListener('datastar-fetch',"
    " (evt) => {{ if (evt.detail.type === 'finished') setTimeout(leave) }});"
    " setTimeout(leave, 3000)}}"
)


def _once_ended(script: str) -> DatastarEvent:
    return ServerSentEventGenerator.execute_script(_ONCE_ENDED.format(script=script))


def redirect(location: str) -> DatastarEvent:
    """Leads the page to `location`, once the answer has ended."""
    return _once_ended(f"window.location = '{location}'")


def reload() -> DatastarEvent:
    """Loads the page again, once the answer has ended."""
    return _once_ended("window.location.reload()")
