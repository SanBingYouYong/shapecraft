import os
import numpy as np
from datetime import datetime
import pandas as pd
import yaml
from colorama import Fore
from dataclasses import dataclass, field
from llm.llms import Models

from utils.consts import *


def job_name():
    '''
    Generates a new job name based on the current date and existing runs on the same date.
    '''
    current_date = datetime.now().strftime("%y%m%d")
    existing_runs = [d for d in os.listdir(RUNS_FOLDER_) if os.path.isdir(os.path.join(RUNS_FOLDER_, d)) and d.startswith(current_date)]
    run_id = max([int(d.split('_')[-1]) for d in existing_runs if d.split('_')[-1].isdigit()] + [0]) + 1
    return f"{current_date}_{run_id:03d}"

def load_cap3D_shapenet(num_lines: int=5, skip: int=0):
    csv_path = os.path.join(PROJ_ROOT_, "dataset", "Cap3D_automated_ShapeNet.csv")
    with open(csv_path, "r", encoding="utf-8") as f:
        lines = f.readlines()[skip:skip + num_lines]
    shapenet_texts = ["".join(line.strip().split(",")[1:]) for line in lines if line.strip()]
    return shapenet_texts

def load_cap3D_objaverse(num_lines: int=5, skip: int=0):
    '''
    Now with chunked reading.
    '''
    csv_path = os.path.join(PROJ_ROOT_, "dataset", "Cap3D_automated_Objaverse_full.csv")
    # just read the corresponding chunk
    chunk_size = 100 + (num_lines + skip) // 10
    chunks = pd.read_csv(csv_path, chunksize=chunk_size, iterator=True, header=None)
    # skip the specified number of lines
    for _ in range(skip // chunk_size):
        next(chunks)
    chunk = next(chunks)
    # get the first num_lines lines after skipping
    lines = chunk.iloc[skip % chunk_size: skip % chunk_size + num_lines].values.tolist()
    # extract the second element (shape description) from each line
    objaverse_texts = [line[1] for line in lines if len(line) > 1]
    return objaverse_texts

def load_cap3D_ABO(first_n_keys: int=5, keep_only_longest: bool=True):
    """Reads a .pkl file (like Cap3D_human_ABO.pkl) using numpy and returns its contents."""
    pkl_path = os.path.join(PROJ_ROOT_, "dataset", "Cap3D_human_ABO.pkl")
    data = np.load(pkl_path, allow_pickle=True)
    # get the first n keys
    keys = list(data.keys())[:first_n_keys]
    # get the values for the keys
    abo_texts = {key: data[key] for key in keys}
    # if keep_only_longest is True, keep only the longest text for each key
    if keep_only_longest:
        for key in keys:
            abo_texts[key] = [str(max(data[key], key=len))]
    else:
        for key in keys:
            abo_texts[key] = [str(item) for item in data[key]]
    return abo_texts

@dataclass
class SamplingConfig:
    paths: int = 1
    steps: int = 3
    earlystop_score: int = 9

    def __post_init__(self):
        if self.paths < 1:
            raise ValueError("Number of paths must be at least 1.")
        if self.steps < 1:
            raise ValueError("Number of steps must be at least 1.")
        if self.earlystop_score < 0 or self.earlystop_score > 10:
            raise ValueError("Early stop score must be between 0 and 10.")
    
    def __str__(self):
        return f"{Fore.BLUE}{self.paths} {self.steps}{Fore.RESET}-step paths, early stopping at score {Fore.BLUE}{self.earlystop_score}/10{Fore.RESET}"
    
    def to_dict(self):
        return {
            "paths": self.paths,
            "steps": self.steps,
            "earlystop_score": self.earlystop_score
        }
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            paths=config_dict.get("paths", 1),
            steps=config_dict.get("steps", 3),
            earlystop_score=config_dict.get("earlystop_score", 9)
        )

@dataclass
class DAGModels:
    initia: Models = Models.GEMINI_25_FLASH
    evalua: Models = Models.GEMINI_25_FLASH
    update: Models = Models.GEMINI_25_FLASH

    def __post_init__(self):
        if not isinstance(self.initia, Models):
            raise ValueError("Initial model must be an instance of Models.")
        if not isinstance(self.evalua, Models):
            raise ValueError("Evaluation model must be an instance of Models.")
        if not isinstance(self.update, Models):
            raise ValueError("Update model must be an instance of Models.")
        
    def __str__(self):
        return f"Model for > initialization: {self.initia} | evaluation: {self.evalua} | update: {self.update}"
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            initia=Models.from_name(config_dict.get("initia", None)),
            evalua=Models.from_name(config_dict.get("evalua", None)),
            update=Models.from_name(config_dict.get("update", None))
        )

@dataclass
class SamplingModels:
    coding: Models = Models.GEMINI_2_FLASH
    evalua: Models = Models.GEMINI_2_FLASH

    def __post_init__(self):
        if not isinstance(self.coding, Models):
            raise ValueError("Coding model must be an instance of Models.")
        if not isinstance(self.evalua, Models):
            raise ValueError("Evaluation model must be an instance of Models.")
    
    def __str__(self):
        return f"Model for > coding: {self.coding} | evaluation: {self.evalua}"
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            coding=Models.from_name(config_dict.get("coding", None)),
            evalua=Models.from_name(config_dict.get("evalua", None))
        )
        
@dataclass
class SelectionModels:
    bbox: Models = Models.GEMINI_2_FLASH
    node: Models = Models.GEMINI_2_FLASH

    def __post_init__(self):
        if not isinstance(self.bbox, Models):
            raise ValueError("Bounding box model must be an instance of Models.")
        if not isinstance(self.node, Models):
            raise ValueError("Node model must be an instance of Models.")
        
    def __str__(self):
        return f"Model for > bounding box: {self.bbox} | node: {self.node}"
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            bbox=Models.from_name(config_dict.get("bbox", None)),
            node=Models.from_name(config_dict.get("node", None))
        )

@dataclass
class ModelChoices:
    dag: DAGModels = field(default_factory=DAGModels)
    bbox: SamplingModels = field(default_factory=lambda: SamplingModels(coding=Models.GEMINI_25_FLASH, evalua=Models.GEMINI_25_FLASH))
    node: SamplingModels = field(default_factory=SamplingModels)
    global_update: SamplingModels = field(default_factory=lambda: SamplingModels(coding=Models.GEMINI_25_FLASH, evalua=Models.GEMINI_25_FLASH))
    selection: SelectionModels = field(default_factory=SelectionModels)

    def __post_init__(self):
        if not isinstance(self.dag, DAGModels):
            raise ValueError("DAG models must be an instance of DAGModels.")
        if not isinstance(self.bbox, SamplingModels):
            raise ValueError("Bounding box models must be an instance of SamplingModels.")
        if not isinstance(self.node, SamplingModels):
            raise ValueError("Node models must be an instance of SamplingModels.")
        if not isinstance(self.global_update, SamplingModels):
            raise ValueError("Global update models must be an instance of SamplingModels.")
        if not isinstance(self.selection, SelectionModels):
            raise ValueError("Selection models must be an instance of SelectionModels.")
    
    def __str__(self):
        output = "Model choices:\n"
        output += f"- DAG {self.dag}\n"
        output += f"- BBox {self.bbox}\n"
        output += f"- Node {self.node}\n"
        output += f"- Global Update {self.global_update}\n"
        output += f"- Selection {self.selection}\n"
        return output
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            dag=DAGModels.from_dict(config_dict.get("dag", {})),
            bbox=SamplingModels.from_dict(config_dict.get("bbox", {})),
            node=SamplingModels.from_dict(config_dict.get("node", {})),
            global_update=SamplingModels.from_dict(config_dict.get("global_update", {})),
            selection=SelectionModels.from_dict(config_dict.get("selection", {}))
        )

@dataclass
class RunConfig:
    node_sampling: SamplingConfig = field(default_factory=SamplingConfig)
    edge_sampling: SamplingConfig = field(default_factory=SamplingConfig)
    global_sampling: SamplingConfig = field(default_factory=SamplingConfig)
    max_error_fix_rounds: int = field(default=3)
    iter_verification_retry: int = field(default=3)
    use_wrapper_methods: bool = field(default=True)
    use_hierarchical_parsing: bool = field(default=True)
    use_bootstrapping: bool = field(default=True)
    models: ModelChoices = field(default_factory=ModelChoices)

    def __post_init__(self):
        if not isinstance(self.node_sampling, SamplingConfig):
            raise ValueError("Node sampling config must be an instance of SamplingConfig.")
        if not isinstance(self.edge_sampling, SamplingConfig):
            raise ValueError("Edge sampling config must be an instance of SamplingConfig.")
        if not isinstance(self.global_sampling, SamplingConfig):
            raise ValueError("Global sampling config must be an instance of SamplingConfig.")
        if not isinstance(self.models, ModelChoices):
            raise ValueError("Model choices must be an instance of ModelChoices.")
        if self.max_error_fix_rounds < 1:
            raise ValueError("Max error fix rounds must be at least 1.")
        if self.iter_verification_retry < 1:
            raise ValueError("Iteration verification retry must be at least 1.")
    
    def __str__(self):
        output = "Run configuration:\n"
        output += f"- Node sampling: {self.node_sampling}\n"
        output += f"- Edge sampling: {self.edge_sampling}\n"
        output += f"- Global sampling: {self.global_sampling}\n"
        output += f"- Max error fix rounds: {Fore.BLUE}{self.max_error_fix_rounds}{Fore.RESET}\n"
        output += f"- Iteration verification retry: {Fore.BLUE}{self.iter_verification_retry}{Fore.RESET}\n"
        output += f"- Using wrapper methods: {Fore.BLUE}{self.use_wrapper_methods}{Fore.RESET}\n"
        output += f"- Using hierarchical parsing: {Fore.BLUE}{self.use_hierarchical_parsing}{Fore.RESET}\n"
        output += f"- Using bootstrapping: {Fore.BLUE}{self.use_bootstrapping}{Fore.RESET}\n"
        output += str(self.models)
        return output
    
    @classmethod
    def from_dict(cls, config_dict):
        return cls(
            node_sampling=SamplingConfig.from_dict(config_dict.get("node_sampling", {})),
            edge_sampling=SamplingConfig.from_dict(config_dict.get("edge_sampling", {})),
            global_sampling=SamplingConfig.from_dict(config_dict.get("global_sampling", {})),
            max_error_fix_rounds=config_dict.get("max_error_fix_rounds", 3),
            iter_verification_retry=config_dict.get("iter_verification_retry", 3),
            use_wrapper_methods=config_dict.get("use_wrapper_methods", True),
            use_hierarchical_parsing=config_dict.get("use_hierarchical_parsing", True),
            use_bootstrapping=config_dict.get("use_bootstrapping", True),
            models=ModelChoices.from_dict(config_dict.get("models", {}))
        )
    
    @classmethod
    def load_from_yaml_path(cls, yaml_path: str):
        if not os.path.exists(yaml_path):
            raise FileNotFoundError(f"Config file {yaml_path} not found.")
        with open(yaml_path, "r") as f:
            config_dict = yaml.safe_load(f)
        return cls.from_dict(config_dict)
    
    @classmethod
    def load(cls, config_name: str):
        '''
        Loads a pre-set config from the configs folder by name without yaml suffix.

        config_name: str
            The name of the config file without the .yaml suffix.
            valid options are:
                - default
                - test_fast
                - full_qwen
                - full_gpt
        '''
        yaml_path = os.path.join(PROJ_ROOT_, "configs", f"{config_name}.yaml")
        if not os.path.exists(yaml_path):
            raise FileNotFoundError(f"Config file {yaml_path} not found.")
        return cls.load_from_yaml_path(yaml_path)


if __name__ == '__main__':
    config = RunConfig.load_from_yaml_path(os.path.join(PROJ_ROOT_, "configs", "default.yaml"))
    print(config)
