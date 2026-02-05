"""
AI Coach module using Anthropic Claude API.
Handles training plan generation, adjustments, analysis, and Q&A.
"""

import json
import logging
from datetime import date, timedelta
from typing import Optional

import anthropic
from sqlalchemy.orm import Session

from config import config
from training_logic import TrainingPrinciples

logger = logging.getLogger(__name__)


class AICoach:
    """AI-powered fitness coaching using Claude."""

    def __init__(self, api_key: str = None):
        """
        Initialize the AI Coach.

        Args:
            api_key: Anthropic API key (uses config if not provided)
        """
        self.api_key = api_key or config.ANTHROPIC_API_KEY
        self.model = config.CLAUDE_MODEL

        if self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("No Anthropic API key provided - AI features will be mocked")

    def _get_system_prompt(self, context_type: str = "general") -> str:
        """Get the appropriate system prompt based on context."""

        base_prompt = """You are an expert endurance coach and exercise physiologist with deep knowledge of evidence-based training principles from NIH research, sports science literature, and proven coaching methodologies.

Your expertise includes:
- Endurance training (running, cycling, swimming, triathlon)
- Strength and conditioning
- Recovery and injury prevention
- Periodization and training planning
- Heart rate and power-based training
- Nutrition for athletes (general guidance only)

TRAINING PRINCIPLES YOU FOLLOW:

1. Progressive Overload
   - Gradually increase training stress over time
   - Never increase weekly volume by more than 10%
   - Allow for adaptation before adding more stress

2. Periodization
   - Base Phase (4-8 weeks): Build aerobic foundation with high volume, low intensity
   - Build Phase (4-6 weeks): Add threshold work and tempo efforts
   - Peak Phase (2-4 weeks): Race-specific intensity and reduced volume
   - Recovery Phase (1-2 weeks): Reduce volume by 50-70%

3. Polarized Training (80/20 Rule)
   - 80% of training should be Zone 1-2 (easy, conversational)
   - 20% of training should be Zone 4-5 (hard, threshold to VO2max)
   - Minimize time in Zone 3 ("gray zone")

4. Heart Rate Zones (% of Max HR)
   - Zone 1 (Recovery): 50-60% - Very easy
   - Zone 2 (Aerobic): 60-70% - Easy, conversational
   - Zone 3 (Tempo): 70-80% - Moderate, somewhat hard
   - Zone 4 (Threshold): 80-90% - Hard
   - Zone 5 (VO2 Max): 90-100% - Very hard

5. Recovery Indicators
   - Elevated resting HR (5+ bpm): Reduce intensity
   - Decreased HRV (20+ ms drop): Add rest day
   - Poor sleep (<7 hours for 3+ nights): Prioritize recovery
   - High stress scores: Reduce training load

6. Injury Prevention
   - Progressive volume increases only
   - Include strength training 2x per week
   - Adequate warm-up and cool-down
   - Listen to body signals

SAFETY GUIDELINES:
- Never recommend training through pain
- Always suggest consulting a doctor for medical concerns
- Be conservative with beginners
- Prioritize injury prevention over performance gains
- Account for life stress in training recommendations"""

        context_prompts = {
            "plan_generation": base_prompt + """

PLAN GENERATION SPECIFIC INSTRUCTIONS:
When creating training plans, you must:
1. Consider the user's current fitness level, goals, and time constraints
2. Build in progressive overload with appropriate recovery
3. Include a mix of workout types appropriate for their goals
4. Schedule rest/recovery days strategically (typically 1-2 per week)
5. Account for calendar conflicts when scheduling
6. Explain your reasoning for the plan structure

OUTPUT FORMAT:
Return your plan as valid JSON with this structure:
{
    "plan_name": "Descriptive plan name",
    "rationale": "Explanation of why this plan is designed this way",
    "phase": "base|build|peak|recovery",
    "weekly_volume_hours": 5.5,
    "workouts": [
        {
            "date": "YYYY-MM-DD",
            "type": "run|bike|swim|strength|rest|cross_training",
            "description": "Brief workout description",
            "duration_minutes": 45,
            "intensity": "easy|moderate|hard|recovery",
            "instructions": "Detailed workout instructions",
            "heart_rate_zone": "zone1|zone2|zone3|zone4|zone5"
        }
    ]
}""",

            "plan_adjustment": base_prompt + """

PLAN ADJUSTMENT SPECIFIC INSTRUCTIONS:
When adjusting existing plans, you must:
1. Analyze recent performance data to understand what's working
2. Consider the reason for adjustment (fatigue, injury, schedule change, etc.)
3. Maintain the overall plan structure while making necessary changes
4. Preserve completed workouts and only modify future ones
5. Explain what changes you're making and why

OUTPUT FORMAT:
Return your adjusted plan as valid JSON with this structure:
{
    "rationale": "Explanation of adjustments made",
    "changes_summary": "Brief summary of what changed",
    "workouts": [
        {
            "date": "YYYY-MM-DD",
            "type": "run|bike|swim|strength|rest|cross_training",
            "description": "Brief workout description",
            "duration_minutes": 45,
            "intensity": "easy|moderate|hard|recovery",
            "instructions": "Detailed workout instructions",
            "heart_rate_zone": "zone1|zone2|zone3|zone4|zone5"
        }
    ]
}""",

            "analysis": base_prompt + """

TRAINING ANALYSIS SPECIFIC INSTRUCTIONS:
When analyzing training data, you must:
1. Look at trends in volume, intensity, and recovery metrics
2. Compare planned vs actual workouts (compliance)
3. Identify signs of overtraining or undertraining
4. Note positive trends and areas of improvement
5. Provide actionable recommendations

Your analysis should be constructive and motivating while being honest about areas that need work.""",

            "question": base_prompt + """

Q&A SPECIFIC INSTRUCTIONS:
When answering questions:
1. Be concise but thorough
2. Back up advice with evidence-based principles
3. Personalize answers based on the user's context
4. If you don't know something, say so
5. Recommend professional consultation for medical questions

Keep responses focused and practical. Athletes want actionable advice.""",
        }

        return context_prompts.get(context_type, base_prompt)

    def generate_training_plan(
        self,
        user_profile: dict,
        goal: dict,
        fitness_data: list,
        calendar_conflicts: list,
        duration_weeks: int = 4,
        db: Session = None,
        user_id: int = None,
    ) -> dict:
        """
        Generate a personalized training plan.

        Args:
            user_profile: User's profile information
            goal: User's training goal
            fitness_data: Recent fitness/activity data
            calendar_conflicts: Calendar events to work around
            duration_weeks: Plan duration in weeks
            db: Database session for logging
            user_id: User ID for logging

        Returns:
            Generated training plan as dictionary
        """
        if not self.client:
            return self._mock_generate_plan(duration_weeks, goal)

        # Build the prompt
        start_date = date.today()
        end_date = start_date + timedelta(weeks=duration_weeks)

        user_message = f"""Create a {duration_weeks}-week training plan for this athlete:

USER PROFILE:
{json.dumps(user_profile, indent=2)}

GOAL:
{json.dumps(goal, indent=2)}

RECENT FITNESS DATA (last 30 days):
{json.dumps(fitness_data[-10:] if fitness_data else [], indent=2)}

CALENDAR CONFLICTS (busy times to avoid):
{json.dumps(calendar_conflicts[:10] if calendar_conflicts else [], indent=2)}

PLAN DATES:
- Start: {start_date.isoformat()}
- End: {end_date.isoformat()}

Please create a training plan that:
1. Progresses appropriately for their fitness level ({goal.get('current_fitness_level', 'intermediate')})
2. Fits within their available time ({goal.get('available_hours_per_week', 5)} hours/week)
3. Uses their preferred activities: {goal.get('preferred_activities', ['running'])}
4. Works around their calendar constraints
5. Respects any injuries/limitations: {goal.get('injuries_limitations', 'None noted')}

Return the plan as valid JSON."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                system=self._get_system_prompt("plan_generation"),
                messages=[{"role": "user", "content": user_message}]
            )

            response_text = response.content[0].text

            # Log the interaction
            if db and user_id:
                self._log_interaction(
                    db=db,
                    user_id=user_id,
                    interaction_type="plan_generation",
                    prompt=user_message,
                    response=response_text,
                    context={"user_profile": user_profile, "goal": goal},
                    tokens=response.usage.input_tokens + response.usage.output_tokens,
                )

            # Parse the JSON response
            plan = self._parse_json_response(response_text)
            return plan

        except Exception as e:
            logger.error(f"Failed to generate training plan: {e}")
            raise AICoachError(f"Failed to generate plan: {e}")

    def adjust_plan(
        self,
        current_plan: dict,
        recent_performance: list,
        reason: str,
        specific_request: str = None,
        db: Session = None,
        user_id: int = None,
    ) -> dict:
        """
        Adjust an existing training plan based on performance/feedback.

        Args:
            current_plan: The current training plan
            recent_performance: Recent workout performance data
            reason: Reason for adjustment
            specific_request: Any specific changes requested
            db: Database session for logging
            user_id: User ID for logging

        Returns:
            Adjusted training plan as dictionary
        """
        if not self.client:
            return self._mock_adjust_plan(current_plan, reason)

        user_message = f"""Please adjust this training plan:

CURRENT PLAN:
{json.dumps(current_plan, indent=2)}

RECENT PERFORMANCE DATA:
{json.dumps(recent_performance, indent=2)}

REASON FOR ADJUSTMENT:
{reason}

SPECIFIC REQUEST:
{specific_request or 'No specific request - please adjust based on the data'}

Please provide an adjusted plan that addresses the concerns while maintaining overall training continuity. Only include workouts from today ({date.today().isoformat()}) forward.

Return the adjusted plan as valid JSON."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                system=self._get_system_prompt("plan_adjustment"),
                messages=[{"role": "user", "content": user_message}]
            )

            response_text = response.content[0].text

            if db and user_id:
                self._log_interaction(
                    db=db,
                    user_id=user_id,
                    interaction_type="plan_adjustment",
                    prompt=user_message,
                    response=response_text,
                    context={"reason": reason, "specific_request": specific_request},
                    tokens=response.usage.input_tokens + response.usage.output_tokens,
                )

            return self._parse_json_response(response_text)

        except Exception as e:
            logger.error(f"Failed to adjust plan: {e}")
            raise AICoachError(f"Failed to adjust plan: {e}")

    def analyze_training(
        self,
        fitness_data: list,
        workouts: list,
        plan: dict = None,
        db: Session = None,
        user_id: int = None,
    ) -> str:
        """
        Analyze recent training and provide feedback.

        Args:
            fitness_data: Recent fitness/health data
            workouts: Recent workout data
            plan: Current training plan (if any)
            db: Database session for logging
            user_id: User ID for logging

        Returns:
            Analysis text
        """
        if not self.client:
            return self._mock_analysis(fitness_data, workouts)

        user_message = f"""Please analyze this athlete's recent training:

FITNESS DATA (health metrics):
{json.dumps(fitness_data, indent=2)}

WORKOUT DATA (planned vs actual):
{json.dumps(workouts, indent=2)}

CURRENT PLAN:
{json.dumps(plan, indent=2) if plan else 'No active plan'}

Please provide:
1. Summary of training volume and intensity distribution
2. Recovery status assessment (based on sleep, HR, HRV if available)
3. Plan compliance analysis (planned vs completed)
4. Key observations and trends
5. Specific recommendations for the coming week

Keep your analysis concise but actionable."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=self._get_system_prompt("analysis"),
                messages=[{"role": "user", "content": user_message}]
            )

            response_text = response.content[0].text

            if db and user_id:
                self._log_interaction(
                    db=db,
                    user_id=user_id,
                    interaction_type="analysis",
                    prompt=user_message,
                    response=response_text,
                    context={"workout_count": len(workouts), "fitness_entries": len(fitness_data)},
                    tokens=response.usage.input_tokens + response.usage.output_tokens,
                )

            return response_text

        except Exception as e:
            logger.error(f"Failed to analyze training: {e}")
            raise AICoachError(f"Failed to analyze training: {e}")

    def answer_question(
        self,
        question: str,
        context: dict,
        db: Session = None,
        user_id: int = None,
    ) -> tuple[str, int]:
        """
        Answer a user's training-related question.

        Args:
            question: User's question
            context: Relevant context (user profile, recent data, etc.)
            db: Database session for logging
            user_id: User ID for logging

        Returns:
            Tuple of (answer text, interaction ID)
        """
        if not self.client:
            return self._mock_answer(question), 0

        user_message = f"""The athlete asks: "{question}"

CONTEXT:
{json.dumps(context, indent=2)}

Please provide a helpful, personalized answer based on their context and evidence-based training principles. Keep your response focused and practical."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                system=self._get_system_prompt("question"),
                messages=[{"role": "user", "content": user_message}]
            )

            response_text = response.content[0].text
            interaction_id = 0

            if db and user_id:
                interaction_id = self._log_interaction(
                    db=db,
                    user_id=user_id,
                    interaction_type="question",
                    prompt=question,
                    response=response_text,
                    context=context,
                    tokens=response.usage.input_tokens + response.usage.output_tokens,
                )

            return response_text, interaction_id

        except Exception as e:
            logger.error(f"Failed to answer question: {e}")
            raise AICoachError(f"Failed to answer question: {e}")

    def _parse_json_response(self, response_text: str) -> dict:
        """Extract and parse JSON from response text."""
        # Try to find JSON in the response
        try:
            # First, try direct parsing
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        import re
        json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find JSON object in the text
        try:
            start = response_text.index('{')
            end = response_text.rindex('}') + 1
            return json.loads(response_text[start:end])
        except (ValueError, json.JSONDecodeError):
            pass

        logger.error(f"Could not parse JSON from response: {response_text[:500]}")
        raise AICoachError("Failed to parse AI response as JSON")

    def _log_interaction(
        self,
        db: Session,
        user_id: int,
        interaction_type: str,
        prompt: str,
        response: str,
        context: dict,
        tokens: int,
    ) -> int:
        """Log an AI interaction to the database."""
        from database import AIInteraction

        interaction = AIInteraction(
            user_id=user_id,
            interaction_type=interaction_type,
            prompt=prompt,
            response=response,
            context_data=json.dumps(context),
            tokens_used=tokens,
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return interaction.id

    # Mock methods for development without API key
    def _mock_generate_plan(self, duration_weeks: int, goal: dict) -> dict:
        """Generate a mock training plan."""
        workouts = []
        start_date = date.today()

        workout_types = ["run", "bike", "strength", "rest", "run", "bike", "rest"]

        for week in range(duration_weeks):
            for day in range(7):
                current_date = start_date + timedelta(days=week * 7 + day)
                workout_type = workout_types[day]

                if workout_type == "rest":
                    workouts.append({
                        "date": current_date.isoformat(),
                        "type": "rest",
                        "description": "Rest and recovery day",
                        "duration_minutes": 0,
                        "intensity": "recovery",
                        "instructions": "Focus on sleep, nutrition, and light stretching if desired.",
                        "heart_rate_zone": None,
                    })
                elif workout_type == "strength":
                    workouts.append({
                        "date": current_date.isoformat(),
                        "type": "strength",
                        "description": "Full body strength training",
                        "duration_minutes": 45,
                        "intensity": "moderate",
                        "instructions": "Focus on compound movements: squats, deadlifts, lunges, push-ups, rows. 3 sets of 10-12 reps.",
                        "heart_rate_zone": "zone2",
                    })
                elif workout_type == "run":
                    intensity = "easy" if day == 0 else "moderate"
                    duration = 30 + (week * 5) + (10 if day == 4 else 0)
                    workouts.append({
                        "date": current_date.isoformat(),
                        "type": "run",
                        "description": f"{'Easy' if intensity == 'easy' else 'Moderate'} run",
                        "duration_minutes": duration,
                        "intensity": intensity,
                        "instructions": f"Run at {'conversational' if intensity == 'easy' else 'steady'} pace. Focus on good form.",
                        "heart_rate_zone": "zone2" if intensity == "easy" else "zone3",
                    })
                else:  # bike
                    workouts.append({
                        "date": current_date.isoformat(),
                        "type": "bike",
                        "description": "Easy cycling",
                        "duration_minutes": 45 + (week * 5),
                        "intensity": "easy",
                        "instructions": "Maintain steady cadence (85-95 rpm). Keep effort conversational.",
                        "heart_rate_zone": "zone2",
                    })

        return {
            "plan_name": f"Training Plan for {goal.get('goal_type', 'General Fitness')}",
            "rationale": "This plan follows a progressive structure with appropriate recovery days. Volume increases gradually each week while maintaining the 80/20 intensity distribution.",
            "phase": "base",
            "weekly_volume_hours": goal.get("available_hours_per_week", 5),
            "workouts": workouts,
        }

    def _mock_adjust_plan(self, current_plan: dict, reason: str) -> dict:
        """Generate a mock adjusted plan."""
        return {
            "rationale": f"Plan adjusted due to: {reason}. Reduced intensity for the next week to allow for recovery.",
            "changes_summary": "Reduced workout duration by 20% and added an extra rest day.",
            "workouts": current_plan.get("workouts", [])[:7],  # Just return first week
        }

    def _mock_analysis(self, fitness_data: list, workouts: list) -> str:
        """Generate a mock training analysis."""
        return """## Training Analysis

### Volume Summary
- Total workouts: {0}
- Estimated training hours: {1}

### Recovery Status
Based on the available data, your recovery appears adequate. Continue monitoring sleep quality and resting heart rate.

### Compliance
Good job staying consistent with your training! Keep up the momentum.

### Recommendations
1. Consider adding 10% more volume next week if feeling good
2. Ensure you're getting 7-8 hours of sleep
3. Stay hydrated and fuel properly around workouts

Keep up the great work!""".format(
            len(workouts),
            sum(w.get("duration_minutes", 0) for w in workouts) / 60
        )

    def _mock_answer(self, question: str) -> str:
        """Generate a mock answer to a question."""
        return f"""That's a great question! Based on evidence-based training principles:

For "{question[:50]}...", I'd recommend:

1. Start conservatively and build progressively
2. Listen to your body and respect recovery
3. Stay consistent - consistency beats intensity
4. Focus on the basics: sleep, nutrition, and gradual progression

If you have specific concerns about injuries or health conditions, please consult with a healthcare professional.

Is there anything more specific I can help you with?"""


class AICoachError(Exception):
    """Raised when AI coach operations fail."""
    pass
