'''
Prompts to do global updates.
'''

# read spem doc
# with open("examples/spem.md", "r", encoding="utf-8") as f:
#     spem_doc = f.read()
spem_doc = "<Wrapper Methods Documentation>"

'''
With only image and not evaluation feedbacks.
'''
def global_update_implicit_paramonly(shape_desc: str, dag_str: str, code_str: str):
    prompt = f"""
# Shape Program Improvement Instruction

A shape description of an object has been used to produce a Directed-Acyclic-Graph representation of its components as nodes and their relationships as edges, and Python methods have been generated for each node and their bounding boxes to produce and assembly the shape in Blender. You will be given the shape description, the DAG representation, the generated code snippets, and the image rendering of generated shape, and you need to first identify any problems in the generated code and shape, and then provide an updated version of the code that improves upon the original. You may assume that the code is already syntactically correct and only change their parameter values to achieve a better result. Note that you don't need to adjust positions based on the bounding box location, since it will be done automatically afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. Tuple parameters are in x-y-z order with z-axis up.

# Format

Return your response in the following format: 
You may start with a short pure-text summary of the problems you found, and then provide the updated code. Use the following format to help an automated pipeline to extract your code:
```python
# maintain original code structure, don't change method names or add/remove methods
# the bpy module is already imported, any methods and modules that original code uses are already imported too, do not import them again
# if original code imports any other modules, keep them as they are
```

# Shape Description

{shape_desc}

# DAG Representation

{dag_str}

# Generated Code

{code_str}

# Improved Code
"""
    return prompt

def global_update_withfeedback(dag_str: str, code_str: str, feedback_str: str):
    prompt = f"""
# Shape Program Improvement Instruction

An object has been decomposed into a Directed-Acyclic-Graph representation of its components as nodes and their relationships as edges, and Python methods have been generated for each node and their bounding boxes to produce and assembly the shape in Blender. Generated mesh are also evaluated based on image renderings. You will be given the shape description, the DAG representation, the generated code snippets, as well as evaluation and scores, and you need to provide an updated version of the code that addresses identified problems and improves upon the original. Note that you don't need to adjust positions based on the bounding box location, since corresponding shapes will be automatically fitted to them afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. The generated code and your updated code can use a set of wrapper methods, and their documentation is provided below. 

{spem_doc}

# Format

Return your response in the following format: 
```python
# any necessary imports, leave blank if not needed
# the bpy module and above wrapper methods are already imported, use as they were used on previous code, do not import them again
# maintain original code structure, don't change method names
# DO NOT remove or skip methods. If a method do not need to be changed, just copy it as is.
# if original code imports any other modules, keep them as they are
# do not include a main method or any lines that calls your methods - they will be called automatically afterwards. 
```

# DAG Representation

{dag_str}

# Generated Code

{code_str}

# Evaluation and Feedback

{feedback_str}

# Your Updated Code
"""
    return prompt

def global_update_withfeedback_no_spem(dag_str: str, code_str: str, feedback_str: str):
    prompt = f"""
# Shape Program Improvement Instruction

An object has been decomposed into a Directed-Acyclic-Graph representation of its components as nodes and their relationships as edges, and Python methods have been generated for each node and their bounding boxes to produce and assembly the shape in Blender. Generated mesh are also evaluated based on image renderings. You will be given the shape description, the DAG representation, the generated code snippets, as well as evaluation and scores, and you need to provide an updated version of the code that addresses identified problems and improves upon the original. Note that you don't need to adjust positions based on the bounding box location, since corresponding shapes will be automatically fitted to them afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. 

# Format

Return your response in the following format: 
```python
# any necessary imports, leave blank if not needed
# the bpy module is already imported
# maintain original code structure, don't change method names
# DO NOT remove or skip methods. If a method do not need to be changed, just copy it as is.
# if original code imports any other modules, keep them as they are
# do not include a main method or any lines that calls your methods - they will be called automatically afterwards. 
```

# DAG Representation

{dag_str}

# Generated Code

{code_str}

# Evaluation and Feedback

{feedback_str}

# Your Updated Code
"""
    return prompt


if __name__ == '__main__':
    print(global_update_implicit_paramonly(
        shape_desc="a cube",
        dag_str="a DAG representation of a cube",
        code_str="a code snippet that generates a cube",
    ))

