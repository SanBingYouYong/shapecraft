from prompt.dag_parsing import parse_dag_prompt, hierarchical_to_dag_prompt
from utils.code_ops import extract_jsonl
from llm.llms import Models, query
from dag.dag import DAG, Node
import json
from pipelines.pipeline_utils import RunConfig


def dag_from_response(shape_desc: str, dag_response: str) -> DAG:
    dag_jsonl = extract_jsonl(dag_response)

    # print(f"dag_jsonl: {dag_jsonl}")

    # Convert the JSONL string to a list of dictionaries
    dag_list = []
    for line in dag_jsonl.split('\n'):
        if line.strip():
            try:
                dag_list.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"Error decoding JSON: {line}")

    nodes_for_colour = []
    dag = DAG(shape_description=shape_desc)
    for item in dag_list:
        if "node" in item:
            node = Node(node_name=item["node"], shape_description=item["shape_description"], bbox_desc=item["bounding_volume"])
            dag.add_node(node)
            nodes_for_colour.append(node.node_name)

    dag.bbox.colour_nodes(nodes_for_colour)

    return dag

def get_dag(shape_desc: str, config: RunConfig) -> DAG:
    """
    Given a shape description, return the DAG representation of the shape.
    """
    # Get the DAG representation of the shape
    dag_prompt = hierarchical_to_dag_prompt(shape_desc)
    dag_response, _ = query(config.models.dag.initia, user_msg=dag_prompt)

    dag = dag_from_response(shape_desc, dag_response)
    return dag


if __name__ == '__main__':
    shape_desc = "a cylindrical coffee mug with rounded handle"
    dag = get_dag(shape_desc, config=RunConfig())
    print(dag.to_json())
    dag.save_as_json("dagwoe.json")

