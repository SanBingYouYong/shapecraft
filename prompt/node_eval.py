'''
Prompts to eval node generation results. Note that these are text parts only, and the vlm request method should be used to provide images for eval.
'''

'''
We are working with one single image for now.
'''
def node_eval_prompt(dag_str: str, node_str: str, code_str: str):
    prompt = f"""
# Shape Evaluation Instruction

You need to provide evaluation and feedback on a shape generation task. Given a shape description of an object, a Directed Acyclic Graph (DAG) representation of the object with components as nodes and their relationships as edges is provided, and an LLM agent has generated a Python script for a specific node in the DAG to create the shape for that component of the object. You will be provided with the DAG, the description of the specific node, the generated code and a set of image renderings of the generated shape. Your task is to evaluate the generation result based on the following criteria and provide feedback for each criterion, looking at both the generated code and the rendered images of the shape. The images are rendered from views in the order of front-right-top view (perspective, while the rest are orthographic), front and back, left and right, top and bottom. You should focus on the shape of the object, not the material, colour or texture since the object is rendered as raw mesh and the focus is on its shape.

On a scale of 1 to 10 (significant flaws score 1, generally acceptable score 5, and perfect examples score 10):
- **Structural Integrity**: Is the generated shape structurally sound? Does it have any missing or broken parts?
- **Geometric Accuracy**: Does the generated shape accurately represent the geometric properties of the node? Are the dimensions and proportions correct?
- **Alignment with Description**: Does the generated shape match the description provided in the DAG? 
- **Code Validity**: Does the code work as intended, that you can locate and make sense between the code and the generated shape?
- **Visual Quality**: How visually appealing is the generated shape? Does it look realistic and well-formed?

# Format

For each criterion, write down your observations and reasonings first and then provide the score, followed by some feedback for improvement. Use the following jsonl format with exactly the same keys: (wrap the whole jsonl in one jsonl code block, and each line is a jsonl object)

```jsonl
{{"criterion": "Structural Integrity", "observations": "<your observations here>", "reasoning": "<your reasoning here>", "score": <1-10 as integers not strings>, "feedback": "<your feedback here>"}}
{{"criterion": "Geometric Accuracy",...}}
{{"criterion": "Alignment with Description",...}}
{{"criterion": "Code Validity",...}}
{{"criterion": "Visual Quality",...}}
```

# DAG Representation

{dag_str}

# Node to be Evaluated

{node_str}

# Generated Code

{code_str}

# Evaluation
"""
    return prompt


if __name__ == '__main__':
    print(node_eval_prompt("<DAG>", "<node>", "<code>"))
