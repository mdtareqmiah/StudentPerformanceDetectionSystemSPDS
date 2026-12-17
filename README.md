# Student Performance Detection System (SPDS)

SPDS is a Flask web application that uses a pre-trained machine-learning model to estimate
a student's grade category from academic and student profile information. Users can register,
submit predictions, and review their saved results. Administrators can review user accounts
and prediction records.

> **Disclaimer:** Predictions are estimates for educational and demonstration purposes. They
> are not official grades and should not be used as the sole basis for academic decisions.

## Features

- User registration and sign-in
- Student grade-category predictions using the included model
- Saved prediction history for signed-in users
- Administrator views for users and prediction records
- Local MySQL support through PyMySQL
- Hosted PostgreSQL support for cloud deployment

## Technology

- Python and Flask
- MySQL or PostgreSQL
- PyMySQL, Psycopg, and bcrypt
- NumPy, Joblib, and XGBoost

## Project structure

```text
.
├── app.py
├── .python-version
├── requirements.txt
├── render.yaml
├── schema.sql
├── schema_postgres.sql
├── student_grade_model.pkl
├── static/
└── templates/
```

## Requirements

- Python 3.13 (the project has been verified with Python 3.13)
- MySQL, or XAMPP with its MySQL service enabled
- Git, if you are cloning the repository

## Local setup

1. Start the MySQL service. With XAMPP, start **MySQL** from the XAMPP Control Panel.
2. From the project directory, create the database and tables:

   ```powershell
   mysql -u root < schema.sql
   ```

   If your MySQL root account has a password, use `mysql -u root -p < schema.sql` and enter
   it when prompted.
3. Create a virtual environment and install the project dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. The local MySQL defaults are `localhost`, user `root`, an empty password, and database
   `spas_db`. If your setup differs, set `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and
   `MYSQL_DB` in your environment before starting the app.
5. Start the application:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```
6. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Administrator access

Register a user account through the application, then promote that account using the database:

```sql
UPDATE users SET role = 'admin' WHERE username = 'your_username';
```

Replace `your_username` with the account's actual username, then sign in through the
**Administrator sign in** link. Do not store plaintext passwords in the database.

## Free cloud deployment

The repository includes a Render Blueprint for a demo deployment using Render's free web service
and a Supabase PostgreSQL database.

1. Create a Supabase project on its Free plan.
2. In the Supabase SQL Editor, run the contents of `schema_postgres.sql`.
3. Copy the PostgreSQL connection URI from the Supabase database settings. Use a Supavisor
   connection-pooler URI if the direct connection is not reachable from your hosting provider.
4. Push this project to your GitHub repository.
5. In Render, choose **New > Blueprint**, connect the GitHub repository, and deploy the
   `render.yaml` blueprint. Enter the Supabase URI when Render prompts for `DATABASE_URL`.
   Render generates `SECRET_KEY` automatically.

The app uses PostgreSQL when `DATABASE_URL` is set and otherwise uses local MySQL. Keep
`DATABASE_URL` and `SECRET_KEY` in the hosting provider's environment settings; never commit
their values to GitHub. The `.python-version` file pins the deployment to the Python version
verified with this project.

Free hosting is intended for demos, not production. Render free web services sleep after
15 minutes without traffic and can take about a minute to wake. Supabase Free projects may pause
after a week of inactivity and have storage and usage limits. Review the providers' current
terms before deployment. Avoid Render's free PostgreSQL database for persistent app data because
Render documents a 30-day expiration for free databases.

## Model file

The application expects `student_grade_model.pkl` in the project root. Keep the model file
available when running the application; predictions will not be available if it is missing or
cannot be loaded. Only load model files from sources you trust.
