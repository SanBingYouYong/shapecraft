import os
import shutil
from typing import List, Dict, Tuple
from colorama import Fore

from dag.dag import *
from prompt.common_prompts import error_msg_prompt
from prompt.node_spem import node_spem_globalview_withbbox, node_sgvb_update_with_feedback, node_no_spem_gvb_update_with_feedback
from prompt.node_spem import node_no_spem_globalview
from prompt.node_spem import node_refine_prompt
from prompt.node_eval import node_eval_prompt
from llm.llms import Models, query
from utils.consts import *
from utils.code_ops import extract_python_code, concat_dest_shape_rawpy, extract_and_parse_jsonl
from utils.blender_ops import get_shape, get_render
from pipelines.pipeline_utils import RunConfig


def _init_node_iter(JOB_FOLDER: str, node: Node) -> Tuple[NodeIter, IterPaths]:
    iter_count = len(node.iterations)
    img_files = []
    for view in MULTI_RENDER_VIEWS:
        img_files.append(f"node-{node.node_name}-{iter_count}_{view}.png")
    node_iter = NodeIter(
        py_file=f"node-{node.node_name}-{iter_count}.py",
        obj_file=f"node-{node.node_name}-{iter_count}.obj",
        img_files=img_files,
        eval_file=f"node-{node.node_name}-{iter_count}_eval.json",
    )
    iter_paths = IterPaths.from_iter(node_iter, JOB_FOLDER)
    return node_iter, iter_paths

def _get_node_code(PYFILE: str, dag_str: str, node_str: str, config: RunConfig) -> str:
    # craft prompt and query llm
    if config.use_wrapper_methods:
        prompt = node_spem_globalview_withbbox(dag_str, node_str)
    else:
        prompt = node_no_spem_globalview(dag_str, node_str)
    output, history = query(model=config.models.node.coding, user_msg=prompt)
    # record
    pycode = extract_python_code(output)
    with open(PYFILE, "w", encoding="utf-8") as f:
        f.write(pycode)
    return pycode, history

def _get_updated_node_code(JOB_FOLDER: str, PYFILE: str, dag_str: str, node_str: str, last_iter: NodeIter, config: RunConfig) -> str:
    '''
    input: shape/dag/node/bbox, previous code, feedback
    output: updated code
    '''
    code_str = last_iter.code_str(JOB_FOLDER)
    feedback_str = last_iter.evaluation.to_str(JOB_FOLDER)
    if config.use_wrapper_methods:
        prompt = node_sgvb_update_with_feedback(dag_str, node_str, code_str, feedback_str)
    else:
        prompt = node_no_spem_gvb_update_with_feedback(dag_str, node_str, code_str, feedback_str)
    output, history = query(model=config.models.node.coding, user_msg=prompt)
    # record
    pycode = extract_python_code(output)
    with open(PYFILE, "w", encoding="utf-8") as f:
        f.write(pycode)
    return pycode, history

def _get_exec_node_code_with_correction(JOB_FOLDER: str, PYFILE: str, dag_str: str, node_str: str, 
                                        config: RunConfig, iter_paths: IterPaths, last_iter: NodeIter | None = None) -> str | None:
    if last_iter is None:
        pycode, history = _get_node_code(PYFILE, dag_str, node_str, config)
    else:
        pycode, history = _get_updated_node_code(
            JOB_FOLDER, PYFILE, dag_str, node_str, last_iter, config
        )
    # exec
    concat_dest_shape_rawpy(pycode, iter_paths.DEST_PYFILE)
    error_str = get_shape(  # error propagates
        obj_export_path=iter_paths.OBJFILE,
        python_file=iter_paths.DEST_PYFILE
    )
    err_iters = 0
    while error_str and err_iters < config.max_error_fix_rounds:
        print(Fore.YELLOW + f"Error in code, trying to fix: {error_str}" + Fore.RESET)
        prompt = error_msg_prompt(error_str)
        output, history = query(model=config.models.node.coding, user_msg=prompt, history=history)
        pycode = extract_python_code(output)
        with open(PYFILE, "w", encoding="utf-8") as f:
            f.write(pycode)
        concat_dest_shape_rawpy(pycode, iter_paths.DEST_PYFILE)
        error_str = get_shape(  # error propagates
            obj_export_path=iter_paths.OBJFILE,
            python_file=iter_paths.DEST_PYFILE
        )
        err_iters += 1
    if error_str:
        print(Fore.RED + f"Error in code cannot be fixed: {error_str}" + Fore.RESET)
        return None
    if not os.path.exists(iter_paths.OBJFILE):
        print(Fore.RED + f"Code execution exported no OBJ files: {iter_paths.OBJFILE}" + Fore.RESET)
        return None
    get_render(obj_import_path=iter_paths.OBJFILE, img_render_paths=iter_paths.IMGFILES)
    for img_file in iter_paths.IMGFILES:
        if not os.path.exists(img_file):  # check if each image file exists
            raise FileNotFoundError(f"Error in rendering, missing image file: {img_file}")  # highly unlikely, so we attract attention here
    return pycode

def _get_node_eval(pycode: str, dag_str: str, node_str: str, iter_paths: IterPaths, config: RunConfig) -> List[Dict]:
    pycode = f"```python\n{pycode}\n```"
    prompt = node_eval_prompt(dag_str, node_str, pycode)
    vlm_response, _ = query(model=config.models.node.evalua, user_msg=prompt, IMG_PATHS=iter_paths.IMGFILES)
    eval_parsed: List[Dict] = extract_and_parse_jsonl(vlm_response, verify_for_eval=True)
    return eval_parsed
    
def _get_eval_score(eval_parsed: List[Dict]) -> float:
    # average of all scores
    score = 0
    for criterion in eval_parsed:
        score += criterion["score"]
    score /= len(eval_parsed)
    return score

def node_withbbox(JOB_FOLDER, dag: DAG, node_name: str, bbox_str: str, config: RunConfig, last_iter: NodeIter | None=None) -> bool:
    '''
    new node iter, query llm for code, exec in blender, query vlm for eval, record node iter in dag.
    Triggers node code init pipeline when last_iter is None (not provided)
    Triggers incremental update with feedback when last_iter is provided.
    '''
    node = dag.nodes[node_name]
    node_str = f"{node.node_name}: {node.shape_description}"
    dag_str = dag.to_str()
    node_iter, iter_paths = _init_node_iter(JOB_FOLDER, node)
    # get and exec code with error correction
    pycode = _get_exec_node_code_with_correction(
        JOB_FOLDER, iter_paths.PYFILE, dag_str, node_str, config, iter_paths, last_iter)
    if pycode is None:
        return False
    # evaluate
    eval_parsed = _get_node_eval(pycode, dag_str, node_str, iter_paths, config)
    score = _get_eval_score(eval_parsed)
    node_iter.record_eval(score, eval_parsed, JOB_FOLDER)
    # verify new iteration and update node
    verified = node.verify_and_add_iteration(node_iter, JOB_FOLDER)
    # update dag
    dag.save_as_json(iter_paths.DAGFILE)
    return verified

def get_node_with_retry(JOB_FOLDER: str, dag: DAG, node_name: str, bbox_str: str, 
                        config: RunConfig, last_iter: NodeIter | None=None) -> int | None:
    '''
    Get node in a dag with retry in case of unsuccessful execution. 
    Triggers node code init pipeline when last_iter is None (not provided)
    Triggers incremental update with feedback when last iteration is provided.
    '''
    node_verified = False
    node_iter = 0
    while not node_verified and node_iter < config.iter_verification_retry:
        node_verified = node_withbbox(JOB_FOLDER, dag, node_name, bbox_str, config, last_iter)
        if node_verified:
            break
        node_iter += 1
    if not node_verified:
        return None
    return node_iter

def sample_path(
        JOB_FOLDER: str, dag: DAG, node_name: str, bbox_str: str, config: RunConfig):
    '''
    Send vlm evaluation back to llm for continued updates of code. 
    '''
    node = dag.nodes[node_name]
    best_iter = -1
    best_score = 0
    last_iter = None
    depth = config.node_sampling.steps
    early_stop = config.node_sampling.earlystop_score
    for step in range(depth):
        last_iter_index = get_node_with_retry(
            JOB_FOLDER, dag, node_name, bbox_str, config, last_iter
        )
        if last_iter_index is None:
            print(Fore.RED + f"Node {node_name} not verified in iteration {step}." + Fore.RESET)
            continue
        last_iter = node.iterations[-1]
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
        JOB_FOLDER: str, dag: DAG, node_name: str, bbox_str: str, config: RunConfig):
    '''
    The go-to method for node gen.
    Sample multiple paths for a node, and return the best one.
    '''
    node = dag.nodes[node_name]
    paths = config.node_sampling.paths
    for path in range(paths):
        sample_path(
            JOB_FOLDER, dag, node_name, bbox_str, config
        )
    # check iteration completeness
    verified_iters = []
    for i in range(len(node.iterations)):
        node_iter = node.iterations[i]
        if all(os.path.exists(os.path.join(JOB_FOLDER, img_file)) for img_file in node_iter.img_files):
            verified_iters.append(i)
    # get best scored iteration
    best_iter = -1
    best_score = 0
    for (i, node_iter) in enumerate(node.iterations):
        score = node_iter.evaluation.score
        if score > best_score:
            best_score = score
            best_iter = i
    print(Fore.BLUE + f"- for node {node_name}, verified iterations: {verified_iters} | best iter: {best_iter} ({best_score}/10)" + Fore.RESET)
    return best_iter

def test_node_eval():
    from prompt.node_eval import flaw_focus_prompt
    test_name = "problematic_chair"
    with open(os.path.join(PROJ_ROOT_, "tests", f"{test_name}.json"), "r", encoding="utf-8") as f:
        dag_json = f.read()
    dag_json = json.loads(dag_json)
    dag = DAG.from_json(dag_json)
    dag_str = dag.to_str()
    node = dag.nodes["chair"]
    node_str=  f"{node.node_name}: {node.shape_description}"
    with open(os.path.join(PROJ_ROOT_, "tests", f"{test_name}.py"), "r", encoding="utf-8") as f:
        code_str = f.read()
    code_str = f"```python\n{code_str}\n```"
    prompt = flaw_focus_prompt(dag_str, node_str, code_str)
    print(prompt)
    img_path = os.path.join(PROJ_ROOT_, "tests", f"{test_name}.png")
    vlm_response, _ = query(model=Models.GEMINI_25_PROEXP, user_msg=prompt, IMG_PATHS=[img_path])
    print(vlm_response)


if __name__ == '__main__':
    test_node_eval()

