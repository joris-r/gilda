# Design

- The interface follows the browser's light or dark preference.
- Header: it stays at the top of the window as the page scrolls.
- Header: a long path is shortened on a narrow screen; there, the tabs
  scroll sideways, the current tab in view.
- Forms: on a narrow screen, a dialog spans the screen's width at its
  bottom.
- Members' preferences: when it scrolls horizontally, the member names
  stay in view.
- My associations: the registrations under "Later" look lighter, but
  the proposed and obsolete ones, and those that "you're away that
  day." follows.
- Schedule:
  - each week has one column per weekday on which an occurrence or an
    obsolete registration of the shown weeks falls, or a closed day:
    a date of the shown weeks that a closure covers, on a slot's
    weekday; time runs down,
    on the same scale in every week, from the earliest start to the
    latest end of the shown occurrences and obsolete registrations,
    rounded to whole hours, on a scale left free when none is shown;
  - an occurrence, or an obsolete registration, is placed and sized by
    its start and end; those of a day that overlap sit side by side;
  - on a narrow screen, each week has one row per such weekday, and
    time runs from left to right;
  - the days before today look different from the others;
  - the planning period's lines and the background of the days within
    it share an accent colour, used by nothing else on the screen;
  - occurrences and obsolete registrations after the period's last
    date are greyed;
  - an occurrence that stands out as the user's shows their name in
    bold and a wider edge; the occurrence the Schedule was opened at
    has a ring around it, in the text colour; neither brings a new
    colour.
- Occurrence menu: it opens beside the occurrence clicked, on its
  right when it fits, else on its left, above or below, inside the
  window; on a narrow screen, it spans the screen's width at its
  bottom, as a dialog does.
