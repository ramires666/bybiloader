"""
API routes for job control.
"""
import logging
from flask import Blueprint, jsonify
from app.jobs import JobManager

logger = logging.getLogger(__name__)

job_api_bp = Blueprint('job_api', __name__)

# This will be set by the factory
job_manager: JobManager = None

def create_job_api_blueprint(manager: JobManager) -> Blueprint:
    global job_manager
    job_manager = manager
    return job_api_bp

@job_api_bp.route('/jobs', methods=['GET'])
def get_all_job_statuses():
    if not job_manager:
        return jsonify({'status': 'error', 'message': 'JobManager not initialized'}), 500
    return jsonify({'status': 'success', 'data': job_manager.get_all_statuses()})

@job_api_bp.route('/job/<string:job_name>/start', methods=['POST'])
def start_job(job_name):
    if not job_manager:
        return jsonify({'status': 'error', 'message': 'JobManager not initialized'}), 500
    job = job_manager.get_job(job_name)
    if not job:
        return jsonify({'status': 'error', 'message': f'Job {job_name} not found'}), 404
    job.start()
    return jsonify({'status': 'success', 'message': f'Job {job_name} started.'})

@job_api_bp.route('/job/<string:job_name>/cancel', methods=['POST'])
def cancel_job(job_name):
    if not job_manager:
        return jsonify({'status': 'error', 'message': 'JobManager not initialized'}), 500
    job = job_manager.get_job(job_name)
    if not job:
        return jsonify({'status': 'error', 'message': f'Job {job_name} not found'}), 404
    job.cancel()
    return jsonify({'status': 'success', 'message': f'Job {job_name} cancelled.'})
