def error_msg_prompt(error_str: str) -> str:
    prompt = f"""
Your code produced the following error message in Blender: 

{error_str}

Please update your code to fix the error. Use the same format to provide your updated code. Provide the whole code, not just the part that needs to be changed. You can also add comments to explain your changes.

# Your Updated Code
"""
    return prompt