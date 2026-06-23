from flask import Flask, jsonify, request, render_template, session, abort, render_template_string,Response, send_from_directory
from models import User, Book, BookRequest, BookIssue, Role, db, Section, Feedback, user_roles
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from config import DevelopmentConfig
from datetime import datetime, timedelta
from flask_login import LoginManager, UserMixin, login_required, current_user,logout_user
from flask_bcrypt import Bcrypt
import logging
from io import StringIO
import pandas as pd
import mail_tasks
from worker import make_celery
from celery.result import AsyncResult
from celery.schedules import crontab
from httplib2 import Http
from flask_mail import Message , Mail
from flask_caching import Cache
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from celery.schedules import crontab, timedelta
from json import dumps
import os
import csv
import worker
import task
from sqlalchemy.orm.exc import NoResultFound

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    app.config.from_object(DevelopmentConfig)
    CORS(app)
    db.init_app(app)
    mail = Mail(app)

    # Configure app
    app.config.update(
        CELERY_BROKER_URL='redis://localhost:6379/0',
        CELERY_RESULT_BACKEND='redis://localhost:6379/0',
        CACHE_TYPE='RedisCache',  # Specify the cache type
        CACHE_REDIS_HOST='localhost',
        CACHE_REDIS_PORT=6379,
        CACHE_REDIS_DB=0,
        CACHE_REDIS_URL='redis://localhost:6379/0'
    )

    cache = Cache(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login_user'

    bcrypt = Bcrypt(app)

    # User loader function
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))


    with app.app_context():
        db.create_all()

    @app.route('/')
    def index():
        return render_template("home.html")
    
    
    # Adding roles to database
    
    def initialize_roles():
        roles = ['librarian', 'student']
        for role_name in roles:
            if not Role.query.filter_by(name=role_name).first():
                new_role = Role(name=role_name)
                db.session.add(new_role)
        db.session.commit()

    # Registering the user

    @app.route('/api/register', methods=['POST'])
    @cache.cached(timeout=120)
    def register_user():
        data = request.get_json()

        username = data.get('username')
        password = data.get('password')
        role = data.get('role')

        if not username or not password or not role:
            logger.error("Registration failed: missing fields")
            return jsonify({"error": "All fields are required"}), 400

        if role == 'librarian':
            librarian_role = Role.query.filter_by(name='librarian').first()
            if librarian_role and User.query.filter(User.roles.contains(librarian_role)).count() > 0:
                logger.error("Registration failed: librarian already registered")
                return jsonify({"error": "A librarian is already registered"}), 400

        hashed_password = generate_password_hash(password)

        new_user = User(username=username, password=hashed_password)
        try:
            db.session.add(new_user)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error registering user: {e}")
            return jsonify({"error": "Internal server error"}), 500

        user_role = Role.query.filter_by(name=role).first()
        if not user_role:
            user_role = Role(name=role)
            try:
                db.session.add(user_role)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                logger.error(f"Error adding role: {e}")
                return jsonify({"error": "Internal server error"}), 500

        new_user.roles.append(user_role)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error assigning role to user: {e}")
            return jsonify({"error": "Internal server error"}), 500

        logger.info(f"User {username} registered successfully with role {role}")
        return jsonify({"message": "User registered successfully"}), 201
    
    # Login API

    @app.route('/api/login', methods=['POST'])
    def login_user():
        data = request.get_json()
        print(f"Received data: {data}")  # Debug print

        username = data.get('username')
        password = data.get('password')
        role = data.get('role')

        if not username or not password or not role:
            return jsonify({"error": "All fields are required"}), 400

        user = User.query.filter_by(username=username).first()
        print(f"User found: {user}")  # Debug print

        if not user:
            print("User not found")  # Debug print
            return jsonify({"error": "Invalid credentials"}), 400

        print(f"Received password: {password}")  # Debug print
        print(f"Stored hashed password: {user.password}")  # Debug print

        if not check_password_hash(user.password, password):
            print("Invalid credentials")  # Debug print
            return jsonify({"error": "Invalid credentials"}), 400

        user_role = Role.query.filter_by(name=role).first()
        print(f"Role found: {user_role}")  # Debug print
        if user_role not in user.roles:
            print("Invalid role")  # Debug print
            return jsonify({"error": "Invalid role"}), 400

        session['user_id'] = user.user_id
        
        return jsonify({"message": "Login successful", "role": role}), 200
    
    
    @app.route('/api/current_user', methods=['GET'])
    def get_current_user():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        role = user.roles[0].name if user.roles else 'student'
        return jsonify({'username': user.username, 'role': role})


    '''@app.route('/api/registered_students', methods=['GET'])
    def get_registered_students():
        try:
            # Get the role ID for the "Student" role
            student_role = Role.query.filter_by(name='Student').first()
            if not student_role:
                return jsonify({'error': 'Student role not found'}), 404
            
            # Query to get the count of registered users with the "Student" role
            count = db.session.query(User).join(user_roles).filter(user_roles.c.role_id == student_role.role_id).count()
            return jsonify({'count': count})
        except Exception as e:
            print(f'Error fetching registered students count: {e}')
            return jsonify({'error': 'Error fetching data'}), 500'''
    
    @app.route('/api/registered_students', methods=['GET'])
    @cache.cached(timeout=120)
    def get_registered_students():
        try:
            student_role = Role.query.filter_by(name='student').first()
            if not student_role:
                return jsonify({"count": 0})
            count = User.query.filter(User.roles.any(Role.role_id == student_role.role_id)).count()
            return jsonify({"count": count})
        except Exception as e:
            print(f"Error fetching registered students: {e}")
            return jsonify({"error": "Internal server error"}), 500

    @app.route('/api/all_books', methods=['GET'])
    @cache.cached(timeout=120)
    def get_all_books():
        try:
            # Query all books from the database using session.get
            books = db.session.query(Book).all()
            
            # Prepare the response data
            books_list = [
                {
                    'book_id': book.book_id,
                    'book_name': book.book_name,
                    'section_id': book.section_id,
                    'authors': book.authors,
                    'publish_year': book.publish_year,
                    'description': book.description,
                    'status': book.status,
                    'view_book': book.view_book,
                    'ratings': book.ratings
                }
                for book in books
            ]
            
            return jsonify({'books': books_list}), 200
        except Exception as e:
            return jsonify({'error': f'An error occurred: {str(e)}'}), 500    
    
    @app.route('/api/pending_approvals', methods=['GET'])
    
    def get_pending_approvals():
        try:
            # Query to get the count of pending book requests
            count = BookRequest.query.filter_by(is_approved=False).count()
            return jsonify({'count': count})
        except Exception as e:
            print(f'Error fetching pending approvals count: {e}')
            return jsonify({'error': 'Error fetching data'}), 500

    @app.route('/api/available_books', methods=['GET'])
    
# @login_required
    def get_available_books():
        try:
            available_books = Book.query.filter_by(status='available').all()
            available_books_count = len(available_books)
            
            # Prepare a list of books with relevant details
            books_data = [{
                'book_id': book.book_id,
                'book_name': book.book_name,
                'section_id': book.section_id,
                'authors': book.authors,
                'publish_year': book.publish_year,
                'description': book.description,
                'status': book.status,
                'view_book': book.view_book,
                'ratings': book.ratings
            } for book in available_books]
            
            return jsonify(count=available_books_count, books=books_data), 200
        except Exception as e:
            return jsonify(error=str(e)), 500

    @app.route('/api/count_issued_books', methods=['GET'])
    # @login_required
    def count_issued_books():
        try:
            issued_books_count = BookIssue.query.filter_by(is_approved=True).count()
            return jsonify(count=issued_books_count), 200
        except Exception as e:
            return jsonify(error=str(e)), 500

    @app.route('/api/book_requests', methods=['GET'])
    @cache.cached(timeout=120)
    #@login_required
    def get_book_requests():
        try:
            requests = BookRequest.query.all()
            requests_data = [{'request_id': r.request_id, 'user': {'username': r.user.username}, 'book': {'book_name': r.book.book_name}} for r in requests]
            return jsonify(requests=requests_data), 200
        except Exception as e:
            return jsonify(error=str(e)), 500

    @app.route('/api/approve_request/<int:request_id>', methods=['POST'])
    def approve_request(request_id):
        try:
            
            book_request = db.session.get(BookRequest, request_id)

            if book_request:
                book_request.is_approved = True
                book = db.session.get(Book, book_request.book_id)
                if book:
                # Update the book status to "Issued"
                    book.status = 'Issued'
                book_issue = BookIssue(
                    user_id=book_request.user_id,
                    book_id=book_request.book_id,
                    issue_date=datetime.now(),
                    return_date=datetime.now() + timedelta(days=7),
                    is_approved=True
                )
                db.session.add(book_issue)
                db.session.commit()
                return jsonify(success=True), 200
            return jsonify(error="Request not found"), 404
        except Exception as e:
            return jsonify(error=str(e)), 500

    @app.route('/api/revoke_request/<int:request_id>', methods=['POST'])
    # @login_required
    def revoke_request(request_id):
        try:
            request = db.session.get(BookRequest, request_id)
            if request:
                book = db.session.get(Book, request.book_id)
                if book:
                # Update the book status to "available"
                    book.status = 'available'
                db.session.delete(request)
                db.session.commit()
                return jsonify(success=True), 200
            return jsonify(error="Request not found"), 404
        except Exception as e:
            return jsonify(error=str(e)), 500
        
    @app.route('/api/delete_request/<int:request_id>', methods=['DELETE'])
    def delete_request(request_id):
        try:
            # Check if the user is logged in
            user_id = session.get('user_id')
            if not user_id:
                return jsonify({'error': 'Unauthorized access'}), 401
            
            # Fetch the current user from the database
            current_user = User.query.get(user_id)
            if not current_user:
                return jsonify({'error': 'User not found'}), 404
            
            # Fetch the book request by its ID
            book_request = BookRequest.query.get(request_id)
            
            # If the request doesn't exist, return a 404 response
            if not book_request:
                return jsonify({'error': 'Request not found'}), 404
            
            # Optional: Check if the current user is authorized to delete this request
            # You can customize the condition below based on your application's rules
            if not current_user.has_role('librarian'):  # Assuming 'librarian' is a role with delete permissions
                return jsonify({'error': 'Permission denied'}), 403
            
            # Delete the request from the database
            db.session.delete(book_request)
            db.session.commit()

            # Return a success response
            return jsonify({'message': f'Request {request_id} deleted successfully'}), 200
        
        except Exception as e:
            # Handle any errors that occur
            db.session.rollback()
            return jsonify({'error': f'Error deleting request: {str(e)}'}), 500

    @app.route('/api/logout', methods=['POST'])
    #@login_required
    def logout():
        try:
            # Flask-Login logout
            logout_user()
            # Manually removing the user_id from session
            session.pop('user_id', None)
            return jsonify(success=True, message='Logged out successfully'), 200
        except Exception as e:
            return jsonify(error=str(e)), 500
        

    #APIs for issued_books.js

    @app.route('/api/revoke_issue/<int:issue_id>', methods=['POST'])
    def revoke_issue(issue_id):
        try:
            # Retrieve the book issue using db.session.query()
            issue = db.session.query(BookIssue).get(issue_id)
            
            if not issue:
                return jsonify({'error': 'Issue not found'}), 404

            # Delete the issue from the database
            db.session.delete(issue)
            db.session.commit()

            return jsonify({'message': 'Issue revoked successfully'}), 200
        
        except NoResultFound:
            # Handle case where no matching record is found
            db.session.rollback()
            return jsonify({'error': 'No matching issue found'}), 404
        
        except Exception as e:
            # Handle any other exceptions
            db.session.rollback()
            return jsonify({'error': f'An unexpected error occurred: {str(e)}'}), 500
        
    @app.route('/api/issued_books', methods=['GET'])
    # @login_required
    def get_issued_books():
        try:
            now = datetime.now()
            overdue_issues = BookIssue.query.filter(
                BookIssue.return_date < now,
                BookIssue.is_approved.is_(True)
            ).all()

            for issue in overdue_issues:
                db.session.delete(issue)
            db.session.commit()

            issues = BookIssue.query.all()
            grouped_issues = {}

            for issue in issues:
                student_id = issue.user.user_id
                if student_id not in grouped_issues:
                    grouped_issues[student_id] = {
                        'student': {
                            'id': issue.user.user_id,
                            'username': issue.user.username
                        },
                        'books': []
                    }
                grouped_issues[student_id]['books'].append({
                    'id': issue.issue_id,
                    'book_name': issue.book.book_name,
                    'issue_date': issue.issue_date.isoformat(),
                    'return_date': issue.return_date.isoformat() if issue.return_date else None
                })

            return jsonify({'students': list(grouped_issues.values())}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500

        

    # API for Manage_Books.js

    #List Books

    @app.route('/api/books', methods=['GET'])
    def get_books():
        books = Book.query.all()
        books_data = [
            {
                'book_id': book.book_id,
                'book_name': book.book_name,
                'section_id': book.section_id,
                'authors': book.authors,
                'publish_year': book.publish_year,
                'status': book.status,
                'description': book.description,
                'cover_page': book.cover_page,
                'view_book': book.view_book
            }
            for book in books
        ]
        return jsonify({'books': books_data})


    @app.route('/api/books', methods=['POST'])
    # @login_required
    def add_book():
        data = request.json
        required_fields = ['book_name', 'section_id', 'authors', 'publish_year', 'status', 'description', 'cover_page', 'view_book']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400

        new_book = Book(
            book_name=data['book_name'],
            section_id=data['section_id'],
            authors=data['authors'],
            publish_year=data['publish_year'],
            status=data['status'],
            description=data['description'],
            cover_page=data['cover_page'],
            view_book=data['view_book']
        )
        db.session.add(new_book)
        db.session.commit()

        return jsonify({
            'book_id': new_book.book_id,
            'book_name': new_book.book_name,
            'section_id': new_book.section_id,
            'authors': new_book.authors,
            'publish_year': new_book.publish_year,
            'status': new_book.status,
            'description': new_book.description,
            'cover_page': new_book.cover_page,
            'view_book': new_book.view_book
        }), 201

    @app.route('/api/books/<int:book_id>', methods=['PUT'])
    # @login_required
    def update_book(book_id):
        data = request.json
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({'error': 'Book not found'}), 404

        book.book_name = data['book_name']
        book.section_id = data['section_id']
        book.authors = data['authors']
        book.publish_year = data['publish_year']
        book.status = data['status']
        book.description = data['description']
        book.cover_page = data['cover_page']
        book.view_book = data['view_book']
        db.session.commit()

        return jsonify({
            'book_id': book.book_id,
            'book_name': book.book_name,
            'section_id': book.section_id,
            'authors': book.authors,
            'publish_year': book.publish_year,
            'status': book.status,
            'description': book.description,
            'cover_page': book.cover_page,
            'view_book': book.view_book
        })
    
    '''@app.route('/api/books', methods=['POST', 'PUT'])
    def save_book():
        data = request.json
        if request.method == 'POST':
            # Check if required fields are present
            required_fields = ['book_name', 'section_id', 'authors', 'publish_year', 'status', 'description', 'cover_page', 'view_book']
            if not all(field in data for field in required_fields):
                return jsonify({'error': 'Missing required fields'}), 400

            new_book = Book(
                book_name=data['book_name'],
                section_id=data['section_id'],
                authors=data['authors'],
                publish_year=data['publish_year'],
                status=data['status'],
                description=data['description'],
                cover_page=data['cover_page'],
                view_book=data['view_book']
            )
            db.session.add(new_book)
            db.session.commit()
            
            return jsonify({
                'book_id': new_book.book_id,
                'book_name': new_book.book_name,
                'section_id': new_book.section_id,
                'authors': new_book.authors,
                'publish_year': new_book.publish_year,
                'status': new_book.status,
                'description': new_book.description,
                'cover_page': new_book.cover_page,
                'view_book': new_book.view_book
            }), 201
        else:
            book_id = data['book_id']
            book = db.session.get(Book, book_id)
            if not book:
                return jsonify({'error': 'Book not found'}), 404
            book.book_name = data['book_name']
            book.section_id = data['section_id']
            book.authors = data['authors']
            book.publish_year = data['publish_year']
            book.status = data['status']
            book.description = data['description']
            book.cover_page = data['cover_page']
            book.view_book = data['view_book']
            db.session.commit()
            
            return jsonify({
                'book_id': book.book_id,
                'book_name': book.book_name,
                'section_id': book.section_id,
                'authors': book.authors,
                'publish_year': book.publish_year,
                'status': book.status,
                'description': book.description,
                'cover_page': book.cover_page,
                'view_book': book.view_book
            })'''

    
    #List Sections
    @app.route('/api/sections', methods=['GET'])
    def get_sections():
        sections = Section.query.all()
        sections_list = [{'section_id': section.section_id, 'section_name': section.section_name, 'section_description': section.section_description} for section in sections]
        return jsonify({'sections': sections_list})
    
    #Search Books
    @app.route('/api/search_books', methods=['GET'])
    def search_books():
        query = request.args.get('query', '')
        books = Book.query.filter(
            (Book.book_name.like(f'%{query}%')) |
            (Book.authors.like(f'%{query}%')) |
            (Section.section_name.like(f'%{query}%'))
        ).all()
        books_list = []
        for book in books:
            book_data = {
                'book_id': book.book_id,
                'book_name': book.book_name,
                'section': {
                    'section_id': book.section.section_id,
                    'section_name': book.section.section_name,
                },
                'authors': book.authors,
                'publish_year': book.publish_year,
                'status': book.status,
                'description': book.description,
                'cover_page': book.cover_page,
                'view_book': book.view_book,
            }
            books_list.append(book_data)
        return jsonify({'books': books_list})
    

    # Delete Book
    @app.route('/api/books/<int:book_id>', methods=['DELETE'])
    def delete_book(book_id):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({'error': 'Book not found'}), 404
        db.session.delete(book)
        db.session.commit()
        return jsonify({'success': True})

    '''#Add/Edit Section
    @app.route('/api/sections', methods=['POST', 'PUT'])
    def save_section():
        data = request.json
        if request.method == 'POST':
            new_section = Section(
                section_name=data['section_name'],
                section_description=data['section_description']
            )
            db.session.add(new_section)
        else:
            section = db.session.get(Section, data['section_id'])  # Updated
            if not section:
                return jsonify({'error': 'Section not found'}), 404
            section.section_name = data['section_name']
            section.section_description = data['section_description']
        db.session.commit()
        return jsonify({'success': True})'''
    
    # Add Section
    @app.route('/api/sections', methods=['POST'])
    def add_section():
        data = request.json
        required_fields = ['section_name', 'section_description']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400

        new_section = Section(
            section_name=data['section_name'],
            section_description=data['section_description']
        )
        db.session.add(new_section)
        db.session.commit()

        return jsonify({
            'section_id': new_section.section_id,
            'section_name': new_section.section_name,
            'section_description': new_section.section_description
        }), 201

    # Update Section
    @app.route('/api/sections/<int:section_id>', methods=['PUT'])
    def update_section(section_id):
        data = request.json
        section = db.session.get(Section, section_id)
        if not section:
            return jsonify({'error': 'Section not found'}), 404

        section.section_name = data['section_name']
        section.section_description = data['section_description']
        db.session.commit()

        return jsonify({
            'section_id': section.section_id,
            'section_name': section.section_name,
            'section_description': section.section_description
        })
    
    #Delete Section
    @app.route('/api/sections/<int:section_id>', methods=['DELETE'])
    def delete_section(section_id):
        section = db.session.get(Section, section_id)  # Updated
        if not section:
            return jsonify({'error': 'Section not found'}), 404
        db.session.delete(section)
        db.session.commit()
        return jsonify({'success': True})
    
    # Getting feedback for librarian
    @app.route('/api/books/<int:book_id>/feedback', methods=['GET'])
    def get_book_feedback(book_id):
        feedback = Feedback.query.filter_by(book_id=book_id).all()
        book = db.session.get(Book, book_id)
        feedback_list = []
        for fb in feedback:
            feedback_list.append({
                'feedback_id': fb.feedback_id,
                'user': {
                    'user_id': fb.user.user_id,
                    'username': fb.user.username
                },
                'rating': fb.rating,
                'comment': fb.comment,
                'created_at': fb.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        return jsonify({
            'feedback': feedback_list,
            'book_name': book.book_name
        })

    
    #API for issued_books.js
    
    '''# Fetch student profile and issued books
    @app.route('/api/student-profile/<int:student_id>', methods=['GET'])
    def get_students_profile(student_id):
        student = User.query.get_or_404(student_id)
        books = BookIssue.query.filter_by(user_id=student.user_id).all()
        books_list = [
            {
                'id': book.issue_id,
                'book_name': book.book.book_name,
                'issue_date': book.issue_date,
                'return_date': book.return_date
            } for book in books
        ]
        student_data = {
            'id': student.user_id,
            'username': student.username,
            'email': student.password,  
            'books': books_list
        }
        return jsonify({'student': student_data})'''
    
    @app.route('/api/student-profile/<int:student_id>', methods=['GET'])
    def get_students_profile(student_id):
        try:
            student = User.query.get(student_id)
            if not student:
                return jsonify({'error': 'Student not found'}), 404
            issued_books = BookIssue.query.filter_by(user_id=student.user_id, is_approved=True).all()
            books = [{'id': book.book_id, 'book_name': book.book.book_name, 'issue_date': book.issue_date, 'return_date': book.return_date} for book in issued_books]
            student_data = {
                'username': student.username,
                #'email': student.email,
                'books': books
            }
            return jsonify({'student': student_data})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    '''# Revoke access to a book
    @app.route('/api/books/<int:book_id>/revoke', methods=['POST'])
    def revoke_book_access(book_id):
        book_issue = BookIssue.query.get_or_404(book_id)
        db.session.delete(book_issue)
        db.session.commit()
        return jsonify({'message': 'Book access revoked successfully'})'''
    @app.route('/api/books/<int:book_id>/revoke', methods=['POST'])
    def revoke_book_access(book_id):
        try:
            # Find the book issue entry
            book_issue = BookIssue.query.filter_by(book_id=book_id, is_approved=True).first()
            
            if book_issue:
                # Delete the book issue entry
                db.session.delete(book_issue)

                # Update the book status to "available"
                book = Book.query.get(book_id)
                if book:
                    book.status = 'available'
                
                # Commit the changes
                db.session.commit()
                return jsonify({'message': 'Book access revoked and status updated to available'})
            else:
                return jsonify({'error': 'Book issue not found'}), 404
        except Exception as e:
            return jsonify({'error': str(e)}), 500


    @app.route('/api/student/<int:student_id>', methods=['DELETE'])
    def delete_student_profile(student_id):
        try:
            student = User.query.get(student_id)
            if not student:
                return jsonify({'error': 'Student not found'}), 404

            # Delete related data
            BookIssue.query.filter_by(user_id=student.user_id).delete()
            BookRequest.query.filter_by(user_id=student.user_id).delete()
            Feedback.query.filter_by(user_id=student.user_id).delete()

            db.session.delete(student)
            db.session.commit()
            return jsonify({'message': 'Student profile deleted successfully'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    #API for librarian_profile.js

    @app.route('/api/librarian_profile', methods=['GET'])
    def get_librarian_profile():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        librarian_data = {
            'id': user.user_id,
            'username': user.username
        }
        return jsonify({'librarian': librarian_data})
    
    @app.route('/api/librarian_profile/<int:user_id>', methods=['PUT'])
    def update_librarian_profile(user_id):
        user_id_session = session.get('user_id')
        if not user_id_session:
            return jsonify({'error': 'Unauthorized'}), 401

        if user_id_session != user_id:
            return jsonify({'error': 'Forbidden'}), 403

        data = request.get_json()
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        user.username = data.get('username', user.username)
        if 'password' in data and data['password']:
            user.password = generate_password_hash(data['password'])
        db.session.commit()

        librarian_data = {
            'id': user.user_id,
            'username': user.username
        }
        return jsonify({'librarian': librarian_data})

    
    @app.route('/api/librarian_profile/<int:user_id>', methods=['DELETE'])
    def delete_librarian_profile(user_id):
        session_user_id = session.get('user_id')
        if not session_user_id or session_user_id != user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        db.session.delete(user)
        db.session.commit()
        session.pop('user_id', None)  # Clear the session since the user is deleted
        return jsonify({'message': 'Librarian profile deleted successfully'})


    #API For student_dashboard.js

    '''@app.route('/api/student_issued_books', methods=['GET'])
    @login_required
    def get_student_issued_books():
        try:
            user_id = current_user.user_id
            # Fetch all issued books for the current user
            issued_books = BookIssue.query.filter_by(user_id=user_id).all()
            
            # Prepare the list of books with their details
            books = []
            for issue in issued_books:
                # Use session.get to fetch the book details
                book = db.session.get(Book, issue.book_id)
                if book:
                    books.append({
                        'book_id': book.book_id,
                        'book_name': book.book_name,
                        'issue_date': issue.issue_date,
                        'return_date': issue.return_date,
                        'is_approved': issue.is_approved
                    })
            
            # Return the list of books as JSON
            return jsonify(books)
        except Exception as e:
            # Handle unexpected errors
            return jsonify(error=str(e)), 500'''
    
    @app.route('/api/student_issued_books', methods=['GET'])
    def student_issued_books():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'message': 'Not logged in.'}), 401
        issues = BookIssue.query.filter_by(user_id=user_id, is_approved=True).all()
        books = [
            {
                'book_id': issue.book.book_id,
                'book_name': issue.book.book_name,
                'issue_date': issue.issue_date,
                'return_date': issue.return_date,
                'view_book': issue.book.view_book 
            }
            for issue in issues
        ]
        return jsonify({'books': books}), 200

    @app.route('/api/student_search_books', methods=['GET'])
    def student_search_books():
        query = request.args.get('query', '')
        
        books = db.session.query(Book).join(Section).filter(
            (Book.book_name.ilike(f'%{query}%')) |
            (Book.authors.ilike(f'%{query}%')) |
            (Section.section_name.ilike(f'%{query}%'))
        ).filter(Book.status == 'available').all()
        
        books_list = [
            {
                'book_id': book.book_id,
                'book_name': book.book_name,
                'authors': book.authors
            } for book in books
        ]
        
        return jsonify({'books': books_list})

    @app.route('/api/add_to_cart', methods=['POST'])
    def add_to_cart():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'message': 'Not logged in.'}), 401
        data = request.json
        book_id = data.get('book_id')
        book_request = BookRequest(user_id=user_id, book_id=book_id)
        db.session.add(book_request)
        db.session.commit()
        return jsonify({'message': 'Book added to cart successfully.'}), 200


    '''@app.route('/api/cart', methods=['GET'])
    @login_required
    def view_cart():
        try:
            # Access the currently logged-in user
            user = current_user
            
            # Ensure user is properly fetched and not a response object
            if not user or not hasattr(user, 'user_id'):
                return jsonify(error="User not found"), 404
            
            # Fetch cart items for the user
            cart = BookRequest.query.filter_by(user_id=user.user_id, is_approved=False).all()
            
            # Prepare the list of books in the cart
            cart_items = [{
                'request_id': item.id,
                'book_id': item.book_id,
                'book_name': Book.query.get(item.book_id).book_name,
                'request_date': item.request_date
            } for item in cart]
            
            return jsonify(cart_items)
        except Exception as e:
            return jsonify(error=str(e)), 500

    @app.route('/api/cart/<int:book_id>', methods=['DELETE'])
    @login_required
    def remove_from_cart(book_id):
        user = get_current_user()
        if user:
            cart_item = BookRequest.query.filter_by(user_id=user.user_id, book_id=book_id, is_approved=False).first()
            if cart_item:
                db.session.delete(cart_item)
                db.session.commit()
                return jsonify({'message': 'Book removed from cart'})
        return jsonify({'error': 'Unauthorized'}), 401

    @app.route('/api/proceed_for_approval', methods=['POST'])
    @login_required
    def proceed_for_approval():
        try:
            # Access the currently logged-in user
            user = current_user
            
            # Ensure user is properly fetched and not a response object
            if not user or not hasattr(user, 'user_id'):
                return jsonify(error="User not found"), 404
            
            # Fetch cart items for the user
            cart_items = BookRequest.query.filter_by(user_id=user.user_id, is_approved=False).all()
            
            # Process approval (example: updating records)
            for item in cart_items:
                item.is_approved = True
            db.session.commit()
            
            return jsonify(success=True), 200
        except Exception as e:
            return jsonify(error=str(e)), 500'''
    
    @app.route('/api/student_issued_books/<int:book_id>/return', methods=['POST'])
    def return_book(book_id):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'message': 'Not logged in.'}), 401
        issue = BookIssue.query.filter_by(book_id=book_id, user_id=user_id, is_approved=True).first()
        if not issue:
            return jsonify({'message': 'Book not issued.'}), 404
        db.session.delete(issue)
        book = db.session.get(Book, book_id)
        book.status = 'available'
        db.session.commit()
        return jsonify({'message': 'Book returned successfully.'}), 200
    
    @app.route('/api/view_book/<int:book_id>', methods=['GET'])
    def view_book(book_id):
        try:
            # Using session.get to fetch the book
            book = db.session.get(Book, book_id)
            if not book:
                return jsonify({'message': 'Book not found.'}), 404
            
            book_details = {
                'book_id': book.book_id,
                'cover_page': book.cover_page,
                'book_name': book.book_name,
                'authors': book.authors,
                'publish_year': book.publish_year,
                'description': book.description,
                'status': book.status,
                'view_book': book.view_book,
                'section': book.section.section_name,
                'ratings': book.ratings
            }
            return jsonify(book_details), 200
        
        except Exception as e:
            return jsonify({'message': str(e)}), 500

    @app.route('/api/notifications', methods=['GET'])
    def get_notifications():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        notifications = []
        book_requests = BookRequest.query.filter_by(user_id=user_id).all()
        for request in book_requests:
            if request.is_approved:
                notifications.append({'id': request.request_id, 'message': f'Your request for {request.book.book_name} has been approved.'})
            else:
                notifications.append({'id': request.request_id, 'message': f'Your request for {request.book.book_name} is pending approval.'})
        book_issues = BookIssue.query.filter_by(user_id=user_id).all()
        for issue in book_issues:
            if not issue.is_approved:
                notifications.append({'id': issue.issue_id, 'message': f'Your issued book {issue.book.book_name} has been revoked.'})
        return jsonify({'notifications': notifications})
    
    @app.route('/api/student/profile', methods=['GET'])
    def get_student_profile():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        student = db.session.get(User, user_id)
        if not student:
            return jsonify({'error': 'User not found'}), 404

        student_data = {
            'id': student.user_id,
            'username': student.username,
            'roles': [role.name for role in student.roles],
            'active': student.active
        }
        return jsonify(student_data)

    @app.route('/api/student/profile', methods=['PUT'])
    def update_student_profile():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        student = db.session.get(User, user_id)
        if not student:
            return jsonify({'error': 'User not found'}), 404

        data = request.json
        student.username = data.get('username', student.username)
        student.active = data.get('active', student.active)
        db.session.commit()
        return jsonify({'message': 'Profile updated successfully'})

    @app.route('/api/student/issued_books/<int:issue_id>/return', methods=['POST'])
    def return_issued_book(issue_id):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        book_issue = BookIssue.query.get(issue_id)
        if not book_issue or book_issue.user_id != user_id:
            return jsonify({'error': 'Book issue not found'}), 404

        db.session.delete(book_issue)
        db.session.commit()
        return jsonify({'message': 'Book returned successfully'})
    
    @app.route('/api/feedback', methods=['POST'])
    def provide_feedback():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401
        data = request.get_json()
        book_id = data.get('book_id')
        rating = data.get('rating')
        comment = data.get('comment', '')

        feedback = Feedback(user_id=user_id, book_id=book_id, rating=rating, comment=comment)
        db.session.add(feedback)
        db.session.commit()

        return jsonify({"message": "Feedback submitted successfully."})


    @app.route('/api/feedback/<int:book_id>', methods=['GET'])
    #@login_required
    def get_feedback(book_id):
        feedbacks = Feedback.query.filter_by(book_id=book_id).all()
        feedback_list = [
            {
                "feedback_id": fb.feedback_id,
                "user": {
                    "user_id": fb.user.user_id,
                    "username": fb.user.username
                },
                "rating": fb.rating,
                "comment": fb.comment,
                "created_at": fb.created_at
            }
        for fb in feedbacks]

        return jsonify({"feedback": feedback_list})

    '''@app.route('/api/student/profile', methods=['GET'])
    #@login_required
    def get_profile():
        user = User.query.get(current_user.user_id)
        profile = {
            'username': user.username,
            'active': user.active
        }
        return jsonify(profile)

    @app.route('/api/student/profile', methods=['PUT'])
    #@login_required
    def update_profile():
        data = request.json
        user = User.query.get(current_user.user_id)
        user.username = data.get('username', user.username)
        user.active = data.get('active', user.active)
        db.session.commit()
        return jsonify({'message': 'Profile updated successfully.'})

    @app.route('/api/student/profile', methods=['DELETE'])
    #@login_required
    def delete_profile():
        user = User.query.get(current_user.user_id)
        db.session.delete(user)
        db.session.commit()
        logout_user()
        return jsonify({'message': 'Profile deleted successfully.'})'''
    
    @app.route('/api/students_with_issued_books', methods=['GET'])
    def get_students_with_issued_books():
        student_role = Role.query.filter_by(name='student').first()
        if not student_role:
            return jsonify({'error': 'Student role not found.'}), 404

        students = User.query.filter(User.roles.contains(student_role)).all()
        students_with_issued_books = []

        for student in students:
            issued_books_count = BookIssue.query.filter_by(user_id=student.user_id).count()
            students_with_issued_books.append({
                'user_id': student.user_id,
                'username': student.username,
                'issuedBooksCount': issued_books_count
            })

        return jsonify({'students': students_with_issued_books})


    #API for Student Profile
    @app.route('/api/student_profile', methods=['GET'])
    def getstudent_profile():
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        student_data = {
            'id': user.user_id,
            'username': user.username
        }
        return jsonify({'student': student_data})

    @app.route('/api/student_profile/<int:user_id>', methods=['PUT'])
    def updatestudent_profile(user_id):
        user_id_session = session.get('user_id')
        if not user_id_session:
            return jsonify({'error': 'Unauthorized'}), 401

        if user_id_session != user_id:
            return jsonify({'error': 'Forbidden'}), 403

        data = request.get_json()
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        if 'password' in data and data['password']:
            user.password = generate_password_hash(data['password'])
        db.session.commit()

        student_data = {
            'id': user.user_id,
            'username': user.username
        }
        return jsonify({'student': student_data})

    @app.route('/api/student_profile/<int:user_id>', methods=['DELETE'])
    def deletestudent_profile(user_id):
        session_user_id = session.get('user_id')
        if not session_user_id or session_user_id != user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Manually delete feedbacks related to the user before deleting the user
        db.session.query(Feedback).filter_by(user_id=user_id).delete()
        db.session.delete(user)
        db.session.commit()
        session.pop('user_id', None)  # Clear the session since the user is deleted
        return jsonify({'message': 'Student profile deleted successfully'})


    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
