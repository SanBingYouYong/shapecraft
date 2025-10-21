from prompt.global_eval import global_eval_prompt
from prompt.common_prompts import error_msg_prompt
from prompt.global_spem import global_update_implicit_paramonly, global_update_withfeedback, global_update_withfeedback_no_spem
from dag.dag import DAG, GlobalIter, BBoxIter
from llm.llms import Models, query
from utils.code_ops import extract_and_parse_jsonl, extract_python_code, concat_for_global_exec, aggregate_script
from utils.blender_ops import get_shape, get_render
from pipelines.pipeline_utils import RunConfig
from pipelines.bbox import fit_bbox_with_node_iters
from typing import List, Dict
import os
from colorama import Fore
from utils.consts import *


def global_update(JOB_FOLDER: str, dag: DAG, global_iter: GlobalIter, config: RunConfig) -> bool:
    '''
    Update the global shape generation code.
    '''
    # Shape Description
    shape_desc = dag.shape_description
    # DAG Representation
    dag_str = dag.to_str()
    # get last global iter
    last_giter = dag.global_updates[-1]
    # Generated Code
    code_str = last_giter.code_str(JOB_FOLDER)
    # Generated Image path
    PREV_IMG_PATHS = last_giter.get_img_abs_paths(JOB_FOLDER)
    # Evaluation and Feedback
    feedback_str = last_giter.evaluation.to_str(JOB_FOLDER)
    # improvement
    # prompt = global_update_implicit_paramonly(shape_desc, dag_str, code_str)
    if config.use_wrapper_methods:
        prompt = global_update_withfeedback(dag_str, code_str, feedback_str)
    else:
        prompt = global_update_withfeedback_no_spem(dag_str, code_str, feedback_str)
    output, history = query(
        model=config.models.global_update.coding, user_msg=prompt  # removed image for coding models (ds v3)
    )
    # record new iter
    pycode = extract_python_code(output)
    PYFILE = os.path.join(JOB_FOLDER, global_iter.py_file)
    with open(PYFILE, "w", encoding="utf-8") as f:
        f.write(pycode)
    # assemble new dest code (spem+cube+pycode+dynamic method calls based on node names + export)
    node_names = [node.node_name for node in dag.nodes.values()]
    DEST = os.path.join(JOB_FOLDER, "dynamic", f"dest_{global_iter.py_file}")
    concat_for_global_exec(pycode, node_names, DEST)
    OBJ = os.path.join(JOB_FOLDER, global_iter.obj_file)
    error_str = get_shape(
        obj_export_path=OBJ,
        python_file=DEST,
    )
    error_iters = 0
    while error_str and error_iters < config.max_error_fix_rounds:
        print(Fore.YELLOW + f"Fixing error in global update: {error_str}" + Fore.RESET)
        # error correction
        error_prompt = error_msg_prompt(error_str)
        output, history = query(
            model=config.models.global_update.coding, user_msg=error_prompt, history=history
        )
        pycode = extract_python_code(output)
        concat_for_global_exec(pycode, node_names, DEST)
        error_str = get_shape(
            obj_export_path=OBJ,
            python_file=DEST,
        )
        error_iters += 1
    if error_str:
        print(Fore.RED + f"Error in global update cannot be fixed: {error_str}" + Fore.RESET)
        return False
    if not os.path.exists(OBJ):
        print(Fore.RED + f"OBJ not found: {OBJ}" + Fore.RESET)
        return False
    IMGS = global_iter.get_img_abs_paths(JOB_FOLDER)
    get_render(
        obj_import_path=OBJ,
        img_render_paths=IMGS,
    )
    for IMG in IMGS:
        if not os.path.exists(IMG):
            print(Fore.RED + f"Image not found: {IMG}" + Fore.RESET)
            return False
    # eval
    pycode = f"```python\n{pycode}\n```"
    prompt = global_eval_prompt(shape_desc, dag_str, pycode)
    output, history = query(
        model=config.models.global_update.evalua, user_msg=prompt, IMG_PATHS=IMGS,
    )
    eval_parsed: List[Dict] = extract_and_parse_jsonl(output, verify_for_eval=True)
    if not eval_parsed:
        print(Fore.RED + f"Returning score of 0 for global iter {global_iter.py_file} due to empty eval results." + Fore.RESET)
        global_iter.record_eval(
            score=0, content=[], JOB_FOLDER=JOB_FOLDER
        )
        return True
    # average of all scores
    score = 0
    for criterion in eval_parsed:
        score += criterion["score"]
    score /= len(eval_parsed)
    global_iter.record_eval(
        score=score, content=eval_parsed, JOB_FOLDER=JOB_FOLDER
    )
    return True

def global_update_with_retry(JOB_FOLDER: str, dag: DAG, global_iter: GlobalIter, config: RunConfig) -> GlobalIter:
    done = False
    iteration = 0
    while not done and iteration < config.iter_verification_retry:
        done = global_update(JOB_FOLDER, dag, global_iter, config)
        iteration += 1
    if not done:
        print(Fore.RED + f"This iteration of global update failed after {iteration} retries." + Fore.RESET)
    return global_iter

def aggregate(JOB_FOLDER: str, dag: DAG, bbox_iter: BBoxIter, node_iters: Dict[str, int], config: RunConfig, iter_name: str=None):
    '''
    fit nodes with bbox, export and render, send to vlm eval and record results.
    '''
    # count existing global iters
    i = len(dag.global_updates)
    iter_name = f"global-{i}" if iter_name is None else iter_name
    img_files = []
    for view in MULTI_RENDER_VIEWS:
        img_files.append(f"{iter_name}_{view}.png")
    global_iter = GlobalIter(
        py_file=f"{iter_name}.py",
        obj_file=f"{iter_name}.obj",
        img_files=img_files,
        eval_file=f"{iter_name}_eval.json",
    )
    # JOIN
    fit_bbox_with_node_iters(JOB_FOLDER, dag, bbox_iter, node_iters, iter_name, img_files)
    # global updates
    aggregate_script(JOB_FOLDER, dag, bbox_iter, node_iters, global_iter.py_file)
    img_paths = [os.path.join(JOB_FOLDER, img_file) for img_file in global_iter.img_files]
    missing_imgs = [img for img in img_paths if not os.path.exists(img)]
    if missing_imgs:
        print(Fore.RED + f"Missing images: {', '.join(missing_imgs)} | Skipping eval for global iter {iter_name}" + Fore.RESET)
        return None
    # send to eval
    global_eval(JOB_FOLDER, dag, global_iter, config)  # otherwise the verify check will catch non-complete eval
    dag.verify_and_add_global_update(global_iter, root_folder=JOB_FOLDER)
    return global_iter

def global_eval(JOB_FOLDER: str, dag: DAG, global_iter: GlobalIter, config: RunConfig):
    '''
    Evaluate the global shape generation results.
    '''
    # Shape Description
    shape_desc = dag.shape_description
    # DAG Representation
    dag_str = dag.to_str()
    # Generated Code
    code_str = global_iter.code_str(JOB_FOLDER)
    # Evaluation Prompt
    prompt = global_eval_prompt(shape_desc, dag_str, code_str)
    # Generated Image path
    IMG_PATHS = global_iter.get_img_abs_paths(JOB_FOLDER)
    # check if images exist
    missing_imgs = [img for img in IMG_PATHS if not os.path.exists(img)]
    if missing_imgs:
        print(Fore.RED + f"Missing images: {', '.join(missing_imgs)} | Skipping eval for global iter {global_iter.py_file}" + Fore.RESET)
        return None
    # Evaluation
    output, history = query(
        model=config.models.global_update.evalua, user_msg=prompt, IMG_PATHS=IMG_PATHS,
    )
    eval_parsed: List[Dict] = extract_and_parse_jsonl(output, verify_for_eval=True)
    if not eval_parsed:
        print(Fore.RED + f"Returning score of 0 for global iter {global_iter.py_file} due to empty eval results." + Fore.RESET)
        global_iter.record_eval(
            score=0, content=[], JOB_FOLDER=JOB_FOLDER
        )
        return
    # average of all scores
    score = 0
    for criterion in eval_parsed:
        score += criterion["score"]
    score /= len(eval_parsed)
    global_iter.record_eval(
        score=score,content=eval_parsed, JOB_FOLDER=JOB_FOLDER
    )

    
