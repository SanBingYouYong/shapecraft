from typing import List, Dict
import os
import json
from dataclasses import dataclass
from utils.named_colours import get_named_colours
from colorama import Fore

'''
Only as data records. 
'''

class Evaluation:
    def __init__(self, score: float, filepath: str):
        self.score = score
        self.filepath = filepath

    def to_str(self, JOB_FOLDER):
        '''
        Returns the evaluation string. 
        Supports two formats:
        1. Criterion-based evaluation for nodes and global updates. 
        2. Bounding box-based evaluation for each node.
        '''
        eval_path = os.path.join(JOB_FOLDER, self.filepath)
        with open(eval_path, "r", encoding="utf-8") as f:
            content = json.load(f)

        output = []
        if all("criterion" in entry for entry in content):
            # Criterion-based evaluation
            for entry in content:
                formatted = (
                    f"### Criterion: {entry['criterion']}\n"
                    f"- **Observations**: {entry['observations']}\n"
                    f"- **Reasoning**: {entry['reasoning']}\n"
                    f"- **Score**: {entry['score']}/10\n"
                    f"- **Feedback**: {entry['feedback']}\n"
                )
                output.append(formatted)
        elif all("bbox" in entry for entry in content):
            # Bounding box-based evaluation
            for entry in content:
                formatted = (
                    f"### Bounding Box: {entry['bbox']}\n"
                    f"- **Feedback**: {entry['feedback']}\n"
                    f"- **Score**: {entry['score']}/10\n"
                )
                output.append(formatted)
        else:
            raise ValueError("Unsupported evaluation format in the JSON file.")

        return "\n".join(output)
    
    def to_json(self):
        return {
            "score": self.score,
            "filepath": self.filepath
        }
    
    def from_json(json_data):
        return Evaluation(json_data["score"], json_data["filepath"])

class ElemIter:
    def __init__(self, py_file: str, obj_file: str, img_files: list[str], eval_file: str):
        '''
        Expects paths relative to dag.json.
        '''
        self.py_file = py_file
        self.obj_file = obj_file
        self.img_files = img_files
        self._eval_file = eval_file
        self.evaluation = Evaluation(-1, eval_file)
    
    def record_eval(self, score: float, content: dict, JOB_FOLDER: str):
        '''
        Records the evaluation score and filepath.
        '''
        self.evaluation.score = score
        with open(os.path.join(JOB_FOLDER, self._eval_file), "w", encoding="utf-8") as f:
            json.dump(content, f, indent=4)

    def verify(self, root_folder: str, raise_errors: bool=False) -> bool:
        '''
        Verifies that the iteration exists before recording it.
        If raise_errors is False, returns False instead of raising an error.
        '''
        py_path = os.path.join(root_folder, self.py_file)
        obj_path = os.path.join(root_folder, self.obj_file)
        img_paths = [os.path.join(root_folder, img_file) for img_file in self.img_files]
        eval_path = os.path.join(root_folder, self.evaluation.filepath)
        try:
            if not os.path.exists(py_path):
                raise FileNotFoundError(f"Python file {py_path} not found.")
            if not os.path.exists(obj_path):
                raise FileNotFoundError(f"Object file {obj_path} not found.")
            for img_path in img_paths:
                if not os.path.exists(img_path):
                    raise FileNotFoundError(f"Image file {img_path} not found.")
            if not os.path.exists(eval_path):
                raise FileNotFoundError(f"Evaluation file {eval_path} not found.")
            if self.evaluation.score == -1:
                raise ValueError(f"Evaluation placeholder not updated.")
        except (FileNotFoundError, ValueError) as e:
            if raise_errors:
                raise e
            print(Fore.RED + f"Verification failed: {e}" + Fore.RESET)
            return False
        return True
    
    def code_str(self, JOB_FOLDER):
        '''
        Returns the code string of the Python file.
        '''
        py_path = os.path.join(JOB_FOLDER, self.py_file)
        with open(py_path, "r", encoding="utf-8") as f:
            code_str = f.read()
        code_str = f"```python\n{code_str}\n```"
        return code_str

    def to_json(self):
        return {
            "py_file": self.py_file,
            "obj_file": self.obj_file,
            "img_files": self.img_files,
            "evaluation": self.evaluation.to_json() if self.evaluation else None  # None in json will be null
        }
    
    @staticmethod
    def from_json(json_data, clz=None):
        if clz is None:
            clz = ElemIter
        evaluation = Evaluation.from_json(json_data["evaluation"]) if json_data["evaluation"] else None
        if not evaluation:
            raise ValueError("Evaluation data is missing.")
        elem_iter = clz(json_data["py_file"], json_data["obj_file"], json_data["img_files"], 
                             evaluation.filepath)
        elem_iter.evaluation = evaluation
        return elem_iter

@dataclass
class IterPaths:
    DAGFILE: str
    PYFILE: str
    OBJFILE: str
    IMGFILES: list[str]
    EVALFILE: str
    DEST_PYFILE: str

    @staticmethod
    def from_iter(iter_obj: ElemIter, root: str) -> 'IterPaths':
        return IterPaths(
            os.path.join(root, "dag.json"),
            os.path.join(root, iter_obj.py_file),
            os.path.join(root, iter_obj.obj_file),
            [os.path.join(root, img_file) for img_file in iter_obj.img_files],
            os.path.join(root, iter_obj.evaluation.filepath),
            os.path.join(root, "dynamic", f"dest_{iter_obj.py_file}"),
        )

class NodeIter(ElemIter):
    pass

class Node:
    def __init__(self, node_name: str, shape_description: str, bbox_desc: str):
        self.node_name = node_name
        self.shape_description = shape_description
        self.bbox_description = bbox_desc
        self.iterations: List[NodeIter] = []

    def verify_and_add_iteration(self, node_iter: NodeIter, root_folder: str):
        verified = node_iter.verify(root_folder)
        if verified:
            self.iterations.append(node_iter)
        return verified

    def add_iteration(self, py_file, obj_file, img_files, eval_score):
        self.iterations.append(NodeIter(py_file, obj_file, img_files, eval_score))

    def to_str(self, md_list: bool=True):
        s = f"Node: {self.node_name} | Shape Description: {self.shape_description} | Bounding Volume Description: {self.bbox_description}"
        if md_list:
            s = f"- {s}"
        return s

    def to_json(self):
        return {
            "node_name": self.node_name,
            "shape_description": self.shape_description,
            "bbox_description": self.bbox_description,
            "iterations": [it.to_json() for it in self.iterations]
        }
    
    @staticmethod
    def from_json(json_data):
        node = Node(json_data["node_name"], json_data["shape_description"], json_data["bbox_description"])
        node.iterations = [NodeIter.from_json(it, NodeIter) for it in json_data["iterations"]]
        return node

class BBoxIter(ElemIter):
    pass

class Colour:
    def __init__(self, name: str, rgb: tuple):
        self.name = name
        self.rgb = rgb
    
    def to_json(self):
        return {
            "name": self.name,
            "rgb": self.rgb
        }
    
    @staticmethod
    def from_json(json_data):
        return Colour(json_data["name"], tuple(json_data["rgb"]))

class BBox:
    def __init__(self, colours: Dict[str, Colour]|None=None, iterations: List[BBoxIter]|None=None):
        self.colours = colours if colours is not None else {}
        self.iterations: List[BBoxIter] = iterations if iterations is not None else []
    
    def colour_nodes(self, node_names: List[str]):
        colours = get_named_colours(len(node_names))
        for i, node_name in enumerate(node_names):
            colour_name, colour = colours[i]
            self.colours[node_name] = Colour(colour_name, colour)
    
    def verify_and_add_iteration(self, bbox_iter: BBoxIter, root_folder: str):
        verified = bbox_iter.verify(root_folder)
        if verified:
            self.iterations.append(bbox_iter)
        return verified
    
    def colour_str(self):
        return "- " + "\n- ".join([f"{name}: {colour.name}" for name, colour in self.colours.items()]) + "\n"

    def to_json(self):
        return {
            "colours": {name: colour.to_json() for name, colour in self.colours.items()},
            "iterations": [it.to_json() for it in self.iterations]
        }
    
    @staticmethod
    def from_json(json_data):
        colours = {name: Colour.from_json(colour) for name, colour in json_data["colours"].items()}
        iterations = [BBoxIter.from_json(it, BBoxIter) for it in json_data["iterations"]]
        return BBox(colours, iterations)

class GlobalIter(ElemIter):
    def get_img_abs_paths(self, JOB_FOLDER: str) -> list[str]:
        IMG_PATHS = []
        for img_file in self.img_files:
            IMG_PATH = os.path.join(JOB_FOLDER, img_file)
            IMG_PATHS.append(IMG_PATH)
        return IMG_PATHS

'''
Assumption: unique nodes and edges, using names as IDs.
'''
class DAG:
    def __init__(self, shape_description: str):
        self.shape_description = shape_description
        self.nodes: Dict[str, Node] = {}
        self.bbox: BBox = BBox()
        self.global_updates: List[GlobalIter] = []
    
    def verify_and_add_global_update(self, global_iter: GlobalIter, root_folder: str):
        verified = global_iter.verify(root_folder)
        if verified:
            self.global_updates.append(global_iter)
        return verified
    
    def add_node(self, node: Node):
        node_id = node.node_name
        self.nodes[node_id] = node
    
    def format_nodes(self):
        return "\n".join([node.to_str() for node in self.nodes.values()])

    def to_str(self):
        return f"DAG: {self.shape_description}\n{self.format_nodes()}\n"
    
    def to_json(self):
        return {
            "shape_description": self.shape_description,
            "nodes": {id: node.to_json() for id, node in self.nodes.items()},
            "bbox": self.bbox.to_json(),
            "global_updates": [update.to_json() for update in self.global_updates]
        }
        
    def save_as_json(self, file_path: str):
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_json(), f, indent=4)
    
    @staticmethod
    def from_json(json_data):
        dag = DAG(json_data["shape_description"])
        dag.nodes = {id: Node.from_json(node) for id, node in json_data["nodes"].items()}
        dag.bbox = BBox.from_json(json_data["bbox"])
        dag.global_updates = [GlobalIter.from_json(update, GlobalIter) for update in json_data["global_updates"]]
        return dag


if __name__ == '__main__':
    # with open("dag/example_dag.json", "r", encoding="utf-8") as f:
    with open("./runs/collected/manual_prompts/gpt_manual_runs/250514_001/dag.json", "r", encoding="utf-8") as f:
        dag_json = json.load(f)
    dag = DAG.from_json(dag_json)
    print(dag.to_str())
