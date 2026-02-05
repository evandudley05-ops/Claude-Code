"""
Training logic module with evidence-based training principles.
Provides calculations and guidelines for training plan creation.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum
from typing import Optional


class FitnessLevel(Enum):
    """Fitness level classifications."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class TrainingPhase(Enum):
    """Training periodization phases."""
    BASE = "base"
    BUILD = "build"
    PEAK = "peak"
    RECOVERY = "recovery"


class Intensity(Enum):
    """Workout intensity levels."""
    RECOVERY = "recovery"
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    MAX = "max"


class HeartRateZone(Enum):
    """Heart rate training zones."""
    ZONE1 = "zone1"  # Recovery: 50-60%
    ZONE2 = "zone2"  # Aerobic: 60-70%
    ZONE3 = "zone3"  # Tempo: 70-80%
    ZONE4 = "zone4"  # Threshold: 80-90%
    ZONE5 = "zone5"  # VO2max: 90-100%


@dataclass
class HeartRateZones:
    """Heart rate zones calculated from max HR."""
    max_hr: int
    zone1_min: int
    zone1_max: int
    zone2_min: int
    zone2_max: int
    zone3_min: int
    zone3_max: int
    zone4_min: int
    zone4_max: int
    zone5_min: int
    zone5_max: int

    @classmethod
    def from_max_hr(cls, max_hr: int) -> "HeartRateZones":
        """Calculate zones from max heart rate."""
        return cls(
            max_hr=max_hr,
            zone1_min=int(max_hr * 0.50),
            zone1_max=int(max_hr * 0.60),
            zone2_min=int(max_hr * 0.60),
            zone2_max=int(max_hr * 0.70),
            zone3_min=int(max_hr * 0.70),
            zone3_max=int(max_hr * 0.80),
            zone4_min=int(max_hr * 0.80),
            zone4_max=int(max_hr * 0.90),
            zone5_min=int(max_hr * 0.90),
            zone5_max=max_hr,
        )

    @classmethod
    def from_age(cls, age: int) -> "HeartRateZones":
        """Calculate zones from age using 220-age formula."""
        max_hr = 220 - age
        return cls.from_max_hr(max_hr)

    def get_zone_range(self, zone: HeartRateZone) -> tuple[int, int]:
        """Get the HR range for a specific zone."""
        zone_map = {
            HeartRateZone.ZONE1: (self.zone1_min, self.zone1_max),
            HeartRateZone.ZONE2: (self.zone2_min, self.zone2_max),
            HeartRateZone.ZONE3: (self.zone3_min, self.zone3_max),
            HeartRateZone.ZONE4: (self.zone4_min, self.zone4_max),
            HeartRateZone.ZONE5: (self.zone5_min, self.zone5_max),
        }
        return zone_map.get(zone, (0, 0))


class TrainingPrinciples:
    """Evidence-based training principles and calculations."""

    # Maximum weekly volume increase (10% rule)
    MAX_WEEKLY_INCREASE = 0.10

    # Polarized training distribution (80/20)
    EASY_PERCENTAGE = 0.80
    HARD_PERCENTAGE = 0.20

    # Recovery week volume reduction
    RECOVERY_WEEK_FACTOR = 0.60

    # Phase durations (in weeks)
    PHASE_DURATIONS = {
        TrainingPhase.BASE: (4, 8),
        TrainingPhase.BUILD: (4, 6),
        TrainingPhase.PEAK: (2, 4),
        TrainingPhase.RECOVERY: (1, 2),
    }

    # Recommended hours per week by fitness level
    WEEKLY_HOURS_BY_LEVEL = {
        FitnessLevel.BEGINNER: (3, 5),
        FitnessLevel.INTERMEDIATE: (5, 8),
        FitnessLevel.ADVANCED: (8, 15),
    }

    # Rest days per week by fitness level
    REST_DAYS_BY_LEVEL = {
        FitnessLevel.BEGINNER: 3,
        FitnessLevel.INTERMEDIATE: 2,
        FitnessLevel.ADVANCED: 1,
    }

    @staticmethod
    def estimate_max_hr(age: int) -> int:
        """
        Estimate max heart rate from age.
        Uses the standard 220-age formula.
        """
        return 220 - age

    @staticmethod
    def estimate_max_hr_tanaka(age: int) -> int:
        """
        Estimate max heart rate using Tanaka formula.
        More accurate for older adults: 208 - (0.7 × age)
        """
        return int(208 - (0.7 * age))

    @staticmethod
    def calculate_training_zones(max_hr: int) -> HeartRateZones:
        """Calculate heart rate training zones."""
        return HeartRateZones.from_max_hr(max_hr)

    @staticmethod
    def calculate_safe_weekly_increase(current_volume: float) -> float:
        """
        Calculate the maximum safe volume increase for next week.

        Args:
            current_volume: Current weekly volume in hours

        Returns:
            Maximum recommended volume for next week
        """
        return current_volume * (1 + TrainingPrinciples.MAX_WEEKLY_INCREASE)

    @staticmethod
    def should_take_recovery_week(week_number: int) -> bool:
        """
        Determine if this should be a recovery week.
        Typically every 4th week.
        """
        return week_number > 0 and week_number % 4 == 0

    @staticmethod
    def get_recovery_week_volume(normal_volume: float) -> float:
        """Calculate reduced volume for recovery week."""
        return normal_volume * TrainingPrinciples.RECOVERY_WEEK_FACTOR

    @staticmethod
    def distribute_intensity(total_minutes: int) -> dict:
        """
        Distribute training time across intensity zones (80/20 rule).

        Args:
            total_minutes: Total training time for the week

        Returns:
            Dictionary with minutes per intensity category
        """
        easy_minutes = int(total_minutes * TrainingPrinciples.EASY_PERCENTAGE)
        hard_minutes = int(total_minutes * TrainingPrinciples.HARD_PERCENTAGE)

        return {
            "easy": easy_minutes,  # Zone 1-2
            "hard": hard_minutes,  # Zone 4-5
            "total": total_minutes,
        }

    @staticmethod
    def get_recommended_hours(fitness_level: FitnessLevel) -> tuple[int, int]:
        """Get recommended weekly training hours for fitness level."""
        return TrainingPrinciples.WEEKLY_HOURS_BY_LEVEL.get(
            fitness_level, (5, 8)
        )

    @staticmethod
    def get_rest_days(fitness_level: FitnessLevel) -> int:
        """Get recommended rest days per week for fitness level."""
        return TrainingPrinciples.REST_DAYS_BY_LEVEL.get(fitness_level, 2)

    @staticmethod
    def assess_recovery_status(
        resting_hr: Optional[int] = None,
        baseline_resting_hr: Optional[int] = None,
        hrv: Optional[float] = None,
        baseline_hrv: Optional[float] = None,
        sleep_hours: Optional[float] = None,
        stress_score: Optional[int] = None,
    ) -> dict:
        """
        Assess recovery status based on available metrics.

        Returns:
            Dictionary with recovery assessment and recommendations
        """
        status = "good"
        warnings = []
        recommendations = []

        # Check resting heart rate
        if resting_hr and baseline_resting_hr:
            hr_elevation = resting_hr - baseline_resting_hr
            if hr_elevation >= 5:
                status = "caution"
                warnings.append(f"Resting HR elevated by {hr_elevation} bpm")
                recommendations.append("Consider reducing intensity today")
            if hr_elevation >= 10:
                status = "poor"
                recommendations.append("Take a rest day or very easy recovery")

        # Check HRV
        if hrv and baseline_hrv:
            hrv_change = baseline_hrv - hrv
            if hrv_change >= 20:
                status = "caution" if status == "good" else status
                warnings.append(f"HRV decreased by {hrv_change:.0f}ms")
                recommendations.append("Focus on recovery activities")

        # Check sleep
        if sleep_hours is not None:
            if sleep_hours < 6:
                status = "poor"
                warnings.append(f"Only {sleep_hours:.1f} hours of sleep")
                recommendations.append("Prioritize sleep over training")
            elif sleep_hours < 7:
                if status == "good":
                    status = "caution"
                warnings.append(f"Sleep below optimal ({sleep_hours:.1f} hours)")

        # Check stress
        if stress_score is not None:
            if stress_score > 75:
                if status == "good":
                    status = "caution"
                warnings.append(f"High stress score ({stress_score})")
                recommendations.append("Consider a lighter workout")

        return {
            "status": status,  # 'good', 'caution', 'poor'
            "warnings": warnings,
            "recommendations": recommendations,
            "train_hard_ok": status == "good",
            "should_rest": status == "poor",
        }

    @staticmethod
    def calculate_training_load(
        duration_minutes: int,
        avg_hr: Optional[int] = None,
        max_hr: Optional[int] = None,
        perceived_effort: Optional[int] = None,
    ) -> float:
        """
        Calculate training load (TRIMP-like score).

        Uses heart rate if available, otherwise perceived effort.
        """
        if avg_hr and max_hr:
            # Heart rate based TRIMP
            hr_reserve_fraction = avg_hr / max_hr
            return duration_minutes * hr_reserve_fraction
        elif perceived_effort:
            # RPE-based training load
            return duration_minutes * (perceived_effort / 10)
        else:
            # Default moderate intensity
            return duration_minutes * 0.6

    @staticmethod
    def get_workout_types_for_goal(goal_type: str) -> list[str]:
        """Get recommended workout types based on goal."""
        goal_workouts = {
            "performance": ["run", "bike", "swim", "intervals", "tempo", "strength"],
            "weight_loss": ["run", "bike", "strength", "hiit", "walk"],
            "general_fitness": ["run", "bike", "strength", "yoga", "cross_training"],
            "race_prep": ["run", "bike", "swim", "intervals", "tempo", "race_pace"],
            "strength": ["strength", "cross_training", "yoga"],
        }
        return goal_workouts.get(goal_type.lower(), ["run", "bike", "strength"])

    @staticmethod
    def get_phase_for_weeks_until_event(weeks: int) -> TrainingPhase:
        """Determine training phase based on weeks until target event."""
        if weeks > 12:
            return TrainingPhase.BASE
        elif weeks > 6:
            return TrainingPhase.BUILD
        elif weeks > 2:
            return TrainingPhase.PEAK
        else:
            return TrainingPhase.RECOVERY  # Taper

    @staticmethod
    def create_weekly_template(
        fitness_level: FitnessLevel,
        available_hours: float,
        preferred_activities: list[str],
    ) -> list[dict]:
        """
        Create a weekly workout template.

        Args:
            fitness_level: User's fitness level
            available_hours: Hours available per week
            preferred_activities: List of preferred activity types

        Returns:
            List of daily workout templates
        """
        rest_days = TrainingPrinciples.get_rest_days(fitness_level)
        training_days = 7 - rest_days
        minutes_per_day = int((available_hours * 60) / training_days)

        # Determine primary and secondary activities
        primary = preferred_activities[0] if preferred_activities else "run"
        secondary = preferred_activities[1] if len(preferred_activities) > 1 else "cross_training"

        # Build template based on training days
        template = []
        day_types = {
            5: ["easy", "moderate", "rest", "easy", "moderate", "long", "rest"],
            4: ["moderate", "rest", "strength", "rest", "moderate", "long", "rest"],
            3: ["moderate", "rest", "strength", "rest", "long", "rest", "rest"],
        }

        week_template = day_types.get(training_days, day_types[4])

        for i, day_type in enumerate(week_template):
            if day_type == "rest":
                template.append({
                    "day": i,
                    "type": "rest",
                    "activity": "rest",
                    "duration_minutes": 0,
                    "intensity": "recovery",
                })
            elif day_type == "long":
                template.append({
                    "day": i,
                    "type": "endurance",
                    "activity": primary,
                    "duration_minutes": int(minutes_per_day * 1.5),
                    "intensity": "easy",
                })
            elif day_type == "strength":
                template.append({
                    "day": i,
                    "type": "strength",
                    "activity": "strength",
                    "duration_minutes": 45,
                    "intensity": "moderate",
                })
            elif day_type == "moderate":
                template.append({
                    "day": i,
                    "type": "aerobic",
                    "activity": primary if i % 2 == 0 else secondary,
                    "duration_minutes": minutes_per_day,
                    "intensity": "moderate",
                })
            else:  # easy
                template.append({
                    "day": i,
                    "type": "recovery",
                    "activity": primary,
                    "duration_minutes": int(minutes_per_day * 0.7),
                    "intensity": "easy",
                })

        return template


class WorkoutBuilder:
    """Helper class to build specific workouts."""

    @staticmethod
    def easy_run(duration_minutes: int) -> dict:
        """Create an easy run workout."""
        return {
            "type": "run",
            "description": "Easy run",
            "duration_minutes": duration_minutes,
            "intensity": "easy",
            "instructions": "Run at a conversational pace. You should be able to hold a full conversation. Focus on good form and relaxed breathing.",
            "heart_rate_zone": "zone2",
        }

    @staticmethod
    def tempo_run(duration_minutes: int, tempo_duration: int) -> dict:
        """Create a tempo run workout."""
        warmup = 10
        cooldown = 10
        return {
            "type": "run",
            "description": f"Tempo run with {tempo_duration} min at threshold",
            "duration_minutes": duration_minutes,
            "intensity": "hard",
            "instructions": f"{warmup} min easy warmup, {tempo_duration} min at threshold pace (comfortably hard, can speak in short sentences), {cooldown} min easy cooldown.",
            "heart_rate_zone": "zone4",
        }

    @staticmethod
    def interval_run(
        total_duration: int,
        interval_count: int,
        interval_duration: int,
        rest_duration: int,
    ) -> dict:
        """Create an interval running workout."""
        return {
            "type": "run",
            "description": f"{interval_count}x{interval_duration} min intervals",
            "duration_minutes": total_duration,
            "intensity": "hard",
            "instructions": f"10 min easy warmup. Then {interval_count} x {interval_duration} min hard efforts with {rest_duration} min easy jog recovery between each. 10 min easy cooldown.",
            "heart_rate_zone": "zone5",
        }

    @staticmethod
    def long_run(duration_minutes: int) -> dict:
        """Create a long run workout."""
        return {
            "type": "run",
            "description": "Long run",
            "duration_minutes": duration_minutes,
            "intensity": "easy",
            "instructions": "Steady, easy pace throughout. Stay in zone 2. Practice fueling and hydration if over 90 minutes.",
            "heart_rate_zone": "zone2",
        }

    @staticmethod
    def easy_bike(duration_minutes: int) -> dict:
        """Create an easy bike workout."""
        return {
            "type": "bike",
            "description": "Easy cycling",
            "duration_minutes": duration_minutes,
            "intensity": "easy",
            "instructions": "Maintain steady cadence (85-95 rpm). Keep effort conversational. Focus on smooth pedaling.",
            "heart_rate_zone": "zone2",
        }

    @staticmethod
    def strength_training(duration_minutes: int = 45, focus: str = "full_body") -> dict:
        """Create a strength training workout."""
        instructions = {
            "full_body": "Squats, deadlifts, lunges, push-ups, rows, planks. 3 sets of 10-12 reps each.",
            "lower_body": "Squats, Romanian deadlifts, lunges, calf raises, glute bridges. 3 sets of 10-12 reps.",
            "upper_body": "Push-ups, rows, shoulder press, lat pulldowns, bicep curls. 3 sets of 10-12 reps.",
            "core": "Planks, Russian twists, dead bugs, bird dogs, leg raises. 3 sets of 30-60 seconds or 12-15 reps.",
        }
        return {
            "type": "strength",
            "description": f"{focus.replace('_', ' ').title()} strength training",
            "duration_minutes": duration_minutes,
            "intensity": "moderate",
            "instructions": instructions.get(focus, instructions["full_body"]),
            "heart_rate_zone": "zone2",
        }

    @staticmethod
    def rest_day() -> dict:
        """Create a rest day."""
        return {
            "type": "rest",
            "description": "Rest and recovery",
            "duration_minutes": 0,
            "intensity": "recovery",
            "instructions": "Complete rest or very light activity (stretching, walking). Focus on sleep, nutrition, and recovery.",
            "heart_rate_zone": None,
        }

    @staticmethod
    def recovery_workout(duration_minutes: int = 30) -> dict:
        """Create an active recovery workout."""
        return {
            "type": "cross_training",
            "description": "Active recovery",
            "duration_minutes": duration_minutes,
            "intensity": "recovery",
            "instructions": "Very easy activity: gentle yoga, easy walk, light stretching, foam rolling. Keep heart rate very low.",
            "heart_rate_zone": "zone1",
        }
