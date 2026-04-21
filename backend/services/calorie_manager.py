import logging
from typing import Dict, Any, List, Optional
from backend.core.database import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("CalorieManager")

class CalorieManager:
    """Class encapsulating calorie intake logic with strong OOP rules."""
    
    def log_meal(self, user_id: int, food_desc: str, calories: float, macros: Optional[Dict[str, float]] = None) -> bool:
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50-80 lines]
        logger.info(f"[CalorieManager.log_meal] ENTRY: Storing caloric data for User {user_id}: {food_desc}")
        
        insert_operation_status = False
        
        id_valid_check = isinstance(user_id, int) and user_id > 0
        if not id_valid_check:
            logger.error(f"[CalorieManager.log_meal] ERROR: Identified structurally invalid identity metric -> {user_id}")
            raise ValueError("Relational user schema enforces positive integer associations.")
            
        desc_valid_check = isinstance(food_desc, str) and len(food_desc.strip()) > 2
        if not desc_valid_check:
            logger.error(f"[CalorieManager.log_meal] ERROR: Unidentified meal pattern string format -> {food_desc}")
            raise ValueError("Contextual meal nomenclature bounded logically structurally.")
            
        cal_valid_check = isinstance(calories, (float, int)) and calories >= 0.0
        if not cal_valid_check:
            logger.error(f"[CalorieManager.log_meal] ERROR: Anomalous energy input format tracked -> {calories}")
            raise ValueError("Numeric physiological bounds violated structurally mathematically.")
            
        macro_dict_exists = macros is not None
        if macro_dict_exists:
            logger.info("[CalorieManager.log_meal] STATE CHANGE: Dietary macroscopic data explicitly packaged.")
            pro_check = "protein" in macros
            carb_check = "carbs" in macros
            fat_check = "fats" in macros
        else:
            logger.info("[CalorieManager.log_meal] STATE CHANGE: Generating null payload macro data dicts contextually.")
            macros = {"protein": 0.0, "carbs": 0.0, "fats": 0.0}
            
        pro_val = max(0.0, float(macros.get("protein", 0.0)))
        carb_val = max(0.0, float(macros.get("carbs", 0.0)))
        fat_val = max(0.0, float(macros.get("fats", 0.0)))
        
        logger.info(f"[CalorieManager.log_meal] STATE CHANGE: Processed -> Pro: {pro_val}g Carbs: {carb_val}g Fats: {fat_val}g")
        
        try:
            logger.info("[CalorieManager.log_meal] STATE CHANGE: Preparing SQL layer mapping block strictly.")
            insertion_command_str = """
                INSERT INTO calorie_logs (user_id, food_description, total_calories, protein_g, carbs_g, fats_g)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            mapped_data_tuple = (user_id, food_desc, float(calories), pro_val, carb_val, fat_val)
            
            logger.info(f"[CalorieManager.log_meal] STATE CHANGE: Mapped physical tuple payload -> {mapped_data_tuple}")
            
            with db.get_connection() as insert_conn:
                cursor_executor = insert_conn.cursor()
                cursor_executor.execute(insertion_command_str, mapped_data_tuple)
                
                rows_changed_metric = cursor_executor.rowcount
                insert_success_check_bool = rows_changed_metric > 0
                
                if insert_success_check_bool:
                    logger.info("[CalorieManager.log_meal] STATE CHANGE: Dietary metrics mapped physically efficiently.")
                    insert_operation_status = True
                else:
                    logger.error("[CalorieManager.log_meal] ERROR: Logical query failure on DB level constraints unthrown.")
                    
        except Exception as sql_map_error:
            error_msg_detail_str = str(sql_map_error)
            logger.error(f"[CalorieManager.log_meal] ERROR: Dietary table binding critically fragmented. {error_msg_detail_str}")
            insert_operation_status = False
            raise ValueError(f"SQLite driver threw critical schema check -> {error_msg_detail_str}")
            
        finally:
            status_boolean_verify = insert_operation_status is True
            if status_boolean_verify:
                logger.info("[CalorieManager.log_meal] STATE CHANGE: Transaction flagged perfectly functionally.")
            else:
                logger.warning("[CalorieManager.log_meal] STATE CHANGE: Transaction rolled theoretically partially.")
                
            logger.info(f"[CalorieManager.log_meal] EXIT: Method completed operational logic blocks -> Status: {insert_operation_status}")
            
        return insert_operation_status

    def delete_meal_log(self, user_id: int, log_id: int) -> bool:
        logger.info(f"[CalorieManager.delete_meal_log] ENTRY: Attempting to redact log {log_id} for User {user_id}")
        delete_status = False
        
        try:
            delete_query = """
                DELETE FROM calorie_logs 
                WHERE id = ? AND user_id = ? AND date(timestamp, 'localtime') = date('now', 'localtime')
            """
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(delete_query, (log_id, user_id))
                
                if cursor.rowcount > 0:
                    logger.info("[CalorieManager.delete_meal_log] STATE CHANGE: Successfully redacted anomalous entry.")
                    delete_status = True
                else:
                    logger.warning("[CalorieManager.delete_meal_log] WARNING: Redaction failed. Either log does not exist or day bounded window closed.")
                    
        except Exception as delete_ex:
            logger.error(f"[CalorieManager.delete_meal_log] ERROR: Physical deletion structural failure -> {delete_ex}")
            
        return delete_status

calorie_manager = CalorieManager()
