# Interface language (English / Korean)

[한국어](LANGUAGE.ko.md)

The web app (`sipi.html`) shows its interface in English or Korean. The **한국어 / English**
button in the top bar switches between them.

- **First visit:** the browser language decides. A browser that prefers Korean (`ko`, `ko-KR`)
  starts in Korean; every other language starts in English.
- **Choice:** the button stores the choice in this browser (`localStorage` key `sipi-lang`).
  It is kept after a reload and is not part of any project or design file.
- **Unchanged:** numbers, units, file names, schema names, port names, engine template names
  and summaries, design names you type, and every saved file: files are written from the
  inputs, not from the page text, so they do not depend on the language.
- **Engine messages:** a message from the engine that has no translation is shown in its
  original words, followed by a short Korean note. Known messages are translated.

## Where the strings are

`ui/i18n.js` holds every interface string: `STRINGS` lists `[English, Korean]` pairs and
`PATTERNS` lists parameterised messages (each with a sample). The modules keep writing
English. In Korean mode `i18n.js` translates text and the `placeholder`, `aria-label`,
`title` and `label` attributes whose whole text has an entry, including text the modules
write later. Switching back to English restores the exact English page. Text inside
`<code>` and `<pre>` is never translated.

To add a string, write it in English in the module and add its pair (or pattern with a
sample) to `i18n.js`; `i18n.test.mjs` fails until it is there.

## Checks

| Check | Needs | Time | Confirms |
|---|---|---|---|
| `node --test workbench/tests/i18n.test.mjs` | Node | < 1 s | every key has Korean text (no duplicates, Hangul present); every pattern sample is translated with its numbers and file names kept; every text of `sipi.html` and the form page and every interface message of the module scripts has an entry; language choice order; engine messages keep their words |
| `node workbench/tests/i18n-browser.mjs STAGED_DIR` | staging, Chrome | about 1 min | English browser starts in English; the button switches to Korean, stores the choice and keeps it after reload; result values unchanged; switching back restores the exact English page; no English interface text left on modules 1–4, the catalog view and the phone hand-off; no horizontal overflow at 390 px; a Korean browser starts in Korean |

The browser check needs no field solver: it runs on any staged workspace.
