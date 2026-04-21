import requests
import json
import time
import sys

API_URL = "http://127.0.0.1:8000/api"

print("Waiting for server at 127.0.0.1:8000...")

try:
    print("--- Testing / (Health check) ---")
    r = requests.get("http://127.0.0.1:8000/")
    print(r.status_code, r.text)
except Exception as e:
    print(f"FAILED TO CONNECT TO BACKEND: {e}")
    sys.exit(1)

print("\n--- Testing /api/signup ---")
signup_payload = {
    "name": "Julian Test",
    "age": 27,
    "height_cm": 172.0,
    "weight_kg": 80.0,
    "goal_weight_kg": 68.0
}
r = requests.post(f"{API_URL}/signup", json=signup_payload)
print(r.status_code, r.text)

if r.status_code == 200:
    user_id = r.json().get("user_id")
    print(f"User ID from signup: {user_id}")

    print(f"\n--- Testing /api/trajectory/{user_id} ---")
    r3 = requests.get(f"{API_URL}/trajectory/{user_id}")
    print(r3.status_code, r3.text)

    print("\n--- Testing /api/voice-command ---")
    voice_payload = {
        "user_id": user_id,
        "transcribed_text": "I ate a large bowl of carbonara with extra parmesan.",
        "model_name": "llama3.2:3b"
    }
    print("Sending request to local AI agent...")
    try:
        r2 = requests.post(f"{API_URL}/voice-command", json=voice_payload)
        print(r2.status_code, r2.text)
    except Exception as e:
        print("Voice command failed:", e)
else:
    print("Signup failed, skipping subsequent tests.")
