# 🏆 Sports Club Management System

A comprehensive web-based database management system for sports clubs, built with Flask and MySQL. This application demonstrates advanced database concepts including triggers, stored procedures, functions, and complex queries.

## ✨ Features

### 📊 Database Operations
- **CRUD Operations**: Complete Create, Read, Update, Delete functionality for players, teams, and tournaments
- **Database Triggers**: Automatic audit logging for player operations (INSERT, UPDATE, DELETE)
- **Stored Procedures**: 
  - Get Team Roster
  - Get Player Statistics
  - Transfer Player between teams
  - Get Tournament Matches
  - Team Player Counts
- **Database Functions**:
  - Count Players in Team
  - Calculate Player Age
  - Get Team of Mentor
- **Complex Queries**:
  - Nested Queries
  - Aggregate Queries
  - Join Queries (INNER, LEFT)

### 🎨 User Interface
- Modern, responsive design with gradient themes
- Sidebar navigation
- Real-time data visualization
- Interactive dashboards
- Separate pages for Triggers, Functions, Procedures, and Complex Queries

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- MySQL Server 8.0 or higher
- Git (optional)

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd SportsClubApp
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   
   Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your database credentials:
   ```env
   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_password_here
   DB_NAME=sportsclubdb_new
   ```

4. **Set up the database**
   - Create a MySQL database named `sportsclubdb_new`
   - Import your database schema and data
   - Ensure all tables, triggers, procedures, and functions are created

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   
   Open your browser and navigate to:
   ```
   http://127.0.0.1:5000
   ```

## 📁 Project Structure

```
SportsClubApp/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (not in git)
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── static/
│   └── style.css              # Application styles
└── templates/
    ├── base.html              # Base template
    ├── index.html             # Dashboard
    ├── players.html           # Player management
    ├── teams.html             # Team management
    ├── tournaments.html       # Tournament management
    ├── trigger_logs.html      # Trigger demonstration
    ├── functions.html         # Database functions
    ├── procedures_demo.html   # Stored procedures
    └── complex_queries.html   # Complex SQL queries
```

## 🔐 Security

- **Password Protection**: Database credentials are stored in `.env` file
- **Git Safety**: `.env` is excluded from version control via `.gitignore`
- **Template Provided**: `.env.example` helps others set up without exposing secrets

## 🛠️ Technologies Used

- **Backend**: Flask 3.0.0
- **Database**: MySQL 8.0
- **Frontend**: HTML5, CSS3, JavaScript
- **Environment Management**: python-dotenv
- **Database Connector**: mysql-connector-python

## 📝 Database Schema

The application manages the following entities:
- Players
- Teams
- Coaches
- Tournaments
- Matches
- Sponsors
- Venues
- Contacts

## 🎯 Key Features Demonstrated

### Triggers
- `log_player_addition`: Logs when a new player is added
- `log_player_update`: Logs when player data is modified
- `log_player_deletion`: Logs when a player is removed

### Stored Procedures
- `GetTeamRoster(team_id)`: Retrieves all players in a team
- `GetPlayerStatistics(player_id)`: Gets detailed player stats
- `TransferPlayer(player_id, new_team_id)`: Transfers player to new team
- `GetTournamentMatches(tournament_id)`: Lists all matches in a tournament
- `get_team_player_counts()`: Counts players per team

### Functions
- `CountPlayersInTeam(team_id)`: Returns player count
- `CalculatePlayerAge(player_id)`: Calculates player age
- `GetTeamOfMentor(mentor_id)`: Gets mentor's team name

## 🤝 Contributing

This is an educational project. Feel free to fork and modify for your own learning purposes.

## 📧 Contact

For questions or support, please contact the project maintainer.

## ⚠️ Important Notes

1. **Never commit `.env`**: Your database password should remain private
2. **Use `.env.example`**: Share this template instead of your actual credentials
3. **Development Server**: This uses Flask's development server - not for production use
4. **Database Backup**: Always backup your database before testing destructive operations

## 🎓 Educational Purpose

This project was created to demonstrate:
- Database design and normalization
- CRUD operations
- Database triggers and their practical applications
- Stored procedures for complex operations
- Database functions for reusable calculations
- Complex SQL queries (nested, aggregate, joins)
- Secure credential management
- Web application development with Flask
