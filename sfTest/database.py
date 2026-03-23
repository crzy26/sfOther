import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

database = 'UNITEDRAILWAYDATABASE.db'

def get_db_connection():
    """Establish and return a connection to the database."""
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create the required tables if they do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );
    """)

    
    # Create ticket_types table if not already present
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ticket_types(
        ticketId INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        cost INTEGER NOT NULL
    );
    """)

    # Create bookings table if not already present
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        date TEXT NOT NULL,
        amount INTEGER NOT NULL,
        ticketId INTEGER NOT NULL,
        FOREIGN KEY (ticketId) REFERENCES ticket_types(ticketId)
    );
    """)

    # Insert default ticket types if not already present
    ticket_types = [
        ('Adult', 30),
        ('Student', 20),
        ('Child', 10)
    ]
    for ticket_type, cost in ticket_types:
        cursor.execute(f"SELECT COUNT(*) FROM ticket_types WHERE type = '{ticket_type}'")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO ticket_types (type, cost) VALUES (?, ?)", (ticket_type, cost))

    conn.commit()
    conn.close()


def execute_db_query(query, args=(), fetchone=False):
    """Helper function to execute a query and return results."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, args)
        if fetchone:
            return cursor.fetchone()
        else:
            conn.commit()
    except sqlite3.Error as e:
        conn.close()
        return f"Database error: {e}"
    conn.close()
    return None

# Hashing password before inserting into the database (use this function in your signup route)
def hash_password(password):
    """Hashes the password before saving it."""
    return generate_password_hash(password)

# Verifying the password (use this function in your login route)
def verify_password(stored_password, provided_password):
    """Verifies the provided password with the stored hash."""
    return check_password_hash(stored_password, provided_password)



