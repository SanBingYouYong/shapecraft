from enum import Enum
from typing import List
from dataclasses import dataclass
from openai import OpenAI
import os

from dotenv import load_dotenv
from utils.logger import Logger, add_json_handler, log_api_token_usage

load_dotenv()


from llm.llm_utils import encode_image
from chat_dump.chat_dump import dump
import time
from openai import RateLimitError
from colorama import Fore



class Model:
    def __init__(self, name: str, t: float, api_key: str, base_url: str, vision: bool):
        self.name = name
        self.t = t
        self.api_key = api_key
        self.base_url = base_url
        self.vision = vision
    
    def __str__(self):
        prefix = "VLM" if self.vision else "LLM"
        url_root = self.base_url.split("//")[-1].split("/")[0]
        return f"{prefix} {Fore.BLUE}{self.name}{Fore.RESET} with t={self.t}, from {Fore.WHITE}{url_root}{Fore.RESET}"

class DeepSeek(Model):
    def __init__(self, name: str, t: float=0.3, vision: bool=False):
        api_key = os.getenv('deepseek')
        base_url = "https://api.deepseek.com"
        super().__init__(name, t, api_key, base_url, vision)

class OllamaModel(Model):
    def __init__(self, name: str, t: float=0.3, vision: bool=True):
        api_key = 'ollama'
        base_url = "http://localhost:11434/v1"
        super().__init__(name, t, api_key, base_url, vision)

class GeminiModel(Model):
    def __init__(self, name: str, t: float=0.3, vision: bool=True):
        api_key = os.getenv('GEMINI')
        base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        super().__init__(name, t, api_key, base_url, vision)

class GPTModel(Model):
    def __init__(self, name: str, t: float=0.3, vision: bool=True):
        api_key = os.getenv('GPT')
        base_url = "https://api.openai.com/v1"
        super().__init__(name, t, api_key, base_url, vision)

class QwenModel(Model):
    def __init__(self, name: str, t: float=0.3, vision: bool=True):
        api_key = os.getenv('QWEN')
        base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        super().__init__(name, t, api_key, base_url, vision)

class Models(Enum): 
    DS_V3: Model = DeepSeek(name="deepseek-chat", t=0.5)
    DS_R1: Model = DeepSeek(name="deepseek-reasoner", t=0.5)
    O_LLAVA: Model = OllamaModel(name="llava:latest", t=0.5)
    O_QWENC: Model = OllamaModel(name="qwen2.5-coder:7b", t=0.5)
    O_QWEN3: Model = OllamaModel(name="qwen3:8b", t=0.5)
    O_GEMMA3: Model = OllamaModel(name="gemma3:27b", t=0.5)
    GEMINI_25_PROEXP: Model = GeminiModel(name="gemini-2.5-pro-exp-03-25", t=0.5)
    GEMINI_25_FLASH: Model = GeminiModel(name="gemini-2.5-flash", t=0.5)
    GEMINI_25_FLASH_LITE: Model = GeminiModel(name="gemini-2.5-flash-lite", t=0.5)
    GEMINI_2_FLASH: Model = GeminiModel(name="gemini-2.0-flash", t=0.5)
    GPT_4OMINI: Model = GPTModel(name="gpt-4o-mini", t=0.5)
    GPT_41: Model = GPTModel(name="gpt-4.1", t=0.5)
    GPT_O4MINI: Model = GPTModel(name="o4-mini", t=1)
    QWEN_TURBO_LATEST: Model = QwenModel(name="qwen-turbo-latest", t=0.5, vision=False)
    QWEN_TURBO: Model = QwenModel(name="qwen-turbo", t=0.5, vision=False)
    QWEN_PLUS_LATEST: Model = QwenModel(name="qwen-plus-latest", t=0.5)
    QWEN_VLMAX: Model = QwenModel(name="qwen-vl-max", t=0.5)
    QWEN_VLMAX_LATEST: Model = QwenModel(name="qwen-vl-max-latest", t=0.5)
    QWEN25_VL_72B: Model = QwenModel(name="qwen2.5-vl-72b-instruct", t=0.5)  # seems to be the open source version of qwen vl max
    QWEN3_A22B: Model = QwenModel(name="qwen3-235b-a22b", t=0.5)
    QWEN3_A3B: Model = QwenModel(name="qwen3-30b-a3b", t=0.5)

    @staticmethod
    def from_name(name: str) -> 'Models':
        if not name:
            print(f"{Fore.YELLOW} Model name is None, using default {Models.GEMINI_2_FLASH.value.name} {Fore.RESET}")
            return Models.GEMINI_2_FLASH
        for model in Models:
            if model.value.name == name:
                return model
        print(f"{Fore.YELLOW} Model name {name} not found in Models, using default {Models.GEMINI_2_FLASH.value.name} {Fore.RESET}")
        return Models.GEMINI_2_FLASH
    
    def __str__(self):
        return self.value.__str__()

def get_client(model: Models) -> OpenAI:
    model: Model = model.value
    return OpenAI(
        api_key=model.api_key, 
        base_url=model.base_url,
    )

def collect_stream_output(completion):
    """
    Helper method to collect and return the streamed output.
    """
    full_content = ""
    usage_info = None
    for chunk in completion:
        if chunk.choices:
            full_content += chunk.choices[0].delta.content
        else:
            if hasattr(chunk, "usage"):
                usage_info = chunk.usage
    return full_content, usage_info

# Initialize logger
logger = Logger("LLMQueryLogger").get_logger()
add_json_handler(logger)

# Update the query method to log token usage
def query(model: Models, user_msg: str, 
          system_msg: str|None=None,
          IMG_PATHS: List[str]|None=None, 
          history: list|None=None, 
          t: float|None=None,
          dump_chat: bool=True,
          max_retry: int=3) -> tuple[str, list]:
    '''
    Query the model with the messages and return the response for once.
    '''
    # print(model)
    if history is None:
        history = []
    if system_msg is not None:
        history.append({"role": "system", "content": system_msg})
        if dump_chat:
            dump(system_msg, None)  # record system message as user message for now
    if IMG_PATHS is None:
        cur_msg = {"role": "user", "content": user_msg}
        if dump_chat:
            dump(user_msg, None)
    else:
        if not model.value.vision:
            raise ValueError(f"Model {model.value.name} does not support vision.")
        # Encode the images to base64
        encoded_images_b64 = [encode_image(img_path) for img_path in IMG_PATHS]
        cur_msg = {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": user_msg,
                },
                *[
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_b64}",
                        }
                    } for img_b64 in encoded_images_b64
                ]
            ],
        }
        if dump_chat:
            local_record = f"{user_msg} {' '.join(IMG_PATHS)}"  # ollama line format
            dump(local_record, None)
    history.append(cur_msg)
    client = get_client(model)
    need_stream = model in [Models.QWEN3_A22B, Models.QWEN3_A3B]  # need streaming for qwen3
    model: Model = model.value
    t = t if t is not None else model.t
    retried = 0
    output = None
    while True and retried < max_retry:
        try:
            if need_stream:
                response = client.chat.completions.create(
                    model=model.name,
                    messages=history,
                    temperature=t,
                    stream=True,
                    extra_body={"enable_thinking": False},  # TODO: support thinking, it needs a different collect output method: https://help.aliyun.com/zh/model-studio/deep-thinking?spm=a2c4g.11186623.0.0.7c921d1cztARgd#5080730f42lul
                    stream_options={"include_usage": True},  # include token usage in the stream
                    timeout=600,  # this seems to be the default value
                )
                output, usage = collect_stream_output(response)
            else:
                response = client.chat.completions.create(
                    model=model.name,
                    messages=history,
                    temperature=t,
                    timeout=600,
                )
                output = response.choices[0].message.content

            # Log token usage
            if hasattr(response, "usage"):
                usage = response.usage
            log_api_token_usage(
                logger,
                token_name=model.name,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens
            )
            break
        except RateLimitError:  # for flash, we likely will hit its 15 RPM
            retried += 1
            print(f"RateLimitError: {retried} times")
            time.sleep(61)  # TODO: add exponential backoff
    if output is None:
        raise ValueError(f"Failed to get response from model {model.name}")
    history.append({"role": "assistant", "content": output})
    if dump_chat:
        dump(output_msg=output)
    return output, history
