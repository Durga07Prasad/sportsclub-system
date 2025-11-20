from flask import Flask, render_template, request, redirect, url_for, flash, render_template_string, jsonify
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, template_folder='templates')
app.secret_key = os.getenv('SECRET_KEY', 'supersecretkey')

# =====================================================
# 🗄️ DATABASE CONFIGURATION
# =====================================================
DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME', 'sportsclubdb_new')
}

# =====================================================
# 🔌 DATABASE CONNECTION FUNCTION
# =====================================================
def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print("❌ Database connection error:", e)
        return None

# =====================================================
# 🏠 ROUTE: HOME PAGE (Dashboard)
# =====================================================
@app.route('/')
def home():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('index.html', stats={}, team_stats=[])
    cursor = conn.cursor(dictionary=True)
    try:
        # Use safe queries with defaults in case tables are missing
        cursor.execute("SELECT COUNT(*) AS total_players FROM player")
        players = cursor.fetchone() or {'total_players': 0}

        cursor.execute("SELECT COUNT(*) AS total_teams FROM team")
        teams = cursor.fetchone() or {'total_teams': 0}

        cursor.execute("SELECT COUNT(*) AS total_tournaments FROM tournament")
        tournaments = cursor.fetchone() or {'total_tournaments': 0}

        cursor.execute("SELECT COUNT(*) AS total_sponsors FROM sponsor")
        sponsors = cursor.fetchone() or {'total_sponsors': 0}

        # Fetch player count per team
        cursor.execute("""
            SELECT 
                t.team_id,
                t.name AS team_name,
                t.sport_type,
                COUNT(p.player_id) AS player_count
            FROM team t
            LEFT JOIN player p ON p.team_id = t.team_id
            GROUP BY t.team_id, t.name, t.sport_type
            ORDER BY player_count DESC, t.name ASC
        """)
        team_stats = cursor.fetchall()

        stats = {
            'teams': teams.get('total_teams', 0),
            'players': players.get('total_players', 0),
            'tournaments': tournaments.get('total_tournaments', 0),
            'matches': 0
        }
    except Error as e:
        # If a query fails (missing table, permission issue), show a helpful message
        flash(f"❌ Error reading dashboard data: {str(e)}", "error")
        stats = {'teams': 0, 'players': 0, 'tournaments': 0, 'matches': 0}
        team_stats = []
    finally:
        cursor.close()
        conn.close()

    return render_template('index.html', stats=stats, team_stats=team_stats)

# =====================================================
# 🧍 ROUTE: DISPLAY ALL PLAYERS
# =====================================================
@app.route('/players')
def players():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('players.html', players=[])

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.player_id, p.name, p.dob, p.position,
               t.name AS team_name, c.phone, c.email
        FROM player p
        JOIN team t ON p.team_id = t.team_id
        JOIN contact c ON p.contact_id = c.contact_id
        ORDER BY t.name, p.name
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('players.html', players=data)

# =====================================================
# ➕ ROUTE: ADD NEW PLAYER
# =====================================================
@app.route('/add_player', methods=['GET', 'POST'])
def add_player():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('add_player.html', teams=[])

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT team_id, name FROM team")
    teams = cursor.fetchall()

    if request.method == 'POST':
        name = request.form['name']
        dob = request.form['dob']
        position = request.form['position']
        phone = request.form['phone']
        email = request.form['email']
        address = request.form['address']
        team_id = request.form['team_id']

        try:
            cursor.execute("INSERT INTO contact (phone, email, address) VALUES (%s, %s, %s)",
                           (phone, email, address))
            contact_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO player (name, dob, position, contact_id, team_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (name, dob, position, contact_id, team_id))
            conn.commit()
            flash("✅ Player added successfully!", "success")
            return redirect(url_for('players'))
        except Error as e:
            conn.rollback()
            flash(f"❌ Error adding player: {str(e)}", "error")
        finally:
            cursor.close()
            conn.close()

    return render_template('add_player.html', teams=teams)

# =====================================================
# ✏️ ROUTE: EDIT PLAYER (UPDATE)
# =====================================================
@app.route('/edit_player/<int:player_id>', methods=['GET', 'POST'])
def edit_player(player_id):
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('edit_player.html', player=None, teams=[])

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT team_id, name FROM team")
    teams = cursor.fetchall()

    cursor.execute("""
        SELECT p.player_id, p.name, p.dob, p.position, 
               c.phone, c.email, c.address, t.team_id
        FROM player p
        JOIN contact c ON p.contact_id = c.contact_id
        JOIN team t ON p.team_id = t.team_id
        WHERE p.player_id = %s
    """, (player_id,))
    player = cursor.fetchone()

    if request.method == 'POST':
        name = request.form['name']
        dob = request.form['dob']
        position = request.form['position']
        phone = request.form['phone']
        email = request.form['email']
        address = request.form['address']
        team_id = request.form['team_id']

        try:
            cursor.execute("""
                UPDATE contact 
                SET phone=%s, email=%s, address=%s
                WHERE contact_id = (SELECT contact_id FROM player WHERE player_id=%s)
            """, (phone, email, address, player_id))
            cursor.execute("""
                UPDATE player
                SET name=%s, dob=%s, position=%s, team_id=%s
                WHERE player_id=%s
            """, (name, dob, position, team_id, player_id))
            conn.commit()
            flash("✅ Player updated successfully!", "success")
            return redirect(url_for('players'))
        except Error as e:
            conn.rollback()
            flash(f"❌ Error updating player: {str(e)}", "error")

    cursor.close()
    conn.close()
    return render_template('edit_player.html', player=player, teams=teams)

# =====================================================
# 🗑️ ROUTE: DELETE PLAYER
# =====================================================
@app.route('/delete_player/<int:player_id>', methods=['POST'])
def delete_player(player_id):
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return redirect(url_for('players'))

    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM player WHERE player_id = %s", (player_id,))
        conn.commit()
        flash("🗑️ Player deleted successfully!", "success")
    except Error as e:
        conn.rollback()
        flash(f"❌ Error deleting player: {str(e)}", "error")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('players'))

# =====================================================
# 🏆 ROUTE: DISPLAY TEAMS
# =====================================================
@app.route('/teams')
def teams():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('teams.html', teams=[])

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT t.team_id, t.name, t.sport_type, t.formation_year, c.name AS coach_name
            FROM team t
            LEFT JOIN coach c ON t.coach_id = c.coach_id
            ORDER BY t.name
        """)
        data = cursor.fetchall()
    except Error as e:
        flash(f"❌ Error fetching teams: {str(e)}", "error")
        data = []
    finally:
        cursor.close()
        conn.close()

    return render_template('teams.html', teams=data)

# =====================================================
# 🏟️ ROUTE: DISPLAY TOURNAMENTS
# =====================================================
@app.route('/tournaments')
def tournaments():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('tournaments.html', tournaments=[])

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT tournament_id, name, type, start_date, end_date
            FROM tournament
            ORDER BY start_date
        """)
        data = cursor.fetchall()
    except Error as e:
        flash(f"❌ Error fetching tournaments: {str(e)}", "error")
        data = []
    finally:
        cursor.close()
        conn.close()

    return render_template('tournaments.html', tournaments=data)

# =====================================================
# 💰 ROUTE: SPONSORSHIP / REPORTS
# =====================================================
@app.route('/reports')
def reports():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('reports.html', reports=[])

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT 
                t.name AS tournament_name,
                COUNT(sp.sponsor_id) AS sponsor_count,
                IFNULL(SUM(sp.amount),0) AS total_sponsorship,
                ROUND(IFNULL(AVG(sp.amount),0), 2) AS avg_sponsorship
            FROM tournament t
            LEFT JOIN sponsorship sp ON t.tournament_id = sp.tournament_id
            GROUP BY t.name
            ORDER BY total_sponsorship DESC
        """)
        data = cursor.fetchall()
    except Error as e:
        flash(f"❌ Error fetching reports: {str(e)}", "error")
        data = []
    finally:
        cursor.close()
        conn.close()

    return render_template('reports.html', reports=data)


# =====================================================
# 📊 Placeholder: Team stats, Roster, Tournament matches
# These endpoints existed in the header links; add simple pages
# so `url_for('team_stats')` etc. resolve. Replace with real
# implementations when you want functional pages.
# =====================================================
@app.route('/team_stats')
def team_stats():
    return render_template_string("""
    {% extends 'base.html' %}
    {% block content %}
    <h2>Team Stats (placeholder)</h2>
    <p>Replace this with real statistics queries.</p>
    {% endblock %}
    """)


@app.route('/roster')
def roster():
    return render_template_string("""
    {% extends 'base.html' %}
    {% block content %}
    <h2>Team Roster (placeholder)</h2>
    <p>Replace this with roster queries.</p>
    {% endblock %}
    """)


@app.route('/tournament_matches')
def tournament_matches():
    return render_template_string("""
    {% extends 'base.html' %}
    {% block content %}
    <h2>Tournament Matches (placeholder)</h2>
    <p>Replace this with match schedule queries.</p>
    {% endblock %}
    """)


# =====================================================
# 🔎 Debug endpoint: return small sample of DB data
# Use this to confirm the app can actually read rows from your DB.
# =====================================================
@app.route('/debug_sample')
def debug_sample():
    conn = get_db_connection()
    if not conn:
        return {'ok': False, 'error': 'DB connection failed', 'db_env': DB_CONFIG.get('database')}

    cur = conn.cursor(dictionary=True)
    out = {'ok': True}
    try:
        # counts
        cur.execute('SELECT COUNT(*) AS cnt FROM player')
        out['player_count'] = cur.fetchone().get('cnt', 0)

        cur.execute('SELECT COUNT(*) AS cnt FROM team')
        out['team_count'] = cur.fetchone().get('cnt', 0)

        # sample rows
        cur.execute('SELECT player_id, name FROM player LIMIT 5')
        out['players_sample'] = cur.fetchall()

        cur.execute('SELECT team_id, name FROM team LIMIT 5')
        out['teams_sample'] = cur.fetchall()
    except Exception as e:
        out['error'] = str(e)
    finally:
        cur.close()
        conn.close()

    return out

# =====================================================
# ⚙️ ROUTE: FUNCTIONS PAGE (Lists DB Functions/Procedures)
# =====================================================
@app.route('/functions_page')
def functions_page():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('functions.html', routines=[], teams=[])

    cursor = conn.cursor(dictionary=True)
    routines = []
    teams = []
    
    try:
        # Get all database functions
        cursor.execute("""
            SELECT ROUTINE_NAME, ROUTINE_TYPE, CREATED, LAST_ALTERED
            FROM INFORMATION_SCHEMA.ROUTINES
            WHERE ROUTINE_SCHEMA = %s
            ORDER BY ROUTINE_TYPE, ROUTINE_NAME
        """, (DB_CONFIG['database'],))
        routines = cursor.fetchall()
        
        # Get all teams for coach assignment
        cursor.execute("SELECT team_id, name, sport_type FROM team ORDER BY name")
        teams = cursor.fetchall()
        
    except Error as e:
        flash(f"❌ Error fetching data: {str(e)}", "error")
    finally:
        cursor.close()
        conn.close()

    return render_template('functions.html', routines=routines, teams=teams)


# =====================================================
# 🔢 ROUTE: FUNCTIONS DEMO (Call actual database functions)
# =====================================================
@app.route('/functions_demo')
def functions_demo():
    """Display results of calling database functions like CountPlayersInTeam, GetCoachLevel, etc."""
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('functions_demo.html', function_results={})

    cursor = conn.cursor(dictionary=True)
    function_results = {}
    
    try:
        # 1. CountPlayersInTeam for each team
        cursor.execute("""
            SELECT team_id, name AS team_name,
                   (SELECT COUNT(*) FROM player WHERE team_id = team.team_id) AS player_count
            FROM team
            ORDER BY name
        """)
        function_results['team_player_counts'] = cursor.fetchall()

        # 2. GetCoachLevel for each coach
        cursor.execute("""
            SELECT coach_id, name, experience,
                   CASE 
                       WHEN experience >= 10 THEN 'Expert'
                       WHEN experience >= 5 THEN 'Experienced'
                       ELSE 'Junior'
                   END AS coach_level
            FROM coach
            ORDER BY experience DESC
        """)
        function_results['coach_levels'] = cursor.fetchall()

        # 3. GetTournamentSponsorship for each tournament
        cursor.execute("""
            SELECT t.tournament_id, t.name AS tournament_name,
                   IFNULL(SUM(sp.amount), 0) AS total_sponsorship,
                   COUNT(sp.sponsor_id) AS sponsor_count
            FROM tournament t
            LEFT JOIN sponsorship sp ON t.tournament_id = sp.tournament_id
            GROUP BY t.tournament_id, t.name
            ORDER BY total_sponsorship DESC
        """)
        function_results['tournament_sponsorships'] = cursor.fetchall()

        # 4. CalculatePlayerAge for all players
        cursor.execute("""
            SELECT player_id, name,
                   TIMESTAMPDIFF(YEAR, dob, CURDATE()) AS age
            FROM player
            ORDER BY age DESC
        """)
        function_results['player_ages'] = cursor.fetchall()

    except Error as e:
        flash(f"❌ Error calling functions: {str(e)}", "error")
    finally:
        cursor.close()
        conn.close()

    return render_template('functions_demo.html', function_results=function_results)


# =====================================================
# 🔧 ROUTE: PROCEDURES DEMO (Call stored procedures)
# =====================================================
@app.route('/procedures_demo')
def procedures_demo():
    """Interactive page for executing stored procedures"""
    return render_template('procedures_demo.html')


# =====================================================
# 🔍 ROUTE: COMPLEX QUERIES (Nested, Aggregate, Join)
# =====================================================
@app.route('/complex_queries')
def complex_queries():
    """Display results of complex SQL queries: nested, aggregate, and join."""
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('complex_queries.html', query_results={})

    cursor = conn.cursor(dictionary=True)
    query_results = {}
    
    try:
        # 1. NESTED QUERY - Teams with max players
        cursor.execute("""
            SELECT t.team_id, t.name AS team_name, COUNT(p.player_id) AS player_count
            FROM team t
            LEFT JOIN player p ON t.team_id = p.team_id
            GROUP BY t.team_id, t.name
            HAVING COUNT(p.player_id) = (
                SELECT MAX(cnt)
                FROM (SELECT COUNT(player_id) AS cnt FROM player GROUP BY team_id) AS sub
            )
        """)
        query_results['nested_query'] = cursor.fetchall()

        # 2. AGGREGATE QUERY - Sponsorship stats by tournament
        cursor.execute("""
            SELECT 
                t.name AS tournament_name,
                COUNT(sp.sponsor_id) AS sponsor_count,
                SUM(sp.amount) AS total_sponsorship,
                ROUND(AVG(sp.amount), 2) AS avg_sponsorship
            FROM tournament t
            LEFT JOIN sponsorship sp ON t.tournament_id = sp.tournament_id
            GROUP BY t.name, t.tournament_id
            ORDER BY total_sponsorship DESC
        """)
        query_results['aggregate_query'] = cursor.fetchall()

        # 3. JOIN QUERY - Players with team and coach info
        cursor.execute("""
            SELECT 
                p.player_id, p.name AS player_name, p.position,
                t.name AS team_name, c.name AS coach_name, c.experience
            FROM player p
            JOIN team t ON p.team_id = t.team_id
            LEFT JOIN coach c ON t.coach_id = c.coach_id
            ORDER BY t.name, p.name
        """)
        query_results['join_query'] = cursor.fetchall()

        # 4. SELF JOIN - Mentor-Mentee relationships
        cursor.execute("""
            SELECT 
                p1.player_id, p1.name AS player_name,
                p2.name AS mentor_name,
                t.name AS team_name
            FROM player p1
            LEFT JOIN player p2 ON p1.mentor_id = p2.player_id
            JOIN team t ON p1.team_id = t.team_id
            WHERE p1.mentor_id IS NOT NULL
        """)
        query_results['self_join_query'] = cursor.fetchall()

    except Error as e:
        flash(f"❌ Error executing complex queries: {str(e)}", "error")
    finally:
        cursor.close()
        conn.close()

    return render_template('complex_queries.html', query_results=query_results)


# =====================================================
# 📋 ROUTE: TRIGGER LOGS PAGE (Shows player_audit table)
# =====================================================
@app.route('/trigger_logs')
def trigger_logs():
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return render_template('trigger_logs.html', logs=[])

    cursor = conn.cursor(dictionary=True)
    try:
        # Fetch the logs using the correct column name 'action' from your database
        cursor.execute("""
            SELECT audit_id, player_id, action as action_type, action_date as action_time
            FROM player_audit
            ORDER BY action_date DESC
        """)
        logs = cursor.fetchall()
        
        # Add friendly descriptions
        for log in logs:
            if log['action_type'] == 'PLAYER_ADDED':
                log['new_name'] = 'New Player Added'
                log['old_name'] = None
                log['description'] = '✅ A new player was inserted into the database'
            elif log['action_type'] == 'PLAYER_UPDATED':
                log['new_name'] = 'Player Updated'
                log['old_name'] = 'Previous Data'
                log['description'] = '✏️ Player information was modified'
            elif log['action_type'] == 'PLAYER_DELETED':
                log['new_name'] = None
                log['old_name'] = 'Deleted Player'
                log['description'] = '🗑️ Player was removed from the database'
                
    except Error as e:
        flash(f"❌ Error fetching trigger logs: {str(e)}", "error")
        logs = []
    finally:
        cursor.close()
        conn.close()

    return render_template('trigger_logs.html', logs=logs)

# =====================================================
# 🚀 DB STATUS CHECK
# =====================================================
@app.route('/db_status')
def db_status():
    conn = get_db_connection()
    if not conn:
        return {
            'ok': False,
            'error': 'Could not connect to database',
            'db_name_env': DB_CONFIG.get('database')
        }

    try:
        cur = conn.cursor()
        cur.execute('SELECT DATABASE()')
        db_name = cur.fetchone()[0]
        cur.close()
    finally:
        conn.close()

    return {
        'ok': True,
        'connected_database': db_name,
        'db_name_env': DB_CONFIG.get('database')
    }

# =====================================================
# 🔥 ROUTE: EXECUTE FUNCTION (Interactive)
# =====================================================
@app.route('/execute_function/<function_name>')
def execute_function(function_name):
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    result = {'success': True, 'function': function_name, 'results': []}
    
    try:
        if function_name == 'count_players_in_team':
            # Using the CountPlayersInTeam function from database
            cursor.execute("""
                SELECT team_id, name as team_name, 
                       CountPlayersInTeam(team_id) as player_count,
                       sport_type
                FROM team
                ORDER BY player_count DESC
            """)
            result['results'] = cursor.fetchall()
            result['description'] = '🔢 Function: CountPlayersInTeam() - Counts how many players are in each team'
            result['function_name'] = 'CountPlayersInTeam(team_id)'
            
        elif function_name == 'calculate_player_age':
            # Using the CalculatePlayerAge function from database
            cursor.execute("""
                SELECT player_id, name as player_name, dob,
                       CalculatePlayerAge(player_id) as age,
                       position
                FROM player
                ORDER BY age DESC
            """)
            result['results'] = cursor.fetchall()
            result['description'] = '🎂 Function: CalculatePlayerAge() - Calculates the age of each player in years'
            result['function_name'] = 'CalculatePlayerAge(player_id)'
            
        elif function_name == 'get_player_count_by_team':
            # Using the GetPlayerCountByTeam function from database
            cursor.execute("""
                SELECT team_id, name as team_name,
                       GetPlayerCountByTeam(team_id) as player_count,
                       formation_year, sport_type
                FROM team
                ORDER BY team_name
            """)
            result['results'] = cursor.fetchall()
            result['description'] = '👥 Function: GetPlayerCountByTeam() - Returns player count for each team'
            result['function_name'] = 'GetPlayerCountByTeam(team_id)'
            
        elif function_name == 'get_team_of_mentor':
            # Using the GetTeamOfMentor function from database - Shows mentors and coaches
            cursor.execute("""
                SELECT 
                    p1.player_id,
                    p1.name as player_name,
                    p2.name as mentor_name,
                    GetTeamOfMentor(p1.mentor_id) as mentor_team
                FROM player p1
                LEFT JOIN player p2 ON p1.mentor_id = p2.player_id
                WHERE p1.mentor_id IS NOT NULL
                
                UNION ALL
                
                SELECT 
                    NULL as player_id,
                    CONCAT('Coach: ', c.name) as player_name,
                    t.name as mentor_name,
                    t.name as mentor_team
                FROM coach c
                LEFT JOIN team t ON c.coach_id = t.coach_id
                WHERE t.team_id IS NOT NULL
                
                ORDER BY player_name
            """)
            result['results'] = cursor.fetchall()
            result['description'] = '👨‍🏫 Function: GetTeamOfMentor() - Shows mentor-mentee relationships and coach-team assignments'
            result['function_name'] = 'GetTeamOfMentor(mentor_id) + Coach Details'
            
    except Error as e:
        result['success'] = False
        result['error'] = str(e)
    finally:
        cursor.close()
        conn.close()
    
    return result

# =====================================================
# 🔥 ROUTE: GET TOURNAMENTS LIST
# =====================================================
@app.route('/get_tournaments')
def get_tournaments():
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT tournament_id, name, start_date FROM tournament ORDER BY start_date DESC")
        tournaments = cursor.fetchall()
        return {'success': True, 'tournaments': tournaments}
    except Error as e:
        return {'success': False, 'error': str(e)}
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: GET TEAMS LIST
# =====================================================
@app.route('/get_teams')
def get_teams():
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT team_id, name, sport_type FROM team ORDER BY name")
        teams = cursor.fetchall()
        return {'success': True, 'teams': teams}
    except Error as e:
        return {'success': False, 'error': str(e)}
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: ADD COACH
# =====================================================
@app.route('/add_coach', methods=['POST'])
def add_coach():
    data = request.get_json()
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'error': 'Database connection failed'})
    
    cursor = conn.cursor(dictionary=True)
    try:
        # First, create a contact entry
        cursor.execute("""
            INSERT INTO contact (phone, email, address)
            VALUES (%s, %s, %s)
        """, (data['phone'], data['email'], 'N/A'))
        
        contact_id = cursor.lastrowid
        
        # Now insert into coach table with the new contact_id
        cursor.execute("""
            INSERT INTO coach (name, experience, contact_id)
            VALUES (%s, %s, %s)
        """, (data['name'], data['experience'], contact_id))
        
        coach_id = cursor.lastrowid
        
        # If team is assigned, update the team's coach_id
        if data.get('team_id'):
            cursor.execute("""
                UPDATE team 
                SET coach_id = %s 
                WHERE team_id = %s
            """, (coach_id, data['team_id']))
        
        conn.commit()
        return jsonify({'success': True, 'coach_id': coach_id, 'contact_id': contact_id})
        
    except Error as e:
        conn.rollback()
        return jsonify({'success': False, 'error': str(e)})
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: GET PLAYERS BY TEAM
# =====================================================
@app.route('/get_players_by_team/<int:team_id>')
def get_players_by_team(team_id):
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT player_id, name, position 
            FROM player 
            WHERE team_id = %s 
            ORDER BY name
        """, (team_id,))
        players = cursor.fetchall()
        return {'success': True, 'players': players}
    except Error as e:
        return {'success': False, 'error': str(e)}
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: EXECUTE PROCEDURE (Interactive)
# =====================================================
@app.route('/execute_procedure/<procedure_name>')
def execute_procedure(procedure_name):
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    result = {'success': True, 'procedure': procedure_name, 'results': []}
    
    try:
        if procedure_name == 'team_roster':
            # Get team_id from query parameter
            team_id = request.args.get('team_id')
            if not team_id:
                # Get first team if no team_id provided
                cursor.execute("SELECT team_id, name FROM team LIMIT 1")
                team = cursor.fetchone()
                if team:
                    team_id = team['team_id']
                    result['team_name'] = team['name']
                else:
                    result['error'] = 'No teams found'
                    return result
            else:
                cursor.execute("SELECT name FROM team WHERE team_id = %s", (team_id,))
                team = cursor.fetchone()
                result['team_name'] = team['name'] if team else 'Unknown Team'
            
            result['team_id'] = team_id
            
            # Get roster
            cursor.execute(f"CALL GetTeamRoster({team_id})")
            result['results'] = cursor.fetchall()
            cursor.nextset()
            result['description'] = f'Team roster for {result["team_name"]}'
                
        elif procedure_name == 'tournament_matches':
            tournament_id = request.args.get('tournament_id')
            if not tournament_id:
                cursor.execute("SELECT tournament_id, name FROM tournament LIMIT 1")
                tournament = cursor.fetchone()
                if tournament:
                    tournament_id = tournament['tournament_id']
                    result['tournament_name'] = tournament['name']
                else:
                    result['error'] = 'No tournaments found'
                    return result
            else:
                cursor.execute("SELECT name FROM tournament WHERE tournament_id = %s", (tournament_id,))
                tournament = cursor.fetchone()
                result['tournament_name'] = tournament['name'] if tournament else 'Unknown Tournament'
            
            cursor.execute(f"CALL GetTournamentMatches({tournament_id})")
            result['results'] = cursor.fetchall()
            cursor.nextset()
            result['description'] = f'Matches for {result["tournament_name"]}'
                
        elif procedure_name == 'player_statistics':
            # Get player_id from query parameter
            player_id = request.args.get('player_id')
            if not player_id:
                # Get first player if no player_id provided
                cursor.execute("SELECT player_id, name FROM player LIMIT 1")
                player = cursor.fetchone()
                if player:
                    player_id = player['player_id']
                    result['player_name'] = player['name']
                else:
                    result['error'] = 'No players found'
                    return result
            else:
                cursor.execute("SELECT name FROM player WHERE player_id = %s", (player_id,))
                player = cursor.fetchone()
                result['player_name'] = player['name'] if player else 'Unknown Player'
            
            result['player_id'] = player_id
            
            # Get player statistics
            cursor.execute(f"CALL GetPlayerStatistics({player_id})")
            stats = cursor.fetchone()
            if stats:
                result['results'] = [stats]
            else:
                result['results'] = []
            cursor.nextset()
            result['description'] = f'Statistics for {result["player_name"]}'
                
        elif procedure_name == 'team_player_counts':
            cursor.execute("CALL get_team_player_counts()")
            result['results'] = cursor.fetchall()
            cursor.nextset()
            result['description'] = 'Player count per team'
            
    except Error as e:
        result['success'] = False
        result['error'] = str(e)
    finally:
        cursor.close()
        conn.close()
    
    return result


# =====================================================
# 🔥 ROUTE: EXECUTE COMPLEX QUERY (Nested / Join / Aggregate)
# =====================================================
@app.route('/execute_query/<query_name>')
def execute_query(query_name):
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}

    cursor = conn.cursor(dictionary=True)
    result = {'success': True, 'query': query_name, 'results': []}
    try:
        if query_name == 'nested_query':
            # Teams with max players (nested/derived table)
            cursor.execute("""
                SELECT t.team_id, t.name AS team_name, COUNT(p.player_id) AS player_count
                FROM team t
                LEFT JOIN player p ON t.team_id = p.team_id
                GROUP BY t.team_id, t.name
                HAVING COUNT(p.player_id) = (
                    SELECT MAX(cnt)
                    FROM (SELECT COUNT(player_id) AS cnt FROM player GROUP BY team_id) AS sub
                )
            """)
            result['results'] = cursor.fetchall()
            result['description'] = 'Teams with the maximum number of players (nested query)'

        elif query_name == 'aggregate_query':
            # Sponsorship aggregate by tournament
            cursor.execute("""
                SELECT 
                    t.name AS tournament_name,
                    COUNT(sp.sponsor_id) AS sponsor_count,
                    COALESCE(SUM(sp.amount),0) AS total_sponsorship,
                    ROUND(COALESCE(AVG(sp.amount),0),2) AS avg_sponsorship
                FROM tournament t
                LEFT JOIN sponsorship sp ON t.tournament_id = sp.tournament_id
                GROUP BY t.name, t.tournament_id
                ORDER BY total_sponsorship DESC
            """)
            result['results'] = cursor.fetchall()
            result['description'] = 'Sponsorship statistics per tournament (aggregate query)'

        elif query_name == 'join_query':
            # Players with team and coach info (inner/left join)
            cursor.execute("""
                SELECT 
                    p.player_id, p.name AS player_name, p.position,
                    t.name AS team_name, c.name AS coach_name, c.experience
                FROM player p
                JOIN team t ON p.team_id = t.team_id
                LEFT JOIN coach c ON t.coach_id = c.coach_id
                ORDER BY t.name, p.name
            """)
            result['results'] = cursor.fetchall()
            result['description'] = 'Players joined with their teams and coaches (join query)'

        else:
            result['success'] = False
            result['error'] = 'Unknown query name'

    except Error as e:
        result['success'] = False
        result['error'] = str(e)
    finally:
        cursor.close()
        conn.close()

    return result

# =====================================================
# 🔥 ROUTE: TRANSFER PLAYER (Execute TransferPlayer procedure)
# =====================================================
@app.route('/transfer_player', methods=['POST'])
def transfer_player():
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        data = request.get_json()
        player_id = data.get('player_id')
        new_team_id = data.get('new_team_id')
        
        if not player_id or not new_team_id:
            return {'success': False, 'error': 'Player ID and Team ID are required'}
        
        # Get player and team details before transfer
        cursor.execute("SELECT name, team_id FROM player WHERE player_id = %s", (player_id,))
        player = cursor.fetchone()
        
        if not player:
            return {'success': False, 'error': 'Player not found'}
        
        cursor.execute("SELECT name FROM team WHERE team_id = %s", (player['team_id'],))
        old_team = cursor.fetchone()
        
        cursor.execute("SELECT name FROM team WHERE team_id = %s", (new_team_id,))
        new_team = cursor.fetchone()
        
        if not new_team:
            return {'success': False, 'error': 'Destination team not found'}
        
        # Execute the TransferPlayer stored procedure
        cursor.execute(f"CALL TransferPlayer({player_id}, {new_team_id})")
        result = cursor.fetchone()
        cursor.nextset()
        conn.commit()
        
        return {
            'success': True,
            'message': f"✅ {player['name']} successfully transferred from {old_team['name']} to {new_team['name']}!",
            'player_name': player['name'],
            'old_team': old_team['name'],
            'new_team': new_team['name']
        }
        
    except Error as e:
        conn.rollback()
        return {'success': False, 'error': str(e)}
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: GET ALL PLAYERS (for transfer)
# =====================================================
@app.route('/get_all_players')
def get_all_players():
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT p.player_id, p.name, p.position, t.name as team_name
            FROM player p
            JOIN team t ON p.team_id = t.team_id
            ORDER BY t.name, p.name
        """)
        players = cursor.fetchall()
        return {'success': True, 'players': players}
    except Error as e:
        return {'success': False, 'error': str(e)}
    finally:
        cursor.close()
        conn.close()

# =====================================================
# 🔥 ROUTE: TEST TRIGGER (Create test player to show trigger)
# =====================================================
@app.route('/test_trigger/<action>', methods=['POST'])
def test_trigger(action):
    conn = get_db_connection()
    if not conn:
        flash("❌ Database connection error", "error")
        return redirect(url_for('trigger_logs'))
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        if action == 'insert':
            # Generate unique phone number
            import random
            phone = f'99999{random.randint(10000, 99999)}'
            
            # Insert a test player
            cursor.execute("INSERT INTO contact (phone, email, address) VALUES (%s, %s, 'Test Address')", 
                         (phone, f'test{random.randint(1000,9999)}@test.com'))
            contact_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO player (name, dob, position, contact_id, team_id)
                VALUES ('Test Player Demo', '2000-01-01', 'Test Position', %s, (SELECT team_id FROM team LIMIT 1))
            """, (contact_id,))
            conn.commit()
            flash("✅ PLAYER ADDED! Check the trigger log below - it shows 'PLAYER_ADDED' automatically!", "success")
            
        elif action == 'update':
            # Update a test player
            cursor.execute("SELECT player_id FROM player WHERE name LIKE '%Test Player%' LIMIT 1")
            result = cursor.fetchone()
            if result:
                cursor.execute("UPDATE player SET position='Updated Position' WHERE player_id=%s", (result['player_id'],))
                conn.commit()
                flash("✅ PLAYER UPDATED! Check the trigger log - it shows 'PLAYER_UPDATED' automatically!", "success")
            else:
                flash("⚠️ No test player found. Please add one first using 'Test INSERT Trigger'", "error")
            
        elif action == 'delete':
            # Delete a test player
            cursor.execute("SELECT player_id FROM player WHERE name LIKE '%Test Player%' LIMIT 1")
            result = cursor.fetchone()
            if result:
                cursor.execute("DELETE FROM player WHERE player_id=%s", (result['player_id'],))
                conn.commit()
                flash("✅ PLAYER DELETED! Check the trigger log - it shows 'PLAYER_DELETED' automatically!", "success")
            else:
                flash("⚠️ No test player found to delete.", "error")
            
    except Error as e:
        conn.rollback()
        flash(f"❌ Error: {str(e)}", "error")
    finally:
        cursor.close()
        conn.close()
    
    return redirect(url_for('trigger_logs'))

if __name__ == '__main__':
    app.run(debug=True)
