'''
Prompts for generating all cubid bounding boxes based on all edges and their descriptions in the dag, relying on primitive cube wrapper method solely.
'''

def all_bbox_prompt(shape_desc: str, dag_str: str):
    prompt = f"""
# Bounding Box Generation Instruction

You will be given a shape description of an object and a Directed Acyclic Graph (DAG) representation of the object's components and their relationships. Each node in the DAG represents a component of the object, and is accompanied with descriptions of their own shape and bounding volume. Your task is to write Python methods for each node that generates a suitable bounding box based on the bounding volume descriptions defined in the DAG. Treat each node as a whole and always generate only one single bounding box in each node's method. When a node contains repeated instances, follow bounding volume instructions to generate a single bounding box that contains all of them. Focus on geometry and ignore other properties like texture or material in the shape description. 

You may use the following wrapper method directly to create a cube as bounding box:
- **cube_bounding_box(name="node_name_bbox", position=(0, 0, 0), scale=(1, 1, 1))**: Generates a cube. The tuples are in x-y-z order and z-axis points upward. Parameter values are floats. Make sure to use the same name as the node name in the DAG and suffix it with "_bbox". It returns the object reference of the created cube and make sure you return it too.

# Format

Return your code in the following methods-only format: 
```python
# any necessary imports, leave blank if not needed
# the wrapper method cube_bounding_box is already imported, do not import it again
def node_name_bbox():  # use exact node name suffixed with _bbox to name your method too, do not include any parameters in the method signature, as it will later be automatically called as is without any parameters
    # write your code here, you may use the provided wrapper method directly.
    # define any parameters inside as no parameters will be supplied when the method is called
# any more bbox methods for other nodes
# do not include a main method or any lines that calls your methods - they will be called automatically afterwards. 
```

# Shape Description

{shape_desc}

# DAG Representation

{dag_str}

# Your Code
"""
    return prompt

def all_bbox_update_prompt(shape_desc: str, dag_str: str, code_str: str, feedback: str):
    prompt = f"""
# Bounding Box Improvement Instruction

You need to improve a code snippet for a bounding box generation task. Given the shape description of an object and a Directed Acyclic Graph (DAG) representation of the object with nodes as its component and each node contains descriptions of their own shape and bounding volume. A Python script has been written to implement methods that generate bounding boxes for each node. You will be provided with these information along with evaluation and feedback regarding the generated bounding boxes, and your task is to improve the code snippet. Treat each node as a whole and always generate only one single bounding box in each node's method. When a node contains repeated instances, follow bounding volume instructions to generate a single bounding box that contains all of them. Focus on geometry and ignore other properties like texture or material in the shape description. 

You may use the following wrapper method directly to create a cube as bounding box:
- **cube_bounding_box(name="node_name_bbox", position=(0, 0, 0), scale=(1, 1, 1))**: Generates a cube. The tuples are in x-y-z order and z-axis points upward. Parameter values are floats. Make sure to use the same name as the node name in the DAG and suffix it with "_bbox". It returns the object reference of the created cube and make sure you return it too.

# Format

Return your code in the following method-only format: 
```python
# maintain original code structure, don't change method names or add/remove methods
# the bpy module is already imported, any methods and modules that original code uses are already imported too, do not import them again
# if original code imports any other modules, keep them as they are
# if you need to import any new modules, do it at the top of the code
# do not include a main method or any lines that calls your methods - they will be called automatically afterwards. 
```

# Shape Description

{shape_desc}

# DAG Representation

{dag_str}

# Previous Code

{code_str}

# Feedback

{feedback}

# Your Updated Code
"""
    return prompt


def bbox_eval_prompt(colour_str: str):
    prompt = f"""
# Bounding Box Evaluation Instruction

An object has been decomposed into its components and a bounding box has been generated for each component. The bounding boxes are represented with different colours in the images attached. You will be given information about the bounding boxes and their corresponding colours, and your task is to provide evaluation and feedback for each bounding box so that they can be improved. The image views are in the order of front-right-top view (perspective, while the rest are orthographic), front and back, left and right, top and bottom. 

On a scale of 1 to 10 (significant flaws score 1, generally acceptable score 5, and perfect examples score 10), please evaluate the following criteria:
- **Structural Integrity**: Is the bounding box structurally sound? Does it have any missing or broken parts?
- **Geometric Accuracy**: Does the bounding box accurately represent the geometric properties of the node? Are the dimensions and proportions correct?
- **Alignment with Description**: Does the bounding box match the description provided?
- **Code Validity**: Does the code work as intended, that you can locate and make sense between the code and the generated shape?

# Format

You will receive mapping of bounding boxes to colours in the following format: 
```
- bounding box name: colour name
```

And for each bounding box, you will provide feedback first and then give a score in the following jsonl format: (wrap the whole jsonl in one jsonl code block, and each line is a jsonl object)

```jsonl
{{"bbox": "bounding box name", "feedback": "your feedback here", "score": 0-10 as integer not string}}
{{...}}
```

Use exact keys and bounding box names as provided. 

# Colours

{colour_str}

# Your Evaluation
"""
    return prompt


if __name__ == '__main__':
    print(all_bbox_update_prompt("<shape description>", "<DAG>", "<previous code>", "<feedback>"))
