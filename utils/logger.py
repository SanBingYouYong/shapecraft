import json
import logging
import os
import time

# Define the centralized logger
class Logger:
    def __init__(self, name: str, log_file: str = "project.log", level: int = logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

        # Create file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)

        # Create console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)

        # Define formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        # Add handlers to logger
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def get_logger(self):
        return self.logger

# Decorator to log execution time of methods
def log_execution_time(logger):
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            logger.info(f"Execution time for {func.__name__}: {end_time - start_time:.2f} seconds")
            return result
        return wrapper
    return decorator

# Define JsonFileHandler globally for structured logging
class JsonFileHandler(logging.Handler):
    def __init__(self, filename):
        super().__init__()
        self.filename = filename

    def emit(self, record):
        log_entry = {
            "timestamp": record.asctime,
            "name": record.name,
            "level": record.levelname,
            "message": record.msg
        }
        with open(self.filename, "a") as f:
            f.write(json.dumps(log_entry) + "\n")

# Add a handler for structured logging
def add_json_handler(logger, json_log_file="structured_logs.jsonl"):
    json_handler = JsonFileHandler(json_log_file)
    logger.addHandler(json_handler)

# Method to log API token usage with token statistics
def log_api_token_usage(logger, token_name, prompt_tokens, completion_tokens, total_tokens):
    logger.info(f"API token used: {token_name}, Prompt Tokens: {prompt_tokens}, Completion Tokens: {completion_tokens}, Total Tokens: {total_tokens}")

    # Log structured data if JSON handler is added
    log_entry = {
        "token_name": token_name,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens
    }
    for handler in logger.handlers:
        if isinstance(handler, JsonFileHandler):
            with open(handler.filename, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

# Utility function to insert custom messages as separators in the log
def log_separator(logger, message="--- Separator ---"):
    logger.info(message)

    # Log structured data if JSON handler is added
    log_entry = {
        "separator": message
    }
    for handler in logger.handlers:
        if isinstance(handler, JsonFileHandler):
            with open(handler.filename, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

# Method to log custom messages with a timestamp in ISO 8601 format
def log_with_timestamp(logger, message):
    timestamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    logger.info(f"{timestamp} - {message}")

    # Log structured data if JSON handler is added
    log_entry = {
        "timestamp": timestamp,
        "message": message
    }
    for handler in logger.handlers:
        if isinstance(handler, JsonFileHandler):
            with open(handler.filename, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

# Method to log the start of a task
def log_task_start(logger, task_name):
    timestamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    logger.info(f"Task Start - {task_name}: {timestamp}")

    # Log structured data if JSON handler is added
    log_entry = {
        "task_name": task_name,
        "event": "start",
        "timestamp": timestamp
    }
    for handler in logger.handlers:
        if isinstance(handler, JsonFileHandler):
            with open(handler.filename, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

# Method to log the end of a task
def log_task_end(logger, task_name):
    timestamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    logger.info(f"Task End - {task_name}: {timestamp}")

    # Log structured data if JSON handler is added
    log_entry = {
        "task_name": task_name,
        "event": "end",
        "timestamp": timestamp
    }
    for handler in logger.handlers:
        if isinstance(handler, JsonFileHandler):
            with open(handler.filename, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
