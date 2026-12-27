import re
from collections.abc import Callable
from typing import Any

from tests.core.conftest import rename_association, shown_text
from tests.page import parse
from tests.planning.conftest import Planning, part, shared_page, shared_token, text_of


# /core/ui/dialog-rename-the-association/submit/changed
# /core/operations/update-association/renamed
# /core/ui/component-header/shared
# /planning/ui/page-shared-schedule/header
# /planning/ui/page-shared-schedule/show/schedule
def test_rename_the_association_share_link_keeps_working_and_shows_the_new_name(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", "10:00", "13:00")
    token = shared_token(planning)

    text = shown_text(rename_association(client, planning.association["slug"], "Jardin des Lilas"))

    assert "The association is now Jardin des Lilas." in text
    shared = shared_page(new_client(), token)
    assert shared.status_code == 200
    header = text_of(part(shared.text, "header"))
    assert "Jardin des Lilas" in header
    assert "Jardin partagé des Lilas" not in header
    assert any(re.fullmatch(r"Week \d+", h2.text) for h2 in parse(shared.text).elements("h2"))
