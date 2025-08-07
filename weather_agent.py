from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
import requests
import uvicorn

app = FastAPI()

#  Define shared secret
SHARED_SECRET = "1234"

#  Dependency to check Authorization header
def verify_shared_secret(request: Request):
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth.split(" ")[1]
    if token != SHARED_SECRET:
        raise HTTPException(status_code=403, detail="Invalid shared secret")

AGENT_CARD = {
    "name": "WeatherAgent",
    "description": "Provides weather data for a given city",
    "url": "http://localhost:9000",
    "version": "1.0.0",
    "skills": [
        {
            "name": "get_weather",
            "description": "Returns weather info for a city",
            "inputs": {"type": "object", "properties": {"city": {"type": "string"}}},
            "outputs": {"type": "object", "properties": {"weather": {"type": "string"}}},
        }
    ],
    "authentication": {"schemes": ["shared-secret"]}
}

@app.get("/.well-known/agent.json")
async def get_agent_card():
    return JSONResponse(content=AGENT_CARD)

@app.get("/")
def server():
    print("weather app is running on port 9000")
    return {"message": "weather app is running on port 9000"}

@app.post("/task")
async def handle_task(request: Request, _: None = Depends(verify_shared_secret)):
    body = await request.json()
    city = body.get("input", {}).get("city", "")

    url =f"https://wttr.in/{city}?format=%C+%t"
    weather_data = requests.get(url)
    if weather_data.status_code != 200:
        raise HTTPException(status_code=502, detail="Weather service unavailable")

    weather_info = f"The weather in {city} is {weather_data.text}"
    return {
        "task_id": body.get("task_id", "unknown"),
        "status": "completed",
        "output": {
            "weather": weather_info
        }
    }

if __name__ == "__main__":
    uvicorn.run("weather_agent:app", host="0.0.0.0", port=9000, reload=True)
