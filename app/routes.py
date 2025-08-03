from flask import Blueprint, request, jsonify, redirect
from .models import URL
from .utils import generate_short_code, is_valid_url
from .db import db
from sqlalchemy.exc import IntegrityError

url_blueprint = Blueprint('url_shortener', __name__)

# Shorten URL
# @url_blueprint.route('/api/shorten', methods=['POST'])
# def shorten_url():
#     data = request.get_json()
#     original_url = data.get('url')

#     if not original_url or not is_valid_url(original_url):
#         return jsonify({'error': 'Invalid or missing URL'}), 400

#     short_code = generate_short_code()

#     # Check for collisions
#     while URL.query.filter_by(short_code=short_code).first():
#         short_code = generate_short_code()

#     short_url = URL(original_url=original_url, short_code=short_code)
#     db.session.add(short_url)
#     db.session.commit()

# from sqlalchemy.exc import IntegrityError

# @url_blueprint.route('/api/shorten', methods=['POST'])
# def shorten_url():
#     data = request.get_json()
#     original_url = data.get('url')

#     if not original_url or not is_valid_url(original_url):
#         return jsonify({'error': 'Invalid or missing URL'}), 400

#     # Try inserting with a unique short code — retry if collision
#     for _ in range(5):  # retry up to 5 times
#         short_code = generate_short_code()
#         new_url = URL(original_url=original_url, short_code=short_code)

#         try:
#             db.session.add(new_url)
#             db.session.commit()
#             return jsonify({
#                 'short_code': short_code,
#                 'short_url': f"http://localhost:5000/{short_code}"
#             }), 201
#         except IntegrityError:
#             db.session.rollback()  # must rollback on IntegrityError
#             continue

#     return jsonify({'error': 'Could not generate unique short code. Please try again.'}), 500


#     return jsonify({
#         'short_code': short_code,
#         'short_url': f"http://localhost:5000/{short_code}"
#     }), 201


# @url_blueprint.route('/api/shorten', methods=['POST'])
# def shorten_url():
#     data = request.get_json()
#     original_url = data.get('url')

#     if not original_url or not is_valid_url(original_url):
#         return jsonify({'error': 'Invalid URL'}), 400

#     existing = URLMap.query.filter_by(original_url=original_url).first()
#     if existing:
#         return jsonify({'short_code': existing.short_code}), 200

#     short_code = generate_short_code()

#     try:
#         with db.session.begin():  # concurrency-safe block
#             url_map = URLMap(original_url=original_url, short_code=short_code)
#             db.session.add(url_map)
#     except Exception as e:
#         return jsonify({'error': 'Database error'}), 500

#     return jsonify({'short_code': short_code}), 201


# # Redirect to original URL
# @url_blueprint.route('/<short_code>', methods=['GET'])
# def redirect_to_url(short_code):
#     record = URL.query.filter_by(short_code=short_code).first()
#     if record:
#         record.clicks += 1
#         db.session.commit()
#         return redirect(record.original_url)
#     return jsonify({'error': 'Short URL not found'}), 404


# # Get analytics
# @url_blueprint.route('/api/stats/<short_code>', methods=['GET'])
# def get_stats(short_code):
#     record = URL.query.filter_by(short_code=short_code).first()
#     if record:
#         return jsonify({
#             'url': record.original_url,
#             'clicks': record.clicks,
#             'created_at': record.created_at.isoformat()
#         })
#     return jsonify({'error': 'Short URL not found'}), 404

from flask import Blueprint, request, jsonify, redirect
from app.models import db, URL
from app.utils import is_valid_url, generate_short_code
from datetime import datetime

url_blueprint = Blueprint('url_shortener', __name__)

# @url_blueprint.route('/api/shorten', methods=['POST'])
# def shorten_url():
#     data = request.get_json()
#     original_url = data.get('url')

#     if not original_url or not is_valid_url(original_url):
#         return jsonify({'error': 'Invalid URL'}), 400

#     existing = URL.query.filter_by(original_url=original_url).first()
#     if existing:
#         jsonify({'short_url': request.host_url + existing.short_code}), 200

#     short_code = generate_short_code()

    # try:
    #     with db.session.begin():  # Safe concurrent insert
    #         url_entry = URL(original_url=original_url, short_code=short_code)
    #         db.session.add(url_entry)
    # except Exception as e:
    #     print("DB Error:", str(e))  
    #     return jsonify({'error': 'Database error'}), 500

    # try:
    #     url_entry = URL(original_url=original_url, short_code=short_code)
    #     db.session.add(url_entry)
    #     db.session.commit()
    # except Exception as e:
    #     print("DB Error:", str(e))
    #     db.session.rollback()
    #     return jsonify({'error': 'Database error'}), 500
    
    # return jsonify({'short_url': request.host_url + short_code}), 201


import threading
lock = threading.Lock()

@url_blueprint.route('/api/shorten', methods=['POST'])
def shorten_url():
    data = request.get_json()
    original_url = data.get('url')

    if not original_url or not is_valid_url(original_url):
        return jsonify({'error': 'Invalid or missing URL'}), 400

    with lock:  # this ensures thread safety when generating/checking short_code
        short_code = generate_short_code()

        # Check for collisions
        while URL.query.filter_by(short_code=short_code).first():
            short_code = generate_short_code()

        short_url = URL(original_url=original_url, short_code=short_code)
        db.session.add(short_url)
        db.session.commit()

    full_short_url = request.host_url + short_code
    return jsonify({'short_url': full_short_url, 'original_url': original_url}), 201


@url_blueprint.route('/<short_code>', methods=['GET'])
def redirect_url(short_code):
    url_entry = URL.query.filter_by(short_code=short_code).first()
    if url_entry is None:
        return jsonify({'error': 'Short code not found'}), 404

    url_entry.clicks += 1
    db.session.commit()
    return redirect(url_entry.original_url)

@url_blueprint.route('/api/stats/<short_code>', methods=['GET'])
def get_stats(short_code):
    url_entry = URL.query.filter_by(short_code=short_code).first()
    if url_entry is None:
        return jsonify({'error': 'Short code not found'}), 404

    return jsonify({
        'url': url_entry.original_url,
        'clicks': url_entry.clicks,
        'created_at': url_entry.created_at.isoformat()
    })
