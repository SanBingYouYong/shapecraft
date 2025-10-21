import os
import json
from colorama import Fore

from dag.dag import *
from utils.consts import *
from pipelines.dag_parsing import get_dag
from pipelines.bbox import fit_bbox_with_node_iters
from pipelines.bbox import multi_path_sampling as bbox_multi_path_sampling
from pipelines.node import multi_path_sampling as node_multi_path_sampling
from pipelines.pipeline_utils import job_name, load_cap3D_shapenet, load_cap3D_objaverse, RunConfig
from pipelines.global_update import global_eval, global_update_with_retry, aggregate
from utils.code_ops import aggregate_script, extract_and_parse_jsonl
from llm.llms import Models, query

from prompt.selections import select_best_bbox_prep, select_best_node_prep


def get_nodes_image_paths(JOB_FOLDER: str, dag: DAG):
    nodes_img_paths: dict[str, list[str]] = {}
    for node_name, node in dag.nodes.items():
        if node_name not in nodes_img_paths:
            nodes_img_paths[node_name] = []
        node_iters: list[NodeIter] = node.iterations
        for node_iter in node_iters:
            IMG_PATH = os.path.join(JOB_FOLDER, node_iter.img_files[0])  # it would be too much, so we only use the three-quarter view
            if IMG_PATH not in nodes_img_paths[node_name]:
                nodes_img_paths[node_name].append(IMG_PATH)
    return nodes_img_paths

def get_bbox_image_paths(JOB_FOLDER: str, dag: DAG):
    IMG_PATHS = []
    for bbox_iter in dag.bbox.iterations:
        IMG_PATH = os.path.join(JOB_FOLDER, bbox_iter.img_files[0])
        if IMG_PATH not in IMG_PATHS:
            IMG_PATHS.append(IMG_PATH)
    return IMG_PATHS

def select_the_best(JOB_FOLDER: str, dag: DAG, config: RunConfig) -> tuple[BBoxIter, dict[str, NodeIter]]:
    '''
    Select the best bbox and node iter for the dag.
    '''
    BBOX_IMG_PATHS = get_bbox_image_paths(JOB_FOLDER, dag)
    user_msg, history = select_best_bbox_prep(dag, BBOX_IMG_PATHS)
    output, history = query(
        model=config.models.selection.bbox,
        user_msg=user_msg,
        history=history
    )
    output_parsed = extract_and_parse_jsonl(output)  # only if nothing was returned...?
    try:
        best_bbox_index = int(str(output_parsed[0]["best_bbox"]).strip().split(" ")[-1].strip())
    except IndexError:
        # Fallback: use the bbox's best-scored iteration
        best_bbox_index = max(
            range(len(dag.bbox.iterations)),
            key=lambda idx: dag.bbox.iterations[idx].evaluation.score
        )
    best_bbox_iter = dag.bbox.iterations[best_bbox_index]
    NODES_IMG_PATHS = get_nodes_image_paths(JOB_FOLDER, dag)
    best_node_iters = {}
    for node_name, node in dag.nodes.items():
        user_msg, history = select_best_node_prep(dag, node, NODES_IMG_PATHS[node_name])
        output, history = query(
            model=config.models.selection.node,
            user_msg=user_msg,
            history=history
        )
        output_parsed = extract_and_parse_jsonl(output)
        try:
            best_node_value = output_parsed[0]["best_node"]
            best_node_index = int(str(best_node_value).strip().split(" ")[-1].strip())
        except (ValueError, KeyError, IndexError):
            # Fallback: use the node's best-scored iteration
            best_node_index = max(
                range(len(node.iterations)),
                key=lambda idx: node.iterations[idx].evaluation.score
            )
        best_node_iters[node_name] = best_node_index    
    print(f"Best bbox iter: {best_bbox_index}")
    print(f"Best node iters: {best_node_iters}")
    return best_bbox_iter, best_node_iters

if __name__ == '__main__':
    # JOB_FOLDER = os.path.join(PROJ_ROOT_, "runs\\0501archive\\vol\\bitbucket\\sz2224\\shape\\shapecode\\runs\\250430_019")
    JOB_FOLDER = os.path.join(PROJ_ROOT_, "runs\\250430_019")
    dag_path = os.path.join(JOB_FOLDER, "dag.json")
    with open(dag_path, "r", encoding="utf-8") as f:
        json_data = json.load(f)
    dag = DAG.from_json(json_data)
    node = dag.nodes["seat_cushion"]
    nodes_img_paths = get_nodes_image_paths(JOB_FOLDER, dag)
    node_img_paths = nodes_img_paths[node.node_name]
    # print(f"nodes_img_paths: {nodes_img_paths}")

    # bbox_img_paths = get_bbox_image_paths(JOB_FOLDER, dag)
    # # print(f"bbox_img_paths: {bbox_img_paths}")

    # user_msg, history = select_best_bbox_prep(dag, bbox_img_paths)
    # # print(f"history: {history}")

    # output, history = query(
    #     model=Models.QWEN_VLMAX_LATEST,
    #     user_msg=user_msg,
    #     history=history
    # )
    # print(output)

    user_msg, history = select_best_node_prep(dag, node, node_img_paths)
    print(f"history: {history}")

    output, history = query(
        model=Models.QWEN_VLMAX_LATEST,
        user_msg=user_msg,
        history=history
    )
    print(output)
    

