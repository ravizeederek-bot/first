from datetime import datetime, timedelta
from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from analyzer import analyze_content
from crawler import crawl_site
from extensions import db
from models import ClientSite, CrawledPage, Issue, Submission

main_bp = Blueprint("main", __name__)


def _site_display_name(url):
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _get_or_create_client_site(base_url):
    site = ClientSite.query.filter_by(base_url=base_url).first()
    if site is None:
        site = ClientSite(name=_site_display_name(base_url), base_url=base_url)
        db.session.add(site)
        db.session.commit()
    return site


def _needs_crawl(site):
    if site.last_crawled_at is None:
        return True
    stale_days = current_app.config["CRAWL_STALE_DAYS"]
    return datetime.utcnow() - site.last_crawled_at > timedelta(days=stale_days)


def _crawl_and_store(site):
    pages = crawl_site(site.base_url, max_pages=current_app.config["CRAWL_MAX_PAGES"])
    CrawledPage.query.filter_by(client_site_id=site.id).delete()
    for page in pages:
        db.session.add(
            CrawledPage(
                client_site_id=site.id,
                url=page["url"],
                title=page["title"],
                text_content=page["text"],
            )
        )
    site.last_crawled_at = datetime.utcnow()
    db.session.commit()


@main_bp.route("/")
@login_required
def index():
    return redirect(url_for("main.dashboard"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    sites = ClientSite.query.order_by(ClientSite.name).all()
    recent_submissions = (
        Submission.query.order_by(Submission.created_at.desc()).limit(15).all()
    )
    return render_template(
        "dashboard.html", sites=sites, recent_submissions=recent_submissions
    )


@main_bp.route("/submissions/new", methods=["GET", "POST"])
@login_required
def new_submission():
    sites = ClientSite.query.order_by(ClientSite.name).all()

    if request.method == "POST":
        url = request.form.get("url", "").strip()
        content_text = request.form.get("content_text", "").strip()
        force_recrawl = request.form.get("force_recrawl") == "on"

        if not url or not content_text:
            flash("Please provide both a homepage URL and the content to QA.", "error")
            return render_template("new_submission.html", sites=sites)

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        site = _get_or_create_client_site(url)

        if force_recrawl or _needs_crawl(site):
            try:
                _crawl_and_store(site)
            except Exception as exc:  # noqa: BLE001 - surfaced to the user, not swallowed
                flash(f"Crawling the site failed: {exc}", "error")
                return render_template("new_submission.html", sites=sites)

        submission = Submission(
            client_site_id=site.id, user_id=current_user.id, content_text=content_text
        )
        db.session.add(submission)
        db.session.commit()

        try:
            pages = [
                {"url": p.url, "title": p.title, "text": p.text_content}
                for p in site.pages
            ]
            issues = analyze_content(
                api_key=current_app.config["ANTHROPIC_API_KEY"],
                model=current_app.config["ANTHROPIC_MODEL"],
                client_site_name=site.name,
                knowledge_base_pages=pages,
                submitted_content=content_text,
            )
            for issue in issues:
                db.session.add(
                    Issue(
                        submission_id=submission.id,
                        issue_type=issue["issue_type"],
                        excerpt=issue["excerpt"],
                        suggestion=issue.get("suggestion", ""),
                        explanation=issue.get("explanation", ""),
                    )
                )
            submission.status = "complete"
            db.session.commit()
        except Exception as exc:  # noqa: BLE001 - surfaced to the user, not swallowed
            submission.status = "error"
            submission.error_message = str(exc)
            db.session.commit()
            flash(f"Analysis failed: {exc}", "error")

        return redirect(url_for("main.view_submission", submission_id=submission.id))

    return render_template("new_submission.html", sites=sites)


@main_bp.route("/submissions/<int:submission_id>")
@login_required
def view_submission(submission_id):
    submission = Submission.query.get_or_404(submission_id)
    return render_template("submission_result.html", submission=submission)


@main_bp.route("/clients/<int:site_id>")
@login_required
def client_history(site_id):
    site = ClientSite.query.get_or_404(site_id)
    return render_template("client_history.html", site=site)
