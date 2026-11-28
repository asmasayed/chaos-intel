import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from services.application_intelligence.pipeline import ApplicationIntelligencePipeline

pipeline = ApplicationIntelligencePipeline()
result = pipeline.analyze("examples/demo-ecommerce-app", "Demo App")
print("SUCCESS!")
print(f"Discovered: {len(result['services'])} services, {len(result['application']['technologies'])} technologies")
print(result["summary"])
