# Planning: migrations

## Notes

After:
- /core/migrations/invisible-names

Earlier:
- The `text` of a note may start or end with a blank character, hold
  only blank characters, hold line breaks, or be longer than 200
  characters (Unicode code points). A blank character has the Unicode
  property White_Space, or is U+200B, U+200C, U+200D, U+2060 or U+FEFF;
  a line break is U+000A, U+000B, U+000C, U+000D, U+0085, U+2028 or
  U+2029.

Cases:
- [existing] Effect: the `text` of each note loses the blank characters
  at its ends, then has each run of blank characters that holds a line
  break replaced by one space, then is cut to its first 200 characters,
  then loses the blank characters at its end; a note whose `text` is then
  empty is deleted.

## Closure labels

After:
- /planning/migrations/notes
- /core/migrations/name-lengths

Earlier:
- The `label` of a closure may be longer than 200 characters (Unicode
  code points), and hold line breaks: U+000A, U+000B, U+000C, U+000D,
  U+0085, U+2028 or U+2029.

Cases:
- [cut] Effect: each `label` longer than 200 characters becomes its first
  200 characters.

## Closure label lines

After:
- /planning/migrations/closure-labels
- /core/migrations/name-lines

Earlier:
- The `label` of a closure may hold line breaks: U+000A, U+000B, U+000C,
  U+000D, U+0085, U+2028 or U+2029.

Cases:
- [existing] Effect: in each `label`, each run of blank characters that
  holds a line break becomes one space, a blank character having the
  Unicode property White_Space, or being U+200B, U+200C, U+200D, U+2060
  or U+FEFF.
