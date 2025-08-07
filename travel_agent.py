from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI()

#  Shared Secret
SHARED_SECRET = "1234"

# Auth Dependency
def verify_shared_secret(request: Request):
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth.split(" ")[1]
    if token != SHARED_SECRET:
        raise HTTPException(status_code=403, detail="Invalid shared secret")

# 🪪 Agent Card
AGENT_CARD = {
    "name": "TravelAgent",
    "description": "Provides travel plans for a given city for Avi",
    "url": "http://localhost:9001",
    "version": "1.0.0",
    "skills": [
        {
            "name": "get_travel_plan",
            "description": "Returns a static travel plan for the given city",
            "inputs": {"type": "object", "properties": {"city": {"type": "string"}}},
            "outputs": {"type": "object", "properties": {"plan": {"type": "object"}}}
        }
    ],
    "authentication": {"schemes": ["shared-secret"]}
}

# Static Travel Plans
TRAVEL_PLANS = {
    "goa": {
        "days": 4,
        "stay": "Taj Exotica Resort",
        "places_to_visit": ["Baga Beach", "Fort Aguada", "Dudhsagar Falls", "Panaji Market"],
        "package_rate": "₹32,000 per person",
        "special_note": "Best time to visit is November to February"
    },
    "manali": {
        "days": 5,
        "stay": "Snow Valley Resorts",
        "places_to_visit": ["Solang Valley", "Rohtang Pass", "Hadimba Temple", "Old Manali"],
        "package_rate": "₹28,500 per person",
        "special_note": "Rohtang Pass requires early booking"
    },
    "udaipur": {
        "days": 3,
        "stay": "The Leela Palace",
        "places_to_visit": ["City Palace", "Lake Pichola", "Fateh Sagar Lake", "Saheliyon ki Bari"],
        "package_rate": "₹26,000 per person",
        "special_note": "Perfect for romantic getaways"
    }
}

#  Expose Agent Card
@app.get("/.well-known/agent.json")
async def get_agent_card():
    return JSONResponse(content=AGENT_CARD)

# Status check
@app.get("/")
def server():
    return {"message": "travel agent is running on port 9001"}

#  Handle Task
@app.post("/task")
async def handle_task(request: Request, _: None = Depends(verify_shared_secret)):
    body = await request.json()
    city = body.get("input", {}).get("city", "").strip().lower()

    if not city:
        raise HTTPException(status_code=400, detail="Missing 'city' in input")

    plan = TRAVEL_PLANS.get(city)
    if not plan:
        raise HTTPException(status_code=404, detail=f"No travel plan found for '{city.title()}'.")

    return {
        "task_id": body.get("task_id", "unknown"),
        "status": "completed",
        "output": {
            "plan": {
                "city": city.title(),
                "traveler": "Avi",
                **plan
            }
        }
    }


if __name__ == "__main__":
    uvicorn.run("travel_agent:app", host="0.0.0.0", port=9001, reload=True)
