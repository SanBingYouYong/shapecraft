from prompt.all_bbox import all_bbox_prompt, all_bbox_update_prompt, bbox_eval_prompt
from prompt.common_prompts import error_msg_prompt
from llm.llms import Models, query
from utils.code_ops import extract_python_code, concat_for_bbox_shape, extract_and_parse_jsonl
from utils.blender_ops import get_shape, get_render_bbox, get_render, get_bbox_fitted_object
from utils.consts import *
from typing import List
from utils.named_colours import get_named_colours
from pipelines.pipeline_utils import RunConfig

from dag.dag import DAG, BBox, BBoxIter, IterPaths
import json
import os
from typing import Dict, List, Tuple
from colorama import Fore

# utils

def fit_bbox_with_node_iters(JOB_FOLDER, dag: DAG, bbox_iter: BBoxIter, node_iters: dict, iter_name: str, img_files: list[str]):
    '''
    Use specified iter obj for each node to fit bbox.
    '''
    node_objects = {}
    for node_name in dag.nodes:
        node = dag.nodes[node_name]
        best_iter = node_iters[node_name]
        node_iter = node.iterations[best_iter]
        OBJ_FILE = os.path.join(JOB_FOLDER, node_iter.obj_file)
        node_objects[node_name] = OBJ_FILE
    bbox_obj_path = os.path.join(JOB_FOLDER, bbox_iter.obj_file)
    obj_export_path = os.path.join(JOB_FOLDER, f"{iter_name}.obj")  # now as 0th global iteration
    node_objects_str = json.dumps(node_objects, ensure_ascii=True, indent=None, separators=(',', ':'))
    node_objects_str = f"'{node_objects_str}'"  # wrap json str for command line
    error_str = get_bbox_fitted_object(
        node_objects=node_objects_str,
        bbox_obj_path=bbox_obj_path,
        obj_export_path=obj_export_path,
    )
    if error_str:
        print(Fore.RED + f"Error in fitting bbox: {error_str}" + Fore.RESET)
        return False
    img_files = [os.path.join(JOB_FOLDER, img_file) for img_file in img_files]
    error_str = get_render(obj_import_path=obj_export_path, img_render_paths=img_files)
    if error_str:
        print(Fore.RED + f"Error in rendering bbox: {error_str}" + Fore.RESET)
        return False
    return True

# queries

def _init_bbox_iter(JOB_FOLDER: str, dag: DAG) -> Tuple[BBoxIter, IterPaths]:
    '''
    Initialize a new bbox iteration.
    '''
    iter_count = len(dag.bbox.iterations)
    img_files = []
    for view in MULTI_RENDER_VIEWS:
        img_files.append(f"bbox-{iter_count}_{view}.png")
    bbox_iter = BBoxIter(
        py_file=f"bbox-{iter_count}.py",
        obj_file=f"bbox-{iter_count}.obj",
        img_files=img_files,
        eval_file=f"bbox-{iter_count}_eval.json",
    )
    iter_paths = IterPaths.from_iter(bbox_iter, JOB_FOLDER)
    return bbox_iter, iter_paths

def _get_bbox_code(dag: DAG, iter_paths: IterPaths, config: RunConfig) -> str:
    prompt = all_bbox_prompt(dag.shape_description, dag.to_str())
    bbox_response, history = query(config.models.bbox.coding, user_msg=prompt)
    bbox_py = extract_python_code(bbox_response)
    with open(iter_paths.PYFILE, "w", encoding="utf-8") as f:
        f.write(bbox_py)
    return bbox_py, history

def _get_updated_bbox_code(JOB_FOLDER: str, dag: DAG, iter_paths: IterPaths, last_iter: BBoxIter, config: RunConfig) -> str:
    prompt = all_bbox_update_prompt(
        dag.shape_description, dag.to_str(), last_iter.code_str(JOB_FOLDER), last_iter.evaluation.to_str(JOB_FOLDER)
    )
    bbox_response, history = query(config.models.bbox.coding, user_msg=prompt)
    bbox_py = extract_python_code(bbox_response)
    with open(iter_paths.PYFILE, "w", encoding="utf-8") as f:
        f.write(bbox_py)
    return bbox_py, history

def _check_bbox_methods(bbox_py: str, dag: DAG) -> List[str] | None:
    '''
    Check that all methods exist and call them in main.
    '''
    node_names = [node.node_name for node in dag.nodes.values()]
    node_methods = [
        f"{node_name}_bbox()" for node_name in node_names
    ]
    all_methods_defined = all(
        f"def {node_method}:" in bbox_py for node_method in node_methods
    )
    if not all_methods_defined:
        print(Fore.RED + f"Not all methods defined in bbox code" + Fore.RESET)
        return None
    return node_methods

def _append_main(bbox_py: str, node_methods: list[str]) -> str:
    lines = "def main():\n"
    lines += "\n".join([f"    {node_method}" for node_method in node_methods])
    return bbox_py + "\n" + lines

def _exec_bbox_code(bbox_py: str, dag: DAG, iter_paths: IterPaths) -> None:
    concat_for_bbox_shape(bbox_py, iter_paths.DEST_PYFILE)
    get_shape(
        obj_export_path=iter_paths.OBJFILE,
        python_file=iter_paths.DEST_PYFILE
    )
    if not os.path.exists(iter_paths.OBJFILE):
        print(Fore.RED + f"bbox obj file not found: {iter_paths.OBJFILE}" + Fore.RESET)
        return False
    # use dag.bbox.colours to get the colours for the nodes and pass in the parameters
    colours = dag.bbox.colours
    # for commandline arg
    colours_str = json.dumps({name: colour.to_json() for name, colour in colours.items()}, ensure_ascii=True, indent=None, separators=(',', ':'))
    get_render_bbox(obj_import_path=iter_paths.OBJFILE, img_render_path=iter_paths.IMGFILES, colours=colours_str, blend_file=BBOX_RENDER_BLEND_, python_file=BBOX_RENDER_SCRIPT_)
    for img_file in iter_paths.IMGFILES:
        if not os.path.exists(img_file):
            print(Fore.RED + f"bbox img file not found: {img_file}" + Fore.RESET)
            return False
    return True

def _get_exec_bbox_code_with_correction(JOB_FOLDER: str, dag: DAG, iter_paths: IterPaths, last_iter: BBoxIter | None, config: RunConfig) -> str:
    if last_iter is None:
        bbox_py, history = _get_bbox_code(dag, iter_paths, config)
    else:
        bbox_py, history = _get_updated_bbox_code(JOB_FOLDER, dag, iter_paths, last_iter, config)
    node_methods = _check_bbox_methods(bbox_py, dag)
    if node_methods is not None:
        bbox_py = _append_main(bbox_py, node_methods)
        concat_for_bbox_shape(bbox_py, iter_paths.DEST_PYFILE)
        error_str = get_shape(
            obj_export_path=iter_paths.OBJFILE,
            python_file=iter_paths.DEST_PYFILE
        )
    else:
        expected_methods = [f"{node.node_name}_bbox()" for node in dag.nodes.values()]
        error_str = f"Error in bbox code: not all methods defined; expected: {expected_methods}"
    error_iters = 0
    while error_str and error_iters < config.max_error_fix_rounds:
        print(Fore.YELLOW + f"Fixing error in bbox: {error_str}" + Fore.RESET)
        # error correction
        error_prompt = error_msg_prompt(error_str)
        output, history = query(
            model=config.models.bbox.coding, user_msg=error_prompt, history=history
        )
        bbox_py = extract_python_code(output)
        with open(iter_paths.PYFILE, "w", encoding="utf-8") as f:
            f.write(bbox_py)
        node_methods = _check_bbox_methods(bbox_py, dag)
        if node_methods is None:
            print(Fore.RED + f"Error in bbox code: not all methods defined" + Fore.RESET)
            error_str = f"Error in bbox code: not all methods defined; expected: {expected_methods}"
            error_iters += 1
            continue
        bbox_py = _append_main(bbox_py, node_methods)
        concat_for_bbox_shape(bbox_py, iter_paths.DEST_PYFILE)
        error_str = get_shape(
            obj_export_path=iter_paths.OBJFILE,
            python_file=iter_paths.DEST_PYFILE
        )
        error_iters += 1
    if error_str:
        print(Fore.RED + f"Error in bbox cannot be fixed: {error_str}" + Fore.RESET)
        return False
    if not os.path.exists(iter_paths.OBJFILE):
        print(Fore.RED + f"bbox obj file not found: {iter_paths.OBJFILE}" + Fore.RESET)
        return False
    # use dag.bbox.colours to get the colours for the nodes and pass in the parameters
    colours = dag.bbox.colours
    # for commandline arg
    colours_str = json.dumps({name: colour.to_json() for name, colour in colours.items()}, ensure_ascii=True, indent=None, separators=(',', ':'))
    get_render_bbox(obj_import_path=iter_paths.OBJFILE, img_render_paths=iter_paths.IMGFILES, colours=colours_str, blend_file=BBOX_RENDER_BLEND_, python_file=BBOX_RENDER_SCRIPT_)
    for img_file in iter_paths.IMGFILES:
        if not os.path.exists(img_file):
            print(Fore.RED + f"bbox img file not found: {img_file}" + Fore.RESET)
            return False
    return True

def _get_bbox_eval(dag: DAG, iter_paths: IterPaths, config: RunConfig) -> List[dict]:
    '''
    Get bbox eval from dag.
    '''
    prompt = bbox_eval_prompt(dag.bbox.colour_str())
    bbox_response, _ = query(config.models.bbox.evalua, user_msg=prompt, IMG_PATHS=iter_paths.IMGFILES)
    bbox_eval = extract_and_parse_jsonl(bbox_response, verify_for_eval=False)
    return bbox_eval

def _get_eval_score(bbox_eval: List[dict]) -> float:
    # average of all scores
    score = 0
    for criterion in bbox_eval:
        score += criterion["score"]
    score /= len(bbox_eval)
    return score
    

def bbox_allatonce(JOB_FOLDER, dag: DAG, config: RunConfig, last_iter: BBoxIter | None = None) -> bool:
    '''
    Takes care of all bbox for all nodes in the dag.
    Last_iter is default to none, and it will generate a new bbox iter from scratch.
    If last_iter is provided, it will update existing code with evaluation and feedback
    '''
    bbox_iter, iter_paths = _init_bbox_iter(JOB_FOLDER, dag)
    exec_good = _get_exec_bbox_code_with_correction(JOB_FOLDER, dag, iter_paths, last_iter, config)
    if not exec_good:
        return False
    eval_parsed = _get_bbox_eval(dag, iter_paths, config)
    score = _get_eval_score(eval_parsed)
    bbox_iter.record_eval(score, eval_parsed, JOB_FOLDER)
    # verify new iteration and update bbox
    verified = dag.bbox.verify_and_add_iteration(bbox_iter, JOB_FOLDER)
    # update dag
    dag.save_as_json(iter_paths.DAGFILE)
    return verified

def get_edges_with_retry(JOB_FOLDER: str, dag: DAG, config: RunConfig, last_iter: BBoxIter | None = None) -> int:
    '''
    Generate all bbox as edges for dag.
    '''
    bbox_verified = False
    bbox_iter = 0
    while not bbox_verified and bbox_iter < config.iter_verification_retry:
        bbox_verified = bbox_allatonce(JOB_FOLDER, dag, config, last_iter)
        if bbox_verified:
            break
        bbox_iter += 1
    if not bbox_verified:  # highly unlikely, it just uses only 1 method
        raise ValueError(f"Failed to verify bbox after {bbox_iter} attempts.")
    return bbox_iter

def sample_path(
        JOB_FOLDER: str, dag: DAG, config: RunConfig):
    '''
    Send vlm evaluation back to llm for continued updates of code. 
    '''
    best_iter = -1
    best_score = 0
    last_iter = None
    depth = config.edge_sampling.steps
    early_stop = config.edge_sampling.earlystop_score
    for step in range(depth):
        get_edges_with_retry(
            JOB_FOLDER, dag, config, last_iter
        )
        last_iter = dag.bbox.iterations[-1]
        # extract evaluation for this iteration
        evaluation = last_iter.evaluation  # then we can't have async exec...
        score = evaluation.score
        if score > best_score:
            best_score = score
            best_iter = step
        # early stop
        if best_score >= early_stop:
            break
    return best_iter  # return best iter in the path (do we need this? in the final step we could just do a max(score) operation to get best iteration across paths)

def multi_path_sampling(
        JOB_FOLDER: str, dag: DAG, config: RunConfig):
    '''
    The go-to method for bbox gen.
    Sample multiple paths for a node, and return the best one.
    '''
    paths = config.edge_sampling.paths
    for path in range(paths):
        sample_path(
            JOB_FOLDER, dag, config
        )
    # get best scored iteration
    best_iter = -1
    best_score = 0
    for (i, node_iter) in enumerate(dag.bbox.iterations):
        score = node_iter.evaluation.score
        if score > best_score:
            best_score = score
            best_iter = i
    return best_iter