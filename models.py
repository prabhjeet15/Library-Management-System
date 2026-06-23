from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

db = SQLAlchemy()

user_roles = db.Table('user_roles',
    db.Column('user_id', db.Integer, db.ForeignKey('users.user_id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('roles.role_id'), primary_key=True)
)

class Role(db.Model):
    __tablename__ = 'roles'
    role_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f'<Role {self.name}>'

class RoleMixin:
    def has_role(self, role_name):
        return role_name in [role.name for role in self.roles]

    def add_role(self, role):
        if not self.has_role(role.name):
            self.roles.append(role)

class User(db.Model, RoleMixin):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    active = db.Column(db.Boolean(), default=True)
    roles = db.relationship('Role', secondary=user_roles, backref='users')

    def __init__(self, username, password):
        self.username = username
        self.password = password

    def __repr__(self):
        return f'<User {self.username}>'

class Section(db.Model):
    __tablename__ = 'sections'
    section_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    section_name = db.Column(db.String(100), nullable=False)
    section_description = db.Column(db.String)
    books = db.relationship('Book', backref='section', lazy=True)

    def __init__(self, section_name, section_description):
        self.section_name = section_name
        self.section_description = section_description

    def __repr__(self):
        return f'<Section {self.section_name}>'

class Book(db.Model):
    __tablename__ = 'books'
    book_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cover_page = db.Column(db.String(200))
    book_name = db.Column(db.String(200), nullable=False)
    section_id = db.Column(db.Integer, db.ForeignKey('sections.section_id'), nullable=False)
    authors = db.Column(db.String(200))
    publish_year = db.Column(db.Integer)
    description = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(100), nullable=False, default='available')
    view_book = db.Column(db.String(200), nullable=False)
    ratings = db.Column(db.Integer, default=0)
    feedbacks = db.relationship('Feedback', back_populates='book', overlaps="book_feedback,feedbacks")

    def __init__(self, cover_page, book_name, section_id, authors, publish_year, description, view_book, status='available'):
        self.cover_page = cover_page
        self.book_name = book_name
        self.section_id = section_id
        self.authors = authors
        self.publish_year = publish_year
        self.description = description
        self.view_book = view_book
        self.status = status

    def __repr__(self):
        return f'<Book {self.book_name}>'

class BookRequest(db.Model):
    __tablename__ = 'book_requests'
    request_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    request_date = db.Column(db.DateTime, default=datetime.now)
    is_approved = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='book_requests', lazy=True)
    book = db.relationship('Book', backref='book_requests_rel', lazy=True, cascade='save-update')

    def __init__(self, user_id, book_id):
        self.user_id = user_id
        self.book_id = book_id

    def __repr__(self):
        return f'<BookRequest {self.request_id}>'

class BookIssue(db.Model):
    __tablename__ = 'book_issues'
    issue_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.now)
    return_date = db.Column(db.DateTime, default=lambda: datetime.now() + timedelta(days=7))
    is_approved = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='book_issues', lazy=True, cascade='save-update')
    book = db.relationship('Book', backref='book_issues_rel', lazy=True,cascade='save-update')

    def __init__(self, user_id, book_id, issue_date, return_date, is_approved=False):
        self.user_id = user_id
        self.book_id = book_id
        self.issue_date = issue_date
        self.return_date = return_date
        self.is_approved = is_approved

    def __repr__(self):
        return f'<BookIssue {self.issue_id}>'

class Feedback(db.Model):
    __tablename__ = 'feedbacks'
    feedback_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref='feedbacks', lazy=True)
    book = db.relationship('Book', back_populates='feedbacks')

    def __init__(self, user_id, book_id, rating, comment=None):
        self.user_id = user_id
        self.book_id = book_id
        self.rating = rating
        self.comment = comment


    def __repr__(self):
        return f'<Feedback {self.feedback_id}>'
