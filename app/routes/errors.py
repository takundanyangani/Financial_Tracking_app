from flask import render_template
from flask_wtf.csrf import CSRFError
from app import db

ERROR_PAGES = {
    400: ('Bad request', "That request didn't work", 'Please go back, refresh the page and try again.'),
    403: ('Access denied', "You don't have access to this page", 'If you think this is a mistake, sign in again.'),
    404: ('Page not found', "We couldn't find that page",
          'The link may be broken, or the record may have been deleted.'),
    405: ('Method not allowed', "That action isn't available here", 'Please use the buttons on the page instead.'),
    429: ('Too many requests', 'Please slow down', 'Wait a few minutes, then try again.'),
    500: ('Server error', 'Something went wrong on our side', 'Please try again in a moment.'),
}


def render_error(code, message=None):
    title, heading, default_message = ERROR_PAGES[code]
    return render_template('errors/error.html', code=code, title=title, heading=heading,
                           message=message or default_message), code


def register_error_handlers(app):
    @app.errorhandler(CSRFError)
    def csrf_error(e):
        return render_error(400, 'Your form expired or came from another site. Go back, refresh the page and try again.')

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()  # leave the database session usable for the error page
        return render_error(500)

    for code in (400, 403, 404, 405, 429):
        app.register_error_handler(code, lambda e, code=code: render_error(code))
