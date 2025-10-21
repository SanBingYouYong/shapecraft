import os
import json
from colorama import Fore
import shutil

import sys
import os
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

from dag.dag import *
from utils.consts import *
from pipelines.dag_parsing import get_dag
from pipelines.bbox import multi_path_sampling as bbox_multi_path_sampling
from pipelines.node import multi_path_sampling as node_multi_path_sampling
from pipelines.pipeline_utils import job_name, load_cap3D_shapenet, load_cap3D_objaverse, load_cap3D_ABO, RunConfig
from pipelines.global_update import global_update_with_retry, aggregate
from llm.llms import Models, query
from concurrent.futures import ThreadPoolExecutor

from prompt.dag_parsing import hierarchical_to_dag_prompt, incremental_dag_update_with_bbox_prompt, dag_eval_with_bbox_prompt, plain_to_dag_prompt
from pipelines.dag_parsing import dag_from_response
from pipelines.selective_combine import select_the_best

from utils.logger import Logger, add_json_handler, log_task_start, log_task_end, log_execution_time, log_separator

def new_job(shape_desc: str, config: RunConfig, empty_dag: bool=False) -> tuple[str, DAG]:
    '''
    Creates a new job folder, and initializes a new DAG.
    If empty_dag is True, it will create an empty DAG with no nodes or edges.(skips querying LLMs)
    '''
    JOB_FOLDER = os.path.join(RUNS_FOLDER_, job_name())
    JOB_DYNAMICS = os.path.join(JOB_FOLDER, "dynamic")
    os.makedirs(JOB_FOLDER)
    os.makedirs(JOB_DYNAMICS)
    DAG_FILE = os.path.join(JOB_FOLDER, "dag.json")
    if empty_dag:
        dag = DAG(shape_desc)
    else:
        dag = get_dag(shape_desc, config)
    with open(DAG_FILE, "w", encoding="utf-8") as f:
        json.dump(dag.to_json(), f, indent=4)
    return JOB_FOLDER, dag

def check_iterations(dag: DAG) -> bool:
    no_iter_nodes = []
    for node_name in dag.nodes:
        node = dag.nodes[node_name]
        iter_recorded = len(node.iterations)
        if iter_recorded == 0:
            no_iter_nodes.append(node_name)
    return no_iter_nodes

def get_all_edges(JOB_FOLDER: str, dag: DAG, config: RunConfig) -> None:
    # EDGE: bbox
    best_bbox_iter_index = bbox_multi_path_sampling(JOB_FOLDER, dag, config=config)
    if best_bbox_iter_index == -1:
        raise ValueError("Edge Initialization failed")
    print(Fore.GREEN + f"Bounding Box Generated with best iteration: {best_bbox_iter_index}" + Fore.RESET)
    return best_bbox_iter_index

def dag_bbox_once(JOB_FOLDER: str, shape_desc: str, config: RunConfig) -> tuple[DAG, BBoxIter]:
    '''
    hierarchical dag parsing and bbox generation, no bootstrapped updates.
    '''
    if config.use_hierarchical_parsing:
        dag_prompt = hierarchical_to_dag_prompt(shape_desc)
    else:
        dag_prompt = plain_to_dag_prompt(shape_desc)
    dag_response, history = query(config.models.dag.initia, user_msg=dag_prompt)
    with open(os.path.join(JOB_FOLDER, "dag_response_init.txt"), "w", encoding="utf-8") as f:
        f.write(dag_response)
    dag = dag_from_response(shape_desc, dag_response)
    dag.save_as_json(os.path.join(JOB_FOLDER, "dag.json"))
    print(Fore.GREEN + f"(init) DAG Parsed and saved to {JOB_FOLDER}" + Fore.RESET)
    best_bbox_iter_index = get_all_edges(JOB_FOLDER, dag, config)
    print(Fore.GREEN + f"(init) All Edges Generated" + Fore.RESET)
    best_bbox_iter = dag.bbox.iterations[best_bbox_iter_index]
    return dag, best_bbox_iter

def dag_bbox_dag_bbox_loop(JOB_FOLDER: str, shape_desc: str, config: RunConfig) -> tuple[DAG, BBoxIter]:
    '''
    Return bootstrapped DAG and Best-scored BBoxIter.
    '''
    if config.use_hierarchical_parsing:
        dag_prompt = hierarchical_to_dag_prompt(shape_desc)
    else:
        dag_prompt = plain_to_dag_prompt(shape_desc)
    dag_response, history = query(config.models.dag.initia, user_msg=dag_prompt)
    with open(os.path.join(JOB_FOLDER, "dag_response_init.txt"), "w", encoding="utf-8") as f:
        f.write(dag_response)
    dag = dag_from_response(shape_desc, dag_response)
    dag.save_as_json(os.path.join(JOB_FOLDER, "dag.json"))
    print(Fore.GREEN + f"(init) DAG Parsed and saved to {JOB_FOLDER}" + Fore.RESET)
    best_bbox_iter_index = get_all_edges(JOB_FOLDER, dag, config)
    print(Fore.GREEN + f"(init) All Edges Generated" + Fore.RESET)
    dag_eval_prompt = dag_eval_with_bbox_prompt(dag.bbox.colour_str())
    # get best bbox iter's image
    bbox_iter = dag.bbox.iterations[best_bbox_iter_index]
    BBOX_IMGS = []
    for img_file in bbox_iter.img_files:
        BBOX_IMGS.append(os.path.join(JOB_FOLDER, img_file))
    dag_feedback, _ = query(config.models.dag.evalua, user_msg=dag_eval_prompt, IMG_PATHS=BBOX_IMGS, history=history)
    incre_dag_prompt = incremental_dag_update_with_bbox_prompt(dag_feedback)
    dag_response, _ = query(config.models.dag.update, user_msg=incre_dag_prompt, history=history)  # re-use the history
    # move old dag and bbox to a backup folder
    dag_backup = os.path.join(JOB_FOLDER, "dag_init")
    os.makedirs(dag_backup, exist_ok=True)
    for file_name in os.listdir(JOB_FOLDER):
        file_path = os.path.join(JOB_FOLDER, file_name)
        if os.path.isfile(file_path):
            os.rename(file_path, os.path.join(dag_backup, file_name))
    with open(os.path.join(JOB_FOLDER, "dag_response_updated.txt"), "w", encoding="utf-8") as f:
        f.write(dag_response)
    dag = dag_from_response(shape_desc, dag_response)
    print(Fore.GREEN + f"(updated) DAG Updated and saved to {JOB_FOLDER}" + Fore.RESET)
    dag.save_as_json(os.path.join(JOB_FOLDER, "dag.json"))
    best_bbox_iter_index = get_all_edges(JOB_FOLDER, dag, config)
    print(Fore.GREEN + f"(updated) All Edges Generated" + Fore.RESET)
    best_bbox_iter = dag.bbox.iterations[best_bbox_iter_index]
    print(Fore.GREEN + f"Best BBox Iteration: {best_bbox_iter.py_file} with score {best_bbox_iter.evaluation.score}" + Fore.RESET)
    return dag, best_bbox_iter

def get_all_nodes(JOB_FOLDER: str, dag: DAG, config: RunConfig) -> list[str]:
    bbox_str = dag.bbox.iterations[-1].code_str(JOB_FOLDER)
    # NODE
    best_node_iters = {}

    def process_node(node_name):
        return node_name, node_multi_path_sampling(JOB_FOLDER, dag, node_name, bbox_str, config=config)

    with ThreadPoolExecutor() as executor:
        results = executor.map(process_node, dag.nodes)

    for node_name, best_node_iter in results:
        best_node_iters[node_name] = best_node_iter

    # dag json has been updated in each individual tasks
    nodes_without_iters = check_iterations(dag)
    if nodes_without_iters != []:
        print(Fore.RED + f"- Found the following nodes without recorded iterations: {nodes_without_iters}" + Fore.RESET)
        return None
    print(Fore.GREEN + f"- All Node Generated with best iterations: {best_node_iters}" + Fore.RESET)
    return best_node_iters

def from_manual_dag(JOB_FOLDER: str, dag: DAG, config: RunConfig) -> None:
    bbox_iter = max(dag.bbox.iterations, key=lambda iter: iter.evaluation.score)
    bbox_str = bbox_iter.code_str(JOB_FOLDER)
    print(f"{Fore.GREEN} BBox Loaded from Existing DAG: {bbox_iter.py_file} {Fore.RESET} \n{bbox_str}\n---\n")
    best_node_iters = get_all_nodes(JOB_FOLDER, dag, config)
    if best_node_iters is None:
        print(Fore.RED + "Node generation failed, skipping global steps and early terminating..." + Fore.RESET)
        return JOB_FOLDER, dag
    # initial global update
    global_iter = aggregate(JOB_FOLDER, dag, best_node_iters, config)
    # check evaluation
    print(global_iter.evaluation.score)
    
def get_and_from_dag(shape_desc: str, config: RunConfig) -> tuple[str, DAG]:
    # print(Fore.BLUE + f"Shape: \n- {shape_desc}" + Fore.RESET)
    print(f"Shape: \n- {Fore.BLUE}{shape_desc}{Fore.RESET}")
    print(f"{config}")
    # if logger is not defined, create one
    if 'logger' not in globals():
        global logger
        logger = Logger("ShapeCraftLogger").get_logger()
        add_json_handler(logger)
    log_separator(logger, f"Shape: {shape_desc}")
    JOB_FOLDER, dag = new_job(shape_desc, config, empty_dag=True)  # False means we don't do hierarchical parsing to dag
    # print(Fore.GREEN + f"DAG Parsed and saved to {JOB_FOLDER}" + Fore.RESET)
    log_task_start(logger, f"DAG&BBOX")
    if config.use_bootstrapping:
        dag, best_bbox_iter = dag_bbox_dag_bbox_loop(JOB_FOLDER, shape_desc, config)  # get dag, get bbox, update dag, get bbox again
    else:
        dag, best_bbox_iter = dag_bbox_once(JOB_FOLDER, shape_desc, config)  # get dag, get bbox, no updates
    log_task_end(logger, f"DAG&BBOX")
    # best_bbox_iter = get_all_edges(JOB_FOLDER, dag, config)
    # dag, best_bbox_iter = plain_dag_bbox_once(JOB_FOLDER, shape_desc, config)  # get dag in plain way, get bbox, no updates
    # dag, best_bbox_iter = hierarchical_dag_bbox_once(JOB_FOLDER, shape_desc, config)  # get dag, get bbox, no updates
    # dag, best_bbox_iter = hierarchical_dag_bbox_dag_bbox_loop(JOB_FOLDER, shape_desc, config)  # get dag, get bbox, update dag, get bbox again
    log_task_start(logger, f"NODES")
    best_node_iters = get_all_nodes(JOB_FOLDER, dag, config)
    log_task_end(logger, f"NODES")
    if best_node_iters is None:
        print(Fore.RED + "Node generation failed, skipping global steps and early terminating..." + Fore.RESET)
        return JOB_FOLDER, dag
    # initial global update
    global_iter = aggregate(JOB_FOLDER, dag, best_bbox_iter, best_node_iters, config)
    if global_iter is None:
        print(Fore.RED + "Initial Global Aggregation failed, skipping subsequent global updates..." + Fore.RESET)
        return JOB_FOLDER, dag
    print(Fore.GREEN + f"Initial global score: {global_iter.evaluation.score}" + Fore.RESET)
    log_task_start(logger, f"GLOBAL")
    # global updates
    global_scores = [global_iter.evaluation.score]
    for gupdate in range(config.global_sampling.steps):
        # currently this is one-path with depth
        iter_name = f"global-{gupdate+1}"
        img_files = []
        for view in MULTI_RENDER_VIEWS:
            img_files.append(f"{iter_name}_{view}.png")
        global_iter = GlobalIter(
            py_file=f"{iter_name}.py",
            obj_file=f"{iter_name}.obj",
            img_files=img_files,
            eval_file=f"{iter_name}_eval.json",
        )
        global_iter = global_update_with_retry(JOB_FOLDER, dag, global_iter, config)
        global_scores.append(global_iter.evaluation.score)
        dag.verify_and_add_global_update(global_iter, root_folder=JOB_FOLDER)
        if global_iter.evaluation.score >= config.global_sampling.earlystop_score:
            print(Fore.GREEN + f"Global update early stop at iteration {gupdate+1}" + Fore.RESET)
            break
    best_global_score = max(global_scores)
    best_global_iter = global_scores.index(best_global_score)
    print(Fore.GREEN + f"Best global update iteration: {best_global_iter} ({best_global_score}/10)" + Fore.RESET)
    log_task_end(logger, f"GLOBAL")
    # selective combine
    selected_bbox_iter, selected_nodes_iters = select_the_best(JOB_FOLDER, dag, config)
    global_iter = aggregate(JOB_FOLDER, dag, selected_bbox_iter, selected_nodes_iters, config, iter_name="global-select")
    if global_iter is None:
        print(Fore.RED + "Selective Global Aggregation failed..." + Fore.RESET)
        return JOB_FOLDER, dag
    print(Fore.GREEN + f"Selective global score: {global_iter.evaluation.score}" + Fore.RESET)
    # save dag with global update
    dag.save_as_json(os.path.join(JOB_FOLDER, "dag.json"))
    # for now
    return JOB_FOLDER, dag


def exp_cap3D_shapenet(count: int=5, config: RunConfig=None, skip: int=0):
    '''
    Experiment with Cap3D ShapeNet dataset.
    '''
    shapenet_texts = load_cap3D_shapenet(count, skip)
    config = config if config is not None else RunConfig()
    for shape_desc in shapenet_texts:
        get_and_from_dag(shape_desc, config)

def exp_cap3D_objaverse(count: int=5, config: RunConfig=None, skip: int=0):
    '''
    Experiment with Cap3D Objaverse dataset.
    '''
    objaverse_texts = load_cap3D_objaverse(count, skip)
    config = config if config is not None else RunConfig()
    for shape_desc in objaverse_texts:
        get_and_from_dag(shape_desc, config)


if __name__ == '__main__':
    logger = Logger("ShapeCraftLogger").get_logger()
    add_json_handler(logger)
    
    prompts = [
        "A laptop with a thin, flat rectanglular base with rounded corners. The screen has a similar shape to the base but with thin bezel around it, and is opened at 90 degrees, forming a clean L-shape with the base. The keyboard is a flat rectangle with small, square keys and it is positioned right on the base. A touchpad with two physical buttons is located below the keyboard, but centered. A set of 2 cylindrical hinges connect the screen to the base, one on each end of the connecting edge. Overall, the laptop is wider than it is deep, with a thin profile.",
        "A wifi router with a rectangular base and four thin, vertical antenna. The base has a flat surface with small, round buttons and small spherical LED indicators. Each antenna is a thin cylindrical and extends upward from the center of its base, slightly angled outward. All four antennas are connected to the base from its behind, evenly spaced apart.",
        "A vertically positioned notebook with a rectangular cover, slightly larger than the pages inside. The cover has rounded corners. The notebook is bound on one side with a string of 5 metal rings, which have a larger diameter than the notebook's thickness."
    ]

    config = RunConfig.load("test_fast")

    for shape_desc in prompts:
        get_and_from_dag(shape_desc, config)
        print("Saving your tokens if you are running on a limited quota; if not, comment out the sys.exit line in pipelines/run.py")
        sys.exit(0)
