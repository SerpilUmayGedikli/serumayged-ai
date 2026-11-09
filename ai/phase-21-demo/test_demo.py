from app import PredictionRequest, health, predict
from train import train

report = train()
assert report["accuracy"] >= 0.5
assert health()["status"] == "healthy"
response = predict(PredictionRequest(features=[0, 0, 0, 0, 0, 0]))
assert "positive_probability" in response
try:
    PredictionRequest(features=[0])
    raise AssertionError("Input validation was not enforced")
except ValueError:
    pass
print("PASS Phase 21 synthetic ML training and API handler validation")
