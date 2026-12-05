# UI

## My availability

    absence overlaps another one." …
  - [absence-registrations] When it returns registrations, the dialog
    closes and a confirmation asks "You are registered during this
    absence: <registrations>. Cancel these registrations?", each
    registration as its date and times, e.g. "Thu 3 Dec 2026,
    10:00–13:00", separated by "; ", with "Yes, cancel them" and "Keep
    them"; "Yes, cancel them" runs
    /planning/operations/cancel-absence-registrations for the absence.
    In French: "Vous avez des inscriptions pendant cette absence :
    <registrations>. Les annuler ?", "Oui, les annuler", "Les garder".
    "This absence overlaps another one." …
  - [edit-absence-registrations] When it returns registrations: as
    /planning/ui/my-availability/absence-registrations.

## Schedule

  from the others. …
- [own-absent] Such an occurrence that one of the user's absences
  covers, as /planning/model/absence defines it, has an absence icon,
  whose text is as /planning/ui/occurrence-menu/absent gives it.
  Schedule opens at its top. …
- [arrive] Opened at an address naming a date, start and end, its form
  left free, it is scrolled instead so that the occurrence, or the
  obsolete registration, with that date, start and end is in view, and
  it has a ring until the user leaves the page. With none in the shown
  weeks: as /planning/ui/schedule/scroll-today.
