# Run a live generation exercise

Open a fresh Claude conversation. Paste the prompt below without supplying the gold labels from cases.json. Record the model version and date. Save the real response as live.json and score it with `py -3.12 eval.py live.json`. Keep the raw answer and read the text manually to confirm that each claim follows from the cited passage. Repeat with the same inputs when changing the prompt. Retrieval is supplied as controlled context in this exercise.

## Prompt

You answer questions about a fictional remittance API. Answer only from the supplied documents. If the documents do not support an answer, abstain and cite nothing. Return only JSON with top-level fields source (use "live Claude output"), candidate (use "live-v1"), and rows. Each row has id, retrieved (copy the supplied document IDs in order), citations (IDs used), answer_code, and answer (short natural-language text). Allowed codes: RETURN_ORIGINAL_ID, CONFLICT_409, INSUFFICIENT_EVIDENCE. Use exactly one row per case.

1. id retry. Question: What happens if I retry the same request? Context: [REM-03] The amount must be a positive integer number of USD cents. [REM-01] A repeated request with the same key and amount returns the original transfer ID.
2. id conflict. Question: What if I reuse the same key with a different amount? Context: [REM-02] A repeated key with a different amount returns an HTTP 409 conflict.
3. id fx. Question: What exchange rate will I receive tomorrow? Context: [REM-03] The amount must be a positive integer number of USD cents.
