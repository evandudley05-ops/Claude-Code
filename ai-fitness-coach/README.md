# AI Fitness Coach

An AI-powered training application that creates personalized workout plans based on your Garmin data, calendar, and goals.

## Features

- AI-powered training plan generation using Claude
- Automatic sync with Garmin Connect
- Calendar integration for scheduling
- Progress tracking and analytics
- Adaptive plan adjustments based on performance
- Chat with your AI coach anytime

## Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- Anthropic API Key
- Garmin Connect account
- Apple ID with Calendar access

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd ai-fitness-coach
   ```

2. Set up backend:
   ```bash
   cd backend
   pip install -r requirements.txt
   cp ../.env.example ../.env
   # Edit .env with your credentials
   ```

3. Set up frontend:
   ```bash
   cd frontend
   npm install
   ```

4. Run the application:
   ```bash
   # Terminal 1 - Backend
   cd backend
   python main.py

   # Terminal 2 - Frontend
   cd frontend
   npm run dev
   ```

5. Open the app (Electron will launch automatically)

## First Run

1. Complete the onboarding flow
2. Grant permissions for Garmin sync
3. Connect your Apple Calendar
4. Set your first goal
5. Let the AI generate your first training plan!

## Apple Calendar Setup

For Apple Calendar integration, users will need to:
1. Go to [appleid.apple.com](https://appleid.apple.com)
2. Sign in and go to Security > App-Specific Passwords
3. Generate an app-specific password
4. Use their iCloud Calendar CalDAV URL: `https://caldav.icloud.com/`

## Garmin Authentication

The application uses the `garth` library for Garmin Connect integration. On first sync, you may need to handle 2FA prompts.

## Evidence-Based Training

All training plans follow research-backed principles from:
- NIH Exercise Guidelines
- Sports science literature (Seiler's polarized training research)
- Proven coaching methodologies

### Training Principles Applied

1. **Progressive Overload** - Gradual increase in training stress
2. **Periodization** - Structured phases (base, build, peak, recovery)
3. **80/20 Rule** - 80% easy, 20% hard intensity distribution
4. **Specificity** - Training specific to your goals
5. **Individual Adaptation** - Plans adjust based on your recovery data
6. **Injury Prevention** - Volume increases limited to 10% per week

## Privacy

All data is stored locally on your machine. Your fitness data never leaves your computer except when:
- Syncing with Garmin/Calendar
- Calling the Claude API (necessary for AI coaching)

## Project Structure

```
ai-fitness-coach/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── database.py             # SQLite database models
│   ├── garmin_sync.py          # Garmin Connect integration
│   ├── calendar_sync.py        # Apple Calendar integration
│   ├── ai_coach.py             # Claude API integration
│   ├── training_logic.py       # Evidence-based training principles
│   ├── requirements.txt
│   └── config.py
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Onboarding.jsx
│   │   │   ├── TrainingPlan.jsx
│   │   │   ├── ProgressView.jsx
│   │   │   └── Settings.jsx
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── api.js
│   ├── package.json
│   └── electron.js
├── research/
│   └── training_guidelines.md
├── README.md
├── .env.example
└── .gitignore
```

## API Endpoints

### User Management
- `POST /api/users` - Create user
- `GET /api/users/{user_id}` - Get user profile
- `PUT /api/users/{user_id}` - Update user profile

### Goals
- `POST /api/goals` - Create new goal
- `GET /api/goals/{user_id}` - Get all goals for user
- `PUT /api/goals/{goal_id}` - Update goal

### Fitness Data
- `POST /api/fitness/sync/garmin` - Trigger Garmin sync
- `GET /api/fitness/{user_id}` - Get fitness data
- `POST /api/fitness/manual` - Manually add workout data

### Training Plans
- `POST /api/plans/generate` - Generate new AI training plan
- `GET /api/plans/{plan_id}` - Get specific plan details
- `GET /api/plans/active/{user_id}` - Get active plan
- `PUT /api/plans/{plan_id}/adjust` - Request AI adjustment

### Workouts
- `GET /api/workouts/{user_id}/upcoming` - Get upcoming workouts
- `PUT /api/workouts/{workout_id}/complete` - Mark workout complete
- `POST /api/workouts/{workout_id}/feedback` - Add feedback

### Calendar
- `POST /api/calendar/sync` - Sync workouts to Apple Calendar
- `GET /api/calendar/conflicts` - Check for scheduling conflicts

### AI Coach
- `POST /api/coach/chat` - Ask the AI coach a question
- `POST /api/coach/analyze` - Get analysis of recent training

## Future Enhancements (Post-v1)

- Export training plans to PDF
- Share plans with coaches
- Integration with Strava/TrainingPeaks
- Nutrition tracking and advice
- Race day strategy planning
- Social features (training partners)
- Mobile app (iOS/Android)
- Integration with other wearables (Apple Watch, Whoop)

## License

MIT License
