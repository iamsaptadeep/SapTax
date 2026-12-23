"""
wsgi.py
=======
WSGI entry-point that registers the SapTax AI chatbot blueprint
without touching app.py.
"""

from app import app
from chatbot_routes import chatbot_bp

app.register_blueprint(chatbot_bp)

if __name__ == '__main__':
    app.run(debug=True)
