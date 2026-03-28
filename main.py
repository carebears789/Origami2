import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import base64

from vision_engine import VisionEngine
from origami_logic import SequenceManager

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
vision = VisionEngine()
logic = SequenceManager("crane_steps.json")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected via WebSocket.")

    # Send the initial step information to the client
    initial_step = logic.steps[logic.current_step_index]
    await websocket.send_json({
        "type": "initial_state",
        "step_id": initial_step["step_id"],
        "description": initial_step["description"],
        "ideal_state": initial_step["ideal_state"]
    })

    try:
        while True:
            # Receive data from client (camera frames in base64)
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "frame":
                base64_image = message.get("image")

                # 1. Vision Edge Module processes frame (10 fps limited inside)
                detected_state = vision.process_frame(base64_image)

                if detected_state is None:
                    # Skipped frame due to rate limiting
                    continue

                # Send the detected state back so frontend can draw SVG overlays
                await websocket.send_json({
                    "type": "detected_state",
                    "state": detected_state
                })

                # 2. Compare detected state with ideal state
                comparison_result = logic.process_frame(detected_state)

                if comparison_result["status"] == "hint":
                    # 3. Tutor Bridge triggers Gemini for advice
                    await websocket.send_json({
                        "type": "tutor_hint",
                        "message": comparison_result["message"]
                    })

                elif comparison_result["status"] == "completed":
                    await websocket.send_json({
                        "type": "completed",
                        "message": comparison_result["message"]
                    })

    except WebSocketDisconnect:
        print("Client disconnected.")
    except Exception as e:
        print(f"Error in websocket loop: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
