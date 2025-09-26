from flask import Blueprint, render_template
from app.web.services.log_service import LogService

logs_bp = Blueprint('logs', __name__)
log_service = LogService()

@logs_bp.route('/logs')
def logs():
    log_content = log_service.get_logs()
    return render_template('logs.html', logs=log_content)
