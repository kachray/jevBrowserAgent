# Jev (TypeSafe System One) API contract

## 1. Sources and scope

Copies of the URLs below, downloaded 2026-12-23 21:19 +05:30:

- https://docs.typesafe.ai/llms.txt (listed only; not used as a source)
- https://docs.typesafe.ai/introduction/quickstart.md
- https://docs.typesafe.ai/api/system-one.md
- https://docs.typesafe.ai/api/errors.md
- https://docs.typesafe.ai/api/list-models.md
- https://docs.typesafe.ai/api/regional-endpoints.md
- https://docs.typesafe.ai/models.md
- https://docs.typesafe.ai/primitives/choice.md
- https://docs.typesafe.ai/confidence.md
- https://api.typesafe.ai/openapi.json

No live call has been made. Verified means stated in the files above,
not tested against the API. Unknown means the files do not settle it.
Scope: Choice questions with text or JSON `state`. Other question
types and assets are named only, not described. Citations show the
file in brackets, then a quote from it.

## 2. Endpoint

- Base URL: [openapi.json] servers "https://api.typesafe.ai".
- POST /v1/systemone: [openapi.json] path `/v1/systemone`;
  [introduction-quickstart.md] "POST https://api.typesafe.ai/v1/systemone".
- GET /v1/models: [openapi.json] path `/v1/models`;
  [api-list-models.md] "List the models and aliases available to the
  authenticated account."
- Default region: [api-regional-endpoints.md] "TypeSafe does not
  guarantee that successive requests are processed in the same region."
- US endpoint: [api-regional-endpoints.md] "The US endpoint,
  `api.us.typesafe.ai`, processes requests only in the United States."
  and "The request path and body stay the same."

## 3. Authentication

- [openapi.json] security scheme `HTTPBearer`:
  `"type":"http","scheme":"bearer"`. Both operations declare
  `"security":[{"HTTPBearer":[]}]`.
- [introduction-quickstart.md] "Authorization: Bearer <API_KEY>".
- [api-system-one.md] "Send your API key in the Authorization header as
  `Bearer <API_KEY>`."
- Missing key: [api-errors.md] 401, "Missing or invalid API key. Check
  the `Authorization` header."

## 4. Request

- [introduction-quickstart.md] "Content-Type: application/json";
  [openapi.json] request body `application/json`.
- Required fields: [openapi.json] SystemOneRequest
  `"required":["model","state","questions"]`.
- `model`: string. [openapi.json] "Name or alias of the model to use."
  and "Available names are returned by GET /v1/models."
- `state`: anyOf string, object, array. [openapi.json] "The content all
  questions in this request refer to."
- `questions`: object, minProperties 1. [openapi.json] "Questions to
  ask about the content, each with a name you choose." and "The
  response uses those names to identify the answers."
- Question: oneOf with discriminator property `type`, mapping `noul`,
  `choice`, `score`, `box` ([openapi.json]).
- Choice question, required fields: [openapi.json]
  `"required":["type","criteria"]`.
  - `type`: const `choice`. [openapi.json] "Identifies a question that
    selects one of the choices in criteria."
  - `instructions`: optional; string, object, array, or null.
    [openapi.json] "What the model should decide when choosing an
    option."; [primitives-choice.md] "The question the model answers."
  - `criteria`: object, minProperties 1, maxProperties 255; each value
    string, object, array, or null. [openapi.json] "Choice names and
    descriptions of when each applies." and "A choice without a
    description is interpreted by its name alone."
  - Option limit: [primitives-choice.md] "A Choice question accepts up
    to 255 options".
  - What the model sees: [primitives-choice.md] "The model never sees
    the question id." and "The option names and their descriptions are
    both sent to the model". Field names inside structured instructions
    or criteria: "The model sees the
    names along with the values".
- Out of scope, named only: `noul`, `score`, `box` questions; `assets`
  (optional; [openapi.json] "Image assets require a vision-language
  model."); `multipart/form-data` request bodies; header
  `TypeSafe-Danger-Zone-Images` ([openapi.json] "Set to true to use
  assets or box questions.").

## 5. Response

- Required fields: [openapi.json] SystemOneResponse
  `"required":["model","answers","usage"]`.
- `model`: [openapi.json] "Name of the model that answered the
  questions." and "May differ from the alias supplied in the request."
- `answers`: object keyed by question name, minProperties 1.
  [openapi.json] "Answers keyed by the question names supplied in the
  request." and "Each answer's type matches its question's type."
- Choice answer, required fields: [openapi.json]
  `"required":["type","choice","confidence","probabilities"]`.
  - `type`: const `choice`.
  - `choice`: [openapi.json] "The name of the choice with the highest
    probability among the question's criteria."; [primitives-choice.md]
    "The option with the highest probability."
  - `confidence`: number. [openapi.json] "Confidence in the selected
    choice, from 0 to 1."
  - `probabilities`: object of number. [openapi.json] "Probability of
    each choice in criteria, keyed by choice name, from 0 to 1." and
    "values sum to approximately 1". [primitives-choice.md] "The full
    probability distribution across every option." and "The sum of all
    values is 1."
- `usage`: required `input_tokens`, `output_tokens`, both integer
  ([openapi.json]). `input_tokens`: [openapi.json] "Number of billable
  input tokens used to evaluate the request." `output_tokens`:
  [openapi.json] "Output tokens are currently free of charge."
- Confidence formula: [confidence.md] "A Choice's `confidence` is
  calculated from its top probability". For n options and top
  probability p_max: confidence = (p_max - 1/n) / (1 - 1/n);
  reference: `return (max(probabilities) - 1 / n) / (1 - 1 / n)`. It
  is [confidence.md] "1 when all the probability is on one outcome" and
  "0 when the probability is spread evenly"; "Only the top probability
  counts". Table: 2 options with top 0.75 gives 0.5; 3 options with top
  0.67 gives 0.5; 10 options with top 0.55 gives 0.5.
- Models list response: [openapi.json] ModelMetadataList required
  `models`, array of ModelMetadata with required `name`, `description`,
  `release_date`; "Model release date, formatted as YYYY-MM-DD."
  [api-list-models.md] "Pass a returned model name as `model` in a POST
  /v1/systemone request."

## 6. Models

- Versioned IDs: [models.md] `jev-1.16.0`, `jev-1.14.0`, `jev-1.13.0`.
- Aliases on the copy date: [models.md] `jev-latest` points to
  `jev-1.14.0`, "The latest stable release and the default in our
  client SDKs."; `jev-preview` points to `jev-1.16.0`, "The latest
  preview when available. Otherwise it tracks `jev-latest`." Aliases
  "move when TypeSafe updates the target release".
- List contents: [models.md] GET /v1/models "currently lists the
  aliases"; versioned IDs such as `jev-1.16.0` "are accepted by the
  `model` field" "whether or not they appear in the list".
- Response field: [models.md] "Each response's `model` field returns
  the versioned ID that answered".
- Long-term support: [models.md] table, Jev 1.16 has "LTSafe"
  "(24 months)"; Jev 1.14 and 1.13 show a dash. "We guarantee a
  24-month lifespan from its December 16, 2026 launch"; "12 months"
  notice before retiring Jev 1.16 or any future LTSafe model.
- [models.md] Box "questions require Jev 1.14 or later."
- Pinning: [models.md] send the versioned ID "to keep using the same
  version when an alias moves".

## 7. Limits

- Context: [models.md] table "64k per-request / 32k per-question".
  Per-request is "the `state` plus all questions combined";
  per-question is "the `state` plus any one question". "Jev ingests
  the `state` once and evaluates every question against it in
  parallel." "There is no separate limit on the number of questions in
  a request."
- Long context: [openapi.json] header
  `TypeSafe-Danger-Zone-Long-Context`: "Set to true to use long
  context." [models.md] "Long context is off by default"; "send the
  `TypeSafe-Danger-Zone-Long-Context: true` header"; "the per-request
  context and the per-question context are both 262k tokens"; "Long
  context costs the same per token as any other request."
- Body size: [api-errors.md] "At most 32 MiB. Headers don't count."
- Encoding: [api-errors.md] "UTF-8 JSON without a byte order mark
  (BOM)."
- Nesting: [api-errors.md] "At most 64 nested levels of objects and
  arrays" in each of `state`, `instructions`, and `criteria`.
- Numbers: [api-errors.md] "Finite numbers only." and "Send identifiers
  and exact large quantities as strings."
- Compression: [api-errors.md] `Content-Encoding: gzip` (or `x-gzip`)
  or `zstd`; "Use one compression layer, and keep zstd's window at most
  8 MiB."; "The 32 MiB limit applies to both the compressed and the
  decompressed body."
- Option limit: 255 per Choice question ([primitives-choice.md];
  [openapi.json] maxProperties 255).
- Rate limits: [models.md] "Rate limits are set per organization.";
  "Limits are measured in tokens per second and requests per second.";
  "A request over either limit returns `429 Too Many Requests`."
  Current limits are in the "developer console"; "Higher limits are
  available on custom and enterprise plans."

## 8. Errors

- [api-errors.md] "Errors use standard HTTP status codes with a JSON
  body describing what went wrong."
- 400: [api-errors.md] the body breaks a request rule, such as
  "invalid UTF-8, too much nesting", a non-finite number or a bad
  compressed body; "With `max_tokens_exceeded`, the request
  is longer than the model's" context length.
- 401: "Missing or invalid API key. Check the `Authorization` header."
- 413: "The body is over 32 MiB."
- 415: "The body uses an unsupported `Content-Encoding` or more than
  one compression layer."
- 422: "The request body failed validation", for example a missing
  field or a malformed question.
- 429: "You have exceeded your rate limit. Back off and retry after a
  short delay."
- 529: "TypeSafe is temporarily overloaded. Retry after a short delay."
- [api-errors.md] "A body over 32 MiB returns `413`; the other rules
  return `400`."; a "malformed compressed body returns `400`".
- 400 shape: [openapi.json] HTTPBadRequestError, required `detail`,
  string or object; "Application validation failures returned with HTTP
  status 400." [api-list-models.md] "String details and message fields
  are bounded"; shortened text ends with an ellipsis.
- 422 shape: [openapi.json] HTTPValidationError, `detail` array of
  ValidationError with required `loc` (array of string or integer),
  `msg`, `type`, optional `input`, `ctx`; "Request validation failures
  returned with HTTP status 422."
- Retry guidance: [api-errors.md], for 429 or 529, "retry the request
  with exponential backoff instead of retrying immediately".
- `retry-after`: the only mention is [models.md], about client SDKs
  ("follow the `retry-after` header when the response includes one").
  Not recorded here as API behaviour; see section 11.

## 9. Pricing

- Standard rate: [models.md] table, "Standard price (per Btok / per
  Mtok)": $42 per Btok, $0.042 per Mtok, for all three versions.
  "You pay per input token. Output tokens are free." "A Btok is a
  billion tokens and an Mtok is a million tokens."
- Discount: [models.md] "50% off Jev 1.16 API usage through December
  31, 2026 (UTC)." The introductory rate for `jev-1.16.0` is $0.021
  "per million input tokens". The standard rate applies "starting
  January 1, 2027 at 00:00 UTC." "Output tokens remain free."
- US endpoint: [api-regional-endpoints.md] "Requests to a
  region-locked endpoint cost" 1.1 times the model rate (table: United
  States only, 1.1x).
  [models.md] "For US-only processing, use `api.us.typesafe.ai`."

## 10. Source disagreements

1. Declared error responses: [openapi.json] both operations list only
   200, 400 and 422; [api-errors.md] table also lists 401, 413, 415,
   429 and 529.
2. Probability sum: [openapi.json] "values sum to approximately 1"
   against [primitives-choice.md] "The sum of all values is 1."
3. Response `model`: [openapi.json] and [api-system-one.md] examples
   show `"model":"jev-latest"` (an alias); [models.md] "Each
   response's `model` field returns the versioned ID that answered".
   [primitives-choice.md] and [introduction-quickstart.md] examples
   show `jev-1.14.0`.
4. Top-level fields: [primitives-choice.md] "The top level has three
   fields" against [openapi.json], which also defines optional
   `assets`.
5. List contents: [models.md] GET /v1/models "currently lists the
   aliases" against [api-list-models.md] "List the models and aliases
   available to the authenticated account."

## 11. Unknown

- Request timeouts (none stated).
- Rate limit numbers (only "in the developer console", per
  organization).
- Error body shapes for 401, 413, 415, 429 and 529 (schemas exist only
  for 400 and 422).
- Other 5xx status codes; any status beyond the [api-errors.md] table.
- Probability sum tolerance ("approximately 1" gives no number).
- How ties between probabilities are broken.
- Confidence with one option (formula divides by zero; minProperties 1).
- Whether extra or unknown request fields are rejected.
- Length or character limits on question names or choice names.
- API-level `retry-after` semantics; it appears only in SDK text.
- `max_tokens_exceeded` error body shape.
- Whether GET /v1/models returns versioned IDs as well as aliases.
