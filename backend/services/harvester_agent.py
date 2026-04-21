import json
import logging
import requests
import re
from backend.services.tools import harvester_tools

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("HarvesterAgent")

class HarvesterAgent:
    def __init__(self, ollama_url: str = "http://localhost:11434/api/generate"):
        self.ollama_url = ollama_url

    def _sanitize_json(self, raw_text: str) -> str:
        """Strips markdown blocks and extracts pure JSON."""
        if "```json" in raw_text:
            raw_text = raw_text.split("```json")[-1].split("```")[0].strip()
        elif "```" in raw_text:
            raw_text = raw_text.split("```")[-1].split("```")[0].strip()
        return raw_text.strip()

    def process_command(self, text: str, user_id: int, model_name: str = "llama3.2:3b") -> dict:
        """Agentic Execution Loop: Think -> Act -> Observe -> Respond."""
        logger.info(f"[HarvesterAgent] Reasoning loop started for user {user_id}: {text}")
        
        # 1. Gather Ground Truth Context for the prompt
        from backend.core.database import db
        known_foods = []
        try:
            with db.get_connection() as conn:
                res = conn.execute("SELECT food_name, base_calories FROM food_cache LIMIT 20").fetchall()
                for r in res:
                    known_foods.append(f"- '{r['food_name']}': {r['base_calories']} kcal")
        except: pass
        context = "\n".join(known_foods) if known_foods else "None."

        system_prompt = f"""
        You are Harvester, the elite Neural Assistant for Gaucho-Cal.
        User Identity: Master {user_id}
        Ground Truth Database: {context}

        INSTRUCTIONS:
        1. If the User wants to LOG food: Identify items and macros. Use RAG context if possible. Use ACTION: "log".
        2. If the User asks for CLARIFICATION: Use ACTION: "clarify".
        3. If the User asks a QUESTION (How much, what is my weight, delete that): You MUST call a tool. Use ACTION: "call_tool".
        
        TOOLS:
        - "get_daily_summary": Returns today's intake.
        - "get_weight_projection": Returns 30-day forecast and current maintenance.
        - "get_goal_audit": Returns specific progress toward a target weight/date, including required daily deficit and survival warnings.
        - "delete_latest_log": Removes the very last food log of today.

        OUTPUT FORMAT (STRICT JSON ONLY):
        {{
            "action": "log" | "clarify" | "call_tool" | "final_response",
            "tool": "string (optional)",
            "items": [..] (for log),
            "question": "string" (for clarify),
            "verbal_response": "Conversational text directed to the master."
        }}
        """

        # RAG / Loop mechanism
        current_input = text
        history = []

        for iteration in range(2): # Max 2 steps: Tool Call -> Final Response
            payload = {
                "model": model_name,
                "prompt": f"{system_prompt}\nUser: {current_input}\nContext History: {history}",
                "stream": False,
                "format": "json"
            }
            
            try:
                response = requests.post(self.ollama_url, json=payload, timeout=60)
                raw_ai = self._sanitize_json(response.json().get("response", "{}"))
                result = json.loads(raw_ai)
                
                # Check for Tool Call
                if result.get("action") == "call_tool":
                    tool_name = result.get("tool")
                    logger.info(f"[HarvesterAgent] AI requested tool: {tool_name}")
                    
                    observation = {}
                    if tool_name == "get_daily_summary":
                        observation = harvester_tools.get_daily_summary(user_id)
                    elif tool_name == "get_weight_projection":
                        observation = harvester_tools.get_weight_projection(user_id)
                    elif tool_name == "get_goal_audit":
                        observation = harvester_tools.get_goal_audit(user_id)
                    elif tool_name == "delete_latest_log":
                        observation = harvester_tools.delete_latest_log(user_id)
                    
                    history.append(f"AI used tool '{tool_name}' and observed: {observation}")
                    current_input = "The tool has been executed. Communicate the result to me in a conversational tone, master."
                    continue # Re-prompt for final conversational verbal response
                
                # Final response (Log, Clarify, or Final Response)
                return result

            except Exception as e:
                logger.error(f"[HarvesterAgent] Neural Loop Failure: {e}")
                return {"action": "clarify", "question": "I am experiencing some semantic distortion analyzing your request. Could you rephrase?"}

        return {"action": "clarify", "question": "My reasoning thread timed out, master. Please simplify your command."}

harvester_agent = HarvesterAgent()
