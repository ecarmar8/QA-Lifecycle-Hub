"""Score structured candidate responses against a labeled synthetic dataset."""
import json
import sys
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def by_id(rows):
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError("Duplicate case IDs")
    return indexed


def validate_documents(ids, documents):
    if (
        not isinstance(ids, list)
        or any(not isinstance(doc, str) or doc not in documents for doc in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("Expected a list of unique known document IDs")


def evaluate(dataset, submission):
    documents = dataset["documents"]
    cases = by_id(dataset["cases"])
    rows = by_id(submission["rows"])
    if not cases or rows.keys() != cases.keys():
        raise ValueError("Candidate must cover every dataset case exactly once")

    accuracy = hits = answerable = 0
    all_passed = True
    print(f'{submission["candidate"]} | {submission["source"]}')
    for case_id, case in cases.items():
        row = rows[case_id]
        doc = case["doc"]
        validate_documents(row["retrieved"], documents)
        validate_documents(row["citations"], documents)
        correct = row["answer_code"] == case["answer_code"]
        accuracy += correct
        cited = set(row["citations"])
        if doc is None:
            supported = correct and not cited
        else:
            if doc not in documents:
                raise ValueError("Gold label references unknown document")
            answerable += 1
            hit = doc in row["retrieved"][:2]
            hits += hit
            supported = hit and cited == {doc}
        passed = correct and supported
        all_passed &= passed
        print(f'{case_id}: {"PASS" if passed else "FAIL"} | label={correct} | evidence rule={supported}')
    print(f'Label accuracy: {accuracy}/{len(cases)} | Hit@2: {hits}/{answerable}')
    return 0 if all_passed else 1


if __name__ == "__main__":
    try:
        sys.exit(evaluate(load(Path(__file__).with_name("cases.json")), load(Path(sys.argv[1]))))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        sys.exit(f"Invalid evaluation input: {error}")
