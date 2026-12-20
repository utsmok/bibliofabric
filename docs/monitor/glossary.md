# Glossary

Every label the report prints, in one place. The JSON payloads on the data branch keep the underlying enum values.

## Battery and targeted outcomes

The battery sends six bare requests per API and reads the answer before the client library sees it. A targeted probe reports Reproduced or Not reproduced for one documented defect.

### Reproduced

The documented defect happened. For a quirk probe this is the expected result, not a client failure.

### Not reproduced

The documented defect did not happen in this run.

### API retired

A control request answered HTTP 410, or every bare battery request did. The API is gone; migrate the probes to its replacement.

### Honored

The API answered the request exactly as asked.

### Error status

The API rejected the request with a 4xx status, for example 404 for a missing id.

### Native error body

The answer is a 2xx whose body carries the protocol's own error, for example an OAI-PMH error code, an SRU diagnostic, or a GraphQL errors list.

### Error in body

The answer is a 200 whose body reports an error in the provider's own format instead of an HTTP status.

### Clamp signalled

The API cut the page size and said so in the answer, through an echoed page size or a next link.

### Documented answer

The probe answer carried the HTTP status that this API's spec records as stable known behavior, for example the 500 that lobidgnd answers for a missing id where other APIs answer 404. A different status shows up as an outcome change.

### Wrong answer, no error

The API answered with a result that differs from the request (fewer, extra, or other records, or missing values), and nothing in the answer says so.

### No quota headers

The answer carried no quota headers. Descriptive only.

### Quota headers

The answer carried quota headers. Descriptive only.

### Inconclusive

The transport could not answer (timeout, 429, 5xx after one retry), or the answer shape defeats the extractor. A comparison that involves such an answer cannot decide either. Says nothing about the contract and never counts as a change.

### n.a.

There is no value to show: the probe does not apply to this API, did not run, or the client leg did not run.

### Skipped

The probe did not run, or is missing from one of two runs.

## Client outcomes

What the bibliofabric client did with the same answer.

### Correct answer

The client returned the data the API sent.

### Guarded

The client raised a typed error before or instead of returning bad data.

### Passed on unchanged

The client returned the API's wrong answer without raising an error, so the defect reaches the calling code.

### Raised an error

The client raised a typed error for an answer it could not use.

### Crashed

The client raised an exception outside its typed error contract. This is always a bibliofabric bug.

## Verdicts

A verdict says how one targeted probe changed between this run and the previous one.

### Workaround harmful

The defect is gone but the client outcome got worse: the guard now hurts. A bibliofabric regression; the release gate fails.

### Client regressed

The defect persists and the client outcome got worse. A bibliofabric regression; the release gate fails.

### New contract break

The defect reproduces now and did not before. Upstream changed; the gate fails only when the client also got worse.

### Fixed upstream

The defect no longer reproduces. Check whether the client-side workaround can go.

### Quirk still present

The documented defect reproduced in both runs. Normal for a documented quirk; the client is expected to guard it.

### Defect absent

The defect did not happen in either run. The probe keeps watching: if the defect comes back, the next comparison reports a new contract break.
