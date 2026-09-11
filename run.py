"""
Local development entry point:  python run.py

Uses the development config unless FLASK_CONFIG says otherwise. In production run the
app factory with a real server instead, e.g.  gunicorn "app:create_app()"  (production config).
"""
import os

from app import create_app

app = create_app(os.environ.get('FLASK_CONFIG', 'development'))

if __name__ == '__main__':
    app.run(debug=app.debug, port=int(os.environ.get('PORT', 5000)))
