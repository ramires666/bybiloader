#!/usr/bin/env python
"""
Job Management for background tasks.

This module provides a state machine for managing long-running jobs like downloading
and processing data.
"""

import logging
import threading
from enum import Enum
from typing import Dict, Optional, Callable

logger = logging.getLogger(__name__)

class JobState(Enum):
    """Enumeration for the state of a background job."""
    IDLE = "IDLE"          # The job has not started yet.
    RUNNING = "RUNNING"    # The job is currently running.
    PAUSED = "PAUSED"      # The job is paused and can be resumed.
    STOPPING = "STOPPING"  # A stop request has been issued.
    CANCELLED = "CANCELLED"# The job was cancelled and cannot be resumed.
    FINISHED = "FINISHED"  # The job completed successfully.
    ERROR = "ERROR"        # The job terminated with an error.

class Job:
    """Represents a single background job with its state."""
    def __init__(self, name: str, target: Callable, *args, **kwargs):
        self.name = name
        self.state = JobState.IDLE
        self.thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self._target = target
        self._args = args
        self._kwargs = kwargs

    def start(self):
        """Starts the job in a new thread."""
        if self.state not in [JobState.IDLE, JobState.CANCELLED, JobState.FINISHED, JobState.ERROR]:
            logger.warning(f"Job '{self.name}' is already active and cannot be started.")
            return

        self.stop_event.clear()
        self.state = JobState.RUNNING
        self.thread = threading.Thread(target=self._run_wrapper)
        self.thread.daemon = True
        self.thread.start()
        logger.info(f"Job '{self.name}' started.")

    def _run_wrapper(self):
        """Wrapper to run the target function and handle state changes."""
        try:
            self._target(stop_event=self.stop_event, *self._args, **self._kwargs)
            if not self.stop_event.is_set():
                self.state = JobState.FINISHED
                logger.info(f"Job '{self.name}' finished successfully.")
        except Exception as e:
            logger.error(f"Job '{self.name}' failed with error: {e}", exc_info=True)
            self.state = JobState.ERROR

    def pause(self):
        """Pauses the job. (Note: Relies on the target function to check the stop_event)."""
        if self.state == JobState.RUNNING:
            self.state = JobState.PAUSED
            self.stop_event.set() # Signal the loop to pause
            logger.info(f"Job '{self.name}' paused.")

    def resume(self):
        """Resumes a paused job."""
        if self.state == JobState.PAUSED:
            # To resume, we effectively start it again. The target function needs to handle this.
            logger.info(f"Resuming job '{self.name}'. This will restart the process.")
            self.state = JobState.IDLE # Reset state to allow starting
            self.start()

    def cancel(self):
        """Cancels the job permanently."""
        if self.state in [JobState.RUNNING, JobState.PAUSED]:
            self.state = JobState.CANCELLED
            self.stop_event.set()
            logger.info(f"Job '{self.name}' cancelled.")

    def get_status(self) -> Dict:
        """Returns the current status of the job."""
        return {
            'name': self.name,
            'state': self.state.value,
            'is_alive': self.thread.is_alive() if self.thread else False
        }

class JobManager:
    """Manages a collection of background jobs."""
    def __init__(self):
        self.jobs: Dict[str, Job] = {}
        self._lock = threading.Lock()

    def register_job(self, name: str, target: Callable, *args, **kwargs):
        """Creates and registers a new job."""
        with self._lock:
            if name in self.jobs:
                logger.warning(f"Job with name '{name}' is already registered.")
                return
            self.jobs[name] = Job(name, target, *args, **kwargs)
            logger.info(f"Job '{name}' registered.")

    def get_job(self, name: str) -> Optional[Job]:
        """Retrieves a job by its name."""
        return self.jobs.get(name)

    def get_all_statuses(self) -> Dict[str, Dict]:
        """Returns the status of all registered jobs."""
        with self._lock:
            return {name: job.get_status() for name, job in self.jobs.items()}
