import React, { useRef, useEffect, useState } from 'react';
import Webcam from 'react-webcam';

const WEBSOCKET_URL = "ws://localhost:8000/ws";

function App() {
  const webcamRef = useRef(null);
  const [ws, setWs] = useState(null);

  // States
  const [isConnected, setIsConnected] = useState(false);
  const [currentStep, setCurrentStep] = useState(null);
  const [detectedState, setDetectedState] = useState(null);
  const [messages, setMessages] = useState([
    { role: 'system', text: 'Welcome to OriSense! Please show your paper to the camera to begin.' }
  ]);

  useEffect(() => {
    const socket = new WebSocket(WEBSOCKET_URL);

    socket.onopen = () => {
      console.log("WebSocket Connected");
      setIsConnected(true);
    };

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);

      switch (data.type) {
        case "initial_state":
          setCurrentStep({
            id: data.step_id,
            description: data.description,
            ideal_state: data.ideal_state
          });
          break;
        case "detected_state":
          setDetectedState(data.state);
          break;
        case "tutor_hint":
          setMessages(prev => [...prev, { role: 'tutor', text: data.message }]);
          break;
        case "completed":
          setMessages(prev => [...prev, { role: 'system', text: data.message }]);
          break;
        default:
          console.warn("Unknown message type:", data.type);
      }
    };

    socket.onclose = () => {
      console.log("WebSocket Disconnected");
      setIsConnected(false);
    };

    setWs(socket);

    return () => {
      socket.close();
    };
  }, []);

  useEffect(() => {
    if (!isConnected || !ws) return;

    // Capture and send frames at roughly 10fps
    const interval = setInterval(() => {
      if (webcamRef.current) {
        const imageSrc = webcamRef.current.getScreenshot();
        if (imageSrc) {
          ws.send(JSON.stringify({
            type: "frame",
            image: imageSrc
          }));
        }
      }
    }, 100);

    return () => clearInterval(interval);
  }, [isConnected, ws]);

  return (
    <div className="flex h-screen w-screen bg-gray-900 text-white font-sans overflow-hidden">

      {/* Left Panel - Vision Edge Split Screen */}
      <div className="w-2/3 h-full relative flex flex-col justify-center items-center bg-black border-r border-gray-700 p-4">

        <h1 className="absolute top-4 left-4 text-2xl font-bold z-10 text-white shadow-md">
          OriSense Tutor
        </h1>

        {currentStep && (
          <div className="absolute top-16 left-4 bg-gray-800 bg-opacity-80 p-3 rounded-lg z-10 max-w-md border border-gray-600">
            <h2 className="text-lg font-semibold text-blue-400">Step {currentStep.id}</h2>
            <p className="text-sm">{currentStep.description}</p>
          </div>
        )}

        <div className="relative w-full max-w-4xl aspect-video rounded-xl overflow-hidden border-2 border-gray-700 bg-gray-800">
          <Webcam
            ref={webcamRef}
            audio={false}
            screenshotFormat="image/jpeg"
            className="w-full h-full object-cover absolute top-0 left-0 z-0"
            videoConstraints={{
              width: 1280,
              height: 720,
              facingMode: "user"
            }}
          />

          {/* SVG Overlay for drawing detected state */}
          <svg className="absolute top-0 left-0 w-full h-full pointer-events-none z-10">
            {detectedState && detectedState.corners && detectedState.corners.map((corner, i) => (
              <circle
                key={i}
                cx={`${corner.x * 100}%`}
                cy={`${corner.y * 100}%`}
                r="6"
                fill="rgba(0, 255, 0, 0.8)"
                stroke="white"
                strokeWidth="2"
              />
            ))}

            {detectedState && detectedState.creases && detectedState.creases.map((crease, i) => (
              <line
                key={i}
                x1={`${crease.start.x * 100}%`}
                y1={`${crease.start.y * 100}%`}
                x2={`${crease.end.x * 100}%`}
                y2={`${crease.end.y * 100}%`}
                stroke={crease.type === 'valley' ? 'rgba(59, 130, 246, 0.8)' : 'rgba(239, 68, 68, 0.8)'}
                strokeWidth="4"
                strokeDasharray={crease.type === 'mountain' ? '8,8' : 'none'}
              />
            ))}
          </svg>
        </div>

        <div className="absolute bottom-4 left-4 flex gap-2 z-10 text-xs">
           <span className={`px-2 py-1 rounded ${isConnected ? 'bg-green-600' : 'bg-red-600'}`}>
              {isConnected ? 'Backend Connected' : 'Backend Disconnected'}
           </span>
        </div>
      </div>

      {/* Right Panel - Chat/Advice */}
      <div className="w-1/3 h-full flex flex-col bg-gray-800 p-6">
        <h2 className="text-xl font-bold mb-4 text-gray-200 border-b border-gray-700 pb-2">AI Guidance</h2>

        <div className="flex-1 overflow-y-auto flex flex-col gap-4">
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`p-4 rounded-xl max-w-[90%] ${
                msg.role === 'tutor'
                ? 'bg-blue-600 self-start text-blue-50'
                : 'bg-gray-700 self-center text-gray-300 italic text-sm'
              }`}
            >
              {msg.text}
            </div>
          ))}
        </div>

        <div className="mt-4 pt-4 border-t border-gray-700 text-xs text-gray-500 text-center">
          Powered by Gemini 3.1 Pro via Vertex AI
        </div>
      </div>

    </div>
  );
}

export default App;
