from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class ClientSite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    base_url = db.Column(db.String(500), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_crawled_at = db.Column(db.DateTime, nullable=True)

    pages = db.relationship(
        "CrawledPage", backref="client_site", cascade="all, delete-orphan"
    )
    submissions = db.relationship(
        "Submission",
        backref="client_site",
        cascade="all, delete-orphan",
        order_by="Submission.created_at.desc()",
    )


class CrawledPage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_site_id = db.Column(db.Integer, db.ForeignKey("client_site.id"), nullable=False)
    url = db.Column(db.String(1000), nullable=False)
    title = db.Column(db.String(500))
    text_content = db.Column(db.Text)
    crawled_at = db.Column(db.DateTime, default=datetime.utcnow)


class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_site_id = db.Column(db.Integer, db.ForeignKey("client_site.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    content_text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default="pending")  # pending / complete / error
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")
    issues = db.relationship(
        "Issue", backref="submission", cascade="all, delete-orphan", order_by="Issue.id"
    )


class Issue(db.Model):
    ISSUE_TYPES = ("typo", "duplicate", "keyword_density", "awkward_phrasing")

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submission.id"), nullable=False)
    issue_type = db.Column(db.String(50), nullable=False)
    excerpt = db.Column(db.Text, nullable=False)
    suggestion = db.Column(db.Text)
    explanation = db.Column(db.Text)
