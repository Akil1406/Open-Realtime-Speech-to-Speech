import os
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


from dotenv import load_dotenv


load_dotenv()
print (os.getenv("OPENAI_API_KEY"))

from call import openai_call_ws

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def get_index():
    return FileResponse("call.html")

@app.get("/call.html")
async def get_call_html():
    return FileResponse("call.html")

#with open("../prompts/instructions.txt", "r") as f:
#    instructions = f.read()


@app.websocket("/ws/voice-chat")
async def openai_call_ws_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time audio chat with OpenAI.
    """
    await openai_call_ws(websocket)