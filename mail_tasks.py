import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from flask_mail import Message, Mail
from celery import Celery
from flask import Flask
from datetime import datetime, timedelta
from flask import render_template_string, jsonify, url_for
from models import User, BookRequest, BookIssue
from httplib2 import Http
from json import dumps
from celery.schedules import crontab
from celery.result import AsyncResult
from flask_cors import CORS
from models import db
from config import DevelopmentConfig


# Import the celery instance
from worker import celery



app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
CORS(app)
db.init_app(app)
mail = Mail(app)

WEBHOOK_URL = "https://chat.googleapis.com/v1/spaces/AAAAfkqhN5g/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=sdmH9nTX9_meB_xervCdOoYnZ5D2FXe6Y4eT0fWXptI"

#app = Celery('mail_tasks', broker='redis://localhost:6379/0')
celery.conf.update(app.config)

@celery.task
def send_reminder_email():
    all_users = User.query.all()
    for user in all_users:
        book_requests = BookRequest.query.filter_by(user_id=user.user_id).all()
        upcoming_returns = [
            book_request for book_request in book_requests
            if book_request.is_approved and book_request.return_date <= datetime.now() + timedelta(days=1)
        ]
        
        if upcoming_returns:
            # Email content
            email_content = render_template_string(
                """
                <html>
                <head>
                    <style>
                        body {
                            font-family: Arial, sans-serif;
                        }
                        h2 {
                            color: #333;
                        }
                        ul {
                            list-style-type: none;
                            padding: 0;
                        }
                        li {
                            margin-bottom: 10px;
                        }
                        .button {
                            background-color: #4CAF50;
                            border: none;
                            color: white;
                            padding: 10px 20px;
                            text-align: center;
                            text-decoration: none;
                            display: inline-block;
                            font-size: 16px;
                            margin: 4px 2px;
                            cursor: pointer;
                            border-radius: 5px;
                        }
                    </style>
                </head>
                <body>
                    <h2>Upcoming Book Returns</h2>
                    <p>Hello {{ user.username }},</p>
                    <p>You have books that are due to be returned soon:</p>
                    <ul>
                        {% for request in requests %}
                            <li>
                                <strong>Book:</strong> {{ request.book.book_name }}<br>
                                <strong>Due Date:</strong> {{ request.return_date }}<br>
                                <a href="{{ url_for('book_return_page', user_id=user.user_id) }}" class="button">Return Book</a>
                            </li>
                        {% endfor %}
                    </ul>
                </body>
                </html>
                """,
                user=user,
                requests=upcoming_returns,
            )

            # Send email
            msg = Message(
                subject="Reminder: Books Due Soon",
                recipients=[user.email],
                html=email_content
            )
            mail.send(msg)

            # Webhook content
            webhook_message = {
                'text': f'Hello {user.username}, you have books due for return soon. Please check your email for details.'
            }
            message_headers = {'Content-Type': 'application/json; charset=UTF-8'}
            http_obj = Http()
            response = http_obj.request(
                uri=WEBHOOK_URL,
                method='POST',
                headers=message_headers,
                body=dumps(webhook_message),
            )
    
    return "Reminder emails and webhook notifications sent successfully"

@celery.task
def send_reminder():
    url = WEBHOOK_URL
    all_users = User.query.all()
    
    for user in all_users:
        latest_request = BookRequest.query.filter_by(user_id=user.user_id).order_by(BookRequest.request_date.desc()).first()
        latest_issue = BookIssue.query.filter_by(user_id=user.user_id).order_by(BookIssue.issue_date.desc()).first()

        bot_message = None
        
        if not latest_request and not latest_issue:
            bot_message = {
                'cards': [
                    {
                        'header': {
                            'title': f'Hello {user.username}',
                            'subtitle': 'You have not made any book requests or issued any books yet.',
                        },
                        'sections': [
                            {
                                'widgets': [
                                    {
                                        'textParagraph': {
                                            'text': 'Please visit our site to make a request or issue a book.'
                                        }
                                    },
                                    {
                                        'buttons': [
                                            {
                                                'textButton': {
                                                    'text': 'VISIT SITE',
                                                    'onClick': {
                                                        'openLink': {
                                                            'url': 'URL_TO_SITE'
                                                        }
                                                    }
                                                }
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        else:
            last_activity_date = max(latest_request.request_date if latest_request else datetime.min,
                                     latest_issue.issue_date if latest_issue else datetime.min)
                                     
            if last_activity_date < datetime.now() - timedelta(days=1):
                bot_message = {
                    'cards': [
                        {
                            'header': {
                                'title': f'Hello {user.username}',
                                'subtitle': 'It has been more than 24 hours since your last book request or issue.',
                            },
                            'sections': [
                                {
                                    'widgets': [
                                        {
                                            'textParagraph': {
                                                'text': 'Please visit our site to make a new request or issue a book.'
                                            }
                                        },
                                        {
                                            'buttons': [
                                                {
                                                    'textButton': {
                                                        'text': 'VISIT SITE',
                                                        'onClick': {
                                                            'openLink': {
                                                                'url': 'URL_TO_SITE'
                                                            }
                                                        }
                                                    }
                                                }
                                            ]
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                }
        
        if bot_message:
            message_headers = {'Content-Type': 'application/json; charset=UTF-8'}
            http_obj = Http()
            response = http_obj.request(
                uri=url,
                method='POST',
                headers=message_headers,
                body=dumps(bot_message),
            )
            print(response)
    
    return "Reminder is being sent successfully"

SMTP_SERVER_HOST = os.getenv('SMTP_SERVER_HOST', 'smtp.example.com')
SMTP_SERVER_PORT = int(os.getenv('SMTP_SERVER_PORT', 587))  # Default to 587 for STARTTLS
SENDER_ADDRESS = os.getenv('SENDER_ADDRESS', '21f1006130@ds.study.iitm.ac.in')
SENDER_PASSWORD = os.getenv('SENDER_PASSWORD', 'password')

def send_email(to_address, subject, message, content="text", attachment_file=None):
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_ADDRESS
        msg["To"] = to_address
        msg["Subject"] = subject

        if content == "html":
            msg.attach(MIMEText(message, "html"))
        else:
            msg.attach(MIMEText(message, "plain"))

        if attachment_file:
            with open(attachment_file, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={os.path.basename(attachment_file)}",
                )
                msg.attach(part)

        with smtplib.SMTP(host=SMTP_SERVER_HOST, port=SMTP_SERVER_PORT) as server:
            server.starttls()
            server.login(SENDER_ADDRESS, SENDER_PASSWORD)
            server.send_message(msg)

        print(f"Email sent successfully to {to_address}")
        return True
    except Exception as e:
        print(f"Failed to send email to {to_address}. Error: {str(e)}")
        return False

@celery.task
def send_reminder_via_email():
    all_users = User.query.all()
    return_date_threshold = datetime.utcnow() + timedelta(days=1)
    
    for user in all_users:
        # Fetch the BookIssue for the user
        bookissue = BookIssue.query.filter_by(user_id=user.user_id).all()
        
        # Query for books that need to be returned
        books_to_return = BookIssue.query.filter(
            BookIssue.user_id == user.user_id,
            BookIssue.return_date <= return_date_threshold
        ).all()

        # Email content for bookings
        if bookissue:
            booking_email_content = render_template_string(
                """
                <html>
                <head>
                    <style>
                        body {
                            font-family: Arial, sans-serif;
                        }
                        h2 {
                            color: #333;
                        }
                        ul {
                            list-style-type: none;
                            padding: 0;
                        }
                        li {
                            margin-bottom: 10px;
                        }
                    </style>
                </head>
                <body>
                    <h2>Your Recent Booking Details</h2>
                    <p>Hello {{ user.username }},</p>
                    <p>Here are your recent bookings:</p>
                    <ul>
                        {% for booking in bookings %}
                            <li>
                                <strong>Booking ID:</strong> {{ booking.id }}<br>
                                <strong>Event:</strong> {{ booking.show_name }}<br>
                                <strong>Date:</strong> {{ booking.booking_date }}<br>
                                <strong>Booked by:</strong> {{ booking.user_name }}<br>
                                <strong>Total Tickets:</strong> {{ booking.tickets }}
                            </li>
                            <br>
                        {% endfor %}
                    </ul>
                </body>
                </html>
                """,
                user=user,
                bookings=bookissue,
            )
        else:
            booking_email_content = None

        # Email content for books to return
        if books_to_return:
            return_email_content = render_template_string(
                """
                <html>
                <head>
                    <style>
                        body {
                            font-family: Arial, sans-serif;
                        }
                        h2 {
                            color: #333;
                        }
                        ul {
                            list-style-type: none;
                            padding: 0;
                        }
                        li {
                            margin-bottom: 10px;
                        }
                    </style>
                </head>
                <body>
                    <h2>Reminder to Return Books</h2>
                    <p>Hello {{ user.username }},</p>
                    <p>The following books need to be returned soon:</p>
                    <ul>
                        {% for book in books %}
                            <li>
                                <strong>Book:</strong> {{ book.book_name }}<br>
                                <strong>Return Date:</strong> {{ book.return_date }}<br>
                            </li>
                        {% endfor %}
                    </ul>
                </body>
                </html>
                """,
                user=user,
                books=books_to_return,
            )
        else:
            return_email_content = None

        # Send email for bookings
        if booking_email_content:
            send_email(
                to_address=user.email,
                subject="Your Recent Book Issues",
                message=booking_email_content,
                content="html"
            )
            
        # Send email for books to return
        if return_email_content:
            send_email(
                to_address=user.email,
                subject="Reminder to Return Books",
                message=return_email_content,
                content="html"
            )
    
    return "Reminder emails sent successfully"

@app.route('/send_reminder', methods=['GET'])
def trigger_send_reminder():
    task = send_reminder.apply_async()
    return jsonify({}), 202, {'Location': url_for('taskstatus', task_id=task.id)}

@app.route('/status/<task_id>')
def taskstatus(task_id):
    task = AsyncResult(task_id, app=celery)
    if task.state == 'PENDING':
        response = {
            'state': task.state,
            'current': 0,
            'total': 1,
            'status': 'Pending...'
        }
    elif task.state != 'FAILURE':
        response = {
            'state': task.state,
            'current': task.info.get('current', 0),
            'total': task.info.get('total', 1),
            'status': task.info.get('status', '')
        }
        if 'result' in task.info:
            response['result'] = task.info['result']
    else:
        response = {
            'state': task.state,
            'current': 1,
            'total': 1,
            'status': str(task.info)
        }
    
    return jsonify(response)

# Set up periodic tasks
@celery.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # Schedule the task to run every day at 5 PM (17:00)
    sender.add_periodic_task(
        crontab(hour=17, minute=0),
        send_reminder_email.s(),
        name='send_reminder_email_at_5pm',
    )

'''celery -A worker.celery worker --loglevel=info
celery -A worker.celery beat --loglevel=info'''