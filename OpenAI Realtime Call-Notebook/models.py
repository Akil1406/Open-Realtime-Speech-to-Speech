import os
import requests
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv("OPENAI_API_KEY")
print("OpenAI Key "+ key)


resp = requests.get(
    "https://api.openai.com/v1/models",
    headers={"Authorization": f"Bearer {key}"}
)

print(resp.json())