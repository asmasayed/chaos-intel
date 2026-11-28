import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent
API_ROOT = WORKSPACE_ROOT / "apps" / "api"
sys.path.insert(0, str(WORKSPACE_ROOT))
sys.path.insert(0, str(API_ROOT))

from fastapi.testclient import TestClient
from apps.api.main import app

client = TestClient(app)

# Test Health
health_res = client.get("/health")
assert health_res.status_code == 200
print("[1] Health Check: OK!")

# Test Ingestion Analysis on Demo Application
res = client.post("/api/v1/applications/analyze", json={
    "source_path": "examples/demo-ecommerce-app",
    "app_name": "Demo E-Commerce Services"
})
print(f"[2] Analyze Response Status: {res.status_code}")
if res.status_code == 201:
    data = res.json()
    print("[+] Successfully analyzed and persisted application!")
    print(f"    App ID: {data['application']['id']}")
    print(f"    Technologies: {data['application']['technologies']}")
    print(f"    Services Count: {len(data['services'])}")
    print(f"    Graph Nodes: {len(data['graph']['nodes'])}, Edges: {len(data['graph']['edges'])}")
    print(f"    Risk Indicators: {len(data['risks'])}")
    print(f"    Test Candidates: {len(data['candidates']['test_candidates'])}")
    print(f"    Experiment Candidates: {len(data['candidates']['experiment_candidates'])}")
else:
    print(f"[-] Analysis Error: {res.text}")
    sys.exit(1)

# Test Listing Applications
list_res = client.get("/api/v1/applications")
assert list_res.status_code == 200
print(f"[3] List Applications: Found {len(list_res.json())} apps in database.")
print("=== ALL API ENDPOINTS VERIFIED & PASSING ===")
