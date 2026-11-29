"""Train and evaluate a synthetic remittance review classifier."""
import random

from sklearn.metrics import confusion_matrix, precision_score, recall_score
from sklearn.tree import DecisionTreeClassifier, export_text

FEATURES = ["same_reference", "same_amount", "same_recipient", "seconds_apart"]
THRESHOLDS = (0.30, 0.50, 0.70)


def examples(seed, count):
    rng = random.Random(seed)
    rows = []
    labels = []
    for _ in range(count):
        reference = rng.randint(0, 1)
        amount = rng.randint(0, 1)
        recipient = rng.randint(0, 1)
        seconds = rng.randint(1, 600)
        # Simulated review decisions, with noise to represent incomplete information.
        probability = 0.02
        if amount and recipient:
            probability += 0.42 if reference else 0.10
            if seconds <= 75:
                probability += 0.35
        rows.append([reference, amount, recipient, seconds])
        labels.append(int(rng.random() < probability))
    return rows, labels


def describe(label, actual, predicted):
    tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
    print(f"{label}: {tp} flagged, {fn} missed, {fp} false alerts, {tn} routine cases")
    print(f"  Precision: {precision_score(actual, predicted, zero_division=0):.2f} | "
          f"Recall: {recall_score(actual, predicted, zero_division=0):.2f}")
    return 5 * fn + fp


def main():
    x_train, y_train = examples(42, 1200)
    x_validation, y_validation = examples(43, 400)
    x_test, y_test = examples(44, 400)
    model = DecisionTreeClassifier(max_depth=4, min_samples_leaf=25, random_state=42)
    model.fit(x_train, y_train)
    print("Synthetic data | Train: 1200 | Validation: 400 | Test: 400")
    print("Illustrative cost: a missed duplicate costs five times a false alert.")
    validation_scores = model.predict_proba(x_validation)[:, 1]
    costs = [
        (describe(f"Validation threshold {threshold:.2f}", y_validation, validation_scores >= threshold), threshold)
        for threshold in THRESHOLDS
    ]
    _, threshold = min(costs)
    print(f"Selected threshold on validation data: {threshold:.2f}")
    reference_rule = [int(reference and amount and recipient) for reference, amount, recipient, _ in x_test]
    describe("Held-out exact-match baseline", y_test, reference_rule)
    scores = model.predict_proba(x_test)[:, 1]
    describe("Held-out decision tree", y_test, scores >= threshold)
    case = [[0, 1, 1, 20]]
    score = model.predict_proba(case)[0, 1]
    print(f"New case: different reference, same amount and recipient, 20 seconds apart. "
          f"Score: {score:.2f} | Decision: {'Review' if score >= threshold else 'Routine handling'}")
    print(export_text(model, feature_names=FEATURES))


if __name__ == "__main__":
    main()
