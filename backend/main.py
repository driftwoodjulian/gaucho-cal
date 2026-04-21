import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.core.monitor import TrafficMonitor

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("MainApplication")

app = FastAPI(title="PROJECT GAUCHO-CAL")

# Add Middlewares
app.add_middleware(TrafficMonitor)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from pydantic import BaseModel
from typing import Optional, List

class SignupRequest(BaseModel):
    name: str
    username: str
    password: str
    age: int
    height_cm: float
    weight_kg: float
    goal_weight_kg: float

class LoginRequest(BaseModel):
    username: str
    password: str

class VoiceCommandRequest(BaseModel):
    user_id: int
    transcribed_text: str
    model_name: Optional[str] = "llama3.2:3b"

class ManualLogRequest(BaseModel):
    user_id: int
    food_description: str
    calories: float
    protein: float
    carbs: float
    fats: float

class WeightUpdatePayload(BaseModel):
    user_id: int
    weight_kg: float

@app.get("/")
def health_check():
    return {"status": "running"}

@app.post("/api/signup")
def create_user(payload: SignupRequest):
    logger.info(f"Received signup payload: {payload.name}")
    from backend.core.database import db
    from backend.core.security import get_password_hash
    
    pw_hash = get_password_hash(payload.password)
    
    query = """
        INSERT INTO users (name, username, password_hash, age, height_cm, weight_kg, goal_weight_kg)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    with db.get_connection() as conn:
        try:
            cursor = conn.cursor()
            cursor.execute(query, (
                payload.name, 
                payload.username, 
                pw_hash, 
                payload.age, 
                payload.height_cm, 
                payload.weight_kg, 
                payload.goal_weight_kg
            ))
            user_id = cursor.lastrowid
            return {"status": "success", "user_id": user_id}
        except Exception as e:
            logger.error(f"Signup failed: {e}")
            return {"status": "error", "message": "Username already exists or database error."}

@app.post("/api/login")
def login_user(payload: LoginRequest):
    from backend.core.database import db
    from backend.core.security import verify_password
    
    query = "SELECT id, name, password_hash FROM users WHERE username = ?"
    with db.get_connection() as conn:
        user = conn.execute(query, (payload.username,)).fetchone()
    
    if user and verify_password(payload.password, user["password_hash"]):
        return {
            "status": "success",
            "user_id": user["id"],
            "name": user["name"]
        }
    
    return {"status": "error", "message": "Invalid username or password."}

@app.post("/api/voice-command")
def parse_voice_calories(payload: VoiceCommandRequest):
    logger.info(f"Received voice text for user {payload.user_id}")
    from backend.services.ai_agent import ai_agent
    from backend.services.calorie_manager import calorie_manager
    
    # 1. Ask Ollama with dynamic model
    result_json = ai_agent.analyze_food_text(payload.transcribed_text, override_model=payload.model_name)
    
    # Check if analysis was successful
    if "error" in result_json:
        return {"status": "error", "message": result_json["error"]}
        
    total_cal = result_json.get("total_calories", 0)
    macros = {
        "protein": sum(item.get("protein", 0) for item in result_json.get("items", [])),
        "carbs": sum(item.get("carbs", 0) for item in result_json.get("items", [])),
        "fats": sum(item.get("fats", 0) for item in result_json.get("items", [])),
    }
    
    # 2. Log Meal
    success = calorie_manager.log_meal(
        user_id=payload.user_id,
        food_desc=payload.transcribed_text,
        calories=total_cal,
        macros=macros
    )
    
    # Extreme warning check (User Story 5)
    warning = None
    if total_cal > 3000:
        warning = "Compassionate Warning: This meal exceeds typical daily recommendations. Consider balancing your next meals."
        
    return {
        "status": "success",
        "saved": success,
        "ai_analysis": result_json,
        "warning": warning
    }

@app.post("/api/manual-log")
def parse_exact_macros(payload: ManualLogRequest):
    logger.info(f"Received exact hardcoded macros for user {payload.user_id}")
    from backend.services.calorie_manager import calorie_manager
    
    macros = {
        "protein": payload.protein,
        "carbs": payload.carbs,
        "fats": payload.fats
    }
    
    success = calorie_manager.log_meal(
        user_id=payload.user_id,
        food_desc=payload.food_description,
        calories=payload.calories,
        macros=macros
    )
    
    warning = None
    if payload.calories > 3000:
        warning = "Compassionate Warning: This manual entry exceeds typical daily limits."
        
    mock_ai_format = {
        "items": [{"name": payload.food_description, "calories": payload.calories, "protein": payload.protein, "carbs": payload.carbs, "fats": payload.fats}],
        "total_calories": payload.calories
    }
        
    return {
        "status": "success",
        "saved": success,
        "ai_analysis": mock_ai_format,
        "warning": warning
    }

@app.post("/api/harvester-intent")
def map_harvester_intent(payload: VoiceCommandRequest):
    from backend.services.harvester_agent import harvester_agent
    logger.info(f"Received Harvester Intent payload from User {payload.user_id}")
    
    # Execute the Agentic Loop
    intent_json = harvester_agent.process_command(
        text=payload.transcribed_text, 
        user_id=payload.user_id, 
        model_name=payload.model_name
    )
    
    # Handle Clarification
    if intent_json.get("action") == "clarify":
        return {
            "status": "success",
            "action": "clarify",
            "question": intent_json.get("question", "Could you elaborate?"),
            "verbal_response": intent_json.get("verbal_response", intent_json.get("question"))
        }
        
    # Handle Logging
    if intent_json.get("action") == "log":
        from backend.services.calorie_manager import calorie_manager
        
        items = intent_json.get("items", [])
        macros = {
            "protein": sum(item.get("protein", 0) for item in items),
            "carbs": sum(item.get("carbs", 0) for item in items),
            "fats": sum(item.get("fats", 0) for item in items),
        }
        total_cal = intent_json.get("total_calories", 0)
        desc = ", ".join([i.get("name", "Unknown") for i in items])
        
        calorie_manager.log_meal(
            user_id=payload.user_id,
            food_desc=desc,
            calories=total_cal,
            macros=macros
        )
        
        return {
            "status": "success",
            "action": "log",
            "total_calories": total_cal,
            "verbal_response": intent_json.get("verbal_response", f"Operation successful. I have logged {total_cal} calories to your ledger, master.")
        }
        
    # Handle Tool-Informed Conversational Responses (Status, Projections, Deletions)
    if intent_json.get("verbal_response"):
        return {
            "status": "success",
            "action": "respond",
            "verbal_response": intent_json.get("verbal_response")
        }

    return {"status": "error", "message": "Neural loop failed to resolve intent."}

@app.get("/api/goal-status/{user_id}")
def get_goal_status(user_id: int):
    from backend.services.tools import harvester_tools
    return harvester_tools.get_goal_audit(user_id)

class SetGoalRequest(BaseModel):
    user_id: int
    target_weight: float
    target_date: str

@app.post("/api/set-goal")
def set_goal(payload: SetGoalRequest):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            conn.execute(
                "UPDATE users SET goal_weight_kg = ?, goal_date = ? WHERE id = ?",
                (payload.target_weight, payload.target_date, payload.user_id)
            )
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Set goal failed: {e}")
        return {"status": "error", "message": str(e)}

@app.post("/api/sync-cache/{user_id}")
def sync_user_rag_cache(user_id: int):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Fetch distinct foods from logs
            cursor.execute("""
                SELECT food_description, total_calories, protein_g, carbs_g, fats_g 
                FROM calorie_logs 
                WHERE user_id = ?
                GROUP BY lower(food_description)
            """, (user_id,))
            
            unique_logs = cursor.fetchall()
            
            inserted_count = 0
            for row in unique_logs:
                # Upsert into food_cache securely via REPLACER
                cursor.execute("""
                    INSERT OR REPLACE INTO food_cache 
                    (food_name, base_calories, base_protein, base_carbs, base_fats)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    row["food_description"].strip().lower(),
                    row["total_calories"] or 0,
                    row["protein_g"] or 0,
                    row["carbs_g"] or 0,
                    row["fats_g"] or 0
                ))
                inserted_count += 1
                
            conn.commit()
            
        return {"status": "success", "message": f"Successfully synchronized {inserted_count} exact historical entities into Neural AI Cache."}
    except Exception as e:
        logger.error(f"Sync Cache failed: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/api/trajectory/{user_id}")
def get_user_trajectory(user_id: int):
    from backend.core.database import db
    from backend.services.trajectory_ai import trajectory_service
    
    # Get User Data
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        
        # Get total calories grouped by unique days for exact mathematical daily averages
        cursor.execute("""
            SELECT date(timestamp, 'localtime'), SUM(total_calories) 
            FROM calorie_logs 
            WHERE user_id = ? AND timestamp >= date('now','-30 days')
            GROUP BY date(timestamp, 'localtime')
        """, (user_id,))
        daily_calorie_aggregates = cursor.fetchall()
        
    if not user_row:
         return {"error": "User not found"}
         
    # Average Daily Intake calculation
    total_cal_30_days = sum(row[1] for row in daily_calorie_aggregates) if daily_calorie_aggregates else 0
    unique_days_logged = len(daily_calorie_aggregates) if daily_calorie_aggregates else 1 
    avg_daily_kcal = total_cal_30_days / unique_days_logged if daily_calorie_aggregates else 2000 
    
    # Run trajectory math
    projection = trajectory_service.calculate_future_weight(
        current_weight_kg=user_row["weight_kg"],
        height_cm=user_row["height_cm"],
        age_y=user_row["age"],
        gender_str=user_row["gender"] or "male",
        activity_factor=user_row["activity_factor"] or 1.2,
        body_fat_percentage=user_row["body_fat_percentage"],
        daily_intake_kcal=avg_daily_kcal,
        days_projection=30
    )
    
    daily_aggregates_formatted = [{"date": row[0], "calories": row[1]} for row in daily_calorie_aggregates] if daily_calorie_aggregates else []
    
    # Calculate BMR and TDEE for Maintenance transparency
    try:
        activity_f = user_row["activity_factor"] or 1.2
        bmr = trajectory_service.calculate_bmr(
            current_weight_kg=user_row["weight_kg"],
            height_cm=user_row["height_cm"],
            age_y=user_row["age"],
            gender_str=user_row["gender"] or "male"
        )
        tdee = trajectory_service.calculate_tdee(bmr, activity_f)
    except Exception as e:
        logger.error(f"[Trajectory Calculation] Critical schema discrepancy: {e}")
        # Default to a safe generic BMR estimate if data is malformed
        bmr = 1800
        tdee = 2160

    return {
        "current_weight": user_row["weight_kg"],
        "projected_weight_30d": projection,
        "goal_weight": user_row["goal_weight_kg"],
        "average_intake": avg_daily_kcal,
        "maintenance_calories": bmr,
        "tdee": tdee,
        "daily_aggregates": daily_aggregates_formatted
    }

@app.get("/api/logs/today/{user_id}")
def get_todays_logs(user_id: int):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM calorie_logs WHERE user_id = ? AND date(timestamp, 'localtime') = date('now', 'localtime') ORDER BY id DESC",
                (user_id,)
            )
            rows = cursor.fetchall()
            logs = []
            for r in rows:
                logs.append({
                    "id": r["id"],
                    "timestamp": r["timestamp"],
                    "food_description": r["food_description"],
                    "calories": r["total_calories"],
                    "protein": r["protein_g"],
                    "carbs": r["carbs_g"],
                    "fats": r["fats_g"]
                })
        return {"status": "success", "logs": logs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/logs/recent/{user_id}")
def get_recent_unique_logs(user_id: int):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT food_description, protein_g, carbs_g, fats_g, total_calories 
                FROM calorie_logs 
                WHERE user_id = ? 
                ORDER BY timestamp DESC
                """,
                (user_id,)
            )
            rows = cursor.fetchall()
            recent_logs = []
            seen_foods = set()
            for r in rows:
                desc_lower = r["food_description"].strip().lower()
                if desc_lower not in seen_foods:
                    seen_foods.add(desc_lower)
                    recent_logs.append({
                        "food_description": r["food_description"],
                        "calories": r["total_calories"],
                        "protein": r["protein_g"],
                        "carbs": r["carbs_g"],
                        "fats": r["fats_g"]
                    })
                    if len(recent_logs) >= 12:  # Limit distinct pulls to an aesthetic dozen
                        break
                        
        return {"status": "success", "recent_logs": recent_logs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.delete("/api/logs/{log_id}")
def delete_log(log_id: int, user_id: int):
    from backend.services.calorie_manager import calorie_manager
    success = calorie_manager.delete_meal_log(user_id=user_id, log_id=log_id)
    if success:
        return {"status": "success", "message": "Meal redacted."}
    return {"status": "error", "message": "Could not delete. Time bound expired or log missing."}

@app.post("/api/weight")
def update_user_weight(payload: WeightUpdatePayload):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET weight_kg = ? WHERE id = ?", (payload.weight_kg, payload.user_id))
            cursor.execute(
                "INSERT OR REPLACE INTO weight_logs (user_id, weight_kg) VALUES (?, ?)", 
                (payload.user_id, payload.weight_kg)
            )
        return {"status": "success", "message": "Weight structurally updated."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/weight/history/{user_id}")
def get_weight_history(user_id: int):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT logged_date, weight_kg FROM weight_logs WHERE user_id = ? ORDER BY logged_date ASC",
                (user_id,)
            )
            rows = cursor.fetchall()
            history = [{"date": r["logged_date"], "weight": r["weight_kg"]} for r in rows]
        return {"status": "success", "history": history}
    except Exception as e:
        return {"status": "error", "message": str(e)}

class ProfileUpdateRequest(BaseModel):
    user_id: int
    gender: str
    activity_factor: float
    body_fat_percentage: Optional[float] = None

@app.post("/api/update-profile")
def update_profile(payload: ProfileUpdateRequest):
    from backend.core.database import db
    try:
        with db.get_connection() as conn:
            conn.execute(
                "UPDATE users SET gender = ?, activity_factor = ?, body_fat_percentage = ? WHERE id = ?",
                (payload.gender, payload.activity_factor, payload.body_fat_percentage, payload.user_id)
            )
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Settings update failed: {e}")
        return {"status": "error", "message": str(e)}

