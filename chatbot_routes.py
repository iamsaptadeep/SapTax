"""
chatbot_routes.py
=================
Flask Blueprint providing the /chatbot endpoint for SapTax AI.
Register via wsgi.py — app.py is not modified.
"""

from flask import Blueprint, request, jsonify
from tax_knowledge import get_response

chatbot_bp = Blueprint('chatbot', __name__)


@chatbot_bp.route('/chatbot', methods=['POST'])
def chatbot():
    """
    POST /chatbot
    Body: {"message": "user question"}
    Returns: {"reply": "answer text"}
    """
    data = request.get_json(silent=True)
    if not data or not isinstance(data.get('message'), str):
        return jsonify({'reply': 'Please send a valid message.'}), 400

    user_message = data['message'].strip()
    if not user_message:
        return jsonify({'reply': 'Please type a question!'}), 400

    # Limit input length for safety
    if len(user_message) > 500:
        user_message = user_message[:500]

    reply = get_response(user_message)
    return jsonify({'reply': reply})
