# Decision API contract (Perplexity Decider v1.3 on NVIDIA NIM)

## 1. Sources and scope

Read 2026-12-26:

- [nvidia] https://build.nvidia.com/perplexity-ai/pplx-decider-v1-3
- [nvidia-api]
  https://build.nvidia.com/perplexity-ai/pplx-decider-v1-3/apireference
- [pplx-api] https://docs.perplexity.ai/api-reference/decisions-post.md

One live run was made on 2026-12-27; see section 8. [nvidia] and [nvidia-api]
describe the host we call. [pplx-api] describes Perplexity's own host for the
same model; what rests only on it is Inferred for NVIDIA until a live run.
Scope: choice questions with text state.

## 2. Endpoint and authentication

- POST https://integrate.api.nvidia.com/v1/decisions [nvidia-api].
- Model: perplexity-ai/pplx-decider-v1.3 [nvidia-api].
- Header: Authorization: Bearer <key> [nvidia-api].
- Content-Type: application/json [nvidia-api].
- [nvidia] lists a free endpoint for this model.

## 3. Request

- Required: model (string), state, questions (object, at least one)
  [nvidia-api].
- state: [nvidia-api] documents a string only. [pplx-api] also accepts an
  object or array.
- Choice question: type "choice", optional instructions, criteria mapping
  option names to a description or null, 1 to 255 options [pplx-api].
  [nvidia-api] names the choice type but shows only a noul example.
- An unknown top-level field returns 400 [pplx-api].

## 4. Response

- Required: model (string), answers (object keyed by question name), usage
  with input_tokens and output_tokens, integers of 0 or more [nvidia-api].
- The NVIDIA example returns model "pplx-decider-v1.3", without the
  "perplexity-ai/" prefix [nvidia-api].
- Choice answer: type, choice, confidence, probabilities [pplx-api].
  - choice is the option with the highest probability.
  - probabilities are keyed by option name, each 0 to 1, summing to about 1.
  - confidence is (p_top - 1/n) / (1 - 1/n), and 1 with one option.

## 5. Errors

- Listed by [nvidia-api]: 400, 401, 403, 422 (not processed, or rejected by
  content screening), 429 (rate or concurrency limit), 500.
- The 400 example body is an "error" object with message, type, param and
  code [nvidia-api].
- Listed by [pplx-api] for its own host: also 413, 502, 503 and 504; a 504
  body may not be JSON.

## 6. Limits

- [pplx-api], for its own host: state plus any one question under 256K input
  tokens; body under 32 MiB; 255 options per choice.

## 7. Unknown

- Whether NVIDIA accepts an object or array as state.
- The exact choice answer NVIDIA returns, including any extra field.
- NVIDIA rate limits, quota and terms of the free endpoint, and price beyond
  it.
- NVIDIA context and body size limits, and request timeouts.
- How NVIDIA treats and keeps request data.
- Error body shapes other than the 400 example.
- Redirect behaviour.

## 8. Observed in one live run (2026-12-27)

- Two calls returned 200 in 1.4 and 0.8 seconds. A third got no reply within
  30 seconds; the cause is unknown.
- A string state was accepted.
- The reply model was "pplx-decider-v1.3". Each choice answer had type, choice,
  confidence and probabilities. No extra field broke parsing.
- usage reported 1416 and 1432 input tokens, and 4 output tokens each.
- Section 7 still applies to everything not listed here.
- In a second run, seven calls returned 200 in 0.6 to 13.2 seconds. The last
  three replies were identical.
- In a third run, with action history in state, six calls returned 200 in 0.5
  to 6.1 seconds.
