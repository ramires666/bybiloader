import os
from config.config import LOG_FILE

class LogService:
    def __init__(self):
        self.log_dir = os.path.dirname(LOG_FILE)

    def get_logs(self) -> str:
        if not os.path.exists(self.log_dir):
            return "Log directory not found."

        log_files = sorted(
            [f for f in os.listdir(self.log_dir) if f.endswith(".log")],
            key=lambda f: os.path.getmtime(os.path.join(self.log_dir, f)),
            reverse=True
        )

        if not log_files:
            return "No log files found."

        log_content = ""
        for log_file in log_files:
            try:
                with open(os.path.join(self.log_dir, log_file), 'r') as f:
                    log_content += f"--- {log_file} ---\n"
                    log_content += f.read()
                    log_content += "\n\n"
            except Exception as e:
                log_content += f"--- Error reading {log_file}: {e} ---\n\n"

        return log_content
