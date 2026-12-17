# Gilda: UI

## Not found

Route:
- Any path that leads nowhere, signed in or not.

Mockup:
- `_design/not-found.html`

Shows:
- [status] It answers 404. An association screen whose slug is unknown
  is not Not found: core's Unknown association.
- [shown] "Page not found", then "Back to the home page", leading to
  `/`.
- [header] Its header is the signed-out one, signed in or not.

## Language

Statements:
- [default] The interface opens in French when the browser prefers
  French, in English otherwise.
- [emails] An email the user triggers, e.g. the sign-in code email, is
  in the interface's language.

## Forms

Mockup:
- `_design/forms.html`

Statements:
- [create] "+" then its name opens a form to create: a button for a
  dialog, a link for a form on its own page; with nothing to enter, a
  button creates at once.
- [edit] An edit icon on a line opens a form to change it.
- [delete] A delete icon on a line asks for confirmation.
- [icon-names] Each icon is named by its action, e.g. "Edit the
  period", "Delete the closure".
- [limits] The fields Name, Display name, Label and Email hold at most
  100, 100, 200 and 320 characters: the browser takes no more, and a
  request that exceeds them shows the generic error.
- [dialog] A form opens in a dialog with a title, its fields, its
  submit button, "Cancel" and a close button.
- [form-focus] It opens with the focus on its first field, unless its
  screen names another place.
- [close] "Cancel", the close button and Escape close it, changing
  nothing.
- [success] On success, the dialog closes and the screen shows the
  result and its message, if any.
- [failure] On failure, the dialog stays open, with its message.
- [confirmation] A confirmation opens in a dialog with its question,
  its action button and "Cancel", unless its screen names another
  button for "Cancel".
  - [focus] It opens with the focus on "Cancel", or the button named
    for it, unless its screen names another place.
  - [cancel] "Cancel" and Escape close it, changing nothing, even after
    a failed try.
  - [nested] Confirming one asked from a form's dialog also closes
    that form.
- [fresh] The message of a refused or failed try in a dialog, the
  generic error included, shows in that dialog only, until the next
  try or the dialog closes: opened again, the dialog shows none.
- [native] Until Datastar has started, the browser running no scripts
  included, sending a form does nothing: the page stays, what was typed
  stays, and no field reaches the URL.
- [managers] Only managers see the buttons and icons that create, edit
  or delete an association's data; a member's own data, on My
  availability, has them for every member.

## Errors

Statements:
- [generic] An operation refused or failing, on the server or on the
  way to it, where the screen names no message for it: "Something went
  wrong. Try again." on its screen.
- [kept] What was typed stays.
- [once] A trigger sends its operation once: after a refusal or a
  failure, on the server or on the network, nothing sends it again but
  one of its triggers firing anew: the user acting again, its page
  opening again when the page runs it on opening, or another event its
  screen names as a trigger.

## No JavaScript

Mockup:
- `_design/no-javascript.html`

Shows:
- [notice] On every page, when the browser runs no scripts, a notice
  shows above the header, as /contents/no-javascript-notice.
- [not-started] On every page, while the browser runs scripts, the
  page has finished loading and Datastar has not started, a notice
  shows above the header, as /contents/not-started-notice.
- [absent] When the browser runs scripts, no notice shows before the
  page has finished loading, nor once Datastar has started.

## Name order

Statements:
- [names] Wherever a screen sorts by name, names are sorted
  alphabetically, ignoring case and accents, e.g. "émile" and "Émile"
  before "Zoé"; between names that are equal once case and accents are
  ignored, the order is left free.

## Changed identifier

Statements:
- [actions] An action on an association or its data, from a screen
  opened before the association's identifier changed, My associations
  included, acts as it would from that screen opened after the change;
  a screen of the association that the action then leads to opens at
  its current URL.

## Notices

Statements:
- [led] A message that an action shows on the screen it leads to,
  e.g. "<name> is deleted." on My associations, shows on that screen
  once it opens in the tab where the action ran; no other screen
  shows it, in that tab or another. Whether it shows again when that
  screen reloads is left free.

## Actions

Statements:
- [cross-site] An action requested from another site, e.g. by a form
  it submits or a script it runs, is refused and changes nothing.
