from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import (generate_password_hash, check_password_hash)

app = Flask(__name__)
app.secret_key = "my_sceret_key"

conn = sqlite3.connect("expense.db")
cursor = conn.cursor()

cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            category TEXT,
            amount REAL,
            date TEXT
            )
         """)

conn.commit()
conn.close()


conn = sqlite3.connect("expense.db")
cursor = conn.cursor()

cursor.execute("""
            CREATE TABLE IF NOT EXISTS users(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               username TEXT UNIQUE,
               password TEXT
            )""")

conn.commit()
conn.close()


@app.route("/")
def index():
   return redirect("/login")


@app.route("/home")
def home():

   if "user_id" not in session:
      return redirect("/login")
   
   conn = sqlite3.connect("expense.db")
   cursor = conn.cursor()

   month = request.args.get("month")
   if month:
      cursor.execute("""
      SELECT * FROM transactions
         WHERE date LIKE ?
         ORDER BY id ASC
         """, (month + "%",))
   else:
      cursor.execute("""
      SELECT * FROM transactions ORDER BY id ASC
      """)
   transactions = cursor.fetchall()

   cursor.execute("""
      SELECT SUM(amount)
      FROM transactions
      WHERE type='Income'
   """)

   total_income = cursor.fetchone()[0] or 0

   cursor.execute("""
      SELECT SUM(amount)
      FROM transactions
      WHERE type='Expense'
   """)

   total_expense = cursor.fetchone()[0] or 0
   balance = total_income - total_expense

   conn.close()

   return render_template("home.html",
                     transactions=transactions,
                     balance=balance
                     )


@app.route("/add", methods=["GET", "POST"])
def add_transaction():

   if request.method == "POST":

      transaction_type = request.form["type"]
      category = request.form["category"]
      amount = request.form["amount"]
      date = request.form["date"]

      conn = sqlite3.connect("expense.db")
      cursor = conn.cursor()

      cursor.execute("""
      INSERT INTO transactions(type, category, amount, date)
      VALUES (?, ?, ?, ?)
      """, (transaction_type, category, amount, date))

      conn.commit()
      conn.close()

      return redirect("/home")
   
   return render_template("add_transaction.html")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_transaction(id):

   conn = sqlite3.connect("expense.db")
   cursor = conn.cursor()

   if request.method == "POST":
      transaction_type = request.form["type"]
      category = request.form["category"]
      amount = request.form["amount"]
      date = request.form["date"]

      cursor.execute("""
      UPDATE transactions
      SET type = ?,
               category = ?,
               amount = ?,
               date = ?
            WHERE id = ?
      """,
      (transaction_type,
      category,
      amount,
      date,
      id))
      
      conn.commit()
      conn.close()
      return redirect("/home")
   
   cursor.execute("SELECT * FROM transactions WHERE id = ?",
                  (id,))
   transaction = cursor.fetchone()
   conn.close()

   return render_template("edit_transaction.html", transaction=transaction)

@app.route("/delete/<int:id>")
def delete_transaction(id):
    conn = sqlite3.connect("expense.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id=?", 
    (id,))

    conn.commit()
    conn.close()
    return redirect("/home")


@app.route("/summary")
def summary():

   conn = sqlite3.connect("expense.db")
   cursor = conn.cursor()

   cursor.execute("""
   SELECT SUM(amount)
   FROM transactions
   WHERE type = 'Income'
   """)

   total_income = cursor.fetchone()[0] or 0

   cursor.execute("""
   SELECT SUM(amount)
   FROM transactions
   WHERE type = 'Expense'
   """)

   total_expense = cursor.fetchone()[0] or 0
   balance = total_income - total_expense

   cursor.execute("""
   SELECT category, SUM(amount)
   FROM transactions
   WHERE type='Expense'
   GROUP BY category
   """)

   category_data = cursor.fetchall()
   conn.close()

   return render_template("summary.html",
                     total_income=total_income,
                     total_expense=total_expense,
                     balance=balance,
                     category_data=category_data
                     )


@app.route("/register", methods=["GET", "POST"])
def register():

   if request.method == "POST":

      username = request.form["username"]
      password = request.form["password"]
      hashed_password = generate_password_hash(password)

      conn = sqlite3.connect("expense.db")
      cursor = conn.cursor()

      try:
         cursor.execute("""
         INSERT INTO users(username, password)
         VALUES (?, ?)   
         """, (username, hashed_password))
         conn.commit()

      except:
         return "User already exists"
      conn.close()
      return redirect("/login")
   return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
   if request.method == "POST":
      username = request.form["username"]
      password = request.form["password"]

      conn = sqlite3.connect("expense.db")
      cursor = conn.cursor()
      cursor.execute("""
      SELECT * FROM users
      WHERE username=?
      """,(username,))

      user = cursor.fetchone()
      conn.close()

      if user and check_password_hash(user[2], password):
         session["user_id"] = user[0]
         session["username"] = user[1]

         return redirect("/home")
      return "Invalid username or password"
   return render_template("login.html")

@app.route("/logout")
def logout():
   session.clear()
   return redirect("/login")

if __name__ == "__main__":
   app.run(debug=True)