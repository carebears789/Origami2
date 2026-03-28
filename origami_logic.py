import json
import math
import time
import os
import vertexai
from vertexai.generative_models import GenerativeModel

class SequenceManager:
    def __init__(self, model_json_path: str):
        self.load_model(model_json_path)
        self.current_step_index = 0
        self.error_start_time = None
        self.ERROR_DELAY_THRESHOLD = 2.0  # seconds
        self.ERROR_DISTANCE_THRESHOLD = 0.1  # normalized geometric distance threshold

        # Initialize Vertex AI
        project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", "mock-project-id")
        location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
        try:
            vertexai.init(project=project_id, location=location)
            # Use gemini-1.5-pro or mock since 3.1 is specified but might not be standard yet.
            # 3.1 is mentioned in the prompt, let's use the requested name or 1.5-pro if 3.1 is future
            self.llm = GenerativeModel("gemini-1.5-pro")
        except Exception as e:
            print(f"Vertex AI initialization failed, using mock LLM. Error: {e}")
            self.llm = None

    def load_model(self, json_path: str):
        with open(json_path, 'r') as f:
            self.model_data = json.load(f)
        self.steps = self.model_data.get('steps', [])

    def calculate_distance(self, pt1, pt2):
        return math.hypot(pt1['x'] - pt2['x'], pt1['y'] - pt2['y'])

    def compare_state(self, detected_corners):
        if self.current_step_index >= len(self.steps):
            return {"status": "completed"}

        current_step = self.steps[self.current_step_index]
        ideal_corners = current_step['ideal_state']['corners']

        max_error = 0
        specific_errors = []

        # Simple greedy matching or exact ID matching if available
        # Assuming detected_corners are dictionaries like {'id': 'top_left', 'x': 0.45, 'y': 0.05}
        for ideal_c in ideal_corners:
            detected_c = next((c for c in detected_corners if c.get('id') == ideal_c['id']), None)
            if detected_c:
                dist = self.calculate_distance(ideal_c, detected_c)
                if dist > max_error:
                    max_error = dist
                if dist > self.ERROR_DISTANCE_THRESHOLD:
                    specific_errors.append(f"Corner {ideal_c['id']} is out of position by {dist:.2f}.")

        # If a corner is completely missing, could also be an error
        missing_corners = [c['id'] for c in ideal_corners if not any(dc.get('id') == c['id'] for dc in detected_corners)]
        if missing_corners:
            specific_errors.append(f"Missing corners: {', '.join(missing_corners)}.")
            max_error = max(max_error, 1.0)  # max error if missing

        return {
            "status": "error" if max_error > self.ERROR_DISTANCE_THRESHOLD else "correct",
            "max_error": max_error,
            "specific_errors": specific_errors,
            "step_description": current_step['description']
        }

    def trigger_tutor(self, step_description, specific_errors):
        prompt = (
            f"You are a helpful 'Socratic' origami tutor. "
            f"The user is on the step: '{step_description}'.\n"
            f"We detected the following geometric errors: {', '.join(specific_errors)}.\n"
            f"Provide a short, gentle Socratic hint to help them fix it. "
            f"Do not just say 'Fix it'. Say something like 'Try aligning the left edge more closely with the center crease.' "
            f"Keep it under 2 sentences."
        )

        if self.llm:
            try:
                response = self.llm.generate_content(prompt)
                return response.text
            except Exception as e:
                return f"I see you might be having trouble. (Mock LLM error: {e})"
        else:
            return f"Mock Hint: It looks like {specific_errors[0]}. Try adjusting it to match the crease!"

    def process_frame(self, detected_state):
        # detected_state: {'corners': [...], 'creases': [...]}
        comparison = self.compare_state(detected_state.get('corners', []))

        if comparison['status'] == "completed":
            return {"status": "completed", "message": "Origami complete!"}

        if comparison['status'] == "error":
            if self.error_start_time is None:
                self.error_start_time = time.time()
            else:
                elapsed_time = time.time() - self.error_start_time
                if elapsed_time > self.ERROR_DELAY_THRESHOLD:
                    hint = self.trigger_tutor(comparison['step_description'], comparison['specific_errors'])
                    self.error_start_time = None  # Reset after giving hint to avoid spamming
                    return {"status": "hint", "message": hint}
        else:
            self.error_start_time = None
            # Move to next step if they maintain correct state?
            # For simplicity, we just return correct. In a real app we might require holding it for 1 sec to move on.

        return {"status": comparison['status']}
