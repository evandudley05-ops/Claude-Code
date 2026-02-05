"""
Garmin Connect integration module.
Uses the garth library to sync fitness data from Garmin Connect.
"""

import logging
from datetime import datetime, date, timedelta
from typing import Optional
import json

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class GarminSync:
    """Handles synchronization with Garmin Connect."""

    def __init__(self, email: str, password: str):
        """
        Initialize and authenticate with Garmin Connect.

        Args:
            email: Garmin Connect email
            password: Garmin Connect password
        """
        self.email = email
        self.password = password
        self._authenticated = False
        self._client = None

    def _authenticate(self):
        """Authenticate with Garmin Connect."""
        if self._authenticated:
            return

        try:
            import garth

            garth.login(self.email, self.password)
            self._client = garth
            self._authenticated = True
            logger.info("Successfully authenticated with Garmin Connect")
        except Exception as e:
            logger.error(f"Failed to authenticate with Garmin Connect: {e}")
            raise GarminAuthError(f"Authentication failed: {e}")

    def get_recent_activities(self, days: int = 30) -> list[dict]:
        """
        Fetch activities from the last N days.

        Args:
            days: Number of days to look back

        Returns:
            List of activity dictionaries
        """
        self._authenticate()

        try:
            # Get activities list
            activities = self._client.connectapi(
                f"/activitylist-service/activities/search/activities",
                params={
                    "limit": 100,
                    "start": 0,
                }
            )

            # Filter to requested date range
            start_date = datetime.now() - timedelta(days=days)
            filtered = []

            for activity in activities:
                activity_date = datetime.fromisoformat(
                    activity.get("startTimeLocal", "").replace("Z", "+00:00")
                )
                if activity_date >= start_date:
                    filtered.append(self._parse_activity(activity))

            logger.info(f"Fetched {len(filtered)} activities from Garmin")
            return filtered

        except Exception as e:
            logger.error(f"Failed to fetch activities: {e}")
            raise GarminSyncError(f"Failed to fetch activities: {e}")

    def _parse_activity(self, raw_activity: dict) -> dict:
        """Parse raw Garmin activity into our format."""
        return {
            "activity_id": raw_activity.get("activityId"),
            "activity_type": self._map_activity_type(raw_activity.get("activityType", {}).get("typeKey", "")),
            "start_time": raw_activity.get("startTimeLocal"),
            "duration_minutes": int(raw_activity.get("duration", 0) / 60),
            "distance_km": raw_activity.get("distance", 0) / 1000 if raw_activity.get("distance") else None,
            "avg_heart_rate": raw_activity.get("averageHR"),
            "max_heart_rate": raw_activity.get("maxHR"),
            "calories": raw_activity.get("calories"),
            "elevation_gain_m": raw_activity.get("elevationGain"),
            "avg_speed_kmh": raw_activity.get("averageSpeed", 0) * 3.6 if raw_activity.get("averageSpeed") else None,
            "raw_data": raw_activity,
        }

    def _map_activity_type(self, garmin_type: str) -> str:
        """Map Garmin activity types to our types."""
        type_mapping = {
            "running": "run",
            "cycling": "bike",
            "swimming": "swim",
            "walking": "walk",
            "hiking": "hike",
            "strength_training": "strength",
            "yoga": "yoga",
            "pilates": "pilates",
            "elliptical": "elliptical",
            "indoor_cycling": "bike",
            "treadmill_running": "run",
            "open_water_swimming": "swim",
            "pool_swimming": "swim",
            "trail_running": "run",
            "virtual_ride": "bike",
        }
        return type_mapping.get(garmin_type.lower(), garmin_type.lower())

    def get_daily_stats(self, target_date: date) -> dict:
        """
        Get daily health stats for a specific date.

        Args:
            target_date: Date to fetch stats for

        Returns:
            Dictionary of daily stats
        """
        self._authenticate()

        try:
            date_str = target_date.strftime("%Y-%m-%d")

            # Get daily summary
            daily_summary = self._client.connectapi(
                f"/usersummary-service/usersummary/daily/{date_str}"
            )

            # Get heart rate data
            hr_data = self._client.connectapi(
                f"/wellness-service/wellness/dailyHeartRate/{date_str}"
            )

            # Get stress data
            stress_data = self._client.connectapi(
                f"/wellness-service/wellness/dailyStress/{date_str}"
            )

            return {
                "date": target_date,
                "steps": daily_summary.get("totalSteps"),
                "active_minutes": daily_summary.get("moderateIntensityMinutes", 0) +
                                  daily_summary.get("vigorousIntensityMinutes", 0),
                "calories": daily_summary.get("totalKilocalories"),
                "resting_heart_rate": hr_data.get("restingHeartRate") if hr_data else None,
                "max_heart_rate": hr_data.get("maxHeartRate") if hr_data else None,
                "stress_score": stress_data.get("overallStressLevel") if stress_data else None,
            }

        except Exception as e:
            logger.warning(f"Failed to fetch daily stats for {target_date}: {e}")
            return {"date": target_date}

    def get_sleep_data(self, target_date: date) -> dict:
        """
        Get sleep data for a specific date.

        Args:
            target_date: Date to fetch sleep data for

        Returns:
            Dictionary of sleep data
        """
        self._authenticate()

        try:
            date_str = target_date.strftime("%Y-%m-%d")

            sleep_data = self._client.connectapi(
                f"/wellness-service/wellness/sleepData/{date_str}"
            )

            if not sleep_data:
                return {"date": target_date, "sleep_hours": None}

            # Calculate total sleep hours
            sleep_seconds = sleep_data.get("sleepTimeSeconds", 0)
            sleep_hours = sleep_seconds / 3600 if sleep_seconds else None

            return {
                "date": target_date,
                "sleep_hours": sleep_hours,
                "deep_sleep_hours": sleep_data.get("deepSleepSeconds", 0) / 3600,
                "light_sleep_hours": sleep_data.get("lightSleepSeconds", 0) / 3600,
                "rem_sleep_hours": sleep_data.get("remSleepSeconds", 0) / 3600,
                "awake_hours": sleep_data.get("awakeSleepSeconds", 0) / 3600,
                "sleep_score": sleep_data.get("sleepScores", {}).get("overall"),
            }

        except Exception as e:
            logger.warning(f"Failed to fetch sleep data for {target_date}: {e}")
            return {"date": target_date, "sleep_hours": None}

    def get_hrv_data(self, target_date: date) -> Optional[float]:
        """
        Get HRV (Heart Rate Variability) data for a specific date.

        Args:
            target_date: Date to fetch HRV for

        Returns:
            HRV value in milliseconds or None
        """
        self._authenticate()

        try:
            date_str = target_date.strftime("%Y-%m-%d")

            hrv_data = self._client.connectapi(
                f"/hrv-service/hrv/{date_str}"
            )

            if hrv_data and "hrvSummary" in hrv_data:
                return hrv_data["hrvSummary"].get("lastNightAvg")

            return None

        except Exception as e:
            logger.warning(f"Failed to fetch HRV data for {target_date}: {e}")
            return None

    def sync_activities(self, db: Session, user_id: int, days: int = 30) -> list:
        """
        Sync activities from Garmin to database.

        Args:
            db: Database session
            user_id: User ID to sync for
            days: Number of days to look back

        Returns:
            List of synced activities
        """
        from database import FitnessData

        activities = self.get_recent_activities(days)
        synced = []

        for activity in activities:
            # Parse the date from start_time
            if activity.get("start_time"):
                activity_date = datetime.fromisoformat(
                    activity["start_time"].replace("Z", "+00:00")
                ).date()
            else:
                continue

            # Check if already exists
            existing = db.query(FitnessData).filter(
                FitnessData.user_id == user_id,
                FitnessData.date == activity_date,
                FitnessData.activity_type == activity.get("activity_type"),
                FitnessData.synced_from == "garmin"
            ).first()

            if existing:
                # Update existing record
                existing.duration_minutes = activity.get("duration_minutes")
                existing.distance_km = activity.get("distance_km")
                existing.avg_heart_rate = activity.get("avg_heart_rate")
                existing.max_heart_rate = activity.get("max_heart_rate")
                existing.calories = activity.get("calories")
                existing.elevation_gain_m = activity.get("elevation_gain_m")
                existing.raw_data = json.dumps(activity.get("raw_data", {}))
            else:
                # Create new record
                fitness_entry = FitnessData(
                    user_id=user_id,
                    date=activity_date,
                    activity_type=activity.get("activity_type"),
                    duration_minutes=activity.get("duration_minutes"),
                    distance_km=activity.get("distance_km"),
                    avg_heart_rate=activity.get("avg_heart_rate"),
                    max_heart_rate=activity.get("max_heart_rate"),
                    calories=activity.get("calories"),
                    elevation_gain_m=activity.get("elevation_gain_m"),
                    synced_from="garmin",
                    raw_data=json.dumps(activity.get("raw_data", {})),
                )
                db.add(fitness_entry)
                synced.append(fitness_entry)

        db.commit()
        logger.info(f"Synced {len(synced)} new activities from Garmin")
        return synced

    def sync_daily_stats(self, db: Session, user_id: int, days: int = 30) -> list:
        """
        Sync daily health stats from Garmin to database.

        Args:
            db: Database session
            user_id: User ID to sync for
            days: Number of days to look back

        Returns:
            List of synced daily stats entries
        """
        from database import FitnessData

        synced = []
        today = date.today()

        for i in range(days):
            target_date = today - timedelta(days=i)

            # Get all stats for this date
            daily = self.get_daily_stats(target_date)
            sleep = self.get_sleep_data(target_date)
            hrv = self.get_hrv_data(target_date)

            # Find or create a "daily_stats" entry for this date
            existing = db.query(FitnessData).filter(
                FitnessData.user_id == user_id,
                FitnessData.date == target_date,
                FitnessData.activity_type == "daily_stats",
                FitnessData.synced_from == "garmin"
            ).first()

            if existing:
                # Update
                existing.steps = daily.get("steps")
                existing.active_minutes = daily.get("active_minutes")
                existing.resting_heart_rate = daily.get("resting_heart_rate")
                existing.stress_score = daily.get("stress_score")
                existing.sleep_hours = sleep.get("sleep_hours")
                existing.hrv = hrv
            else:
                # Create new
                if any([daily.get("steps"), sleep.get("sleep_hours"), hrv]):
                    entry = FitnessData(
                        user_id=user_id,
                        date=target_date,
                        activity_type="daily_stats",
                        steps=daily.get("steps"),
                        active_minutes=daily.get("active_minutes"),
                        resting_heart_rate=daily.get("resting_heart_rate"),
                        stress_score=daily.get("stress_score"),
                        sleep_hours=sleep.get("sleep_hours"),
                        hrv=hrv,
                        synced_from="garmin",
                    )
                    db.add(entry)
                    synced.append(entry)

        db.commit()
        logger.info(f"Synced {len(synced)} daily stats entries from Garmin")
        return synced


class GarminAuthError(Exception):
    """Raised when Garmin authentication fails."""
    pass


class GarminSyncError(Exception):
    """Raised when Garmin sync fails."""
    pass


# Mock implementation for development without Garmin credentials
class MockGarminSync:
    """Mock Garmin sync for development and testing."""

    def __init__(self, email: str = None, password: str = None):
        self.email = email
        self.password = password

    def get_recent_activities(self, days: int = 30) -> list[dict]:
        """Return mock activities."""
        activities = []
        today = datetime.now()

        for i in range(min(days, 10)):
            activity_date = today - timedelta(days=i)
            activities.append({
                "activity_id": f"mock_{i}",
                "activity_type": ["run", "bike", "strength"][i % 3],
                "start_time": activity_date.isoformat(),
                "duration_minutes": 30 + (i * 5),
                "distance_km": 5.0 + (i * 0.5) if i % 3 != 2 else None,
                "avg_heart_rate": 140 + (i * 2),
                "max_heart_rate": 165 + (i * 2),
                "calories": 300 + (i * 30),
                "elevation_gain_m": 50 + (i * 10) if i % 3 == 1 else None,
                "raw_data": {},
            })

        return activities

    def get_daily_stats(self, target_date: date) -> dict:
        """Return mock daily stats."""
        return {
            "date": target_date,
            "steps": 8000 + (target_date.day * 100),
            "active_minutes": 30 + target_date.day,
            "calories": 2000 + (target_date.day * 50),
            "resting_heart_rate": 58 + (target_date.day % 5),
            "stress_score": 30 + (target_date.day % 20),
        }

    def get_sleep_data(self, target_date: date) -> dict:
        """Return mock sleep data."""
        return {
            "date": target_date,
            "sleep_hours": 7.0 + (target_date.day % 3) * 0.5,
            "deep_sleep_hours": 1.5,
            "light_sleep_hours": 4.0,
            "rem_sleep_hours": 1.5,
            "awake_hours": 0.5,
            "sleep_score": 75 + (target_date.day % 10),
        }

    def get_hrv_data(self, target_date: date) -> float:
        """Return mock HRV data."""
        return 45.0 + (target_date.day % 15)

    def sync_activities(self, db: Session, user_id: int, days: int = 30) -> list:
        """Sync mock activities to database."""
        from database import FitnessData

        activities = self.get_recent_activities(days)
        synced = []

        for activity in activities:
            activity_date = datetime.fromisoformat(activity["start_time"]).date()

            entry = FitnessData(
                user_id=user_id,
                date=activity_date,
                activity_type=activity.get("activity_type"),
                duration_minutes=activity.get("duration_minutes"),
                distance_km=activity.get("distance_km"),
                avg_heart_rate=activity.get("avg_heart_rate"),
                max_heart_rate=activity.get("max_heart_rate"),
                calories=activity.get("calories"),
                elevation_gain_m=activity.get("elevation_gain_m"),
                synced_from="garmin",
                raw_data=json.dumps(activity.get("raw_data", {})),
            )
            db.add(entry)
            synced.append(entry)

        db.commit()
        return synced

    def sync_daily_stats(self, db: Session, user_id: int, days: int = 30) -> list:
        """Sync mock daily stats to database."""
        from database import FitnessData

        synced = []
        today = date.today()

        for i in range(days):
            target_date = today - timedelta(days=i)
            daily = self.get_daily_stats(target_date)
            sleep = self.get_sleep_data(target_date)
            hrv = self.get_hrv_data(target_date)

            entry = FitnessData(
                user_id=user_id,
                date=target_date,
                activity_type="daily_stats",
                steps=daily.get("steps"),
                active_minutes=daily.get("active_minutes"),
                resting_heart_rate=daily.get("resting_heart_rate"),
                stress_score=daily.get("stress_score"),
                sleep_hours=sleep.get("sleep_hours"),
                hrv=hrv,
                synced_from="garmin",
            )
            db.add(entry)
            synced.append(entry)

        db.commit()
        return synced
