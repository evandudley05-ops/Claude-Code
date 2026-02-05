"""
Apple Calendar integration module.
Uses CalDAV protocol to sync workouts with Apple Calendar.
"""

import logging
from datetime import datetime, date, timedelta
from typing import Optional
import uuid

logger = logging.getLogger(__name__)


class CalendarSync:
    """Handles synchronization with Apple Calendar via CalDAV."""

    def __init__(self, calendar_url: str, username: str, password: str):
        """
        Initialize connection to Apple Calendar.

        Args:
            calendar_url: CalDAV URL (typically https://caldav.icloud.com/)
            username: Apple ID email
            password: App-specific password
        """
        self.calendar_url = calendar_url
        self.username = username
        self.password = password
        self._client = None
        self._calendar = None
        self._connected = False

    def _connect(self):
        """Establish connection to CalDAV server."""
        if self._connected:
            return

        try:
            import caldav

            self._client = caldav.DAVClient(
                url=self.calendar_url,
                username=self.username,
                password=self.password
            )

            principal = self._client.principal()
            calendars = principal.calendars()

            if not calendars:
                raise CalendarError("No calendars found")

            # Use the first calendar (typically the main one)
            # You could make this configurable
            self._calendar = calendars[0]
            self._connected = True

            logger.info(f"Connected to calendar: {self._calendar.name}")

        except Exception as e:
            logger.error(f"Failed to connect to calendar: {e}")
            raise CalendarConnectionError(f"Failed to connect: {e}")

    def create_workout_event(self, workout) -> Optional[str]:
        """
        Create a calendar event for a workout.

        Args:
            workout: Workout object or dict with workout details

        Returns:
            Calendar event ID if successful, None otherwise
        """
        self._connect()

        try:
            # Handle both Workout objects and dicts
            if hasattr(workout, "scheduled_date"):
                scheduled_date = workout.scheduled_date
                workout_type = workout.workout_type
                description = workout.workout_description
                duration = workout.duration_minutes
                instructions = workout.specific_instructions or ""
                intensity = workout.intensity
            else:
                scheduled_date = workout.get("scheduled_date")
                if isinstance(scheduled_date, str):
                    scheduled_date = date.fromisoformat(scheduled_date)
                workout_type = workout.get("workout_type", "Workout")
                description = workout.get("workout_description", "")
                duration = workout.get("duration_minutes", 60)
                instructions = workout.get("specific_instructions", "")
                intensity = workout.get("intensity", "moderate")

            # Create event times (default to morning workout time)
            start_datetime = datetime.combine(scheduled_date, datetime.min.time().replace(hour=7))
            end_datetime = start_datetime + timedelta(minutes=duration)

            # Format title with emoji based on workout type
            emoji = self._get_workout_emoji(workout_type)
            title = f"{emoji} {workout_type.title()}: {description}"

            # Format description
            event_description = f"""
Intensity: {intensity.title()}
Duration: {duration} minutes

{instructions}

---
Created by AI Fitness Coach
            """.strip()

            # Create the event
            event = self._calendar.save_event(
                dtstart=start_datetime,
                dtend=end_datetime,
                summary=title,
                description=event_description
            )

            event_id = str(event.id) if hasattr(event, 'id') else str(uuid.uuid4())
            logger.info(f"Created calendar event: {title}")

            return event_id

        except Exception as e:
            logger.error(f"Failed to create calendar event: {e}")
            return None

    def _get_workout_emoji(self, workout_type: str) -> str:
        """Get an appropriate emoji for workout type."""
        emojis = {
            "run": "🏃",
            "bike": "🚴",
            "swim": "🏊",
            "strength": "💪",
            "yoga": "🧘",
            "rest": "😴",
            "recovery": "🧘",
            "cross_training": "🎯",
            "hike": "🥾",
            "walk": "🚶",
        }
        return emojis.get(workout_type.lower(), "🏋️")

    def update_workout_event(self, event_id: str, workout) -> bool:
        """
        Update an existing calendar event.

        Args:
            event_id: Calendar event ID
            workout: Updated workout data

        Returns:
            True if successful, False otherwise
        """
        self._connect()

        try:
            # Find the event
            events = self._calendar.events()
            target_event = None

            for event in events:
                if str(event.id) == event_id or (hasattr(event, 'url') and event_id in str(event.url)):
                    target_event = event
                    break

            if not target_event:
                logger.warning(f"Event not found: {event_id}")
                return False

            # Handle both Workout objects and dicts
            if hasattr(workout, "scheduled_date"):
                scheduled_date = workout.scheduled_date
                workout_type = workout.workout_type
                description = workout.workout_description
                duration = workout.duration_minutes
                instructions = workout.specific_instructions or ""
                intensity = workout.intensity
            else:
                scheduled_date = workout.get("scheduled_date")
                if isinstance(scheduled_date, str):
                    scheduled_date = date.fromisoformat(scheduled_date)
                workout_type = workout.get("workout_type", "Workout")
                description = workout.get("workout_description", "")
                duration = workout.get("duration_minutes", 60)
                instructions = workout.get("specific_instructions", "")
                intensity = workout.get("intensity", "moderate")

            # Update event
            start_datetime = datetime.combine(scheduled_date, datetime.min.time().replace(hour=7))
            end_datetime = start_datetime + timedelta(minutes=duration)

            emoji = self._get_workout_emoji(workout_type)
            title = f"{emoji} {workout_type.title()}: {description}"

            event_description = f"""
Intensity: {intensity.title()}
Duration: {duration} minutes

{instructions}

---
Updated by AI Fitness Coach
            """.strip()

            # Modify the event using icalendar
            ical = target_event.icalendar_component
            ical['summary'] = title
            ical['description'] = event_description
            ical['dtstart'] = start_datetime
            ical['dtend'] = end_datetime

            target_event.save()

            logger.info(f"Updated calendar event: {title}")
            return True

        except Exception as e:
            logger.error(f"Failed to update calendar event: {e}")
            return False

    def delete_workout_event(self, event_id: str) -> bool:
        """
        Delete a calendar event.

        Args:
            event_id: Calendar event ID

        Returns:
            True if successful, False otherwise
        """
        self._connect()

        try:
            events = self._calendar.events()

            for event in events:
                if str(event.id) == event_id or (hasattr(event, 'url') and event_id in str(event.url)):
                    event.delete()
                    logger.info(f"Deleted calendar event: {event_id}")
                    return True

            logger.warning(f"Event not found for deletion: {event_id}")
            return False

        except Exception as e:
            logger.error(f"Failed to delete calendar event: {e}")
            return False

    def get_calendar_events(self, start_date: date, end_date: date) -> list[dict]:
        """
        Fetch calendar events within a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range

        Returns:
            List of event dictionaries
        """
        self._connect()

        try:
            start_datetime = datetime.combine(start_date, datetime.min.time())
            end_datetime = datetime.combine(end_date, datetime.max.time())

            events = self._calendar.date_search(
                start=start_datetime,
                end=end_datetime,
                expand=True
            )

            result = []
            for event in events:
                try:
                    ical = event.icalendar_component
                    vevent = ical.walk('VEVENT')[0] if ical.walk('VEVENT') else ical

                    dtstart = vevent.get('dtstart')
                    dtend = vevent.get('dtend')

                    event_data = {
                        "id": str(event.id) if hasattr(event, 'id') else None,
                        "title": str(vevent.get('summary', '')),
                        "description": str(vevent.get('description', '')),
                        "start": dtstart.dt.isoformat() if dtstart else None,
                        "end": dtend.dt.isoformat() if dtend else None,
                        "all_day": not isinstance(dtstart.dt, datetime) if dtstart else False,
                    }
                    result.append(event_data)
                except Exception as e:
                    logger.warning(f"Failed to parse event: {e}")
                    continue

            logger.info(f"Found {len(result)} events between {start_date} and {end_date}")
            return result

        except Exception as e:
            logger.error(f"Failed to fetch calendar events: {e}")
            return []

    def find_free_slots(self, target_date: date, duration_minutes: int = 60) -> list[dict]:
        """
        Find available time slots on a given date.

        Args:
            target_date: Date to check
            duration_minutes: Required duration for workout

        Returns:
            List of available time slots
        """
        events = self.get_calendar_events(target_date, target_date)

        # Define potential workout times (morning, lunch, evening)
        potential_slots = [
            {"start_hour": 6, "end_hour": 8, "name": "Early Morning"},
            {"start_hour": 12, "end_hour": 13, "name": "Lunch"},
            {"start_hour": 17, "end_hour": 19, "name": "Evening"},
        ]

        available_slots = []

        for slot in potential_slots:
            slot_start = datetime.combine(target_date, datetime.min.time().replace(hour=slot["start_hour"]))
            slot_end = datetime.combine(target_date, datetime.min.time().replace(hour=slot["end_hour"]))

            # Check if any events conflict with this slot
            is_available = True
            for event in events:
                if event.get("start") and event.get("end"):
                    event_start = datetime.fromisoformat(event["start"].replace("Z", "+00:00"))
                    event_end = datetime.fromisoformat(event["end"].replace("Z", "+00:00"))

                    # Normalize to same timezone for comparison
                    event_start = event_start.replace(tzinfo=None)
                    event_end = event_end.replace(tzinfo=None)

                    # Check for overlap
                    if not (event_end <= slot_start or event_start >= slot_end):
                        is_available = False
                        break

            if is_available:
                available_slots.append({
                    "name": slot["name"],
                    "start": slot_start.isoformat(),
                    "end": slot_end.isoformat(),
                    "duration_available": (slot_end - slot_start).seconds // 60,
                })

        return available_slots


class CalendarConnectionError(Exception):
    """Raised when calendar connection fails."""
    pass


class CalendarError(Exception):
    """General calendar error."""
    pass


# Mock implementation for development without calendar credentials
class MockCalendarSync:
    """Mock calendar sync for development and testing."""

    def __init__(self, calendar_url: str = None, username: str = None, password: str = None):
        self.calendar_url = calendar_url
        self.username = username
        self.password = password
        self._events = {}

    def create_workout_event(self, workout) -> str:
        """Create a mock calendar event."""
        event_id = str(uuid.uuid4())

        if hasattr(workout, "scheduled_date"):
            scheduled_date = workout.scheduled_date
            workout_type = workout.workout_type
            description = workout.workout_description
        else:
            scheduled_date = workout.get("scheduled_date")
            workout_type = workout.get("workout_type", "Workout")
            description = workout.get("workout_description", "")

        self._events[event_id] = {
            "id": event_id,
            "title": f"🏃 {workout_type}: {description}",
            "date": str(scheduled_date),
        }

        logger.info(f"Created mock calendar event: {event_id}")
        return event_id

    def update_workout_event(self, event_id: str, workout) -> bool:
        """Update a mock calendar event."""
        if event_id in self._events:
            if hasattr(workout, "workout_description"):
                self._events[event_id]["title"] = workout.workout_description
            else:
                self._events[event_id]["title"] = workout.get("workout_description", "")
            return True
        return False

    def delete_workout_event(self, event_id: str) -> bool:
        """Delete a mock calendar event."""
        if event_id in self._events:
            del self._events[event_id]
            return True
        return False

    def get_calendar_events(self, start_date: date, end_date: date) -> list[dict]:
        """Return mock calendar events."""
        # Return some mock events to simulate a busy schedule
        mock_events = []
        current = start_date

        while current <= end_date:
            # Add some random events
            if current.weekday() < 5:  # Weekdays
                mock_events.append({
                    "id": f"work_{current}",
                    "title": "Work",
                    "description": "Regular work hours",
                    "start": datetime.combine(current, datetime.min.time().replace(hour=9)).isoformat(),
                    "end": datetime.combine(current, datetime.min.time().replace(hour=17)).isoformat(),
                    "all_day": False,
                })

            if current.weekday() == 2:  # Wednesday
                mock_events.append({
                    "id": f"meeting_{current}",
                    "title": "Team Meeting",
                    "description": "Weekly team sync",
                    "start": datetime.combine(current, datetime.min.time().replace(hour=14)).isoformat(),
                    "end": datetime.combine(current, datetime.min.time().replace(hour=15)).isoformat(),
                    "all_day": False,
                })

            current += timedelta(days=1)

        return mock_events

    def find_free_slots(self, target_date: date, duration_minutes: int = 60) -> list[dict]:
        """Return mock free slots."""
        return [
            {
                "name": "Early Morning",
                "start": datetime.combine(target_date, datetime.min.time().replace(hour=6)).isoformat(),
                "end": datetime.combine(target_date, datetime.min.time().replace(hour=8)).isoformat(),
                "duration_available": 120,
            },
            {
                "name": "Evening",
                "start": datetime.combine(target_date, datetime.min.time().replace(hour=18)).isoformat(),
                "end": datetime.combine(target_date, datetime.min.time().replace(hour=20)).isoformat(),
                "duration_available": 120,
            },
        ]
