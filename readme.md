<p align="center">
  <h2 align="center"><strong>[NeurIPS 2025] ShapeCraft:<br> LLM Agents for Structured, Textured and Interactive 3D Modeling</strong></h2>
<p align="center">
    <a href="https://sanbingyouyong.github.io">Shuyuan Zhang</a><sup>1,*</sup>,
    <a href="https://jiangchenhan.github.io/">Chenhan Jiang</a><sup>2,*</sup>,
    <a href="https://leo9344.github.io/">Zuoou Li</a><sup>1</sup>,
    <a href="https://jiankangdeng.github.io">Jiankang Deng</a><sup>1,†</sup>
    <br>
    <sup>1</sup>Imperial College London,
    <sup>2</sup>Hong Kong University of Science and Technology
    <br>
    <sup>*</sup>Indicates Equal Contribution, <sup>†</sup>Corresponding Author
</p>

<div align="center">

<a href='https://arxiv.org/abs/2510.17603'><img src='https://img.shields.io/badge/arXiv-2510.17603-b31b1b.svg'></a>
&nbsp;&nbsp;&nbsp;&nbsp;
<a href='https://sanbingyouyong.github.io/shapecraft/'><img alt="Static Badge" src="https://img.shields.io/badge/Project%20Page-8250df?link=https%3A%2F%2Fsanbingyouyong.github.io%2Fshapecraft%2F"></a> &nbsp;&nbsp;&nbsp;&nbsp;

</div>

<div align="center">
    <video width="80%" controls>
        <source src="https://sanbingyouyong.github.io/shapecraft/static/videos/ShapeCraft.mp4" type="video/mp4">
        Your browser does not support the video tag.
    </video>
</div>

## 📚 Table of Contents

- [🚀 Quick Start](#quick-start)
- [🔍 Code Structure](#code-structure)
- [📄 BibTeX](#bibtex)

## 🚀 Quick Start

- Set up API keys in `.env` file: e.g. `GPT`, `GEMINI`, `deepseek`, `QWEN`, check `llm/llms.py` for env var retrieved;
    - Set up blender path in `.env` file too under the name `BLENDER_EXE_` if you cannot call blender in terminal by simply writing `blender ...`
- Use `python pipelines/run.py` to run experiments; configure different model choices from `./config` yaml files; currently what prompts to run is still left within `run.py`.
- Dockerfile is available with pip install lines; Download blender 4.2.9 LTS tar.xz file from [here](https://www.blender.org/download/release/Blender4.2/blender-4.2.9-linux-x64.tar.xz) and put into `./docker`, then run `docker build -t shapecraft .`; it currently disabled dependencies needed to run on external datasets and evaluations for avoiding heavy packages;
    - alternatively, pyproject.toml contains *every* dependencies if you would like to `uv sync`, but still, you need to install blender and set up the path.

## 🔍 Code Structure

I personally apologize for not delivering the best code quality in this code base... but if you insist in looking into the details:

- `pipelines/run.py` as main entry point.
- `prompt` folder holds various prompts used.
- `baselines` for running baseline experiments.
- `evaluation` for calculating metrics.
- `runs` the result folder with each run time-stamped.
- `llm` the wrapper for llm queries.
- `blends` holds blender files for automatic rendering set-ups. 
- `code_snippets` folder hold processes that are dynamiclly concatenated to execute in blender.
- `dag` the wrapper for our graph-based procedural shape representation.
- `utils/consts.py` hold constant values like project root.
- `chat_dump` and `vis` for visualization (e.g. chat histories).


## 📄 BibTeX

```
@misc{zhang2025shapecraftllmagentsstructured,
      title={ShapeCraft: LLM Agents for Structured, Textured and Interactive 3D Modeling}, 
      author={Shuyuan Zhang and Chenhan Jiang and Zuoou Li and Jiankang Deng},
      year={2025},
      eprint={2510.17603},
      archivePrefix={arXiv},
      primaryClass={cs.CV},
      url={https://arxiv.org/abs/2510.17603}, 
}
```
