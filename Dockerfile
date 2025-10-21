FROM python:3.10-slim

# I had to manually test out the dependencies... this still has a EGL BAD MATCH error during executing blender but it executes scripts and renders normally
# (for new projects you might want to use bpy directly as a python package)
RUN apt-get update && apt-get install -y xz-utils git nano libx11-6 libxrender1 libxxf86vm1 libxfixes3 libxi6 libxkbcommon0 libsm6 libgl1 libegl1 && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app
# move blender archive to /app and extract it
COPY ./docker/blender-4.2.9-linux-x64.tar.xz /app/blender-4.2.9-linux-x64.tar.xz
RUN tar -xf blender-4.2.9-linux-x64.tar.xz && \
    rm blender-4.2.9-linux-x64.tar.xz

ENV PATH="/app/blender-4.2.9-linux-x64:$PATH"

# for running our pipelines only
RUN pip install --no-cache-dir tqdm colorama openai pillow PyYAML dotenv
# thrills
RUN pip install --no-cache-dir fake-bpy-module-4.2 ipython streamlit matplotlib fastapi uvicorn
# add python path
ENV PYTHONPATH="/usr/local/lib/python3.10/site-packages:/app"

# copy over necessary files
COPY ./blends/auto_render.blend /app/blends/auto_render.blend
COPY ./blends/bbox_render.blend /app/blends/bbox_render.blend
COPY ./chat_dump/chat_dump.py /app/chat_dump/chat_dump.py
COPY ./code_snippets/ /app/code_snippets
COPY ./configs/ /app/configs
COPY ./dag/ /app/dag
COPY ./dataset/collected_prompts.py /app/dataset/collected_prompts.py
COPY ./evaluation/ /app/evaluation
COPY ./examples/ /app/examples
COPY ./llm/ /app/llm
COPY ./pipelines/ /app/pipelines
COPY ./prompt/ /app/prompt
COPY ./utils/ /app/utils
COPY ./vis/ /app/vis
COPY .env /app/.env
RUN mkdir /app/runs

# overwrite blender path
ENV BLENDER_EXE_="/app/blender-4.2.9-linux-x64/blender"

# Set the default command to enter the shell
CMD ["/bin/bash"]
