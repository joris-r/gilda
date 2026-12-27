# Gilda: index

Purpose:
- Gilda schedules the volunteers of small associations: each
  association has weekly slots, its members say when they are
  available and sign up for the openings, and its managers fill the
  gaps.
- One site on the internet, holding its users' emails.

Non-goals:
- No notification: members are not told of changes to their
  association or its schedule.
- One site, one time zone.

Depends on:
- [/common](common/README.md): what every screen shares.
- [/core](core/README.md): accounts, sessions, associations and their
  members.
- [/planning](planning/README.md): the schedule of an association and
  its members' registrations.
- [/home](home/README.md): My associations, the summary of each
  association.

Documents:
- [technical.md](technical.md): stack, parts, conventions and tests.
- [security.md](security.md): the threat model.
- [_design/](_design/): the mockup of Not found, checked by eye.
- [api.md](api.md): what holds for every request, and the work the server
  runs by itself.
- [ui.md](ui.md): Not found.
- [scenarios.md](scenarios.md): typical use, and an attacker playing a
  threat.
