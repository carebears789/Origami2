# OriSense

OriSense is an AI-powered interactive origami tutor. It uses computer vision to track your progress and provides real-time Socratic hints using Gemini via Vertex AI.

## Project Description

OriSense assists users in learning origami by providing real-time feedback. It captures frames from the user's webcam and uses an advanced computer vision model (YOLO) to detect the corners and creases of the origami paper. It compares the detected state with an ideal state definition and triggers a Gemini-powered tutor when the user makes an error, providing a Socratic hint to guide them back on track.

## Architecture

*   **Frontend**: Built with React, utilizing `react-webcam` to capture video and WebSockets to send frames to the backend. It also renders SVG overlays to show the detected state.
*   **Backend**: Built with FastAPI. Uses WebSockets to establish a real-time connection with the frontend.
*   **Vision Engine**: Uses OpenCV and Ultralytics YOLO to detect corners and creases from the webcam frames.
*   **Logic & AI**: Custom logic compares the current geometric state of the paper with the ideal state defined in `crane_steps.json`. If an error is detected and persists, it uses Vertex AI (Gemini) to generate context-aware Socratic hints.

## Files

*   `main.py`: The FastAPI application entry point, managing WebSocket connections and coordinating the Vision and Logic engines.
*   `vision_engine.py`: Contains the `VisionEngine` class, which uses YOLO to process frames and return detected corners and creases. It includes a mock mode for testing without YOLO.
*   `origami_logic.py`: Contains the `SequenceManager` class, which tracks progress, compares states against `crane_steps.json`, and triggers Vertex AI for hints when necessary.
*   `App.js`: The React frontend application.
*   `crane_steps.json`: Defines the steps and ideal geometric states for making an origami crane.

## Setup and Run Instructions

### Prerequisites

*   Python 3.8+
*   Node.js and npm (for the frontend, assuming a standard React setup if you build on `App.js`)
*   Google Cloud Platform project with Vertex AI API enabled and appropriate credentials.

### Backend Setup

1.  **Install Python dependencies**:
    ```bash
    pip install fastapi uvicorn opencv-python numpy websockets
    # To use the real vision engine instead of mock:
    pip install ultralytics
    # To use the AI tutor:
    pip install google-cloud-aiplatform
    ```

2.  **Set Environment Variables**:
    Set your Google Cloud project details for Vertex AI:
    ```bash
    export GOOGLE_CLOUD_PROJECT="your-project-id"
    export GOOGLE_CLOUD_LOCATION="us-central1" # Or your region
    ```
    *Note: Ensure you have authenticated with Google Cloud (e.g., using `gcloud auth application-default login`).*

3.  **Run the Backend Server**:
    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
    ```
    The WebSocket server will start at `ws://localhost:8000/ws`.

### Frontend Setup

1.  **Install Node dependencies** (Assuming you have a standard React setup like Create React App or Vite where `App.js` resides):
    ```bash
    npm install react-webcam
    # or
    yarn add react-webcam
    ```

2.  **Run the Frontend**:
    ```bash
    npm start
    # or
    yarn start
    ```
    The frontend should connect to the backend automatically. Make sure to allow camera access in your browser.
