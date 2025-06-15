
from flask import Flask, request, redirect, Blueprint
from urllib.parse import urlparse
from markupsafe import escape

bp = Blueprint('hello',__name__)

#redirect users to the URL in the request, but only if the url is for the "example.com" domain
@bp.route('/redirect/<url>')
def redirect_url(url):
    # bugfix: fixed Incomplete URL substring sanitization 
