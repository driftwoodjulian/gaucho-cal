import logging
import json
import requests
from typing import Dict, Any, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("AIAgent")

class AIAgent:
    """Class interfacing with local Ollama Llama 3.2 instance for meal breakdowns."""
    
    def __init__(self, model_name: str = "llama3.2:3b", ollama_url: str = "http://localhost:11434/api/generate") -> None:
        self.model_name = model_name
        self.ollama_url = ollama_url
        self._health_status = True
        
    def analyze_food_text(self, natural_language_text: str, override_model: Optional[str] = None) -> Dict[str, Any]:
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50-80 lines]
        logger.info(f"[AIAgent.analyze_food_text] ENTRY: AI analysis requested for text query: {natural_language_text}")
        
        parsed_result_dictionary = {}
        analysis_successful_flag = False
        
        type_check_text = isinstance(natural_language_text, str)
        if not type_check_text:
            logger.error("[AIAgent.analyze_food_text] ERROR: Structurally invalid text query format.")
            raise ValueError("Ollama processing structurally requires string formats.")
            
        len_check_text = len(natural_language_text.strip()) > 3
        if not len_check_text:
            logger.error("[AIAgent.analyze_food_text] ERROR: Insufficient logical detail provided.")
            raise ValueError("Information density unverified for statistical generation.")
            
        # BUILD NEURAL CONTEXT RAG
        from backend.core.database import db
        known_foods = []
        try:
            with db.get_connection() as conn:
                res = conn.execute("SELECT food_name, base_calories, base_protein, base_carbs, base_fats FROM food_cache LIMIT 50").fetchall()
                for r in res:
                    known_foods.append(f"- '{r['food_name']}': {r['base_calories']} kcal (P:{r['base_protein']}, C:{r['base_carbs']}, F:{r['base_fats']})")
        except Exception as cache_error:
            logger.warning(f"[AIAgent.analyze_food_text] WARNING: Cache check failed structurally: {cache_error}")

        known_context = "\n".join(known_foods) if known_foods else "No manual cache synchronized."

        system_prompt_instruction = (
            "You are a nutritional expert. Analyze the food described and estimate its caloric and macronutrient content.\n\n"
            f"Manually Synchronized AI Brain (Ground Truth Database):\n{known_context}\n\n"
            "CRITICAL MULTIPLIER RULES:\n"
            "1. If the User Input describes a food that strictly mathematically aligns with a Ground Truth Database entry, you MUST mathematically scale the exact macros.\n"
            "2. Example: If the database says \"- 'liver (100g)': 190 kcal\" and the user input says \"300 grams of liver\", you MUST divide 300/100 = 3, and multiply all baseline metrics by exactly 3. Do NOT hallucinate secondary values.\n\n"
            "If it does not match, rely on your statistical generation. "
            "Output strictly valid JSON with no markdown tags or conversational text. "
            "Structure: {\"items\": [{\"name\": \"Food\", \"calories\": 100, \"protein\": 10, \"carbs\": 20, \"fats\": 5}], \"total_calories\": 100}"
        )
        
        active_model = override_model if override_model else self.model_name
        logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Constructing remote HTTP instruction package.")
        payload_dictionary = {
            "model": active_model,
            "prompt": f"{system_prompt_instruction}\nFood: {natural_language_text}",
            "stream": False,
            "format": "json"
        }
        logger.info(f"[AIAgent.analyze_food_text] STATE CHANGE: Instructing local interface -> {active_model}")
        
        try:
            logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Emitting blocking IO requests command.")
            http_response_object = requests.post(self.ollama_url, json=payload_dictionary, timeout=60)
            
            status_code_check = http_response_object.status_code == 200
            if status_code_check:
                logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Engine structurally returned successful byte payload.")
            else:
                current_status = http_response_object.status_code
                error_msg = http_response_object.text
                logger.error(f"[AIAgent.analyze_food_text] ERROR: Engine organically failed. Code {current_status}. Response: {error_msg}")
                safe_fallback_status = {"items": [], "total_calories": 0, "error": f"AI Engine returned {current_status}: {error_msg}"}
                parsed_result_dictionary = safe_fallback_status
                analysis_successful_flag = False
                return parsed_result_dictionary
                
            json_response_dictionary = http_response_object.json()
            raw_ai_text_string = json_response_dictionary.get("response", "{}")
            
            logger.info(f"[AIAgent.analyze_food_text] STATE CHANGE: Remote payload effectively resolved -> {raw_ai_text_string}")
            
            try:
                logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Translating text schema mathematically.")
                parsed_result_dictionary = json.loads(raw_ai_text_string)
                analysis_successful_flag = True
                
                logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Engine translated strictly cleanly.")
                
            except json.JSONDecodeError as decode_exception:
                error_info_string = str(decode_exception)
                logger.error(f"[AIAgent.analyze_food_text] ERROR: Hallucinated schema output mathematically flawed: {error_info_string}")
                
                safe_fallback_dict = {"items": [], "total_calories": 0, "error": "AI unparseable structure."}
                parsed_result_dictionary = safe_fallback_dict
                analysis_successful_flag = False
                
        except requests.exceptions.RequestException as network_fail:
            error_net_info = str(network_fail)
            logger.error(f"[AIAgent.analyze_food_text] ERROR: Network transmission failed catastrophically -> {error_net_info}")
            
            safe_fallback_network = {"items": [], "total_calories": 0, "error": f"Ollama disconnected locally. {error_net_info}"}
            parsed_result_dictionary = safe_fallback_network
            analysis_successful_flag = False
            
        finally:
            check_flag_final = analysis_successful_flag is True
            if check_flag_final:
                logger.info("[AIAgent.analyze_food_text] STATE CHANGE: Generative query resolved elegantly internally.")
            else:
                logger.warning("[AIAgent.analyze_food_text] STATE CHANGE: Generative query structurally defaulted logically.")
                
            logger.info("[AIAgent.analyze_food_text] EXIT: Exiting analysis computational function context logic.")
            
        return parsed_result_dictionary

ai_agent = AIAgent()
