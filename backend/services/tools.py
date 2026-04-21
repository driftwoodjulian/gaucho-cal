import logging
from datetime import datetime
from backend.core.database import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("HarvesterTools")

class HarvesterTools:
    """Registry of skills Harvester can use to query and manage user data."""

    @staticmethod
    def get_daily_summary(user_id: int) -> dict:
        """Calculates today's nutritional totals."""
        logger.info(f"[Tools] Calculating daily summary for User {user_id}")
        query = """
            SELECT SUM(total_calories), SUM(protein_g), SUM(carbs_g), SUM(fats_g), COUNT(*)
            FROM calorie_logs
            WHERE user_id = ? AND date(timestamp, 'localtime') = date('now', 'localtime')
        """
        try:
            with db.get_connection() as conn:
                res = conn.execute(query, (user_id,)).fetchone()
                if res and res[4] > 0:
                    return {
                        "total_calories": round(res[0], 1),
                        "protein": round(res[1], 1),
                        "carbs": round(res[2], 1),
                        "fats": round(res[3], 1),
                        "meal_count": res[4],
                        "status": "success"
                    }
                return {"status": "empty", "message": "No logs found for today."}
        except Exception as e:
            logger.error(f"[Tools] Daily summary failed: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def get_weight_projection(user_id: int) -> dict:
        """Fetches the 30-day forecast from the Trajectory service logic."""
        logger.info(f"[Tools] Fetching weight projection for User {user_id}")
        from backend.main import get_user_trajectory
        try:
            data = get_user_trajectory(user_id)
            if "error" in data:
                return {"status": "error", "message": data["error"]}
            
            return {
                "current_weight": data["current_weight"],
                "projected_30d": data["projected_weight_30d"],
                "delta": round(data["projected_weight_30d"] - data["current_weight"], 2),
                "maintenance": data["maintenance_calories"],
                "status": "success"
            }
        except Exception as e:
            logger.error(f"[Tools] Projection fetch failed: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def delete_latest_log(user_id: int) -> dict:
        """Removes the absolute most recent entry for the current day."""
        logger.info(f"[Tools] Attempting to redact latest log for User {user_id}")
        find_query = """
            SELECT id, food_description, total_calories 
            FROM calorie_logs 
            WHERE user_id = ? AND date(timestamp, 'localtime') = date('now', 'localtime')
            ORDER BY timestamp DESC LIMIT 1
        """
        try:
            with db.get_connection() as conn:
                res = conn.execute(find_query, (user_id,)).fetchone()
                if not res:
                    return {"status": "failure", "message": "No removable logs found for today."}
                
                log_id, desc, cals = res
                conn.execute("DELETE FROM calorie_logs WHERE id = ?", (log_id,))
                conn.commit()
                return {
                    "status": "success", 
                    "deleted_item": desc, 
                    "calories_removed": cals,
                    "message": f"Successfully redacted: {desc} ({cals} kcal)."
                }
        except Exception as e:
            logger.error(f"[Tools] Deletion failed: {e}")
            return {"status": "error", "message": str(e)}

    @staticmethod
    def get_goal_audit(user_id: int) -> dict:
        """Calculates current progress toward target weight and checks for survival constraints."""
        logger.info(f"[Tools] Auditing goal for User {user_id}")
        from backend.services.trajectory_ai import trajectory_service
        from backend.core.database import db
        
        try:
            with db.get_connection() as conn:
                user = conn.execute("SELECT height_cm, age, gender, activity_factor, body_fat_percentage, goal_weight_kg, goal_date FROM users WHERE id = ?", (user_id,)).fetchone()
            
            if not user or not user["goal_date"]:
                return {"status": "error", "message": "No specific goal date set, master."}
            
            metrics = trajectory_service.calculate_goal_metrics(
                user_id, 
                user["height_cm"], 
                user["age"], 
                user["gender"] or "male",
                user["activity_factor"] or 1.2, 
                user["body_fat_percentage"],
                user["goal_weight_kg"], 
                user["goal_date"]
            )
            
            # Additional context: Calories eaten today
            today = HarvesterTools.get_daily_summary(user_id)
            metrics["calories_today"] = today.get("total_calories", 0)
            metrics["remaining_for_goal"] = round(metrics["intake_target"] - metrics["calories_today"], 0)
            
            return metrics
        except Exception as e:
            logger.error(f"[Tools] Goal audit failed: {e}")
            return {"status": "error", "message": str(e)}

harvester_tools = HarvesterTools()
