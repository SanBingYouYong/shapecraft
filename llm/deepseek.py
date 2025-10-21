from openai import OpenAI
from dotenv import load_dotenv
import os
from enum import Enum

from chat_dump.chat_dump import dump

class Model(Enum):
    V3 = "deepseek-chat"
    R1 = "deepseek-reasoner"
    
    def get_t(self):
        return 0.0

class LLM:
    def __init__(self, model: Model=Model.V3, temperature: float=0.0):  # v3 recommends t=0 for code generation
        load_dotenv()
        self.client = OpenAI(api_key=os.getenv('deepseek'), base_url="https://api.deepseek.com")
        self.model: str = model.value
        self.t = temperature
    
    def request(self, user_msg: str, history_msgs: list|None=None, dump_chat: bool=True):
        if history_msgs is None:
            history_msgs = []
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                *history_msgs,
                {"role": "user", "content": user_msg},
            ],
            temperature=self.t,  # r1 will ignore temperature
        )
        history_msgs.append({"role": "user", "content": user_msg})
        output = response.choices[0].message.content
        history_msgs.append({"role": "assistant", "content": output})
        if dump_chat:
            dump(user_msg, output)
        return output, history_msgs
