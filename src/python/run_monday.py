# ⚙️ Oracle Systems - Monday Agent Core Runner
import uvicorn
from fastapi import FastAPI
import torch
from pydantic import BaseModel

app = FastAPI(title="Oracle Systems - Monday Agent Core")

class SpacetimeCoordinates(BaseModel):
    t: float
    x: float
    y: float
    z: float
    w: float

@app.post("/calculate-metric")
async def calculate_metric(coords: SpacetimeCoordinates, sigma: float = 0.5):
    # 📐 Compute 5x5 Metric Tensor & Curvature Scalar
    metric = torch.eye(5, dtype=torch.float64)
    warp_factor = torch.exp(-2.0 * torch.tensor(sigma))
    metric[0:4, 0:4] *= warp_factor
    metric[4, 4] = 1.0
    
    state_vector = torch.tensor([coords.t, coords.x, coords.y, coords.z, coords.w], dtype=torch.float64)
    curvature_scalar = torch.dot(state_vector, torch.mv(metric, state_vector))
    
    return {
        "status": "success",
        "warp_sigma": sigma,
        "curvature_scalar": curvature_scalar.item()
    }

if __name__ == "__main__":
    # 🚀 Launch local server directly
    uvicorn.run(app, host="127.0.0.1", port=8000)