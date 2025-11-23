import asyncio
import base64
import json
import os
from dotenv import load_dotenv

from fastapi import WebSocket, WebSocketDisconnect
from websockets import connect
from websockets.exceptions import ConnectionClosedError, ConnectionClosedOK

load_dotenv()

voice_to_voice_model = "gpt-realtime-mini"
voice_to_transcript_model = "gpt-4o-transcribe"

OPENAI_REALTIME_WS = f"wss://api.openai.com/v1/realtime?model={voice_to_voice_model}"

headers = {
    "Authorization": "Bearer " + os.getenv("OPENAI_API_KEY"),
    "OpenAI-Beta": "realtime=v1",
}


async def openai_call_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        async with connect(OPENAI_REALTIME_WS, additional_headers=headers) as realtime_ws:
            print("Connected to OpenAI Realtime WebSocket")
            await realtime_ws.send(
                json.dumps(
                    {
                        "type": "session.update",
                        "session": {
                            "input_audio_transcription": {
                                "model": voice_to_transcript_model,
                                "prompt": "",
                                "language": "en",
                            },
                            "instructions": "you are my personal assistant",
                        },
                    }
                )
            )

            ## Input
            async def send_audio_to_openai():
                try:
                    while True:
                        audio_chunk = await websocket.receive_bytes()
                        # Send base64 encoded audio chunk to OpenAI realtime WS
                        encoded = base64.b64encode(audio_chunk).decode("utf-8")
                        await realtime_ws.send(
                            json.dumps(
                                {"type": "input_audio_buffer.append", "audio": encoded}
                            )
                        )
                except WebSocketDisconnect as e:
                    await realtime_ws.close()
                    print(f"WebSocket disconnected: {e}")
                except (ConnectionClosedOK, ConnectionClosedError) as e:
                    print(f"Connection closed: {e}")

            ## Output
            async def receive_openai_messages():
                partial_transcript = ""
                partial_response = ""
                try:
                    async for message in realtime_ws:
                        msg = json.loads(message)
                        mtype = msg.get("type")

                        print("*"*100)
                        for key, val in msg.items():
                            print(f"{key}: {val}")
                        print("#"*100)

                        if mtype == "response.audio.delta":
                            await websocket.send_json(
                                {"type": "audio_delta", "audio": msg["delta"]}
                            )
                        elif mtype == "response.audio_transcript.delta":
                            partial_transcript += msg["delta"]
                            await websocket.send_json(
                                {"type": "response_delta", "text": partial_transcript}
                            )
                        elif mtype == "response.audio_transcript.done":
                            partial_transcript = ""
                            await websocket.send_json(
                                {"type": "response_done", "text": ""}
                            )
                        elif (
                            mtype
                            == "conversation.item.input_audio_transcription.completed"
                        ):
                            partial_response = ""
                            await websocket.send_json(
                                {
                                    "type": "transcript_complete",
                                    "text": msg["transcript"],
                                }
                            )
                        elif (
                            mtype == "conversation.item.input_audio_transcription.delta"
                        ):
                            partial_response += msg["delta"]
                            await websocket.send_json(
                                {"type": "transcript_delta", "text": partial_response}
                            )
                except (ConnectionClosedOK, ConnectionClosedError) as e:
                    print(f"Connection closed: {e}")

            await asyncio.gather(send_audio_to_openai(), receive_openai_messages())

    except Exception as e:
        print(f"Connection closed with error: {e}")
        await websocket.close()