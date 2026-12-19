# Medicine Inventory Management and Expiry Date Tracking System

Case study: Nyarugenge District Hospital pharmacy, Rwanda.
Course: MSE 9115 - Advanced Software Development Platforms.

## Features
- Secure staff login and staff account creation
- Medicine registration, editing, and deletion
- Stock in and stock out recording with full history
- Automatic low-stock alerts
- Expiry tracking (expiring within 30 days, and expired)
- Dashboard, inventory report, print, and download
- Search on the medicines page

## Technologies
Python, Flask, HTML, CSS, SQLite, Git and GitHub, Visual Studio Code

## How to run (Windows)
1. python -m venv venv
2. venv\Scripts\activate
3. pip install -r requirements.txt
4. python init_db.py
5. python seed_data.py   (optional sample medicines)
6. python app.py
7. Open http://127.0.0.1:5000

## Sample login (testing only)
Username: pharmacist
Password: admin123
Change this password before any real use.

## Data note
The system is tested with sample pharmaceutical data, not real hospital records.

## Future improvements
- Separate administrator and staff roles
- Email or text message alerts
- Medicine supplier records