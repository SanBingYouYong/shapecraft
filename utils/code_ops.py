from utils.consts import *
import yaml
import json
from typing import List, Dict
from dag.dag import DAG, NodeIter, BBoxIter
import os
from colorama import Fore

def extract_python_code(response: str) -> str:
    '''
    Extracts the python code from ```python\n<code>\n``` as str.
    '''
    lines = response.strip().split('\n')
    if lines[0] == "```python" and lines[-1] == "```":
        return '\n'.join(lines[1:-1])
    code_block = False
    code_lines = []
    for line in lines:
        if line.startswith("```python"):
            code_block = True
        elif code_block:
            if line.startswith("```"):
                break
            code_lines.append(line)
    return '\n'.join(code_lines)

def extract_jsonl(response: str) -> str:
    '''
    Extracts the jsonl code from ```jsonl\n<code>\n``` as str.
    # TODO: sometimes multiple jsonl blocks are returned, need to handle that; already specified in prompt, but just in case
    '''
    lines = response.strip().split('\n')
    if lines[0] == "```jsonl" and lines[-1] == "```":
        return '\n'.join(lines[1:-1])
    code_block = False
    code_lines = []
    for line in lines:
        if line.startswith("```jsonl"):
            code_block = True
        elif code_block:
            if line.startswith("```"):
                break
            code_lines.append(line)
    return '\n'.join(code_lines)

def extract_and_parse_jsonl(response: str, verify_for_eval: bool=False, raise_error: bool=False) -> List[dict]:
    '''
    if verify, then ensure that keys are just Structural Integrity, Geometric Accuracy, Alignment with Description, Code Validity, Visual Quality. 
    '''
    jsonl_lines = extract_jsonl(response)
    jsonl_lines = jsonl_lines.strip().split('\n')
    jsonl_lines = [line for line in jsonl_lines if line.strip() != ""]
    loaded_lines = []
    problem = False
    for i in range(len(jsonl_lines)):
        try:
            loaded_lines.append(json.loads(jsonl_lines[i]))
        except json.JSONDecodeError:
            problem = True
            print(Fore.RED + f"Skipping Invalid JSONL format: {jsonl_lines[i]}" + Fore.RESET)
            continue
    if problem:
        jsonl_str = "\n".join(jsonl_lines)
        print(Fore.RED + f"Invalid JSONL format detected. Displaying raw lines: \n{jsonl_str}" + Fore.RESET)
    jsonl_lines = loaded_lines
    if verify_for_eval:
        keys = ["Structural Integrity", "Geometric Accuracy", "Alignment with Description", "Code Validity", "Visual Quality"]
        found_keys = set()
        for line in jsonl_lines:
            found_keys.add(line["criterion"])
        if found_keys != set(keys):
            if raise_error:
                raise ValueError(f"Invalid keys found in JSONL: {found_keys}. Expected keys: {keys}")
            else:
                print(Fore.RED + f"Invalid keys found in JSONL: {found_keys}. Expected keys: {keys}" + Fore.RESET)
    return jsonl_lines


def extract_and_parse_yaml(response: str) -> dict:
    '''
    Extracts the yaml code from ```yaml\n<code>\n``` as dict.
    '''
    lines = response.strip().split('\n')  # TODO: check if other responses are bother by the same "" "" start/end too
    if lines[0].strip() == "```yaml" and lines[-1].strip() == "```":
        return yaml.safe_load('\n'.join(lines[1:-1]))
    # the yaml dict structure may no be valid anymore
    code_block = False
    code_lines = []
    for line in lines:
        line = line.strip()
        if line.startswith("```yaml"):
            code_block = True
        elif code_block:
            if line.startswith("```"):
                break
            code_lines.append(line)
    return yaml.safe_load('\n'.join(code_lines))

def join_python_codes(dest_file: str, *src_files: str):
    with open(dest_file, "w", encoding="utf-8") as f:
        for src_file in src_files:
            with open(src_file, "r", encoding="utf-8") as g:
                f.write(g.read())
                f.write("\n")

def fit_bbox_lines(node_name):
    return f"""
# Fit BBox for {node_name}
bbox_obj_name = '{node_name}_bbox'
{node_name}_bbox()
bpy.ops.object.select_all(action='DESELECT')
{node_name}()
nodeobj_names = [obj.name for obj in bpy.context.selected_objects]
normalize_objects_by_name(nodeobj_names, bbox_obj_name, uniform_scale=False)
bpy.data.objects.remove(bpy.data.objects[bbox_obj_name])
"""

def concat_for_bbox_shape(bbox_py: str, dest_file: str):
    '''
    Current method to concat only the bbox cube method and llm-generated code into a single file. Norm and export as usual.
    '''
    with open(CUBE_, "r", encoding="utf-8") as f:
        cube_py = f.read()
    with open(NORM_AND_EXPORT_, "r", encoding="utf-8") as f:
        norm_and_export_py = f.read()
    concat_py = "\n".join([cube_py, bbox_py, norm_and_export_py])
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(concat_py)

def concat_for_global_exec(pycode: str, node_names: List[str], dest_file: str):
    '''
    Concat the spem, cube, pycode, and dynamic fit-bbox method calls based on node names + export.
    '''
    with open(CUBE_, "r", encoding="utf-8") as f:
        cube_py = f.read()
    with open(SPEM_, "r", encoding="utf-8") as f:
        spem_py = f.read()
    with open(FIT_BBOX_, "r", encoding="utf-8") as f:
        fit_bbox_py = f.read()
    with open(NORM_AND_EXPORT_AS_IS_, "r", encoding="utf-8") as f:
        norm_and_export_py = f.read()
    # clear default objects
    cleanup_lines = """
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
"""
    # dynamic method calls
    # for all nodes: deselect all, execute node method, node objects will become selected, get their names, deselect, execute bbox method, get bbox object names, deselect, call fit bbox method with names
    # then norm and export
    dynamics_lines = []
    for node_name in node_names:
        dynamics_lines.append(fit_bbox_lines(node_name))
    dynamics_lines = "\n".join(dynamics_lines)
    concat_py = "\n".join([spem_py, cube_py, fit_bbox_py, pycode, cleanup_lines, dynamics_lines, norm_and_export_py])
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(concat_py)

def concat_dest_shape_rawpy(shape_py: str, dest_file: str):
    '''
    Current method to concat all code snippets and llm-generated code into a single file.
    '''
    # with open(PRIMITIVES_, "r", encoding="utf-8") as f:
    #     primitives_py = f.read()
    # with open(EXTRA_, "r", encoding="utf-8") as f:
    #     extra_py = f.read()
    # with open(ALL_MODIFIERS_, "r", encoding="utf-8") as f:
    #     mod_py = f.read()
    # combined spem
    with open(SPEM_, "r", encoding="utf-8") as f:
        spem_py = f.read()
    with open(NORM_AND_EXPORT_, "r", encoding="utf-8") as f:
        norm_and_export_py = f.read()
    concat_py = "\n".join([spem_py, shape_py, norm_and_export_py])
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(concat_py)

def concat_dest_shape_pyfile(shape_file: str, dest_file: str):
    with open(PRIMITIVES_, "r", encoding="utf-8") as f:
        primitives_py = f.read()
    with open(NORM_AND_EXPORT_, "r", encoding="utf-8") as f:
        norm_and_export_py = f.read()
    with open(shape_file, "r", encoding="utf-8") as f:
        shape_py = f.read()
    concat_py = "\n".join([primitives_py, shape_py, norm_and_export_py])
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(concat_py)

def concat_for_clean_norm_export(pycode: str, dest_file: str):
    with open(CLEAN_UP_, "r", encoding="utf-8") as f:
        cleanup_py = f.read()
    with open(NORM_AND_EXPORT_AS_IS_, "r", encoding="utf-8") as f:
        norm_and_export_py = f.read()
    concat_py = "\n".join([cleanup_py, pycode, norm_and_export_py])
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(concat_py)

def read_py_as_lines(py_file: str) -> List[str]:
    with open(py_file, 'r', encoding='utf-8') as file:
        lines = file.readlines()
    return lines

def read_node_lines_renamed(PY_FILE: str, node_name: str) -> List[str]:
    with open(PY_FILE, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    renamed_lines = []
    for line in lines:
        if line.strip().startswith("def main("):
            # Replace 'main' with the new name, keeping the rest of the line
            line = line.replace("def main(", f"def {node_name}(")
        renamed_lines.append(line)
    
    return renamed_lines

def aggregate_script(JOB_FOLDER: str, dag: DAG, bbox_iter: BBoxIter, best_iters: dict, py_dest: str):
    '''
    Combine all script for the dag: bbox as is and all nodes with main replaced by node name
    '''
    aggregated_lines = ["# Bounding Boxes:\n"]
    bbox_file = os.path.join(JOB_FOLDER, bbox_iter.py_file)
    aggregated_lines += read_py_as_lines(bbox_file) + ["\n\n# Nodes:\n"]
    
    for node_name in dag.nodes:
        node = dag.nodes[node_name]
        node_iter: NodeIter = node.iterations[best_iters[node_name]]
        node_file = os.path.join(JOB_FOLDER, node_iter.py_file)
        aggregated_lines += read_node_lines_renamed(node_file, node_name) + ["\n\n"]
    
    # write to file
    with open(os.path.join(JOB_FOLDER, py_dest), "w", encoding="utf-8") as f:
        f.writelines(aggregated_lines)



if __name__ == '__main__':
    with open(PROJ_ROOT_ + "/runs/250416_002/global-0.py", "r", encoding="utf-8") as f:
        pycode = f.read()
    concat_for_global_exec(pycode, ["body", "handle"], "tempout.py")

    # JOB_FOLDER = "C:\\ZSY\\imperial\\research\\shapecode\\runs\\250415_010"
    # aggregated_lines = []
    # bbox_file = os.path.join(JOB_FOLDER, "bbox-0.py")
    # aggregated_lines += read_py_as_lines(bbox_file)

    # aggregated_lines += ["\n\n"]
    
    # nodes = ["cylinder", "handle"]
    # for node_name in nodes:
    #     node_file = os.path.join(JOB_FOLDER, f"node-{node_name}-0.py")
    #     aggregated_lines += read_node_lines_renamed(node_file, node_name)
    #     aggregated_lines += "\n\n"
    # print(aggregated_lines)
    # print("".join(aggregated_lines))

    
#     yml = """
#  ```yaml
# Structural Integrity:
#     observations: The generated shape appears to be structurally sound with no missing or broken parts visible in the image.
#     reasoning: The chair is composed of cylinders and rectangular prisms, which are connected in a way that suggests stability and support.
#     score: 9
#     feedback: The structure looks solid and well-built.
# Geometric Accuracy:
#     observations: The generated shape accurately represents the geometric properties of the chair node in the DAG. The dimensions and proportions seem correct, with a slanted backrest and a cushioned seat.
#     reasoning: The chair's design is consistent with the description provided in the DAG.
#     score: 10
#     feedback: The geometric accuracy is excellent.
# Alignment with Description:
#     observations: The generated shape matches the description provided in the DAG for a four-legged chair with a slanted backrest and a cushioned seat.
#     reasoning: The image shows a chair that aligns well with the given description.
#     score: 10
#     feedback: The alignment with the description is perfect.
# Code Validity:
#     observations: The code provided appears to be valid and correctly implements the chair structure as described in the DAG.
#     reasoning: The code uses appropriate functions and arguments to create the chair, and the resulting shape matches the intended design.
#     score: 10
#     feedback: The code is valid and effectively generates the chair.
# Visual Quality:
#     observations: The generated shape has a realistic appearance and looks well-formed.
#     reasoning: The chair appears to be visually appealing, with a clear distinction between the seat cushion, backrest, legs, and support bars.
#     score: 9
#     feedback: The visual quality is excellent, with only minor imperfections that do not detract from the overall appearance of the chair.
# ```
# """
#     yml = extract_and_parse_yaml(yml)
#     print(yml)
#     # for k, v in yml.items():
#     #     print(k, v["score"])
#     # print(sum([v["score"] for k, v in yml.items()]) / len(yml))
