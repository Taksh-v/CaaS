from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

response = client.post(
    "/api/v1/cyber/policies/generate",
    json={"policy_type": "INFO_SEC"}
)
print(f"Status Code: {response.status_code}")
print(f"Response Body: {response.json()}")
