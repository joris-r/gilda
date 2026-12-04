# Member names

Each member has a member name in each association, by default their
display name. Members who share a member name get "-1", "-2"… there;
each member can then choose their local name in the association, and
change their display name.

## Outline

1. Local names done.
2. Change my local name done.
3. Change my display name: /core/operations/change-display-name,
   /core/ui/header, /security/threats, `_design/header.html`.

## Lessons

- 3: the Members list and the "Use my display name (...)" label read the signed-in user's `display_name` from `AssociationDetail`, so a display-name change must refresh them; `_member_label` in `test_general_rules.py` picks the "Edit ..." button because own lines hold two buttons.

## For the human

- Concurrent uniqueness: two simultaneous "Add a member" requests with the same name in one association can both pass, so a lock per association, or a unique index on lower(member name), would keep /core/model/membership/distinct-names.
- Renaming only the case: a member named "Alice-2" cannot change it to "alice-2" while another member's display name is "Alice", as /core/operations/set-local-name/same compares letter for letter and /core/operations/set-local-name/taken compares variants ignoring case.
