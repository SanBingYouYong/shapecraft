from openai import OpenAI
from dotenv import load_dotenv
import os
from enum import Enum
from typing import List
from chat_dump.chat_dump import dump
from llm.llm_utils import encode_image

class Model(Enum):
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_4O = "gpt-4o"
    O3_MINI = "o3-mini"
    O1_MINI = "o1-mini"

    def get_t(self):
        return 0.0


class LLM:
    def __init__(self, model: Model = Model.GPT_4O_MINI, temperature: float = 0.7):
        load_dotenv()
        self.client = OpenAI(api_key=os.getenv('GPT'))
        self.model: str = model.value
        self.t = temperature

    def request(self, user_msg: str, history_msgs: list | None = None, dump_chat: bool = True):
        if history_msgs is None:
            history_msgs = []
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                *history_msgs,
                {"role": "user", "content": user_msg},
            ],
            temperature=self.t,
        )
        history_msgs.append({"role": "user", "content": user_msg})
        output = response.choices[0].message.content
        history_msgs.append({"role": "assistant", "content": output})
        if dump_chat:
            dump(user_msg, output)
        return output, history_msgs


class VLM:
    def __init__(self, model: Model = Model.GPT_4O_MINI, temperature: float = 0.0):
        self.client = OpenAI(api_key=os.getenv('GPT'))
        self.model: str = model.value
        self.t = temperature

    def request(self, user_msg: str, IMG_PATHS: List[str], history_msgs: list | None = None, dump_chat: bool = True):
        if history_msgs is None:
            history_msgs = []
        # Encode the images to base64
        encoded_images_b64 = [encode_image(img_path) for img_path in IMG_PATHS]
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                *history_msgs,
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": user_msg,
                        },
                        *[
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{img_b64}"},
                            }
                            for img_b64 in encoded_images_b64
                        ],
                    ],
                },
            ],
            temperature=self.t,
        )
        user_msg_with_imgpaths = f"{user_msg} {' '.join(IMG_PATHS)}"
        history_msgs.append({"role": "user", "content": user_msg_with_imgpaths})
        output = response.choices[0].message.content
        history_msgs.append({"role": "assistant", "content": output})
        if dump_chat:
            dump(user_msg_with_imgpaths, output)
        return output, history_msgs

if __name__ == '__main__':
    vlm = VLM()
    output, hist = vlm.request("What is this?", [   "temp_outs/temp.png"])
    print(output)
