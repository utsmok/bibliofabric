# Monitor glossary

Every label the report prints, in one place. The JSON payloads on the
data branch keep the underlying enum values.

## Battery outcomes

The battery sends six bare requests per API and reads the answer raw,
before the client library sees it.

### Reproduced

The documented defect happened. For a quirk probe this is the expected,
honest answer; it is not a failure of the client.

### Honored

The API answered the request exactly as asked.

### Signalled in body

A 200 answer whose body reports an error. The API spoke, but outside
HTTP status codes.

### Clamp signalled

The API cut the page size and said so in the answer.

### Documented answer

The probe answer carried the HTTP status the spec records as this
API's stable known behavior, for example the 500 that lobidgnd answers
for a missing id where other APIs answer 404. The row records the
quirk instead of reading inconclusive every night; a different status
shows up as an outcome change.

### Silent data loss

The API cut or dropped data and said nothing. This is the worst bare
outcome: the client cannot defend against what it cannot see.

### Inconclusive

The transport could not answer (timeout, 429, 5xx after one retry), or
the answer shape defeats the extractor. Inconclusive says nothing about
the contract and never counts as a change.

## Client outcomes

What the bibliofabric client did with the same answer.

### Correct answer

The client returned the data the API sent.

### Guarded

The client raised a typed error before or instead of returning bad
data.

### Silent data loss

The client returned fewer or wrong items than the API sent, without
saying so.

### Raised an error

The client raised a typed error for an answer it could not use.

### Crashed

The client raised an exception outside its typed error contract. This
is always a bibliofabric bug.

## Verdicts

How the targeted probe changed between this run and the previous one.

### Quirk still present

The documented defect reproduced in both runs. Normal for a documented
quirk; the client is expected to guard it.

### Fixed upstream

The defect no longer reproduces. Check whether the client-side
workaround can be removed.

### Workaround harmful

The defect is gone but the client outcome got worse: the workaround now
hurts. This is a bibliofabric regression and fails the release gate.

### Client regressed

The defect persists and the client outcome got worse. This is a
bibliofabric regression and fails the release gate.

### New contract break

The defect reproduces now and did not before. Upstream changed; the
gate fails only when the client also got worse.

### Skipped

The probe could not be compared: missing from one run, or the whole API
retired (every battery row answered 410).

### Retired

The API that the probe targets is gone: a 410 with a retirement notice
answered where the data used to be (every battery row for the probe's
API, or the control request of a targeted probe). No verdict about the
quirk or the client is possible; the report shows which probes this
affects.
