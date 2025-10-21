import json
from pathlib import Path
import os
from utils.consts import PROJ_ROOT_

DUMP_FILE = os.path.join(PROJ_ROOT_, "chat_dump", "history.jsonl")

def dump(user_msg: str=None, output_msg: str=None, HISTORY_FILE=DUMP_FILE):
    history_path = Path(HISTORY_FILE)

    # Open the file in append mode to add new messages
    with open(history_path, 'a', encoding='utf-8') as file:
        if user_msg:
            json.dump({"role": "user", "content": user_msg}, file, ensure_ascii=False)
            file.write('\n')  # Add a newline after each JSON object
        if output_msg:
            json.dump({"role": "assistant", "content": output_msg}, file, ensure_ascii=False)
            file.write('\n')  # Add a newline after each JSON object
