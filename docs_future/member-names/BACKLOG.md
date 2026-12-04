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

- 2, 3: tests that add an existing user under another display name now read it as the local name; to read a user's own display name, sign in again on a browser and read the header's raw HTML (`test_general_rules._signed_in_name`), as the parser collapses spaces in a name.
- 2: a local name that is another member's member name, or a variant of another's display name, stays refused by /core/operations/set-local-name/taken.

## For the human

- Concurrent uniqueness: two simultaneous "Add a member" requests with the same name in one association can both pass, so a lock per association, or a unique index on lower(member name), would keep /core/model/membership/distinct-names.
- Renaming only the case: a member named "Alice-2" cannot change it to "alice-2" while another member's display name is "Alice", as /core/operations/set-local-name/same compares letter for letter and /core/operations/set-local-name/taken compares variants ignoring case.
