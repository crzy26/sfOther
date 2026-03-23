from flask import Flask, request, render_template, redirect, url_for, session
from database import init_db, hash_password, verify_password, execute_db_query

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Initialize the database and create the tables
init_db()

@app.route('/')
def index():
    """Render the home page."""
    return render_template("index.html")

@app.route('/about')
def about():
    """Render the about page."""
    return render_template("about.html")

@app.route('/news')
def news():
    """Render the news page."""
    return render_template("news.html")

@app.route('/booking', methods=["GET", "POST"])
def booking():
    if 'username' not in session:
        session['nextUrl'] = request.url
        return redirect("/login")

    if request.method == "POST":
        selected_date = request.form.get("date")
        adultT = int(request.form.get("adultT", 0))
        studentT = int(request.form.get("studentT", 0))
        childT = int(request.form.get("childT", 0))

        amount = adultT + studentT + childT
        maxTicketsDay = 100

        conn = get_db_connection()
        cursor = conn.cursor()

        # Fetch ticketId and cost for each ticket type
        cursor.execute("SELECT ticketId, cost FROM ticket_types WHERE type = 'Adult'")
        adult_ticket = cursor.fetchone()
        
        cursor.execute("SELECT ticketId, cost FROM ticket_types WHERE type = 'Student'")
        student_ticket = cursor.fetchone()

        cursor.execute("SELECT ticketId, cost FROM ticket_types WHERE type = 'Child'")
        child_ticket = cursor.fetchone()

        # Calculate total cost
        total_cost = (adultT * adult_ticket['cost']) + (studentT * student_ticket['cost']) + (childT * child_ticket['cost'])

        # Check how many tickets have been booked for the selected date
        cursor.execute("SELECT SUM(amount) FROM bookings WHERE date = ?", (selected_date,))
        booked = cursor.fetchone()[0] or 0

        if booked + amount > maxTicketsDay:
            conn.close()
            remaining = maxTicketsDay - booked

            if remaining <= 0:
                message = f"Sorry, no tickets are available for <br>{selected_date}."
            else:
                message = f"Only {remaining} tickets remaining for {selected_date}."

            return render_template(
                "booking.html",
                username=session["username"],
                error=message
            )

        # Insert tickets into the bookings table
        if adultT > 0:
            cursor.execute("INSERT INTO bookings (username, date, amount, ticketId) VALUES (?, ?, ?, ?)",
                           (session["username"], selected_date, adultT, adult_ticket['ticketId']))
        
        if studentT > 0:
            cursor.execute("INSERT INTO bookings (username, date, amount, ticketId) VALUES (?, ?, ?, ?)",
                           (session["username"], selected_date, studentT, student_ticket['ticketId']))
        
        if childT > 0:
            cursor.execute("INSERT INTO bookings (username, date, amount, ticketId) VALUES (?, ?, ?, ?)",
                           (session["username"], selected_date, childT, child_ticket['ticketId']))

        conn.commit()
        conn.close()

        return render_template("confirm.html", date=selected_date, amount=amount, total_cost=total_cost)

    return render_template("booking.html", username=session["username"])

@app.route('/bookings', methods=['GET','POST'])
def bookings():
    """Render the bookings page."""
    return render_template("bookings.html")

@app.route('/destinations')
def destinations():
    """Render the destinations page."""
    return render_template("destinations.html")

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Handle user sign-up."""
    if request.method == 'POST':
        first_name = request.form.get('firstName')
        last_name = request.form.get('lastName')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirmPassword')

        # Check if passwords match
        if password != confirm_password:
            return render_template('signup.html', error="Passwords do not match")

        # Hash the password before storing
        hashed_password = hash_password(password)

        # Check if username/email exists
        if execute_db_query("SELECT * FROM user WHERE username = ?", (username,)):
            return render_template('signup.html', error="Username already exists")
        
        if execute_db_query("SELECT * FROM user WHERE email = ?", (email,)):
            return render_template('signup.html', error="Email is already in use")

        full_name = f"{first_name} {last_name}"

        # Insert the new user with the hashed password
        insert_error = execute_db_query("""
            INSERT INTO user (name, email, username, password) 
            VALUES (?, ?, ?, ?)
        """, (full_name, email, username, hashed_password))

        if insert_error:
            return render_template('signup.html', error=insert_error)

        return redirect(url_for('login'))

    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login."""
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')

        # Get user from the database
        user = execute_db_query("""
            SELECT * FROM user WHERE email=? AND username=?;
        """, (email, username), fetchone=True)

        # Verify if the password matches
        if user and verify_password(user['password'], password):
            session['username'] = username
            return redirect(url_for('index'))  # Redirect to home or dashboard page
        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


# Log out
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(debug=True)
