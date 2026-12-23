"""
wsgi.py
=======
WSGI entry point (Procfile: `gunicorn wsgi:app`). The /chatbot blueprint is
registered in app.py, so `gunicorn app:app` works too.
"""

from app import app

if __name__ == '__main__':
    app.run(debug=True)
