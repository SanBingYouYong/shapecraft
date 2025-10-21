'''
A series of prompts for generating script for a node using SPEM.
'''

# read spem doc
# with open("examples/spem.md", "r", encoding="utf-8") as f:
    # spem_doc = f.read()
# placeholder spem doc for visualization
spem_doc = "<Wrapper Methods Documentation>"

'''
With global info on overall shape and other nodes.
'''
def node_spem_globalview(dag_str: str, node: str):
    prompt = f"""
# Shape Program Generation Instruction

You need to write a Python method to create a shape in Blender. Specifically, an object has been decomposed into a Directed Acyclic Graph (DAG) representation and you are in charge of writing the code for a specific node in the DAG. The node represents a component of the object, and you need to create the geometry for that component only. You will be given the overall DAG representation of the object along with the shape description of the node you are working on. Your code can use a set of wrapper methods to create shapes and apply modifiers, their documentation is provided below. Focus on geometry and ignore other properties like texture or material in the shape description. 

{spem_doc}

# Format

Return your code in the following method-only format: 
```python
# any necessary imports, leave blank if not needed
# wrapper methods are already imported, do not import them again
def main():  # do not include any parameters in the method signature, as it will later be automatically called as is without any parameters
    # write your code here, you may use the provided wrapper methods directly.
```

# Overall DAG

{dag_str}

# Your Node Description

{node}

# Your Code
"""
    return prompt

def node_spem_globalview_withbbox(dag_str: str, node_str: str):
    prompt = f"""
# Shape Program Generation Instruction

You need to write a Python method to create a shape in Blender. Specifically, an object has been decomposed into a Directed Acyclic Graph (DAG) representation and you are in charge of writing the code for a specific node in the DAG. The node represents a component of the object and comes with descriptions of its own shape and its bounding volume, and you need to create the geometry for that component only. You will be given the overall DAG representation of the object along with the shape description of the node you are working on. Note that you don't need to adjust positions based on the bounding volumes, since it will be fitted automatically afterwards. Your code can use a set of wrapper methods to create shapes and apply modifiers, their documentation is provided below. Focus on geometry and ignore other properties like texture or material in the shape description. 

{spem_doc}

# Format

Return your code in the following method-only format: 
```python
# any necessary imports, leave blank if not needed
# wrapper methods are already imported, do not import them again
def main():  # do not include any parameters in the method signature, as it will later be automatically called as is without any parameters
    # write your code here, you may use the provided wrapper methods directly.
```

# Overall DAG

{dag_str}

# Your Node Description

{node_str}

# Your Code
"""
    return prompt

def node_no_spem_globalview(dag_str: str, node_str: str):
    prompt = f"""
# Shape Program Generation Instruction

You need to write a Python method to create a shape in Blender. Specifically, an object has been decomposed into a Directed Acyclic Graph (DAG) representation and you are in charge of writing the code for a specific node in the DAG. The node represents a component of the object and comes with descriptions of its own shape and its bounding volume, and you need to create the geometry for that component only. You will be given the overall DAG representation of the object along with the shape description of the node you are working on. Note that you don't need to adjust positions based on the bounding volumes, since it will be fitted automatically afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. 

# Format

Return your code in the following method-only format: 
```python
# any necessary imports, leave blank if not needed
def main():  # do not include any parameters in the method signature, as it will later be automatically called as is without any parameters
    # write your code here
```

# Overall DAG

{dag_str}

# Your Node Description

{node_str}

# Your Code
"""
    return prompt


def node_refine_prompt():
    prompt = f"""
Your code has been executed in Blender and produced a shape rendered in the image. Please identify problems and apply fixes to your code. Wrap your updated code in the same method-only format as before. If there are no more problems worth fixing, say "task done".
"""
    return prompt

# without image
def node_sgvb_update_with_feedback(dag_str: str, node_str: str, code_str: str, feedback: str):
    prompt = f"""
# Shape Program Improvement Instruction

You need to improve a code snippet for a shape generation task. Given a shape description of an object, a Directed Acyclic Graph (DAG) representation of the object with components as nodes is provided, and each node contains information on its own shape and its bounding volume. A Python script has been written for a specific node in the DAG to create the shape for that component of the object. You will be given the overall DAG representation of the object along with the shape description and generated code of the node you are working on, as well as some evaluation and feedback on the generation results. Your task is to improve the code based on these information. Note that you don't need to adjust positions based on the boudning volume, since it will be fitted automatically afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. 

Your code can use a set of wrapper methods to create shapes and apply modifiers, their documentation is provided below: 

{spem_doc}

# Format

Return your code in the following method-only format: 
```python
# maintain original code structure, don't change method names or add/remove methods
# the bpy module is already imported, any methods and modules that original code uses are already imported too, do not import them again
# if original code imports any other modules, keep them as they are
# if you need to import any new modules, do it at the top of the code
```

# Overall DAG

{dag_str}

# Your Node Description

{node_str}

# Previous Code

{code_str}

# Feedback

{feedback}

# Your Updated Code
"""
    return prompt

# without image
def node_no_spem_gvb_update_with_feedback(dag_str: str, node_str: str, code_str: str, feedback: str):
    prompt = f"""
# Shape Program Improvement Instruction

You need to improve a code snippet for a shape generation task. Given a shape description of an object, a Directed Acyclic Graph (DAG) representation of the object with components as nodes is provided, and each node contains information on its own shape and its bounding volume. A Python script has been written for a specific node in the DAG to create the shape for that component of the object. You will be given the overall DAG representation of the object along with the shape description and generated code of the node you are working on, as well as some evaluation and feedback on the generation results. Your task is to improve the code based on these information. Note that you don't need to adjust positions based on the boudning volume, since it will be fitted automatically afterwards. Focus on geometry and ignore other properties like texture or material in the shape description. 

# Format

Return your code in the following method-only format: 
```python
# maintain original code structure, don't change method names or add/remove methods
# the bpy module is already imported, any methods and modules that original code uses are already imported too, do not import them again
# if original code imports any other modules, keep them as they are
# if you need to import any new modules, do it at the top of the code
```

# Overall DAG

{dag_str}

# Your Node Description

{node_str}

# Previous Code

{code_str}

# Feedback

{feedback}

# Your Updated Code
"""
    return prompt


if __name__ == '__main__':
    print(node_no_spem_gvb_update_with_feedback("<DAG>", "<node>", "<previous code>", "<feedback>"))

