# Expense Tracker

A web-based expense management application built using Python, Flask, HTML, CSS, and JavaScript. It helps users manage personal expenses, track budgets, set savings goals, and manage shared group expenses.

## Features

### User Authentication
- User registration and login
- Login using username or email
- Forgot password with email OTP verification
- Secure password hashing
- Change password and update account details

### Personal Expense Management
- Add, edit, and delete personal transactions
- Track income and expenses
- Dashboard with financial summaries
- Monthly and category-wise expense charts

### Budget Management
- Create and manage monthly budgets
- Track spending against budget limits

### Savings Goals
- Create savings goals
- Track saved amounts and progress
- Add money to existing goals

### Group Expense Management
- Create expense-sharing groups
- Add registered users to groups
- Record and manage shared expenses
- View individual contributions and balances
- Record settlements between members
- Upload and access settlement proofs
- View settlement history

### Reports
- View expense reports
- Download transaction reports in CSV format

### Security
- CSRF protection
- Rate limiting for authentication and OTP routes
- Protected user-specific records
- Private settlement proof storage
- Secure session cookie settings

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy
- **Authentication:** Flask-Login
- **Security:** Flask-WTF, Flask-Limiter
- **Charts:** Chart.js
- **Email:** Gmail SMTP

## Project Structure

```text
expense-tracker/
│
├── backened/
│   ├── app.py
│   ├── models.py
│   ├── requirements.txt
│   └── templates/
│
├── index.html
├── script.js
├── style.css
├── .env.example
├── .gitignore
└── README.md
```

## Installation and Setup

1. Clone or download this repository.

2. Open the project folder in VS Code.

3. Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

4. Install the required packages:

```bash
pip install -r backened/requirements.txt
```

5. Create a `.env` file inside the `backened/` folder using `.env.example` as a reference.

6. Add your own secret key and Gmail credentials to the `.env` file.

7. Run the Flask application:

```bash
python backened/app.py
```

8. Open the application in your browser:

```text
http://127.0.0.1:5000/
```

## Environment Variables

The application requires the following environment variables:

- `SECRET_KEY`
- `MAIL_USERNAME`
- `MAIL_PASSWORD`

Never upload your actual `.env` file or credentials to GitHub.

## Future Improvements

- Online deployment
- Additional financial analytics
- Improved user experience

## Author

Developed as a personal project to practice Python, Flask, database management, frontend development, and web application security.
