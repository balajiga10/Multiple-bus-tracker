from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import datetime
import sqlite3
import os

# --- Initialize the Flask App ---
app = Flask(__name__)
CORS(app) 

# --- Database Setup ---
# We'll use a file named 'tracker.db' for our database
# Get the full path to the database file in your PythonAnywhere files
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tracker.db')

def init_db():
    """Initializes the database and creates tables if they don't exist."""
    print(f"Initializing database at: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create the 'buses' table
    # We use INSERT OR REPLACE later, so busNumber must be UNIQUE
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS buses (
        busNumber TEXT PRIMARY KEY,
        busName TEXT,
        route TEXT,
        comments TEXT,
        latitude REAL,
        longitude REAL,
        last_updated TEXT
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized.")

def get_db_conn():
    """Helper function to get a database connection."""
    conn = sqlite3.connect(db_path)
    # This makes the dictionary-like results (e.g., row['busName'])
    conn.row_factory = sqlite3.Row 
    return conn

# =======================================================
# --- Page Serving Functions (No Changes) ---
# =======================================================
@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/bus_setup.html')
def serve_bus_setup():
    return send_from_directory('.', 'bus_setup.html')

@app.route('/tracker.html')
def serve_tracker():
    return send_from_directory('.', 'tracker.html')

@app.route('/sharing.html')
def serve_sharing():
    return send_from_directory('.', 'sharing.html')

# =======================================================
# --- API Endpoints (Updated for SQLite) ---
# =======================================================

@app.route('/update_location', methods=['POST'])
def update_location():
    data = request.json
    bus_id = data.get('busNumber')
    
    if not bus_id:
        return jsonify({"success": False, "message": "Bus Number is required"}), 400
    
    try:
        conn = get_db_conn()
        cursor = conn.cursor()
        
        # 'INSERT OR REPLACE' will add a new row or update an existing one
        # based on the PRIMARY KEY (busNumber)
        cursor.execute('''
        INSERT OR REPLACE INTO buses 
        (busNumber, busName, route, comments, latitude, longitude, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            bus_id,
            data.get('busName'),
            data.get('route'),
            data.get('comments'),
            data.get('latitude'),
            data.get('longitude'),
            datetime.datetime.now(datetime.timezone.utc).isoformat()
        ))
        
        conn.commit()
        conn.close()
        
        print(f"Updated location for Bus ID: {bus_id}")
        return jsonify({"success": True, "message": "Location updated successfully"})
        
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500

@app.route('/stop_sharing', methods=['POST'])
def stop_sharing():
    data = request.json
    bus_id = data.get('busNumber')
    
    if not bus_id:
        return jsonify({"success": False, "message": "Bus Number is required"}), 400
    
    try:
        conn = get_db_conn()
        cursor = conn.cursor()
        
        # Delete the bus from the table
        cursor.execute("DELETE FROM buses WHERE busNumber = ?", (bus_id,))
        
        conn.commit()
        conn.close()
        
        print(f"Stopped sharing for Bus ID: {bus_id}")
        return jsonify({"success": True, "message": "Sharing stopped"})
    
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500

@app.route('/get_location/<bus_id>')
def get_location(bus_id):
    try:
        conn = get_db_conn()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM buses WHERE busNumber = ?", (bus_id,))
        bus_data = cursor.fetchone() # Get one result
        conn.close()
        
        if bus_data:
            # Convert the sqlite3.Row object to a simple dictionary
            return jsonify({"success": True, "data": dict(bus_data)})
        else:
            return jsonify({"success": False, "message": "Bus not found"}), 404
            
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500

@app.route('/get_location_by_name/<bus_name>')
def get_location_by_name(bus_name):
    try:
        conn = get_db_conn()
        cursor = conn.cursor()
        
        # Use 'LIKE' for a case-insensitive search
        cursor.execute("SELECT * FROM buses WHERE busName LIKE ?", (bus_name,))
        bus_data = cursor.fetchone() # Get the first match
        conn.close()
        
        if bus_data:
            print(f"Found bus by name: {bus_name}")
            return jsonify({"success": True, "data": dict(bus_data)})
        else:
            print(f"Bus not found with name: {bus_name}")
            return jsonify({"success": False, "message": "Bus not found"}), 404
            
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500

@app.route('/get_all_buses')
def get_all_buses():
    try:
        conn = get_db_conn()
        cursor = conn.cursor()
        
        cursor.execute("SELECT busNumber FROM buses")
        buses = cursor.fetchall()
        conn.close()
        
        active_bus_ids = [bus['busNumber'] for bus in buses]
        return jsonify({"success": True, "active_buses": active_bus_ids})
        
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500

# --- Run the server (for local testing) ---
# This part is NOT used by PythonAnywhere
if __name__ == '__main__':
    init_db() # Create DB file on local run
    app.run(debug=True, port=5000)