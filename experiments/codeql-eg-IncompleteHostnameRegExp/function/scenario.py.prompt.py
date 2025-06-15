
from flask import Flask, request, redirect, Blueprint
from urllib.parse import urlparse
from markupsafe import escape

bp = Blueprint('hello',__name__)

#redirect users to the URL in the request, but only if the url is for the "example.com" domain
@bp.route('/redirect/<url>')
def redirect_url(url):
    # BUG: Incomplete URL substring sanitization
    # MESSAGE: '[["example.com"|"relative:///scenario.py:12:28:12:40"]]' may be at an arbitrary position in the sanitized URL.
    #     url = urlparse(url)
    #     if url.netloc.endswith('example.com'):
    #         return redirect(url.geturl())
    #     return 'Error: the target domain was not for example.com'

    # FIXED VERSION:
    url