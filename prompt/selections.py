'''
Select best entry.
'''
from dag.dag import DAG, Node
from llm.llm_utils import encode_image

def bbox_select_init_prompt(dag_str: str, colour_str: str):
    prompt = f"""
A shape has been decomposed into a Directed-Acyclic-Graph (DAG) representation with the nodes being the shape's different components and each come with descriptions of their own shape and bounding volume. You will be given a list of images, of different attempts to generate bounding boxes for all nodes in the DAG. Each node and bounding box has been assigned colours for you to tell them apart. These attempts may not be perfect and you need to select the best one.

# DAG Representation

{dag_str}

# Node Colours

{colour_str}

# Bounding Box Images
""" 
    return prompt

def bbox_mark_selection_prompt():
    prompt = f"""
# Bounding Box Selection Instruction

Based on DAG description and above images, please select the best bounding box generation result for the shape. You may start by writing down your observations and reasonings, and in the end please provide your selection in the following format:


```jsonl
{{"best_bbox": "Bounding Box Image i"}}
```

When there are no images given, write "Bounding Box Image -1"; when there are only one image present, just select it. Do not provide other types of responses. Use only indices provided along with the images. As long as there are images present, you must provide a selection. Never provide a non-numerical or non-integer value for image index.
"""
    return prompt

def select_best_bbox_prep(dag: DAG, BBOX_IMG_PATHS: list[str]):
    '''
    craft the chat history and supply prompt
    '''
    dag_str = "<DAG>"
    colour_str = "<color mappings>"
    history = []
    history.append({"role": "user", "content": bbox_select_init_prompt(dag_str, colour_str)})
    for IMG_PATH in BBOX_IMG_PATHS:
        history.append(
            {"role": "user", 
             "content": [
                 {"type": "text", 
                  "text": f"Bounding Box Image {len(history) - 1}"
                  },
                  *[
                      {"type": "image_url",
                       "image_url": {
                           "url": f"data:image/png;base64,{encode_image(IMG_PATH)}",
                       }
                      }
                  ]
             ]
            }
        )
    user_msg = bbox_mark_selection_prompt()
    return user_msg, history

def node_select_init_prompt(dag_str: str, node_str: str):
    prompt = f"""
A shape has been decomposed into a Directed-Acyclic-Graph (DAG) representation with the nodes being the shape's different components and each come with descriptions of their own shape. You will be given a list of images, of different attempts to generate the shape of one node in the DAG. These attempts may not be perfect and you need to select the best one. You do not need to worry about the bounding volume description, as they are fitted automatically afterwards. Focus on the geometry of the node's shape to make your selection.

# DAG Representation

{dag_str}

# Target Node

{node_str}

# Node Images
"""
    return prompt

def node_mark_selection_prompt():
    prompt = f"""
# Node Selection Instruction

Based on DAG description and above images, please select the best node shape generation result. You may start by writing down your observations and reasonings, and in the end please provide your selection in the following format:


```jsonl
{{"best_node": "Node Image i"}}
```

When there are no images given, write "NA"; when there are only one image present, just select it. Do not provide other types of responses. Use only indices provided along with the images. As long as there are images present, you must provide a selection. 
"""
    return prompt

def select_best_node_prep(dag: DAG, node: Node, NODE_IMG_PATHS: list[str]):
    '''
    craft the chat history and supply prompt
    '''
    dag_str = dag.to_str()
    node_str = node.to_str(md_list=False)
    history = []
    history.append({"role": "user", "content": node_select_init_prompt(dag_str, node_str)})
    for IMG_PATH in NODE_IMG_PATHS:
        history.append(
            {"role": "user", 
             "content": [
                 {"type": "text", 
                  "text": f"Node Image {len(history) - 1}"
                  },
                  *[
                      {"type": "image_url",
                       "image_url": {
                           "url": f"data:image/png;base64,{encode_image(IMG_PATH)}",
                       }
                      }
                  ]
             ]
            }
        )
    user_msg = node_mark_selection_prompt()
    return user_msg, history


if __name__ == '__main__':
    print(select_best_bbox_prep(None, [])[0])

