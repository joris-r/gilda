# Planning: api-server

Part:
- /common/technical/server

Default inputs:
- `user`: the user of the session that /core/api-server/use-session leaves
  to the request; none without one.
- `now`: the time of the request.

Format:
- [trimmed] A note or a label goes through `trim` before its type is
  checked.
- [ids] An entity is given by its id, an association by the slug in the
  URL of the request. One that names nothing, whatever its form, is of
  its type when a case of the operation answers it.

## Show slots

Runs:
- /planning/operations/show-slots

## Add slot

Runs:
- /planning/operations/add-slot

## Edit slot

Runs:
- /planning/operations/edit-slot

## Delete slot

Runs:
- /planning/operations/delete-slot

## Add closure

Runs:
- /planning/operations/add-closure

## Edit closure

Runs:
- /planning/operations/edit-closure

## Delete closure

Runs:
- /planning/operations/delete-closure

## Set planning period

Runs:
- /planning/operations/set-planning-period

## Clear planning period

Runs:
- /planning/operations/clear-planning-period

## Show members' preferences

Runs:
- /planning/operations/show-members-preferences

## Show availability

Runs:
- /planning/operations/show-availability

## Set preference

Runs:
- /planning/operations/set-preference

## Add absence

Runs:
- /planning/operations/add-absence

## Edit absence

Runs:
- /planning/operations/edit-absence

## Delete absence

Runs:
- /planning/operations/delete-absence

## Cancel registrations

Runs:
- /planning/operations/cancel-registrations

## Set note

Runs:
- /planning/operations/set-note

## Delete note

Runs:
- /planning/operations/delete-note

## Get schedule

Runs:
- /planning/operations/get-schedule

## Show occurrence

Runs:
- /planning/operations/show-occurrence

## Register

Runs:
- /planning/operations/register

## Change registration

Runs:
- /planning/operations/change-registration

## Create share link

Runs:
- /planning/operations/create-share-link

## Revoke share link

Runs:
- /planning/operations/revoke-share-link

## Get shared schedule

Runs:
- /planning/operations/get-shared-schedule
