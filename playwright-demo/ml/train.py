"""Train a small classifier to flag duplicate-transfer review on synthetic data."""
from sklearn.dummy import DummyClassifier
from sklearn.metrics import confusion_matrix
from sklearn.tree import DecisionTreeClassifier, export_text

FEATURES = ["same_reference", "same_amount"]
# 0 = routine handling, 1 = review as a possible duplicate.
# Synthetic examples, deliberately small so the decision rule is easy to inspect.
TRAIN = [
    ([0, 0], 0), ([0, 1], 0), ([1, 0], 0), ([1, 1], 1),
    ([0, 1], 0), ([1, 0], 0), ([1, 1], 1), ([0, 0], 0),
]
TEST = [([1, 1], 1), ([0, 1], 0), ([1, 0], 0), ([1, 1], 1)]


def main():
    x_train, y_train = zip(*TRAIN)
    x_test, y_test = zip(*TEST)
    baseline = DummyClassifier(strategy="most_frequent").fit(x_train, y_train)
    model = DecisionTreeClassifier(max_depth=2, random_state=42)
    model.fit(x_train, y_train)

    print(f"Training examples: {len(TRAIN)} | Separate test examples: {len(TEST)}")
    for name, estimator in [("Majority-class baseline", baseline), ("Decision tree", model)]:
        predictions = estimator.predict(x_test)
        tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
        print(f"{name}: {tp} duplicates flagged, {fn} missed, {fp} false alerts, {tn} routine cases handled.")
    print("\nLearned tree (1 means review):")
    print(export_text(model, feature_names=FEATURES))


if __name__ == "__main__":
    main()
