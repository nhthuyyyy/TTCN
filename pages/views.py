from pathlib import Path

from django.http import FileResponse, Http404
from django.views.decorators.csrf import ensure_csrf_cookie


PUBLIC_DIR = Path(__file__).resolve().parent.parent / 'public'


@ensure_csrf_cookie
def public_file(request, path):
    """Phục vụ tệp công khai và từ chối đường dẫn thoát khỏi thư mục public."""
    requested_path = (PUBLIC_DIR / path).resolve()

    if not requested_path.is_relative_to(PUBLIC_DIR.resolve()) or not requested_path.is_file():
        raise Http404

    return FileResponse(requested_path.open('rb'))
