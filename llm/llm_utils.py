import base64

def encode_image(IMG_PATH):
    with open(IMG_PATH, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")
