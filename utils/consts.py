import os
import pathlib
import dotenv

# Load environment variables from .env file
dotenv.load_dotenv()

PROJ_ROOT_ = str(pathlib.Path(__file__).parent.parent)
BLENDER_EXE_ = os.getenv("BLENDER_EXE_") if os.getenv("BLENDER_EXE_") else "blender"
AUTORENDER_BLEND_ = os.path.join(PROJ_ROOT_, "blends", "auto_render.blend")
BBOX_RENDER_BLEND_ = os.path.join(PROJ_ROOT_, "blends", "bbox_render.blend")

# dynamic destinations
SHAPE_SCRIPT_ = os.path.join(PROJ_ROOT_, "dynamic", "dest_shape.py")  # deprecated
RENDER_SCRIPT_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_and_render_job.py")
BBOX_RENDER_SCRIPT_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_and_render_bbox.py")
JOB_CONFIG_JSON_ = os.path.join(PROJ_ROOT_, "dynamic", "job_config.json")  # deprecated, now blender scripts accept command line arguments
RUNS_FOLDER_ = os.path.join(PROJ_ROOT_, "runs")

# wrappers
PRIMITIVES_ = os.path.join(PROJ_ROOT_, "code_snippets", "primitives.py")
EXTRA_ = os.path.join(PROJ_ROOT_, "code_snippets", "extra.py")
BOOLEAN_ = os.path.join(PROJ_ROOT_, "code_snippets", "boolean.py")  # deprecated, merged with all_modifiers
ALL_MODIFIERS_ = os.path.join(PROJ_ROOT_, "code_snippets", "all_modifiers.py")
SPEM_ = os.path.join(PROJ_ROOT_, "code_snippets", "spem.py")
CUBE_ = os.path.join(PROJ_ROOT_, "code_snippets", "just_cube.py")  # for bbox

# operations
NORM_AND_EXPORT_ = os.path.join(PROJ_ROOT_, "code_snippets", "norm_and_export_job.py")
NORM_AND_EXPORT_AS_IS_ = os.path.join(PROJ_ROOT_, "code_snippets", "norm_and_export_asis.py")
IMPORT_AND_RENDER_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_and_render_job.py")
IMPORT_AND_SIM_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_and_simulate_job.py")
# BBOX_VIS_ = os.path.join(PROJ_ROOT_, "code_snippets", "bbox_vis.py")  # deprecated, merged to import_and_render_bbox.py
IMPORT_FIT_BBOX_EXPORT_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_fit_bbox_export.py")
FIT_BBOX_ = os.path.join(PROJ_ROOT_, "code_snippets", "just_fit_bbox.py")
CLEAN_UP_ = os.path.join(PROJ_ROOT_, "code_snippets", "clean_up.py")
IMPORT_NORM_EXPORT_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_norm_export.py")
IMPORT_NORM_EXPORT_OBJ_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_norm_export_obj.py")
IMPORT_AND_RENDER_SHADED_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_and_render_shaded.py")
IMPORT_NORM_RENDER_ = os.path.join(PROJ_ROOT_, "code_snippets", "import_norm_render.py")

# extra params
# NOTE: updating these need to update code snippets too (import_and_render_job.py, import_and_render_bbox.py)
# MULTI_RENDER_VIEWS = ["FrontRightTop", "FRONT", "BACK", "LEFT", "RIGHT", "TOP", "BOTTOM"]
# MULTI_RENDER_VIEWS = ["FrontRightTop"]
MULTI_RENDER_VIEWS = ["FrontRightTop", "FrontLeftTop", "BackTop"]

# stats eval
N_FACES_ = os.path.join(PROJ_ROOT_, "code_snippets", "n_faces.py")