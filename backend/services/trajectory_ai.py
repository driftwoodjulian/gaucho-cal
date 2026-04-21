import logging
import datetime
from typing import Dict, Any, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TrajectoryAI")

class TrajectoryAI:
    """Class handling mathematical projections for the Weight Loss Engine."""
    
    def __init__(self) -> None:
        pass
        
    def calculate_bmr(self, current_weight_kg: float, height_cm: float, age_y: int, gender_str: str) -> float:
        """Formula 1: Mifflin-St Jeor Equation (BMR)"""
        base_weight_component = 10.0 * float(current_weight_kg)
        base_height_component = 6.25 * float(height_cm)
        base_age_component = 5.0 * float(age_y)
        aggregate_base = base_weight_component + base_height_component - base_age_component
        
        is_male_gender = gender_str.lower() == "male"
        if is_male_gender:
            return aggregate_base + 5.0
        else:
            return aggregate_base - 161.0

    def calculate_tdee(self, bmr: float, activity_factor: float) -> float:
        """Formula 2: Total Daily Energy Expenditure (TDEE)"""
        return bmr * float(activity_factor)

    def calculate_bfp(self, weight_kg: float, height_cm: float, age_y: int, gender_str: str) -> float:
        """Formula 3: Estimated Body Fat Percentage (Deurenberg Regression)"""
        # BMI = weight_kg / (height_m * height_m)
        height_m = float(height_cm) / 100.0
        bmi = float(weight_kg) / (height_m * height_m)
        
        gender_val = 1 if gender_str.lower() == "male" else 0
        bfp = (1.20 * bmi) + (0.23 * float(age_y)) - (10.8 * gender_val) - 5.4
        return max(bfp, 3.0)  # Physiological floor safety check

    def calculate_mfe(self, weight_kg: float, bfp: float) -> float:
        """Formula 4: Lipolysis Capacity (Max Sustainable Deficit - Alpert's Limit)"""
        fat_mass_kg = float(weight_kg) * (float(bfp) / 100.0)
        mfe = fat_mass_kg * 69.0  # 69 kcal per kg of fat
        return mfe

    def calculate_future_weight(self, current_weight_kg: float, height_cm: float, age_y: int, gender_str: str, 
                                activity_factor: float, body_fat_percentage: Optional[float],
                                daily_intake_kcal: float, days_projection: int) -> float:
        """Formula 5: Weight Loss Trajectory (EDA) with 2kg BMR Recalibration"""
        logger.info(f"[TrajectoryAI] Calculating future weight {current_weight_kg}kg for {days_projection} days.")
        
        simulated_weight = float(current_weight_kg)
        last_recal_weight = simulated_weight
        
        bmr = self.calculate_bmr(simulated_weight, height_cm, age_y, gender_str)
        tdee = self.calculate_tdee(bmr, activity_factor)
        
        for day in range(days_projection):
            # Recalculate BMR/TDEE if user dropped 2kg since last calculation
            if (last_recal_weight - simulated_weight) >= 2.0:
                bmr = self.calculate_bmr(simulated_weight, height_cm, age_y, gender_str)
                tdee = self.calculate_tdee(bmr, activity_factor)
                last_recal_weight = simulated_weight
                
            daily_caloric_balance = daily_intake_kcal - tdee
            
            # Convert caloric balance to weight change (7700 kcal = 1kg)
            weight_change = daily_caloric_balance / 7700.0
            simulated_weight += weight_change
             
            if simulated_weight <= 30.0: # Extreme floor
                simulated_weight = 30.0
                break
                
        return simulated_weight

    def calculate_7day_avg_weight(self, user_id: int) -> float:
        """Fetch the mean weight from the last 7 measurements for stability."""
        from backend.core.database import db
        try:
            with db.get_connection() as conn:
                res = conn.execute("""
                    SELECT weight_kg FROM weight_logs 
                    WHERE user_id = ? 
                    ORDER BY logged_date DESC LIMIT 7
                """, (user_id,)).fetchall()
                
                if not res:
                    profile = conn.execute("SELECT weight_kg FROM users WHERE id = ?", (user_id,)).fetchone()
                    return profile["weight_kg"] if profile else 70.0
                
                weights = [r["weight_kg"] for r in res]
                return sum(weights) / len(weights)
        except Exception as e:
            logger.error(f"[TrajectoryAI] 7-day avg weight failed: {e}")
            return 70.0

    def calculate_goal_metrics(self, user_id: int, height_cm: float, age_y: int, gender_str: str, 
                               activity_factor: float, body_fat_percentage: Optional[float],
                               target_weight: float, target_date_str: str) -> dict:
        """
        Computes required daily deficit to reach a target weight by a target date.
        Incorporates MFE safety throttling & TDEE baselines.
        """
        current_stable_weight = self.calculate_7day_avg_weight(user_id)
        
        bmr = self.calculate_bmr(current_stable_weight, height_cm, age_y, gender_str)
        tdee = self.calculate_tdee(bmr, activity_factor)
        
        if body_fat_percentage is None:
            bfp = self.calculate_bfp(current_stable_weight, height_cm, age_y, gender_str)
        else:
            bfp = body_fat_percentage
            
        mfe = self.calculate_mfe(current_stable_weight, bfp)
        
        try:
            target_date = datetime.datetime.strptime(target_date_str, "%Y-%m-%d").date()
            today = datetime.date.today()
            days_remaining = (target_date - today).days
            
            if days_remaining <= 0:
                days_remaining = 1
                
            weight_to_lose = current_stable_weight - target_weight
            total_kcal_deficit_needed = weight_to_lose * 7700.0
            daily_deficit_required = total_kcal_deficit_needed / days_remaining
            
            # Baseline target intake
            intake_target = tdee - daily_deficit_required
            
            # System Status Logic (Alpert's Limit / Muscle Catabolism check)
            is_physically_dangerous = False
            throttle_applied = False
            recommended_deficit = daily_deficit_required
            
            if daily_deficit_required > mfe:
                is_physically_dangerous = True
                throttle_applied = True
                recommended_deficit = mfe
                intake_target = tdee - mfe
            
            # Absolute Floor: Do not recommend eating strictly below BMR consistently unless closely monitored, 
            # though Lipolysis limit is more scientific. 
            # We flag BMR violation as a secondary warning.
            bmr_violation = intake_target < bmr
                
            return {
                "current_stable_weight": round(current_stable_weight, 2),
                "days_remaining": days_remaining,
                "weight_to_lose": round(weight_to_lose, 2),
                "target_weight": target_weight,
                "target_date": target_date_str,
                "daily_deficit_required": round(daily_deficit_required, 0),
                "intake_target": round(intake_target, 0),
                "bmr": round(bmr, 0),
                "tdee": round(tdee, 0),
                "bfp": round(bfp, 1),
                "mfe": round(mfe, 0),
                "is_physically_dangerous": is_physically_dangerous,
                "bmr_violation": bmr_violation,
                "status": "active"
            }
        except Exception as e:
            logger.error(f"[TrajectoryAI] Goal metrics failed: {e}")
            return {"status": "error", "message": str(e)}

trajectory_service = TrajectoryAI()
