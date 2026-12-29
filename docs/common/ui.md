# Common: ui

Part:
- /common/technical/page

Rules:
- [language] Every page is in the language of the `language` cookie;
  without one, in French when the browser prefers French, in English
  otherwise.
- [icon] The browser tab's icon is `_design/favicon.svg`.
- [no-javascript] When the browser runs no scripts, every page shows,
  above its header: "Gilda needs JavaScript to work. Please enable it in
  your browser.", in French "Gilda a besoin de JavaScript pour
  fonctionner. Veuillez l'activer dans votre navigateur."
- [not-started] When the browser runs scripts, and Datastar has not
  started once the page has finished loading, every page shows, above its
  header, until Datastar starts: "Gilda could not start. Reload the page;
  if this keeps happening, check that nothing in your browser blocks its
  scripts.", in French "Gilda n'a pas pu démarrer. Rechargez la page ; si
  cela se reproduit, vérifiez que rien dans votre navigateur ne bloque
  ses scripts."
- [native] Until Datastar has started, sending a form does nothing: the
  page stays, what was typed stays, and no field reaches the URL.
- [once] A call is sent once: after a refusal or without an answer, only a
  trigger of its event firing again sends it again.
- [waiting] A button is disabled while a call waits for its answer that a
  click on it or its submit sent, or that an outcome of that call
  triggered.
- [limits] A text field takes no more characters than its type allows,
  unless its section has a message that names the limit.
- [form] A dialog that holds a form has a title, then its fields, its
  submit button, "Cancel", or the button its section names in its place,
  and a close button; it opens with the focus on its first field, unless
  its section names another place.
- [confirmation] A dialog that asks for a confirmation has its question,
  its action button and "Cancel", or the button its section names in its
  place; it opens with the focus on that last button, unless its section
  names another place.
- [close] "Cancel", or the button in its place, the close button and
  Escape close a dialog, and change nothing.
- [kept] After a refusal, or without an answer, what was typed stays.
- [failure] After a refusal, or without an answer, a dialog stays open,
  and the message shows in that dialog only, unless its section says
  otherwise.
- [fresh] The message of a refusal, or of an answer that did not come,
  leaves a dialog when the user next tries.

Default outcomes:
- [signed-out]
  - goes to `/`

Default no answer:
- [failed]
  - ./error shows "Something went wrong. Try again."
