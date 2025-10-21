'''
Prompts to eval global shape generation results. Note that these are text parts only, and the vlm request method should be used to provide images for eval.
'''

'''
We are working with one single image for now.
'''
def global_eval_prompt(shape_desc: str, dag_str: str, code_str: str):
    prompt = f"""
# Shape Evaluation Instruction

You need to provide evaluation and feedback on a shape generation task. Given a shape description of an object, a Directed Acyclic Graph (DAG) representation of the object with components as nodes and their relationships as edges is provided, and LLM agents have generated Python scripts for each node in the DAG to create the shape for components, and also their corresponding bounding boxes that each node's shape will eventually be placed in. The code snippets have been executed and produced a mesh and image renderings. You will be provided with the original shape description, the DAG representation, the code snippets, and the image renderings of generated shape, and your task is to evaluate the generated code snippets based on the following criteria and provide feedback for each criterion, looking at both the generated code and the rendered image of the shape. The image views are in the order of front-right-top view (perspective, while the rest are orthographic), front and back, left and right, top and bottom. You should focus on the shape of the object, not the material, colour or texture since the object is rendered as raw mesh and the focus is on its shape.

On a scale of 1 to 10 (significant flaws score 1, generally acceptable score 5, and perfect examples score 10):
- **Structural Integrity**: Is the generated shape structurally sound? Does it have any missing or broken parts?
- **Geometric Accuracy**: Does the generated shape accurately represent the geometric properties of the node? Are the dimensions and proportions correct?
- **Alignment with Description**: Does the generated shape match the description provided? 
- **Code Validity**: Does the code work as intended, that you can locate and make sense between the code and the generated shape?
- **Visual Quality**: How visually appealing is the generated shape? Does it look realistic and well-formed?

# Format

For each criterion, write down your observations and reasonings first and then provide the score, followed by some feedback for improvement. Use the following jsonl format with exactly the same keys:

```jsonl
{{"criterion": "Structural Integrity", "observations": "<your observations here>", "reasoning": "<your reasoning here>", "score": <1-10 as integers not strings>, "feedback": "<your feedback here>"}}
{{"criterion": "Geometric Accuracy",...}}
{{"criterion": "Alignment with Description",...}}
{{"criterion": "Code Validity",...}}
{{"criterion": "Visual Quality",...}}
```

# Shape Description

{shape_desc}

# DAG Representation

{dag_str}

# Generated Code

{code_str}

# Evaluation
"""
    return prompt


def global_eval_selectnode_prompt(shape_desc: str, dag_str: str, code_str: str):
    prompt = f"""
# Shape Evaluation Instruction

Given a shape description of an object, a Directed Acyclic Graph (DAG) representation of the object with components as nodes and their relationships as edges is provided, and LLM agents have generated Python scripts for each node in the DAG to create the shape for components, and also their corresponding bounding boxes that each node's shape will eventually be placed in. The code snippets have been executed and produced a mesh and image renderings. You will be provided with the original shape description, the DAG representation, the code snippets, and the image renderings of generated shape, and your task is to identify the nodes that still need improvement and provide instructions for how to improve. The image views are in the order of front-right-top view (perspective, while the rest are orthographic), front and back, left and right, top and bottom. Focus on geometry and structure, not on material, colour or texture since the object is rendered as raw mesh and the focus here is to obtain a final shape that matches the description.

# Format

You may start by writing down your observations and reasonings, and then provide the list of nodes and corresponding instructions in the following jsonl format with exactly the same keys and node names: (wrap the whole jsonl in one jsonl code block, and each line is a jsonl object)
```jsonl
{{"node": "<node_name>", "instructions": "<your instructions here>"}}
{{...}}
```

# Shape Description

{shape_desc}

# DAG Representation

{dag_str}

# Generated Code

{code_str}

# Your Selection and Instructions
"""
    return prompt
