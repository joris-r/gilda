# Changelog

Newest version first.

## 1.1.0 (2026-12-15)

Migration: run the database migrations before starting this version.

Members and names
- Each member has a name of their own in each association; members who
  share a name are told apart by "-1", "-2"…
- A member changes their name in an association; anyone changes their
  display name from the header.
- Blank names are refused, names are kept on one line without
  surrounding spaces, and existing names are cleaned up.
- Maximum lengths: 100 characters for names and association names, 200
  for closure labels, 320 for email addresses, 128 for passwords.

My associations
- The registrations of the next 7 days come first, the later ones
  follow under "Later".
- Each registration leads to the Schedule, opened at its slot.
- A proposed registration no longer offers Confirm.
- Registrations covered by an absence are shown as such.
- The planning-period reminder comes first, and "Choose your slots"
  opens the Schedule at the start of the planning period.

Schedule
- Opens scrolled to today, with one's own slots standing out.
- A new absence that covers one's registrations offers to cancel them;
  the absence icon on one's own slots is red.
- After the planning period's end, only the red slots are greyed.
- On a narrow screen, the Today, Planning start and Planning end lines
  sit within their week.
- Shows at most 24 weeks from the Monday of last week.
- A note is one line of at most 200 characters, and can be deleted.
- The Add a slot dialog opens at 09:00-10:00, moves To along with From,
  and reopens with the values of the last slot added.
- When someone took a slot in the meantime, its menu shows it as it now
  is.
- The Settings and Members screens are now named Slots and Association.

General
- An error shows only in the dialog or screen it comes from.
- Dialogs and sign-in steps open with the focus where you act next.
- A notice says when JavaScript is disabled or fails to start.
- Expired sessions and sign-in codes are deleted daily.
- The Schedule loads faster.
- The API schema is no longer served.

## 1.0.0 (2026-12-02)

First release. Gilda schedules the volunteers of small associations.

Accounts
- Sign in with an email address and a one-time code sent by email, or
  with a password once set.
- Set or change a password, which refuses the most common ones.
- Delete one's account.
- English and French.

Associations and members
- Create an association and manage its name.
- Add members by email, send them an invitation, change their role
  (manager or member), remove them.
- My associations: the list of one's associations, with a summary of
  each.

Schedule
- Managers define the weekly slots, the closures and the planning
  period.
- Members give their availability: preferences per slot, absences and
  a note.
- Members register for the openings and change their registration;
  managers fill the gaps.
- Share the schedule through a link that can be revoked, readable
  without an account.
