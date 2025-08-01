from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict
from fastapi.middleware.cors import CORSMiddleware
import re
import os
from dotenv import load_dotenv
from google import genai

# Load environment
load_dotenv("../.env.sh")

# Gemini Client Setup
client = genai.Client(vertexai=True, project="nutrinest-454611", location="global")
MODEL_ID = "gemini-2.0-flash-lite-001"

app = FastAPI(title="Gemini Recipe Generator")

# CORS for frontend usage
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://kitchenly.co.in", "http://localhost:8080"],  # Replace with your frontend domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request format
class RecipeInput(BaseModel):
    ingredients: List[str]
    cuisine: str
    custom_input: str = None

def get_prompt(payload: Dict) -> str:
    prompt = (
        "You are given a json payload that has a list of different ingredients and preferred cuisine. "
        "Analyse this and return a list of recipes that can be made with these ingredients. "
        "Also give me the list of ingredients that are missing to make these recipes individually. "
        "This list should only include items with long shelf life like spices, rice, flour, dried herbs. "
        "Show recipes that need the least number of missing ingredients first. "
        "Also add optional after the list of ingredients, the instructions to make the recipe. "
        "There can be one more field with custom user input in payload['custom_input'], like protein rich or vegetarian. Filter the recipes for that as well, put the response for it in optional field. "
        "The response should be in JSON format with the following structure:\n\n"
        "{\n"
        '  "recipes": [\n'
        "    {\n"
        '      "name": "string",\n'
        '      "missing ingredients": "comma separated list",\n'
        '      "instructions": "comma separated instructions"\n'
        '      "optional": "provide response to the custom_input from the user"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        f"This is the payload.\n{payload}"
    )
    return prompt

def call_gemini(prompt: str) -> str:
    response = client.models.generate_content(model=MODEL_ID, contents=prompt)
    return response.text

def clean_output(raw: str) -> str:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE)
    raw = raw.replace("“", "\"").replace("”", "\"").replace("‘", "'").replace("’", "'")
    return raw

@app.post("/generate-recipes/")
async def generate_recipes(data: RecipeInput):
    try:
        payload = data.dict()
        print(f"Received payload: {payload}")
        prompt = get_prompt(payload)
        raw_output = call_gemini(prompt)
        cleaned = clean_output(raw_output)

        # Try parsing it as JSON to verify it's well-formed
        import json
        parsed = json.loads(cleaned)
        return {"success": True, "data": parsed}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating recipes: {str(e)}")
