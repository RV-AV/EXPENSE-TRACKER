# EXPENSE TRACKER 

A web-based expense management application built using Python, Flask, HTML, CSS, and JavaScript. It helps users manage personal expenses, track budgets, set savings goals, and manage shared group expenses.

@@ **APPLICATION SCREENSHOTS**

._**Dashboard**_ - 

<img width="941" height="441" alt="image" src="https://github.com/user-attachments/assets/b5cde8bc-75de-4fdd-9f2d-a1ed837bd007" />
<img width="701" height="472" alt="image" src="https://github.com/user-attachments/assets/29922236-f6e5-4368-a2a3-ad6bf459239b" />
<img width="706" height="473" alt="image" src="https://github.com/user-attachments/assets/5c6b55c1-b619-4676-84f6-4f29a0ad3a49" />
<img width="924" height="425" alt="image" src="https://github.com/user-attachments/assets/99154f0d-a3cf-4697-945b-f418711cefb8" />

._**Transactions**_ - 

<img width="909" height="483" alt="image" src="https://github.com/user-attachments/assets/19f76f91-a2ec-4245-8c33-cb71b57aed12" />

._**Budgets**_ - 

<img width="920" height="488" alt="image" src="https://github.com/user-attachments/assets/308884aa-5bae-4d90-a0aa-7603a21a3e28" />
<img width="926" height="461" alt="image" src="https://github.com/user-attachments/assets/0a53e6c2-7207-4c94-8599-94e393c9eac1" />

._**Savings Goals**_ -

<img width="905" height="475" alt="image" src="https://github.com/user-attachments/assets/abee5620-65f8-477b-9888-b035d84ab31f" />
<img width="707" height="323" alt="image" src="https://github.com/user-attachments/assets/f455c2ec-7c1e-44ce-848f-615d388dde4c" />

._**Group Expenses**_ - 

<img width="845" height="459" alt="image" src="https://github.com/user-attachments/assets/5614ef76-b07a-40ba-9ee9-fa42fcfc69e4" />
<img width="511" height="479" alt="image" src="https://github.com/user-attachments/assets/60938901-f421-4f1f-a520-118a402e3fa6" />

._**Group Balances**_ - 

<img width="775" height="421" alt="image" src="https://github.com/user-attachments/assets/3abeaa59-1126-4154-9d7e-e70c00467a45" />
<img width="535" height="477" alt="image" src="https://github.com/user-attachments/assets/d8eeab4c-117d-48c9-aacb-fbe2694033e9" />
<img width="533" height="410" alt="image" src="https://github.com/user-attachments/assets/13cbf1c5-3a87-428f-81ea-872ce0367d72" />
<img width="522" height="358" alt="image" src="https://github.com/user-attachments/assets/45568e8d-715d-4117-8f93-d46fc34f0553" />

._**Reports**_ -

<img width="769" height="441" alt="image" src="https://github.com/user-attachments/assets/041ab9d2-09c4-4f2c-924e-ff53915fca77" />
<img width="534" height="491" alt="image" src="https://github.com/user-attachments/assets/8a1b24a0-8ac4-4c76-b3b7-d37282293d95" />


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

## Author

**Developed by:** [AASTHA VAISH]

**AI Development Assistance:** ChatGPT (OpenAI)

Developed as an independent project to gain practical experience in full-stack web development, Python, Flask, database management, frontend technologies, and web application security.

