# JSON Schemas for saved documents

[한국어](../../locales/ko/pages/packages/sipi/json_schemas.md)

`schemas/` holds one JSON Schema (draft 2020-12) for every saved document
version that `sipi.execution.saved_schemas()` registers, at
`schemas/<name>/<version>.schema.json` (for example
`schemas/quasistatic-line/1.schema.json` for `sipi.quasistatic-line/1`), and
`schemas/document.schema.json`, which accepts any registered document and
selects the per-version schema from its `schema` field. A web page or another
tool can use them to check a file's shape before sending it to SIPI.

Each schema checks:

- that the value is an object and `schema` is exactly that version's name;
- the top-level field names: every required field present, no unknown field.

They do **not** check value types, ranges, units, array shapes, nested objects
(including nested documents such as a quasistatic line's `section`) or
cross-field rules such as strictly increasing frequencies or a matching
geometry. The engine checks those, and it is the final authority:
`sipi.execution.normalize_saved(text)` accepts a document or raises
`ValueError`. A document a schema accepts can still be refused by the engine;
a document the engine accepts is never refused by its schema (tested below).

The files are generated, not written by hand. `tools/json_schemas.py` loads the
registry sample of every version (the samples the test suite already requires
for every registered version, plus the field-coverage samples of
`tests/sipi/test_execution.schema_samples()` where one sample cannot use every
optional field of its version) with the engine's own `from_dict`, records the
field checks it makes on the whole document, and then asks the engine: a field
is required only if the engine refuses the sample without it, and unknown
fields are refused only if the engine refuses one. For example,
`sipi.transmission-line/9` may omit `recovery`, because the engine fills it in.

```sh
PYTHONPATH=src python tools/json_schemas.py          # regenerate schemas/
PYTHONPATH=src python tools/json_schemas.py --check  # exit 1 if out of date
```

Regenerate after adding or changing a saved version; the test fails until
`schemas/` matches.

`tools/tests/test_json_schemas.py` checks, with a small built-in evaluator of
the keywords the generator writes (no JSON Schema library is a dependency):

- the files are current and there is one per registered version;
- every registry sample, every document nested in one, and every SIPI document
  in the repository's JSON fixtures is accepted by its schema and by
  `document.schema.json`;
- for every version, an unknown field, an unregistered `schema` name, a
  non-object and each missing required field are refused by both the engine
  and the schema;
- the looser cases below are refused by the engine and accepted by the schema.

Where the schemas are looser than the engine:

| Case | Example in `sipi.quasistatic-line/1` |
|---|---|
| value type | `frequency_hz` given as a string |
| range | negative `length_m` |
| nested object fields | an unknown field inside `section` |
| nested document version | `section.schema` an unregistered version |
| cross-field rules | decreasing `frequency_hz` |

The `$id` of each file is its address on the main branch
(`https://raw.githubusercontent.com/fieldalgo/sipi/main/schemas/...`); the
index refers to the per-version files by relative path.
