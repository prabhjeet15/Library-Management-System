import os
import pandas as pd
from flask import send_from_directory, jsonify, Flask
from models import User, Book, BookRequest, BookIssue, Role, db, Section, Feedback, user_roles
from flask_cors import CORS
from config import DevelopmentConfig


app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
CORS(app)
db.init_app(app)

@app.route('/trigger_mail_task')
def trigger_mail_task():
    from mail_tasks import send_reminder_email
    task = send_reminder_email.delay()
    return jsonify({"task_id": task.id})

@app.route('/generate_csv', methods=['GET'])
def generate_csv():
    try:
        # Query your data from the database
        all_book_issues = BookIssue.query.all()
        if not all_book_issues:
            return jsonify({"message": "No data available"}), 404

        # Convert data to a list of dictionaries
        data = [{
            'User ID': issue.user_id,
            'Book Name': issue.book.book_name,
            'Issue Date': issue.issue_date,
            'Return Date': issue.return_date,
        } for issue in all_book_issues]

        # Create a DataFrame
        df = pd.DataFrame(data)

        # Create the filename
        filename = 'book_issues.csv'
        file_path = os.path.join('static', filename)

        # Save DataFrame to CSV in the static folder
        df.to_csv(file_path, index=False)

        return jsonify({"message": f"CSV file saved to static/{filename}"}), 200
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@app.route('/download_csv', methods=['GET'])
def download_csv():
    filename = 'book_issues.csv'
    return send_from_directory('static', filename, as_attachment=True)
