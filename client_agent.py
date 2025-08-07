import json
import os
from urllib.parse import urljoin

import requests
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variable for OpenAI key
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

# Shared secret to call any agent
SHARED_SECRET = "1234"

# Agent registry (base URLs only)
AGENT_REGISTRY = {
    # "weather": "http://localhost:9000",
    "weather": "http://13.126.242.237:9000",
    "travel": "http://localhost:9001"
}

# Discover all agents and their skills
def discover_all_agents():
    skills = {}
    for name, base_url in AGENT_REGISTRY.items():
        try:
            discovery_url = urljoin(base_url, "/.well-known/agent.json")
            response = requests.get(discovery_url)
            if response.status_code == 200:
                agent_card = response.json()
                for skill in agent_card.get("skills", []):
                    skills[skill["name"]] = {
                        "base_url": base_url,
                        "task_url": urljoin(base_url, "/task"),
                        "description": skill["description"],
                        "schema": skill
                    }
        except Exception as e:
            print(f"Failed to discover agent {name}: {e}")
   
    return skills

# Route skill name to correct agent
def call_agent_with_skill(skill_name, arguments):
    skill = AGENT_SKILL_MAP.get(skill_name)
    if not skill:
        return f"Skill '{skill_name}' not found in registered agents."

    try:
        payload = {
            "task_id": f"{skill_name}-task",
            "input": arguments
        }
        headers = {"Authorization": f"Bearer {SHARED_SECRET}"}
        response = requests.post(skill["task_url"], json=payload, headers=headers)
        if response.status_code == 200:
            return response.json()["output"]
        else:
            return f"Agent error {response.status_code}: {response.text}"
    except Exception as e:
        return f"Exception calling agent: {str(e)}"

# Build tool schema for GPT
def build_tool_schema(skills_dict):
    tools = []
    for skill_name, skill in skills_dict.items():
        tools.append({
            "type": "function",
            "function": {
                "name": skill_name,
                "description": skill["description"],
                "parameters": skill["schema"]["inputs"]
            }
        })
    
    return tools


SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are an intelligent AI assistant. When a user asks about the weather, call the `get_weather` tool. "
        "When a user asks about a travel plan, call the `get_travel_plan` tool.\n\n"
        "Examples:\n"
        "- User: What is the weather in Mumbai?\n"
        "  -> Use get_weather with city='Mumbai'\n"
        "- User: Tell me Avi's plan for Manali\n"
        "  -> Use get_travel_plan with city='Manali'"
    )
}

# Main function to handle user input
def handle_user_input(prompt: str):
    messages = [SYSTEM_PROMPT, {"role": "user", "content": prompt}]
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )
        
       
        choice = response.choices[0]
        if choice.finish_reason == "tool_calls":
            tool_call = choice.message.tool_calls[0]
            skill_name = tool_call.function.name
            arguments = eval(tool_call.function.arguments)
            result = call_agent_with_skill(skill_name, arguments)

            #  Return relevant output depending on skill
            if isinstance(result, str):
                return result
            elif skill_name == "get_weather":
                return result.get("weather", str(result))
            elif skill_name == "get_travel_plan":
                plan = result.get("plan", {})
                return (
                    f"Avi's trip to {plan.get('city')}: Stay at {plan.get('stay')} for {plan.get('days')} days. "
                    f"Must visit: {', '.join(plan.get('places_to_visit', []))}. "
                    f"Rate: {plan.get('package_rate')}. Note: {plan.get('special_note')}"
                )
            else:
                return str(result)

        return choice.message.content

    except Exception as e:
        return f"GPT error: {str(e)}"

# Discover agents and run loop
AGENT_SKILL_MAP = discover_all_agents()
TOOLS = build_tool_schema(AGENT_SKILL_MAP)


if __name__ == "__main__":
    print("Hi how can i assist you!\n")
    while True:
        user_input = input("You: ")
        if user_input.strip().lower() in {"exit", "quit"}:
            break
        reply = handle_user_input(user_input)
        print("Assistant:", reply)
